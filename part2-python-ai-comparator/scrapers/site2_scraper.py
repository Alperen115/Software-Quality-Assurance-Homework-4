from scrapers.base_scraper import BaseScraper


class Site2Scraper(BaseScraper):
    """Vatan Bilgisayar. ⚠ Seçiciler canlı siteyle doğrulanmalıdır."""
    SITE_NAME = "Vatan Bilgisayar"
    SHORT = "vatan"
    HOME_URL = "https://www.vatanbilgisayar.com/"
    SEARCH_URL = "https://www.vatanbilgisayar.com/arama/{q}/"
    SELECTORS = {
        "search_box": "#navbar-search-input, input[name='q'], input[type='search']",
        "cookie": "#cookiesAcceptAll, .cookie-accept, button[id*='accept']",
        "card": ".product-list, .product-list--list-page",
        "name": ".product-list__product-name, h3",
        "price": ".product-list__price, .product-list__current-price",
        "rating": ".rating-percent, [class*='rating']",
        "review": ".product-list__rating-count, [class*='comment']",
        "link": "a[href]",
    }
