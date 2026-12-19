# SENG 311 – 4. Ödev: Selenium WebDriver + TestNG + ChatGPT Ürün Karşılaştırma

Teslim: yalnızca **slaytlar + kaynak kod + otomatik üretilen rapor/ekran görüntüleri** (ayrı ödev raporu yoktur).

## Kısa uygulama açıklaması
| Bölüm | Teknoloji | İçerik |
|---|---|---|
| 1.1 | Java, Selenium 4, TestNG | 3 siteden aynı ürünün fiyatı → en ucuz / ortalama / en pahalı, `price_comparison_report.html` |
| 1.2 | Java, TestNG (2 tarayıcı) | `login.html` + `dashboard.html`; 1 pozitif + 3 negatif senaryo, Chrome ve Edge |
| 1.3 | TestNG `@Factory` | 4 dinamik `LoginDynamicTest` nesnesi |
| 2 | Python, Selenium, BeautifulSoup+lxml, Pandas, OpenAI, Jinja2 | Girdi → 3+ sitede arama → ≥10 ürün → DataFrame → ChatGPT analizi → 5 bölümlü HTML (+PDF) rapor |

Veri sözleşmesi: `part2-python-ai-comparator/data/raw_products.json` (5 alan: ad, fiyat, puan, yorum sayısı, URL).

## Çalıştırma
### Bölüm 1 (Java 17+, Maven, Chrome + Edge kurulu)
```bash
cd part1-java-testng
mvn clean test                                   # tüm suite (testng.xml), demo fiyat modu
mvn test -Dprice.mode=live                       # 1.1'i gerçek sitelerle (önce src/test/resources/price-sites.properties doldurulmalı)
mvn test -DsuiteFile=testng-chrome-only.xml      # Edge yoksa
mvn test -Dheadless=true                         # pencere açmadan
```
Rapor: `target/surefire-reports/emailable-report.html`, fiyat raporu: `target/price_comparison_report.html`, ekran görüntüleri: `screenshots/`.
Sürücüler Selenium Manager ile otomatik yönetilir (internet gerekir).

### Bölüm 2 (Python 3.10+)
```bash
cd part2-python-ai-comparator
python -m venv .venv && .venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env     # içine OPENAI_API_KEY yazın (cp .env.example .env)

python main.py                                   # CANLI: ürün adını sorar, 3 siteyi tarar
python main.py --query "Gaming Laptop"
python main.py --query "Gaming Laptop" --use-mock   # B planı: scraping yok, mock veri
python main.py --query "Gaming Laptop" --use-mock --offline-demo   # B planı: OpenAI da yok (yerel yedek analiz, raporda açıkça etiketli)
python main.py --query "Gaming Laptop" --no-pdf     # PDF üretimini atla
python main.py --query "Gaming Laptop" --headless   # tarayıcı penceresiz (demo için önerilmez)
pytest -q tests                                  # 12 birim/entegrasyon testi (internet gerekmez)
```
Çıktılar: `output/comparison_report.html` ve `.pdf` (PDF, kurulu Chrome/Edge ile üretilir), `screenshots/`.

## Önemli notlar
* Site seçicileri (`scrapers/site*_scraper.py`, `SELECTORS`) ve `price-sites.properties` canlı sitelerle **sizin makinenizde doğrulanmalıdır**; siteler HTML'ini sık değiştirir. Seçici tutmazsa genel (fiyat regex'li) ayrıştırıcı devreye girer.
* `data/mock_products.json` yalnızca geliştirme/yedek içindir (15 kayıt: 1 mükerrer, 1 bozuk fiyat, 3 eksik puan).
* `.env` Git'e eklenmez (`.gitignore`).
* OpenAI anahtarı yoksa / API hata verirse `main.py` çökmez; raporda **"Offline Deterministic Preview"** olarak açıkça etiketlenen yedek analize geçer. Teslim edilecek rapor mutlaka gerçek anahtarla üretilmelidir.
