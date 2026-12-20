import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

from selenium import webdriver

SHOTS = Path(__file__).resolve().parent.parent / "screenshots"
SHOTS.mkdir(exist_ok=True)

CANDIDATES = {
    "Hepsiburada": "https://www.hepsiburada.com/ara?q={q}",
    "Trendyol": "https://www.trendyol.com/sr?q={q}",
    "Amazon TR": "https://www.amazon.com.tr/s?k={q}",
    "MediaMarkt": "https://www.mediamarkt.com.tr/tr/search.html?query={q}",
    "Pazarama": "https://www.pazarama.com/arama?q={q}",
    "Incehesap": "https://www.incehesap.com/arama/?q={q}",
    "Sinerji": "https://www.sinerji.gen.tr/arama?q={q}",
    "Itopya": "https://www.itopya.com/HomeArama/?q={q}",
}
PRICE = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,2})?\s*(?:TL|₺)|\d{4,6}(?:,\d{1,2})?\s*(?:TL|₺)")
BLOCK_WORDS = ("you have been blocked", "access denied", "captcha", "robot", "unusual traffic",
               "verify you are human", "erişim engellendi", "güvenlik doğrulaması",
               "attention required", "just a moment")


def main():
    keyword = sys.argv[1] if len(sys.argv) > 1 else "Gaming Laptop"
    results = []
    for name, url in CANDIDATES.items():
        opts = webdriver.ChromeOptions()
        opts.add_argument("--window-size=1366,900")
        opts.add_argument("--lang=tr-TR")
        driver = webdriver.Chrome(options=opts)
        try:
            print(f"\n>>> {name} açılıyor...")
            driver.get(url.format(q=quote_plus(keyword)))
            time.sleep(8)
            driver.execute_script("window.scrollBy(0, 1500);")
            time.sleep(2)
            html = driver.page_source
            low = (driver.title + " " + html[:4000]).lower()
            blocked = next((w for w in BLOCK_WORDS if w in low), None)
            n_prices = len(PRICE.findall(driver.execute_script("return document.body.innerText") or ""))
            ts = datetime.now().strftime("%H%M%S")
            shot = SHOTS / f"probe_{name.replace(' ', '')}_{ts}.png"
            driver.save_screenshot(str(shot))
            status = "ENGEL" if blocked else ("UYGUN" if n_prices >= 8 else "AZ/BOS")
            results.append((name, status, n_prices, blocked or "-", shot.name))
            print(f"    durum={status} fiyat_sayisi={n_prices} engel_isareti={blocked or '-'} baslik={driver.title[:60]!r}")
        except Exception as e:
            results.append((name, "HATA", 0, str(e)[:60], "-"))
            print(f"    HATA: {e}")
        finally:
            driver.quit()
            time.sleep(3)

    print("\n================ OZET ================")
    for r in results:
        print(f"{r[0]:<12} {r[1]:<7} fiyat={r[2]:<4} engel={r[3]:<22} ekran={r[4]}")


if __name__ == "__main__":
    main()