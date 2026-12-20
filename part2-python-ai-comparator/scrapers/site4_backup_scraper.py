from scrapers.base_scraper import BaseScraper


class BackupScraper(BaseScraper):
    """YEDEK 4. site (Pazarama): 3 siteden biri hata verirse ≥10 ürün eşiğini korur (canlı doğrulandı)."""
    SITE_NAME = "Pazarama"
    SHORT = "pazarama"
    HOME_URL = "https://www.pazarama.com/"
    SEARCH_URL = "https://www.pazarama.com/arama?q={q}"
    SELECTORS = {
        "search_box": "input[placeholder*='ara'], input[type='search'], input[name='q']",
        "cookie": "#onetrust-accept-btn-handler, .cookie-accept, button[id*='accept']",
        "card": ".product-card",
        "name": "h2, .line-clamp-2",
        "price": ".product-card__price div.font-semibold, .product-card__price p.font-semibold, .product-card__price",
        "rating": "[class*='rating'], [class*='score']",
        "review": "[class*='comment'], [class*='review']",
        "link": "a[href]",
    }
