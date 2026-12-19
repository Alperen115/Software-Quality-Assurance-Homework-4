from scrapers.base_scraper import BaseScraper


class Site3Scraper(BaseScraper):
    """Teknosa. ⚠ Seçiciler canlı siteyle doğrulanmalıdır."""
    SITE_NAME = "Teknosa"
    SHORT = "teknosa"
    HOME_URL = "https://www.teknosa.com/"
    SEARCH_URL = "https://www.teknosa.com/arama/?s={q}"
    SELECTORS = {
        "search_box": "input[name='s'], input[type='search'], #search-input",
        "cookie": "#onetrust-accept-btn-handler, .cookie-accept",
        "card": ".prd, .product-item",
        "name": ".prd-title, .prd-name, h3",
        "price": ".prd-prc2, .prd-prc1, .prc",
        "rating": ".prd-rating, [class*='rating']",
        "review": ".prd-comment, [class*='comment']",
        "link": "a.prd-link, a[href]",
    }
