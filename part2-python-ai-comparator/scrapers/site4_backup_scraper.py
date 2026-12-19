from scrapers.base_scraper import BaseScraper


class BackupScraper(BaseScraper):
    """YEDEK 4. site (İtopya): 3 siteden biri çökerse ≥10 ürün eşiğini korumak için kullanılır."""
    SITE_NAME = "İtopya"
    SHORT = "itopya"
    HOME_URL = "https://www.itopya.com/"
    SEARCH_URL = "https://www.itopya.com/HomeArama/?q={q}"
    SELECTORS = {
        "search_box": "input[name='q'], input[type='search'], #search",
        "cookie": ".cookie-accept, button[id*='accept']",
        "card": ".product, .product-item",
        "name": ".title, h3, h2",
        "price": ".price, [class*='price']",
        "rating": "[class*='rating']",
        "review": "[class*='comment'], [class*='review']",
        "link": "a[href]",
    }
