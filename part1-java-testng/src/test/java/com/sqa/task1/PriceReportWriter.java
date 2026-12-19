package com.sqa.task1;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

/** price_comparison_report.html üretir (en ucuz / ortalama / en pahalı). */
public final class PriceReportWriter {

    public record Row(String site, String url, double price, String screenshot) { }

    private PriceReportWriter() { }

    private static String tl(double v) { return String.format(java.util.Locale.forLanguageTag("tr-TR"), "%,.2f TL", v); }

    private static String esc(String s) { return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"); }

    public static Path write(Path target, String product, String mode, List<Row> rows,
                             Row cheapest, Row priciest, double avg, double diffPct) throws IOException {
        StringBuilder sb = new StringBuilder();
        sb.append("<!DOCTYPE html><html lang='tr'><head><meta charset='UTF-8'><title>Fiyat Karşılaştırma</title>")
          .append("<style>body{font-family:Segoe UI,Arial;margin:32px;color:#222}table{border-collapse:collapse;width:100%}")
          .append("th,td{border:1px solid #ccc;padding:8px;text-align:left}th{background:#1f3a5f;color:#fff}")
          .append(".cards{display:flex;gap:16px;margin:20px 0}.c{flex:1;padding:16px;border-radius:10px;color:#fff}")
          .append(".g{background:#2e7d32}.b{background:#1565c0}.r{background:#c62828}.c b{font-size:22px;display:block}</style></head><body>");
        sb.append("<h1>Görev 1.1 — Fiyat Karşılaştırma Raporu</h1>");
        sb.append("<p><b>Ürün:</b> ").append(esc(product)).append(" &nbsp; <b>Mod:</b> ").append(esc(mode)).append("</p>");
        sb.append("<div class='cards'>");
        sb.append("<div class='c g'>En Ucuz<b>").append(tl(cheapest.price())).append("</b>").append(esc(cheapest.site())).append("</div>");
        sb.append("<div class='c b'>Ortalama<b>").append(tl(avg)).append("</b>3 sitenin aritmetik ortalaması</div>");
        sb.append("<div class='c r'>En Pahalı<b>").append(tl(priciest.price())).append("</b>").append(esc(priciest.site()))
          .append(" (en ucuzdan %").append(String.format(java.util.Locale.forLanguageTag("tr-TR"), "%.2f", diffPct)).append(" pahalı)</div>");
        sb.append("</div><table><tr><th>Site</th><th>Fiyat</th><th>URL</th><th>Ekran görüntüsü</th></tr>");
        for (Row r : rows) {
            sb.append("<tr><td>").append(esc(r.site())).append("</td><td>").append(tl(r.price())).append("</td><td>")
              .append(esc(r.url())).append("</td><td>").append(esc(r.screenshot())).append("</td></tr>");
        }
        sb.append("</table></body></html>");
        Files.createDirectories(target.getParent());
        Files.writeString(target, sb.toString(), StandardCharsets.UTF_8);
        return target;
    }
}
