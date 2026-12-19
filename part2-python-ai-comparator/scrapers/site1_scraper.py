from scrapers.base_scraper import BaseScraper


class Site1Scraper(BaseScraper):
    """N11. ⚠ Seçiciler canlı siteyle 1. günde doğrulanmalıdır; tutmazsa genel ayrıştırıcı devreye girer."""
    SITE_NAME = "N11"
    SHORT = "n11"
    HOME_URL = "https://www.n11.com/"
    SEARCH_URL = "https://www.n11.com/arama?q={q}"
    SELECTORS = {
        "search_box": "#searchData, input[name='q']",
        "cookie": "#userKvkkContainer .btn, .cookie-accept, button[id*='accept']",
        "card": "li.column, div.pro",
        "name": ".productName, h3",
        "price": ".priceContainer ins, .newPrice ins, ins",
        "rating": ".ratingCont .rating, .rate",
        "review": ".ratingCont .ratingText, .rateCount",
        "link": "a.plink, a[href]",
    }
