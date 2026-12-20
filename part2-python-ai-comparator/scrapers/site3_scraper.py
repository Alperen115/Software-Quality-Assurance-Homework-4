from scrapers.base_scraper import BaseScraper


class Site3Scraper(BaseScraper):
    """Trendyol — güncel ürün kartı, fiyat, puan ve yorum sayısı seçicileri (canlı doğrulandı)."""
    SITE_NAME = "Trendyol"
    SHORT = "trendyol"
    HOME_URL = "https://www.trendyol.com/"
    SEARCH_URL = "https://www.trendyol.com/sr?q={q}"
    SELECTORS = {
        "search_box": "[data-testid='suggestion'], input[placeholder*='ürün'], input[type='search']",
        "cookie": "#onetrust-accept-btn-handler, .cookie-accept",
        "card": "a.product-card, .p-card-wrppr",
        "name": "h2.title, .brand-name-wrapper, .prdct-desc-cntnr",
        "price": ".single-price, .discounted-price, .price-section, .prc-box-dscntd",
        "rating": ".average-rating, .rating-score",
        "review": ".total-count, .ratingCount",
        "link": "a[href]",
    }
