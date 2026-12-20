package com.sqa.task1;

import com.sqa.base.BaseTest;
import com.sqa.base.ScreenshotUtil;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.testng.Assert;
import org.testng.Reporter;
import org.testng.annotations.Test;

import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Properties;

/**
 * Görev 1.1 — 3 farklı siteye bağlanıp AYNI ürünün fiyatını çeker; en ucuz / ortalama / en pahalı
 * fiyatı hesaplar, konsola + Reporter.log'a + price_comparison_report.html'e yazar.
 *
 * Mod: -Dprice.mode=demo (varsayılan, yerel fixture) | live (price-sites.properties içindeki gerçek siteler)
 */
public class PriceCompareTest extends BaseTest {

    private Properties props() throws IOException {
        Properties p = new Properties();
        try (InputStream in = getClass().getResourceAsStream("/price-sites.properties")) {
            p.load(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8));
        }
        return p;
    }

    private List<SiteConfig> sites(Properties p, String mode) {
        List<SiteConfig> list = new ArrayList<>();
        for (int i = 1; i <= 3; i++) {
            String k = mode + ".site" + i + ".";
            list.add(new SiteConfig(p.getProperty(k + "name"), p.getProperty(k + "url"),
                    p.getProperty(k + "priceSelector"), p.getProperty(k + "cookieSelector", "")));
        }
        return list;
    }

    private static void log(String msg) {
        System.out.println(msg);
        Reporter.log(msg, true);
    }

    @Test(description = "3 siteden aynı ürünün fiyatı -> min/ort/max raporu")
    public void comparePriceAcrossThreeSites() throws IOException {
        String mode = System.getProperty("price.mode", "demo").toLowerCase();
        Properties p = props();
        String product = p.getProperty("product");
        List<SiteConfig> sites = sites(p, mode);
        log("Ürün: " + product + " | mod: " + mode);

        List<PriceReportWriter.Row> rows = new ArrayList<>();
        int idx = 0;
        for (SiteConfig s : sites) {
            idx++;
            Assert.assertFalse(s.url().startsWith("TODO") || s.priceSelector().startsWith("TODO"),
                    "price-sites.properties içindeki 'live.site" + idx + "' URL/seçici henüz doldurulmamış (TODO).");
            String url = mode.equals("live") ? s.url() : localPage(s.url());
            log("[" + idx + "/3] " + s.name() + " açılıyor: " + url);
            driver.get(url);

            if (!s.cookieSelector().isBlank()) {
                try {   // çerez penceresi opsiyoneldir, yoksa kısa sürede devam et
                    new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(4))
                            .until(ExpectedConditions.elementToBeClickable(By.cssSelector(s.cookieSelector()))).click();
                } catch (Exception ignored) { log("   (çerez penceresi bulunamadı, devam)"); }
            }
            WebElement priceEl = wait.until(ExpectedConditions.visibilityOfElementLocated(By.cssSelector(s.priceSelector())));
            String rawText = priceEl.getText().trim();
            if (rawText.isEmpty()) {
                rawText = String.valueOf(priceEl.getAttribute("textContent")).trim();
            }
            double price = PriceParser.parse(rawText);
            Path shot = ScreenshotUtil.save(driver, "task1_site" + idx + ".png");   // fiyat okunduğu an
            log("   fiyat metni='" + rawText + "' -> " + price + " | ekran görüntüsü: " + shot);
            Assert.assertTrue(price > 0, "fiyat > 0 olmalı");
            rows.add(new PriceReportWriter.Row(s.name(), url, price, shot.toString()));
        }

        Assert.assertEquals(rows.size(), 3, "3 siteden fiyat okunmalı");
        PriceReportWriter.Row cheapest = rows.stream().min(Comparator.comparingDouble(PriceReportWriter.Row::price)).get();
        PriceReportWriter.Row priciest = rows.stream().max(Comparator.comparingDouble(PriceReportWriter.Row::price)).get();
        double avg = (rows.get(0).price() + rows.get(1).price() + rows.get(2).price()) / 3.0;
        double diffPct = (priciest.price() - cheapest.price()) / cheapest.price() * 100.0;

        log(String.format("EN UCUZ   : %s = %.2f TL (%s)", cheapest.site(), cheapest.price(), cheapest.url()));
        log(String.format("ORTALAMA  : %.2f TL", avg));
        log(String.format("EN PAHALI : %s = %.2f TL (en ucuzdan %%%.2f pahalı)", priciest.site(), priciest.price(), diffPct));

        Path report = PriceReportWriter.write(Paths.get("target", "price_comparison_report.html"),
                product, mode, rows, cheapest, priciest, avg, diffPct);
        log("Rapor: " + report.toAbsolutePath());

        Assert.assertTrue(cheapest.price() <= avg && avg <= priciest.price(), "min <= ort <= max");
    }
}
