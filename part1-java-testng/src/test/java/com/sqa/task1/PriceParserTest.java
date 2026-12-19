package com.sqa.task1;

import org.testng.Assert;
import org.testng.annotations.DataProvider;
import org.testng.annotations.Test;

public class PriceParserTest {

    @DataProvider(name = "prices")
    public Object[][] prices() {
        return new Object[][] {
                {"54.999,00 TL", 54999.00},
                {"54.999 TL", 54999.0},
                {"₺52.499,90", 52499.90},
                {"54999.50", 54999.50},
                {"1.234.567,89 TL", 1234567.89},
                {"\u00A0 57.999,00\u00A0TL", 57999.0},
        };
    }

    @Test(dataProvider = "prices")
    public void parsesTurkishPrices(String raw, double expected) {
        Assert.assertEquals(PriceParser.parse(raw), expected, 0.001);
    }

    @Test(expectedExceptions = IllegalArgumentException.class)
    public void rejectsGarbage() {
        PriceParser.parse("Stokta yok");
    }
}
