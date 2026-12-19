package com.sqa.base;

import org.openqa.selenium.WebDriver;
import org.testng.annotations.AfterClass;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Optional;
import org.testng.annotations.Parameters;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Duration;

/**
 * Ortak test tabanı: testng.xml'deki "browser" parametresine göre sürücü açar,
 * 15 sn'lik WebDriverWait sağlar ve her testten sonra driver.quit() çağırır.
 */
public abstract class BaseTest {

    protected WebDriver driver;
    protected WebDriverWait wait;
    protected String browserName;

    @Parameters("browser")
    @BeforeClass(alwaysRun = true)
    public void setUp(@Optional("chrome") String browser) {
        this.browserName = browser;
        this.driver = DriverFactory.create(browser);
        this.wait = new WebDriverWait(driver, Duration.ofSeconds(15));
    }

    @AfterClass(alwaysRun = true)
    public void tearDown() {
        if (driver != null) {
            driver.quit();   // zombi tarayıcı süreci kalmasın
        }
    }

    /** Proje köküne göre göreli yoldan file:// URI üretir (sabit yol yok). */
    public static String localPage(String relativePath) {
        Path p = Paths.get(relativePath).toAbsolutePath().normalize();
        return p.toUri().toString();
    }
}
