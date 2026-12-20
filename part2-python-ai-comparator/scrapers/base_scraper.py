"""Ortak Selenium altyapısı + BeautifulSoup/lxml ayrıştırma (Gereksinim 2 ve 3).

Selenium sayfayı açar / arama yapar / bekler; HTML elde edilince BeautifulSoup(html, "lxml") ayrıştırır.
Tüm CSS seçicileri alt sınıflardaki SELECTORS sözlüğünde durur (site değişince tek yerden güncellenir).
"""
from __future__ import annotations

import logging
import re
from datetime import datetime
from urllib.parse import quote_plus, urljoin

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

import config

log = logging.getLogger("scraper")

PRICE_RE = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?\s*(?:TL|₺)|\d{3,6}(?:,\d{1,2})?\s*(?:TL|₺)")
INT_RE = re.compile(r"\d[\d.]*")


def extract_int(text: str | None) -> int | None:
    """'(1.248 yorum)' -> 1248 ; sayı yoksa None."""
    if not text:
        return None
    m = INT_RE.search(text)
    return int(m.group().replace(".", "")) if m else None


def extract_float(text: str | None) -> float | None:
    """'4,7' / '4.7' -> 4.7 ; sayı yoksa None. 5'in üstündeyse (örn. %94) 5'lik ölçeğe çevirir."""
    if not text:
        return None
    m = re.search(r"\d+(?:[.,]\d+)?", text)
    if not m:
        return None
    v = float(m.group().replace(",", "."))
    if v > 5:
        v = round(v / 20, 1) if v <= 100 else None   # yüzde -> 5'lik ölçek
    return v


def _txt(el) -> str | None:
    return el.get_text(" ", strip=True) if el else None


def parse_results(page_source: str, base_url: str, site_name: str, selectors: dict, limit: int = 5) -> list[dict]:
    """Önce site seçicileriyle; yetmezse genel (heuristic) ayrıştırıcıyla ürün kartlarını çıkarır.
    Eksik puan / yorum sayısı için ürün ATLANMAZ, None yazılır."""
    soup = BeautifulSoup(page_source, "lxml")
    items: list[dict] = []
    seen: set[str] = set()

    def add(card, name_el, price_txt, rating_txt, review_txt, link_el):
        if not (name_el_text := name_el) or not price_txt or not link_el or not link_el.get("href"):
            return
        price_matches = PRICE_RE.findall(price_txt)
        if price_matches:
            price_txt = price_matches[-1].strip()
        url = urljoin(base_url, link_el["href"])
        if not url.startswith("http") or url in seen:
            return
        seen.add(url)
        items.append({"source_site": site_name, "product_name": name_el_text, "price_raw": price_txt,
                      "rating": extract_float(rating_txt), "review_count": extract_int(review_txt), "product_url": url})

    # 1) Site seçicileriyle
    for card in soup.select(selectors.get("card", "")) if selectors.get("card") else []:
        name_el = card.select_one(selectors.get("name", "")) if selectors.get("name") else None
        price_el = card.select_one(selectors.get("price", "")) if selectors.get("price") else None
        link_el = card if card.name == "a" and card.get("href") else card.select_one(selectors.get("link", "a[href]"))
        rating_el = card.select_one(selectors["rating"]) if selectors.get("rating") else None
        review_el = card.select_one(selectors["review"]) if selectors.get("review") else None
        add(card, _txt(name_el), _txt(price_el), _txt(rating_el), _txt(review_el), link_el)
        if len(items) >= limit:
            return items

    # 2) Genel yedek: içinde "xx.xxx TL" geçen ve link içeren en yakın kart
    if len(items) < limit:
        for node in soup.find_all(string=PRICE_RE):
            card = node.parent
            for _ in range(7):
                if card is None:
                    break
                if card.select_one("a[href]") and len(card.get_text(" ", strip=True)) < 700 and card.name not in ("body", "html"):
                    break
                card = card.parent
            if card is None or card.name in ("body", "html"):
                continue
            link_el = card if card.name == "a" else card.select_one("a[href]")
            name = None
            for cand in card.select("h1,h2,h3,h4,[class*=name],[class*=title]"):
                if _txt(cand) and not PRICE_RE.search(_txt(cand)):
                    name = _txt(cand)
                    break
            if not name and link_el is not None:
                name = link_el.get("title") or _txt(link_el)
            price = PRICE_RE.search(node).group().strip()
            rating_el = card.select_one("[class*=rating],[class*=star],[class*=puan]")
            review_el = card.select_one("[class*=review],[class*=comment],[class*=yorum]")
            add(card, name, price, _txt(rating_el), _txt(review_el), link_el)
            if len(items) >= limit:
                break
    return items[:limit]


class BaseScraper:
    SITE_NAME = "Site"
    SHORT = "site"
    HOME_URL = ""
    SEARCH_URL = ""          # {q} yer tutucusu; arama kutusu bulunamazsa doğrudan bu URL açılır
    SELECTORS: dict = {}     # card, name, price, rating, review, link, search_box, cookie

    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver: webdriver.Chrome | None = None
        self.screenshot_path: str | None = None

    # --- sürücü (Selenium Manager: elle driver indirme yok) ---
    def _make_driver(self):
        opts = webdriver.ChromeOptions()
        w, h = config.WINDOW_SIZE
        opts.add_argument(f"--window-size={w},{h}")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--lang=tr-TR")
        opts.add_argument("--disable-blink-features=AutomationControlled")
        if self.headless:
            opts.add_argument("--headless=new")
            opts.add_argument("--no-sandbox")
            opts.add_argument("--disable-dev-shm-usage")
        return webdriver.Chrome(options=opts)

    def _wait(self, timeout: int | None = None) -> WebDriverWait:
        return WebDriverWait(self.driver, timeout or config.WAIT_SECONDS)

    def _accept_cookies(self):
        sel = self.SELECTORS.get("cookie")
        if not sel:
            return
        try:
            self._wait(5).until(EC.element_to_be_clickable((By.CSS_SELECTOR, sel))).click()
        except TimeoutException:
            log.info("[%s] çerez penceresi yok, devam.", self.SITE_NAME)

    def _search(self, keyword: str):
        """Arama kutusuna yazıp Enter; kutu bulunamazsa doğrudan arama URL'sine gider."""
        self.driver.get(self.HOME_URL)
        self._accept_cookies()
        try:
            box = self._wait(8).until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, self.SELECTORS.get("search_box", "input[type='search'], input[name='q']"))))
            box.clear()
            box.send_keys(keyword + Keys.RETURN)
        except (TimeoutException, WebDriverException):
            log.warning("[%s] arama kutusu bulunamadı -> doğrudan arama URL'si.", self.SITE_NAME)
            self.driver.get(self.SEARCH_URL.format(q=quote_plus(keyword)))
            self._accept_cookies()

    def _wait_results(self):
        card_sel = self.SELECTORS.get("card")
        try:
            if card_sel:
                self._wait().until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, card_sel)))
            else:
                self._wait().until(lambda d: PRICE_RE.search(d.page_source))
        except TimeoutException:
            log.warning("[%s] ürün kartları beklenen sürede görünmedi; genel ayrıştırıcı denenecek.", self.SITE_NAME)

    def _screenshot(self) -> str:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = config.SCREENSHOT_DIR / f"{self.SHORT}_{ts}.png"
        self.driver.save_screenshot(str(path))
        self.screenshot_path = path.relative_to(config.BASE_DIR).as_posix()
        return self.screenshot_path

    def run(self, keyword: str, limit: int | None = None) -> list[dict]:
        limit = limit or config.PRODUCTS_PER_SITE
        try:
            self.driver = self._make_driver()
            self._search(keyword)
            self._wait_results()
            # ≥ limit ürün için sayfayı aşağı kaydırıp tembel yüklemeyi tetikle
            for _ in range(3):
                self.driver.execute_script("window.scrollBy(0, document.body.scrollHeight / 3);")
                self._wait(2).until(lambda d: True)
            self._screenshot()
            products = parse_results(self.driver.page_source, self.driver.current_url, self.SITE_NAME,
                                     self.SELECTORS, limit)
            log.info("[%s] %d ürün bulundu", self.SITE_NAME, len(products))
            return products
        finally:
            if self.driver:
                self.driver.quit()   # zombi Chrome kalmasın
