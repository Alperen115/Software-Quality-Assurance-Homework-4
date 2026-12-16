# SENG 311 — Software Quality Assurance (Homework 4)

**Team Members (50/50 Split):**
- **Alperen Yıldız** — Java TestNG Core (Tasks 1.2 & 1.3) + Python Data Processing, AI Analysis & Automated Reporting (Part 2 Req 4, 5, 6 + Optional PDF)
- **Ahmet** — Java 3-Site Price Comparison (Task 1.1) + Python Web Search, Scraping & Automation Screenshots (Part 2 Req 1, 2, 3)

**Due Date:** 21 December 2026

---

## Project Overview (Brief Explanation of the Implementation)

This repository implements both parts of Homework 4 using a clean two-project monorepo:

1. **`part1-java-testng/` (40 Points — Java, Selenium WebDriver 4, TestNG 7):**
   - **Task 1.1 (`com.sqa.task1` — Ahmet):** Connects to 3 e-commerce websites via WebDriver, retrieves the price of the same product, and generates a comparison report (cheapest, average, most expensive) with screenshots.
   - **Task 1.2 (`com.sqa.task2` + `static-login-app/` — Alperen):** Provides a 2-page static login interface (`login.html` & `dashboard.html`) and verifies positive & negative authentication scenarios using TestNG assertions across **two different browsers** (Google Chrome and Microsoft Edge) configured via `testng.xml`.
   - **Task 1.3 (`com.sqa.task3` — Alperen):** Demonstrates TestNG's `@Factory` annotation by dynamically instantiating multiple independent test class objects with different browser/credential configurations and reporting execution results.

2. **`part2-python-ai-comparator/` (60 Points — Python, Selenium, BeautifulSoup/lxml, Pandas, OpenAI API):**
   - **Stage 1 (`scrapers/` — Ahmet):** Accepts user search input, searches at least 3 e-commerce sites with Selenium, parses ≥10 products (name, price, rating, review count, URL) via `BeautifulSoup(..., "lxml")`, captures automation screenshots, and writes `data/raw_products.json`.
   - **Stage 2 (`analytics/` — Alperen):** Loads the JSON contract into a structured **Pandas DataFrame** with explicit missing-value handling (`NaN`), performs 4-part AI analysis via **OpenAI / ChatGPT API**, and generates an automated 5-section **HTML + PDF** comparison report in `output/`.

---

## Repository Structure

```text
Software-Quality-Assurance-Homework-4/
├── .gitignore
├── README.md
├── presentation/                         # Presentation slides (NO separate academic report)
├── part1-java-testng/                    # Part 1: Java + Selenium + TestNG (40 pts)
│   ├── pom.xml
│   ├── testng.xml
│   ├── static-login-app/
│   │   ├── login.html
│   │   └── dashboard.html
│   ├── src/test/java/com/sqa/
│   │   ├── base/BaseTest.java
│   │   ├── task1/                        # [Ahmet] 3-Site Price Comparison
│   │   ├── task2/LoginCrossBrowserTest.java
│   │   └── task3/LoginScenarioFactory.java & LoginDynamicTest.java
│   └── screenshots/
└── part2-python-ai-comparator/           # Part 2: Python + Selenium + BS4 + Pandas + AI (60 pts)
    ├── .env.example
    ├── scrapers/                         # [Ahmet] User Input, 3-Site Selenium + BS4/lxml
    ├── analytics/                        # [Alperen] Pandas, ChatGPT API, HTML/PDF Report
    ├── data/
    │   └── mock_products.json            # Shared JSON Data Contract
    ├── screenshots/
    └── output/
```

---

## Quick Start

### Part 1 — Java + TestNG
```bash
cd part1-java-testng
mvn clean test
```
- **TestNG HTML Report:** `part1-java-testng/target/surefire-reports/emailable-report.html`
- **Run only Alperen's tasks (1.2 + 1.3):**
  ```bash
  mvn test -DsuiteXmlFile=testng-alperen.xml
  ```

### Part 2 — Python + AI Comparator
```bash
cd part2-python-ai-comparator
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # Add your OPENAI_API_KEY
python main.py
```

---

## Git Workflow
- `main`: Clean, verified integration branch.
- `alperen`: Alperen's development branch (`static-login-app/`, `base/`, `task2/`, `task3/`, `analytics/`).
- `ahmet`: Ahmet's development branch (`task1/`, `scrapers/`, `screenshots/`).
- **Never commit `.env` or API keys.**
