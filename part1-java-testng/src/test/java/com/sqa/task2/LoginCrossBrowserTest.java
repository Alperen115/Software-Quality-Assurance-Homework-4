package com.sqa.task2;

import com.sqa.base.BaseTest;
import com.sqa.base.ScreenshotUtil;
import org.openqa.selenium.By;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.testng.Assert;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.Test;

/**
 * Görev 1.2 — 2 statik sayfa (login.html + dashboard.html), 2 tarayıcı (testng.xml parametresi).
 * 1 pozitif + 3 negatif senaryo + çıkış testi.
 */
public class LoginCrossBrowserTest extends BaseTest {

    private static final String LOGIN = "static-login-app/login.html";

    @BeforeMethod(alwaysRun = true)
    public void openLogin() {
        driver.get(localPage(LOGIN));
        // Önceki testten kalan oturumu temizle
        ((org.openqa.selenium.JavascriptExecutor) driver).executeScript("sessionStorage.clear();");
        driver.navigate().refresh();
        wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("loginBtn")));
    }

    private void login(String user, String pass) {
        driver.findElement(By.id("username")).clear();
        driver.findElement(By.id("username")).sendKeys(user);
        driver.findElement(By.id("password")).clear();
        driver.findElement(By.id("password")).sendKeys(pass);
        driver.findElement(By.id("loginBtn")).click();
    }

    @Test(description = "POZİTİF: doğru kullanıcı + doğru şifre -> dashboard")
    public void validLoginShowsDashboard() {
        login("admin", "Sqa2026!");
        wait.until(ExpectedConditions.urlContains("dashboard.html"));
        wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("welcomeMsg")));
        Assert.assertTrue(driver.getCurrentUrl().contains("dashboard.html"), "dashboard.html açılmalı");
        Assert.assertEquals(driver.findElement(By.id("welcomeMsg")).getText(), "Hoş geldiniz, admin!");
        ScreenshotUtil.saveStamped(driver, "login_" + browserName + "_positive");
    }

    @Test(description = "NEGATİF: doğru kullanıcı + yanlış şifre")
    public void wrongPasswordShowsError() {
        login("admin", "YanlisSifre");
        wait.until(ExpectedConditions.textToBePresentInElementLocated(By.id("errorMsg"), "Hatalı"));
        Assert.assertTrue(driver.getCurrentUrl().contains("login.html"), "yönlendirme olmamalı");
        Assert.assertEquals(driver.findElement(By.id("errorMsg")).getText(), "Hatalı kullanıcı adı veya şifre.");
        ScreenshotUtil.saveStamped(driver, "login_" + browserName + "_wrong_password");
    }

    @Test(description = "NEGATİF: yanlış kullanıcı + doğru şifre")
    public void wrongUserShowsError() {
        login("hacker", "Sqa2026!");
        wait.until(ExpectedConditions.textToBePresentInElementLocated(By.id("errorMsg"), "Hatalı"));
        Assert.assertTrue(driver.getCurrentUrl().contains("login.html"));
        Assert.assertFalse(driver.getCurrentUrl().contains("dashboard.html"));
        ScreenshotUtil.saveStamped(driver, "login_" + browserName + "_wrong_user");
    }

    @Test(description = "NEGATİF: boş alanlar -> zorunlu alan uyarısı")
    public void emptyFieldsShowRequiredMessage() {
        login("", "");
        wait.until(ExpectedConditions.textToBePresentInElementLocated(By.id("errorMsg"), "zorunludur"));
        Assert.assertEquals(driver.findElement(By.id("errorMsg")).getText(), "Kullanıcı adı ve şifre zorunludur.");
        Assert.assertTrue(driver.getCurrentUrl().contains("login.html"));
        ScreenshotUtil.saveStamped(driver, "login_" + browserName + "_empty");
    }

    @Test(description = "Çıkış butonu oturumu kapatır ve login'e döner",
          dependsOnMethods = "validLoginShowsDashboard", alwaysRun = false)
    public void logoutReturnsToLogin() {
        login("admin", "Sqa2026!");
        wait.until(ExpectedConditions.urlContains("dashboard.html"));
        driver.findElement(By.id("logoutBtn")).click();
        wait.until(ExpectedConditions.urlContains("login.html"));
        Assert.assertTrue(driver.findElement(By.id("loginBtn")).isDisplayed());
    }
}
