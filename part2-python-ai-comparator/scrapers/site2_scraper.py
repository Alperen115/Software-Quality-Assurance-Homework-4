from scrapers.base_scraper import BaseScraper


class Site2Scraper(BaseScraper):
    """Vatan Bilgisayar — güncel ürün kartı, fiyat ve ürün puanı seçicileri (canlı doğrulandı)."""
    SITE_NAME = "Vatan Bilgisayar"
    SHORT = "vatan"
    HOME_URL = "https://www.vatanbilgisayar.com/"
    SEARCH_URL = "https://www.vatanbilgisayar.com/arama/{q}/"
    SELECTORS = {
        "search_box": "#navbar-search-input, input[name='q'], input[type='search']",
        "cookie": "#cookiesAcceptAll, .cookie-accept, button[id*='accept']",
        "card": ".product-list--list-page, .product-list",
        "name": ".product-list__product-name, h3",
        "price": ".price-basket-camp--new-price, .product-list__price, .product-list__current-price",
        "rating": ".product-card-bottom__score, .rating-percent",
        "review": ".product-list__rating-count, [class*='comment']",
        "link": "a.product-list-link, a[href]",
    }
