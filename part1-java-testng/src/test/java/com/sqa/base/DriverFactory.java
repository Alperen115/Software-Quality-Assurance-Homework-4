package com.sqa.base;

import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.edge.EdgeDriver;
import org.openqa.selenium.edge.EdgeOptions;
import org.openqa.selenium.firefox.FirefoxDriver;
import org.openqa.selenium.firefox.FirefoxOptions;

/**
 * Tarayıcı üretici. Sürücüler Selenium Manager ile otomatik yönetilir
 * (chromedriver.exe / msedgedriver.exe elle indirilmez, sabit yol yoktur).
 * -Dheadless=true ile pencere açmadan da çalıştırılabilir.
 */
public final class DriverFactory {

    private DriverFactory() { }

    public static boolean isHeadless() {
        return Boolean.parseBoolean(System.getProperty("headless", "false"));
    }

    public static WebDriver create(String browser) {
        String b = browser == null ? "chrome" : browser.trim().toLowerCase();
        boolean headless = isHeadless();
        switch (b) {
            case "edge": {
                EdgeOptions o = new EdgeOptions();
                o.addArguments("--window-size=1366,900", "--disable-notifications", "--lang=tr-TR",
                        "--disable-blink-features=AutomationControlled");
                if (headless) { o.addArguments("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"); }
                return new EdgeDriver(o);
            }
            case "firefox": {
                FirefoxOptions o = new FirefoxOptions();
                o.addArguments("--width=1366", "--height=900");
                if (headless) { o.addArguments("-headless"); }
                return new FirefoxDriver(o);
            }
            case "chrome":
            default: {
                ChromeOptions o = new ChromeOptions();
                o.addArguments("--window-size=1366,900", "--disable-notifications", "--lang=tr-TR",
                        "--disable-blink-features=AutomationControlled");
                if (headless) { o.addArguments("--headless=new", "--no-sandbox", "--disable-dev-shm-usage"); }
                return new ChromeDriver(o);
            }
        }
    }
}
