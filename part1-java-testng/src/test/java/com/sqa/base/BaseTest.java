package com.sqa.base;

import org.openqa.selenium.Dimension;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.edge.EdgeDriver;
import org.openqa.selenium.edge.EdgeOptions;
import org.openqa.selenium.firefox.FirefoxDriver;
import org.openqa.selenium.firefox.FirefoxOptions;
import org.openqa.selenium.support.ui.WebDriverWait;
import org.testng.Reporter;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/**
 * Shared base utilities for Part 1 (Java + Selenium WebDriver 4 + TestNG).
 * Uses Selenium 4 built-in Selenium Manager so no manual driver binaries are required.
 */
public abstract class BaseTest {

    protected static final Duration DEFAULT_WAIT = Duration.ofSeconds(15);
    private static final DateTimeFormatter TS_FORMAT = DateTimeFormatter.ofPattern("yyyyMMdd_HHmmss");

    /**
     * Creates a configured WebDriver instance for Chrome, Edge, or Firefox.
     * Supports optional `-Dheadless=true` JVM property; defaults to visible browser for live demos.
     */
    protected WebDriver createDriver(String browserName) {
        String normalized = (browserName == null || browserName.isBlank())
                ? "chrome"
                : browserName.trim().toLowerCase();
        boolean headless = Boolean.parseBoolean(System.getProperty("headless", "false"));

        WebDriver driver;
        switch (normalized) {
            case "edge":
            case "msedge":
                EdgeOptions edgeOptions = new EdgeOptions();
                if (headless) {
                    edgeOptions.addArguments("--headless=new");
                }
                edgeOptions.addArguments("--window-size=1366,900");
                driver = new EdgeDriver(edgeOptions);
                break;

            case "firefox":
                FirefoxOptions firefoxOptions = new FirefoxOptions();
                if (headless) {
                    firefoxOptions.addArguments("-headless");
                }
                driver = new FirefoxDriver(firefoxOptions);
                driver.manage().window().setSize(new Dimension(1366, 900));
                break;

            case "chrome":
            default:
                ChromeOptions chromeOptions = new ChromeOptions();
                if (headless) {
                    chromeOptions.addArguments("--headless=new");
                }
                chromeOptions.addArguments("--window-size=1366,900");
                driver = new ChromeDriver(chromeOptions);
                break;
        }

        driver.manage().timeouts().pageLoadTimeout(Duration.ofSeconds(30));
        return driver;
    }

    protected WebDriverWait createWait(WebDriver driver) {
        return new WebDriverWait(driver, DEFAULT_WAIT);
    }

    /**
     * Resolves the local static login page URL without any hardcoded machine paths.
     */
    protected String getStaticLoginUrl() {
        Path direct = Paths.get("static-login-app", "login.html");
        Path fromRoot = Paths.get("part1-java-testng", "static-login-app", "login.html");

        Path resolved = Files.exists(direct) ? direct : fromRoot;
        if (!Files.exists(resolved)) {
            throw new IllegalStateException("Static login page not found at: " + resolved.toAbsolutePath());
        }
        return resolved.toAbsolutePath().normalize().toUri().toString();
    }

    /**
     * Saves a PNG screenshot inside `part1-java-testng/screenshots/` as proof of Selenium automation.
     */
    protected Path captureScreenshot(WebDriver driver, String label) {
        if (!(driver instanceof TakesScreenshot)) {
            return null;
        }
        try {
            Path screenshotsDir = Files.exists(Paths.get("pom.xml"))
                    ? Paths.get("screenshots")
                    : Paths.get("part1-java-testng", "screenshots");
            Files.createDirectories(screenshotsDir);

            String safeLabel = label.replaceAll("[^a-zA-Z0-9_-]", "_");
            String fileName = safeLabel + "_" + LocalDateTime.now().format(TS_FORMAT) + ".png";
            Path target = screenshotsDir.resolve(fileName);

            byte[] bytes = ((TakesScreenshot) driver).getScreenshotAs(OutputType.BYTES);
            Files.write(target, bytes);
            Reporter.log("Screenshot saved: " + target.toAbsolutePath(), true);
            return target;
        } catch (IOException e) {
            Reporter.log("Warning: Could not save screenshot [" + label + "]: " + e.getMessage(), true);
            return null;
        }
    }

    protected void quitDriver(WebDriver driver) {
        if (driver != null) {
            try {
                driver.quit();
            } catch (Exception ignored) {
                // Ensure teardown never masks test assertions
            }
        }
    }
}
