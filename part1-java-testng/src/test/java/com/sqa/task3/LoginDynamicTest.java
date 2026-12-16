package com.sqa.task3;

import com.sqa.base.BaseTest;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import org.testng.Assert;
import org.testng.ITest;
import org.testng.Reporter;
import org.testng.annotations.AfterClass;
import org.testng.annotations.BeforeClass;
import org.testng.annotations.Test;

/**
 * Dynamically instantiated test class produced by {@link LoginScenarioFactory}.
 *
 * Each @Factory instance owns an independent browser session and runs a multi-step
 * lifecycle (@BeforeClass -> verifyLoginPageLoaded -> executeLoginScenario -> @AfterClass),
 * demonstrating why TestNG @Factory is used when distinct stateful test instances are needed.
 */
public class LoginDynamicTest extends BaseTest implements ITest {

    private final String scenarioName;
    private final String browser;
    private final String username;
    private final String password;
    private final boolean expectedSuccess;
    private final String expectedAssertionText;

    private WebDriver driver;
    private WebDriverWait wait;

    public LoginDynamicTest(
            String scenarioName,
            String browser,
            String username,
            String password,
            boolean expectedSuccess,
            String expectedAssertionText) {
        this.scenarioName = scenarioName;
        this.browser = browser;
        this.username = username;
        this.password = password;
        this.expectedSuccess = expectedSuccess;
        this.expectedAssertionText = expectedAssertionText;
    }

    @Override
    public String getTestName() {
        return scenarioName;
    }

    @BeforeClass(alwaysRun = true)
    public void setUpInstance() {
        this.driver = createDriver(browser);
        this.wait = createWait(driver);
        driver.get(getStaticLoginUrl());
        Reporter.log("[Factory Instance START] " + scenarioName, true);
    }

    @Test(priority = 1, description = "Step 1: Verify login page elements are loaded for this factory instance")
    public void verifyLoginPageLoaded() {
        WebElement heading = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("pageHeading")));
        WebElement submitBtn = driver.findElement(By.id("loginBtn"));

        Assert.assertEquals(driver.getTitle(), "SENG 311 Portal — Login");
        Assert.assertTrue(heading.isDisplayed(), "Login page heading should be visible");
        Assert.assertTrue(submitBtn.isEnabled(), "Sign In button should be enabled");
    }

    @Test(priority = 2, dependsOnMethods = "verifyLoginPageLoaded",
            description = "Step 2: Execute credential validation and verify expected positive/negative outcome")
    public void executeLoginScenario() {
        WebElement userField = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("username")));
        WebElement passField = driver.findElement(By.id("password"));
        WebElement submitBtn = driver.findElement(By.id("loginBtn"));

        userField.clear();
        userField.sendKeys(username);
        passField.clear();
        passField.sendKeys(password);
        submitBtn.click();

        if (expectedSuccess) {
            wait.until(ExpectedConditions.urlContains("dashboard.html"));
            WebElement welcomeMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("welcomeMsg")));
            WebElement roleBadge = driver.findElement(By.id("userRoleBadge"));

            Assert.assertTrue(driver.getCurrentUrl().endsWith("dashboard.html"),
                    scenarioName + " should reach dashboard.html");
            Assert.assertTrue(welcomeMsg.isDisplayed(), "Welcome message should be visible");
            Assert.assertEquals(roleBadge.getText(), expectedAssertionText,
                    "Authenticated role mismatch for " + scenarioName);

            captureScreenshot(driver, "task3_factory_" + username + "_" + browser);
            Reporter.log("[Factory PASS - POSITIVE] " + scenarioName + " -> Role: " + roleBadge.getText(), true);
        } else {
            WebElement errorMsg = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("errorMsg")));

            Assert.assertTrue(driver.getCurrentUrl().endsWith("login.html"),
                    scenarioName + " should stay on login.html");
            Assert.assertTrue(errorMsg.isDisplayed(), "Error banner should be displayed");
            Assert.assertTrue(errorMsg.getText().contains(expectedAssertionText),
                    "Expected error containing '" + expectedAssertionText + "', got: '" + errorMsg.getText() + "'");

            Reporter.log("[Factory PASS - NEGATIVE] " + scenarioName + " -> Error: " + errorMsg.getText(), true);
        }
    }

    @AfterClass(alwaysRun = true)
    public void tearDownInstance() {
        quitDriver(driver);
        Reporter.log("[Factory Instance END] " + scenarioName, true);
    }
}
