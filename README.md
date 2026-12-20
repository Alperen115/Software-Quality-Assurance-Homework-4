# SENG 311 — Yazılım Kalite Güvencesi (4. Ödev)

**Grup Üyeleri (50/50 Görev Dağılımı):**
- **Alperen Yıldız:** Java TestNG altyapısı, Görev 1.2 (Statik Login + Chrome/Edge), Görev 1.3 (`@Factory`), Python Veri İşleme (Pandas + `NaN` yönetimi), OpenAI/ChatGPT Analizi ve 5 Bölümlü Otomatik HTML/PDF Raporlama
- **Ahmet:** Java Görev 1.1 (3 Site Aynı Ürün Fiyat Karşılaştırması), Python Web Otomasyonu (Kullanıcı Girdisi, 3+ E-Ticaret Sitesinde Selenium Arama, BeautifulSoup + lxml Ayrıştırma, Alaka Filtresi, Ekran Görüntüleri)

> **Teslimat Kuralı:** Ayrı bir akademik ödev raporu yoktur; yalnızca **kaynak kodlar, sunum slaytları, otomatik üretilen karşılaştırma raporları (HTML/PDF) ve Selenium ekran görüntüleri** sunulmaktadır.

---

## Kısa Uygulama Açıklaması (Brief Explanation of the Implementation)

| Bölüm | Teknoloji | Uygulanan Kapsam |
|---|---|---|
| **1.1** | Java 17+, Selenium 4.55, TestNG 7.10 | 3 gerçek e-ticaret sitesinden (**N11, Trendyol, Vatan Bilgisayar**) aynı ürünün (`Apple iPhone 15 128 GB Siyah`) fiyatını çeker; en ucuz, ortalama ve en pahalı fiyatları hesaplayıp `target/price_comparison_report.html` ve ekran görüntüleri (`screenshots/task1_site1..3.png`) üretir. |
| **1.2** | Java, Selenium 4.55, TestNG (2 Tarayıcı) | 2 sayfalı statik giriş arayüzü (`static-login-app/login.html` & `dashboard.html`); doğru ve yanlış/boş kimliklerle pozitif + negatif TestNG senaryolarını **Google Chrome** ve **Microsoft Edge** üzerinde doğrular. |
| **1.3** | Java, TestNG `@Factory` | `LoginScenarioFactory` çalışma zamanında farklı tarayıcı/kimlik kombinasyonları için 4 bağımsız `LoginDynamicTest` nesnesi üretip çalıştırır ve `emailable-report.html`'de ayrı satırlarda raporlar. |
| **2** | Python 3.12, Selenium, BeautifulSoup + lxml, Pandas, OpenAI/ChatGPT, Jinja2 | Kullanıcıdan ürün/kategori alır → **N11, Vatan Bilgisayar, Trendyol** (+ yedek **Pazarama**) sitelerinde otomatik arama yapar → ≥10 ürün (hedef 15) için ad, fiyat, puan, yorum sayısı ve URL çıkarır → Pandas DataFrame'de temizleyip eksik verileri `NaN`/`pd.NA` olarak yönetir → ChatGPT / OpenAI API ile 4 maddelik analiz + sonuç üretir → 5 bölümlü otomatik **HTML + PDF** rapor oluşturur. |

Ortak veri sözleşmesi: `part2-python-ai-comparator/data/raw_products.json`

---

## Çalıştırma Komutları

### Bölüm 1 — Java + Selenium WebDriver + TestNG (40 Puan)
```powershell
cd part1-java-testng

# Tüm suite'i CANLI 3 e-ticaret sitesi + Chrome & Edge + @Factory ile çalıştır:
mvn clean test

# İnternet yoksa B planı (yerel fixture fiyat sayfaları):
mvn test -Dprice.mode=demo

# Sadece Chrome ile çalıştırmak için:
mvn test -DsuiteFile=testng-chrome-only.xml
```
- **TestNG Raporu:** `part1-java-testng/target/surefire-reports/emailable-report.html`
- **Fiyat Karşılaştırma Raporu:** `part1-java-testng/target/price_comparison_report.html`
- **Ekran Görüntüleri:** `part1-java-testng/screenshots/`

### Bölüm 2 — Python + Selenium + BS4/lxml + Pandas + ChatGPT (60 Puan)
```powershell
cd part2-python-ai-comparator
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # OpenAI API kullanacaksanız OPENAI_API_KEY girin

# 1) CANLI uçtan uca çalıştırma (OpenAI API ile):
python main.py
python main.py --query "Gaming Laptop"

# 2) CANLI scraping + ChatGPT Web (chatgpt.com) modu (API anahtarı gerekmeden):
python main.py --query "Gaming Laptop" --write-prompt
# -> data/ai_prompt.txt içeriğini chatgpt.com'a yapıştırıp JSON yanıtı data/ai_response.json olarak kaydedin:
python main.py --query "Gaming Laptop" --input-json data/raw_products.json --ai-json data/ai_response.json

# 3) B planı (mock veri veya yerel önizleme):
python main.py --query "Gaming Laptop" --use-mock --offline-demo

# 4) Otomatik birim ve entegrasyon testleri (30 test, internet gerekmez):
pytest -q tests
```
- **Otomatik Raporlar:** `part2-python-ai-comparator/output/comparison_report.html` ve `comparison_report.pdf`
- **Temizlenmiş Veri Seti:** `part2-python-ai-comparator/data/processed_products.csv`
- **Otomasyon Ekran Görüntüleri:** `part2-python-ai-comparator/screenshots/`
