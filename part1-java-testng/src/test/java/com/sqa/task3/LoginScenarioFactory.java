package com.sqa.task3;

import org.testng.annotations.Factory;

/**
 * Görev 1.3 — TestNG @Factory.
 * Çalışma zamanında 4 ayrı LoginDynamicTest nesnesi üretir (farklı roller / geçerli-geçersiz kimlikler).
 *
 * @Factory vs @DataProvider: DataProvider tek nesnede tek metodu farklı veriyle yineler;
 * Factory ise her biri kendi durumuna ve yaşam döngüsüne sahip birden çok test nesnesi üretir.
 */
public class LoginScenarioFactory {

    @Factory
    public Object[] createInstances() {
        return new Object[] {
                new LoginDynamicTest("chrome", "admin",   "Sqa2026!", true),
                new LoginDynamicTest("edge",   "student", "Test123!", true),
                new LoginDynamicTest("chrome", "admin",   "WrongPwd", false),
                new LoginDynamicTest("edge",   "",        "",         false)
        };
    }
}
