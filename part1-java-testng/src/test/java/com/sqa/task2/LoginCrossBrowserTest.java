package com.sqa.task2;

import com.sqa.base.BaseTest;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import org.testng.Assert;
import org.testng.Reporter;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.BeforeMethod;
import org.testng.annotations.Optional;
import org.testng.annotations.Parameters;
import org.testng.annotations.Test;

/**
 * Homework 4 — Part 1, Task 1.2 (Alperen):
 * Tests a 2-page static login web interface (login.html -> dashboard.html)
 * verifying both valid (positive) and invalid (negative) login scenarios
 * across TWO different browsers (Chrome and Edge) via TestNG parameters.
 */
public class LoginCrossBrowserTest extends BaseTest {

    private WebDriver driver;
    private WebDriverWait wait;
    private String activeBrowser;

    @Parameters("browser")
    @BeforeMethod(alwaysRun = true)
    public void setUp(@Optional("chrome") String browser) {
        this.activeBrowser = browser;
        this.driver = createDriver(browser);
        this.wait = createWait(driver);
        driver.get(getStaticLoginUrl());
        wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("loginForm")));
        Reporter.log("[Task 1.2 | " + activeBrowser + "] Opened login page: " + driver.getTitle(), true);
    }

    @AfterMethod(alwaysRun = true)
    public void tearDown() {
        quitDriver(driver);
    }

    private void attemptLogin(String username, String password) {
        WebElement userField = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("username")));
        WebElement passField = driver.findElement(By.id("password"));
        WebElement submitBtn = driver.findElement(By.id("loginBtn"));

        userField.clear();
        userField.sendKeys(username);
        passField.clear();
        passField.sendKeys(password);
        submitBtn.click();
    }

    @Test(priority = 1, description = "Positive: Valid credentials log in and navigate to dashboard, then logout works")
    public void testValidLoginAndLogout() {
        attemptLogin("admin", "Sqa2026!");

        wait.until(ExpectedConditions.urlContains("dashboard.html"));
        WebElement welcomeMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("welcomeMsg")));
        WebElement roleBadge = driver.findElement(By.id("userRoleBadge"));
        WebElement activeUser = driver.findElement(By.id("activeUsername"));

        Assert.assertTrue(driver.getCurrentUrl().endsWith("dashboard.html"),
                "Valid login should redirect to dashboard.html");
        Assert.assertEquals(welcomeMsg.getText(), "Welcome, Alperen Admin!",
                "Welcome greeting should display the authenticated user's name");
        Assert.assertEquals(roleBadge.getText(), "Administrator",
                "Role badge should match Administrator");
        Assert.assertEquals(activeUser.getText(), "admin");

        captureScreenshot(driver, "task2_" + activeBrowser + "_valid_login_dashboard");
        Reporter.log("[PASS | " + activeBrowser + "] Valid login verified on dashboard.html", true);

        // Also verify logout returns safely to login.html
        driver.findElement(By.id("logoutBtn")).click();
        wait.until(ExpectedConditions.urlContains("login.html"));
        Assert.assertTrue(driver.getCurrentUrl().endsWith("login.html"),
                "Logout button should redirect back to login.html");
    }

    @Test(priority = 2, description = "Negative: Correct username with wrong password must be rejected")
    public void testInvalidPasswordFailsLogin() {
        attemptLogin("admin", "WrongPassword999");

        WebElement errorMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("errorMsg")));
        Assert.assertTrue(driver.getCurrentUrl().endsWith("login.html"),
                "Invalid password must remain on login.html");
        Assert.assertTrue(errorMsg.isDisplayed(), "Error banner must be visible");
        Assert.assertTrue(errorMsg.getText().contains("Invalid username or password"),
                "Expected invalid credentials message, got: " + errorMsg.getText());

        captureScreenshot(driver, "task2_" + activeBrowser + "_invalid_password");
        Reporter.log("[PASS | " + activeBrowser + "] Wrong password properly blocked.", true);
    }

    @Test(priority = 3, description = "Negative: Unknown username with valid password must be rejected")
    public void testInvalidUsernameFailsLogin() {
        attemptLogin("nonexistent_user", "Sqa2026!");

        WebElement errorMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("errorMsg")));
        Assert.assertTrue(driver.getCurrentUrl().endsWith("login.html"),
                "Unknown username must remain on login.html");
        Assert.assertTrue(errorMsg.getText().contains("Invalid username or password"),
                "Expected invalid credentials message, got: " + errorMsg.getText());

        Reporter.log("[PASS | " + activeBrowser + "] Unknown username properly blocked.", true);
    }

    @Test(priority = 4, description = "Negative: Submitting empty username and password must be rejected")
    public void testEmptyCredentialsFailLogin() {
        attemptLogin("", "");

        WebElement errorMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("errorMsg")));
        Assert.assertTrue(driver.getCurrentUrl().endsWith("login.html"),
                "Empty submission must remain on login.html");
        Assert.assertEquals(errorMsg.getText(), "Username and password are required.",
                "Expected required-fields error message");

        Reporter.log("[PASS | " + activeBrowser + "] Empty credentials properly blocked.", true);
    }

    @Test(priority = 5, description = "Negative: Valid username with empty password must be rejected")
    public void testEmptyPasswordFailsLogin() {
        attemptLogin("student", "");

        WebElement errorMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("errorMsg")));
        Assert.assertTrue(driver.getCurrentUrl().endsWith("login.html"),
                "Empty password must remain on login.html");
        Assert.assertEquals(errorMsg.getText(), "Password is required.",
                "Expected password-required error message");

        Reporter.log("[PASS | " + activeBrowser + "] Empty password properly blocked.", true);
    }
}
