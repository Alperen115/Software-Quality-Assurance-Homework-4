package com.sqa.task1;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** "54.999,00 TL", "54.999 TL", "₺54999.50" gibi fiyat metinlerini double'a çevirir. */
public final class PriceParser {

    private static final Pattern NUMBER = Pattern.compile("\\d[\\d.,]*");

    private PriceParser() { }

    public static double parse(String raw) {
        if (raw == null) { throw new IllegalArgumentException("Fiyat metni boş"); }
        Matcher m = NUMBER.matcher(raw.replace('\u00A0', ' '));
        if (!m.find()) { throw new IllegalArgumentException("Fiyat bulunamadı: '" + raw + "'"); }
        String s = m.group();
        int lastDot = s.lastIndexOf('.');
        int lastComma = s.lastIndexOf(',');
        if (lastComma >= 0 && lastDot >= 0) {
            // son ayraç ondalıktır
            if (lastComma > lastDot) { s = s.replace(".", "").replace(',', '.'); }   // 54.999,00
            else { s = s.replace(",", ""); }                                          // 54,999.00
        } else if (lastComma >= 0) {
            // "54999,50" -> ondalık ; "54,999" -> binlik
            s = (s.length() - lastComma - 1 == 3) ? s.replace(",", "") : s.replace(',', '.');
        } else if (lastDot >= 0) {
            // "54.999" -> binlik ; "54999.50" -> ondalık
            s = (s.length() - lastDot - 1 == 3) ? s.replace(".", "") : s;
        }
        return Double.parseDouble(s);
    }
}
