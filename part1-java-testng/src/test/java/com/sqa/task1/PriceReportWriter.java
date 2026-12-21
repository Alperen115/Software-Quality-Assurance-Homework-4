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

    private static String buildPieChartHtml(List<Row> rows, Row cheapest, Row priciest) {
        String[] colors = { "#2e7d32", "#1565c0", "#d97706", "#7c3aed", "#c62828" };
        double total = 0.0;
        for (Row r : rows) {
            if (r.price() > 0) {
                total += r.price();
            }
        }
        if (total <= 0.0 || rows.isEmpty()) {
            return "";
        }

        double cx = 95.0, cy = 95.0, radius = 80.0;
        double startAngle = -Math.PI / 2.0;
        StringBuilder svg = new StringBuilder();
        svg.append("<svg viewBox='0 0 190 190' width='190' height='190' role='img' aria-label='Site Bazlı Fiyat Pasta Grafiği'>");

        StringBuilder legend = new StringBuilder();
        legend.append("<ul class='pie-legend'>");

        int validCount = 0;
        for (Row r : rows) {
            if (r.price() > 0) validCount++;
        }

        for (int i = 0; i < rows.size(); i++) {
            Row r = rows.get(i);
            if (r.price() <= 0) continue;
            String color = colors[i % colors.length];
            double frac = r.price() / total;
            double pct = frac * 100.0;
            String pctText = String.format(java.util.Locale.forLanguageTag("tr-TR"), "%%%.1f", pct);

            if (validCount == 1) {
                svg.append(String.format(java.util.Locale.US,
                        "<circle cx='%.2f' cy='%.2f' r='%.2f' fill='%s' stroke='#fff' stroke-width='2'/>",
                        cx, cy, radius, color));
                svg.append(String.format(java.util.Locale.US,
                        "<text x='%.1f' y='%.1f' text-anchor='middle' dominant-baseline='central' fill='#fff' font-size='12' font-weight='700'>%s</text>",
                        cx, cy, pctText));
            } else {
                double sweep = frac * 2.0 * Math.PI;
                double endAngle = startAngle + sweep;
                double x1 = cx + radius * Math.cos(startAngle);
                double y1 = cy + radius * Math.sin(startAngle);
                double x2 = cx + radius * Math.cos(endAngle);
                double y2 = cy + radius * Math.sin(endAngle);
                int largeArc = sweep > Math.PI ? 1 : 0;

                svg.append(String.format(java.util.Locale.US,
                        "<path d='M %.2f,%.2f L %.2f,%.2f A %.2f,%.2f 0 %d,1 %.2f,%.2f Z' fill='%s' stroke='#fff' stroke-width='2'><title>%s: %s (%s)</title></path>",
                        cx, cy, x1, y1, radius, radius, largeArc, x2, y2, color, esc(r.site()), esc(tl(r.price())), pctText));

                if (frac >= 0.08) {
                    double mid = startAngle + sweep / 2.0;
                    double lx = cx + (radius * 0.62) * Math.cos(mid);
                    double ly = cy + (radius * 0.62) * Math.sin(mid);
                    svg.append(String.format(java.util.Locale.US,
                            "<text x='%.1f' y='%.1f' text-anchor='middle' dominant-baseline='central' fill='#fff' font-size='11' font-weight='700'>%s</text>",
                            lx, ly, pctText));
                }
                startAngle = endAngle;
            }

            String tag = "";
            if (r == cheapest) {
                tag = " <span class='tag tag-g'>En Ucuz</span>";
            } else if (r == priciest) {
                tag = " <span class='tag tag-r'>En Pahalı</span>";
            }
            legend.append("<li><span class='swatch' style='background:").append(color).append("'></span>")
                  .append("<span class='leg-site'><b>").append(esc(r.site())).append("</b>").append(tag).append("</span>")
                  .append("<span class='leg-val'>").append(tl(r.price())).append(" (").append(pctText).append(")</span></li>");
        }

        svg.append("</svg>");
        legend.append("</ul>");

        return "<div class='chart-box'><h2>Site Bazlı Fiyat Dağılımı (Pasta Grafiği)</h2>"
                + "<div class='pie-wrap'>" + svg + legend + "</div></div>";
    }

    public static Path write(Path target, String product, String mode, List<Row> rows,
                             Row cheapest, Row priciest, double avg, double diffPct) throws IOException {
        StringBuilder sb = new StringBuilder();
        sb.append("<!DOCTYPE html><html lang='tr'><head><meta charset='UTF-8'><title>Fiyat Karşılaştırma</title>")
          .append("<style>body{font-family:Segoe UI,Arial;margin:32px;color:#222;background:#f5f7fb}")
          .append(".wrap{max-width:980px;margin:0 auto;background:#fff;padding:28px;border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.08)}")
          .append("table{border-collapse:collapse;width:100%;margin-top:16px}th,td{border:1px solid #d0d7e2;padding:9px;text-align:left}th{background:#1f3a5f;color:#fff}")
          .append(".cards{display:flex;gap:16px;margin:20px 0}.c{flex:1;padding:16px;border-radius:10px;color:#fff}")
          .append(".g{background:#2e7d32}.b{background:#1565c0}.r{background:#c62828}.c b{font-size:22px;display:block;margin:4px 0}")
          .append(".chart-box{background:#f8fafc;border:1px solid #d0d7e2;border-radius:10px;padding:18px 22px;margin:20px 0}")
          .append(".chart-box h2{margin:0 0 14px 0;font-size:17px;color:#1f3a5f}")
          .append(".pie-wrap{display:flex;align-items:center;gap:28px;flex-wrap:wrap}")
          .append(".pie-legend{list-style:none;margin:0;padding:0;flex:1;min-width:260px}")
          .append(".pie-legend li{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid #e2e8f0;font-size:14px}")
          .append(".pie-legend li:last-child{border-bottom:none}")
          .append(".swatch{width:14px;height:14px;border-radius:3px;display:inline-block;flex-shrink:0}")
          .append(".leg-site{flex:1}.leg-val{font-weight:600;color:#1e293b;white-space:nowrap}")
          .append(".tag{display:inline-block;font-size:11px;font-weight:700;padding:2px 7px;border-radius:999px;margin-left:6px}")
          .append(".tag-g{background:#d1fae5;color:#065f46}.tag-r{background:#fee2e2;color:#991b1b}</style></head><body><div class='wrap'>");
        sb.append("<h1>Görev 1.1 — Fiyat Karşılaştırma Raporu</h1>");
        sb.append("<p><b>Ürün:</b> ").append(esc(product)).append(" &nbsp;|&nbsp; <b>Mod:</b> ").append(esc(mode)).append("</p>");
        sb.append("<div class='cards'>");
        sb.append("<div class='c g'>En Ucuz<b>").append(tl(cheapest.price())).append("</b>").append(esc(cheapest.site())).append("</div>");
        sb.append("<div class='c b'>Ortalama<b>").append(tl(avg)).append("</b>3 sitenin aritmetik ortalaması</div>");
        sb.append("<div class='c r'>En Pahalı<b>").append(tl(priciest.price())).append("</b>").append(esc(priciest.site()))
          .append(" (en ucuzdan %").append(String.format(java.util.Locale.forLanguageTag("tr-TR"), "%.2f", diffPct)).append(" pahalı)</div>");
        sb.append("</div>");
        sb.append(buildPieChartHtml(rows, cheapest, priciest));
        sb.append("<table><tr><th>Site</th><th>Fiyat</th><th>URL</th><th>Ekran görüntüsü</th></tr>");
        for (Row r : rows) {
            sb.append("<tr><td>").append(esc(r.site())).append("</td><td><b>").append(tl(r.price())).append("</b></td><td>")
              .append(esc(r.url())).append("</td><td>").append(esc(r.screenshot())).append("</td></tr>");
        }
        sb.append("</table></div></body></html>");
        Files.createDirectories(target.getParent());
        Files.writeString(target, sb.toString(), StandardCharsets.UTF_8);
        return target;
    }
}
