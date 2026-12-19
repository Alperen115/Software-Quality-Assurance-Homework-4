package com.sqa.task3;

import com.sqa.base.BaseTest;
import com.sqa.base.DriverFactory;
import com.sqa.base.ScreenshotUtil;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import org.testng.Assert;
import org.testng.ITest;
import org.testng.annotations.AfterClass;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

import java.time.Duration;

/**
 * @Factory tarafından kurucu parametreleriyle üretilen bağımsız test nesnesi.
 * Her nesnenin kendi @BeforeClass -> @Test -> @AfterClass yaşam döngüsü ve kendi tarayıcısı vardır.
 */
public class LoginDynamicTest implements ITest {

    private final String browser;
    private final String username;
    private final String password;
    private final boolean shouldSucceed;

    private WebDriver driver;
    private WebDriverWait wait;

    public LoginDynamicTest(String browser, String username, String password, boolean shouldSucceed) {
        this.browser = browser;
        this.username = username;
        this.password = password;
        this.shouldSucceed = shouldSucceed;
    }

    /** Raporda her örneğin ayrı satır olarak görünmesi için. */
    @Override
    public String getTestName() {
        String u = username.isEmpty() ? "<boş>" : username;
        return "Login[" + browser + ", user=" + u + ", beklenen=" + (shouldSucceed ? "BAŞARILI" : "BAŞARISIZ") + "]";
    }

    @BeforeClass(alwaysRun = true)
    public void open() {
        driver = DriverFactory.create(browser);
        wait = new WebDriverWait(driver, Duration.ofSeconds(15));
        driver.get(BaseTest.localPage("static-login-app/login.html"));
        wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("loginBtn")));
    }

    @Test
    public void loginScenario() {
        driver.findElement(By.id("username")).sendKeys(username);
        driver.findElement(By.id("password")).sendKeys(password);
        driver.findElement(By.id("loginBtn")).click();

        if (shouldSucceed) {
            wait.until(ExpectedConditions.urlContains("dashboard.html"));
            wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("welcomeMsg")));
            Assert.assertEquals(driver.findElement(By.id("welcomeMsg")).getText(),
                    "Hoş geldiniz, " + username + "!");
        } else {
            wait.until(ExpectedConditions.not(ExpectedConditions.textToBe(By.id("errorMsg"), "")));
            Assert.assertFalse(driver.findElement(By.id("errorMsg")).getText().isEmpty(), "Hata mesajı beklenirdi");
            Assert.assertTrue(driver.getCurrentUrl().contains("login.html"), "Yönlendirme olmamalı");
        }
        ScreenshotUtil.saveStamped(driver, "factory_" + browser + "_" + (username.isEmpty() ? "empty" : username));
    }

    @AfterClass(alwaysRun = true)
    public void close() {
        if (driver != null) { driver.quit(); }
    }
}
