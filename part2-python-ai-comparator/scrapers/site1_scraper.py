from scrapers.base_scraper import BaseScraper


class Site1Scraper(BaseScraper):
    """N11 — güncel ürün kartı, fiyat ve yorum sayısı seçicileri (canlı doğrulandı)."""
    SITE_NAME = "N11"
    SHORT = "n11"
    HOME_URL = "https://www.n11.com/"
    SEARCH_URL = "https://www.n11.com/arama?q={q}"
    SELECTORS = {
        "search_box": "#searchData, input[name='q']",
        "cookie": "#userKvkkContainer .btn, .cookie-accept, button[id*='accept']",
        "card": "div.product-deal-products__item, a.product-item, li.column, div.pro",
        "name": ".product-card__detail-title, .product-title, .productName, h3",
        "price": ".product-card__detail-finalPriceDiv, .newPrice ins, .priceContainer ins, ins",
        "rating": ".rating-score",
        "review": ".product-card__detail__rate, .rate-number-text, .ratingText",
        "link": "a.plink, a[href]",
    }
