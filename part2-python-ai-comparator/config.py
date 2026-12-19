"""Merkezi yol ve ayar tanımları. Sabit (hardcoded) yol yok: hepsi bu dosyanın konumuna göredir."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SCREENSHOT_DIR = BASE_DIR / "screenshots"
OUTPUT_DIR = BASE_DIR / "output"

RAW_JSON = DATA_DIR / "raw_products.json"
MOCK_JSON = DATA_DIR / "mock_products.json"

PRODUCTS_PER_SITE = 5        # site başı hedef (3 site x 5 = 15 ürün)
MIN_TOTAL_PRODUCTS = 10      # ödev alt sınırı
WAIT_SECONDS = 20            # WebDriverWait süresi
WINDOW_SIZE = (1366, 900)

for _d in (DATA_DIR, SCREENSHOT_DIR, OUTPUT_DIR):
    _d.mkdir(parents=True, exist_ok=True)
