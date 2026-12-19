package com.sqa.base;

import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;

/** TakesScreenshot yardımcısı: screenshots/ klasörüne PNG yazar (göreli yol). */
public final class ScreenshotUtil {

    private static final Path DIR = Paths.get("screenshots");

    private ScreenshotUtil() { }

    /** Sabit isimli kayıt (örn. task1_site1.png). */
    public static Path save(WebDriver driver, String fileName) {
        return write(driver, DIR.resolve(fileName));
    }

    /** Zaman damgalı kayıt (örn. login_chrome_positive_20261218_143000.png). */
    public static Path saveStamped(WebDriver driver, String prefix) {
        String ts = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd_HHmmss_SSS"));
        return write(driver, DIR.resolve(prefix + "_" + ts + ".png"));
    }

    private static Path write(WebDriver driver, Path target) {
        try {
            Files.createDirectories(DIR);
            Path tmp = ((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE).toPath();
            Files.copy(tmp, target, StandardCopyOption.REPLACE_EXISTING);
            return target;
        } catch (IOException e) {
            throw new RuntimeException("Ekran görüntüsü kaydedilemedi: " + target, e);
        }
    }
}
