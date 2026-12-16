package com.sqa.task3;

import org.testng.annotations.Factory;

/**
 * Homework 4 — Part 1, Task 1.3 (Alperen):
 * Demonstrates TestNG's @Factory annotation by dynamically creating 6 independent
 * {@link LoginDynamicTest} instances across Chrome & Edge covering both positive
 * (multi-role) and negative authentication scenarios.
 */
public class LoginScenarioFactory {

    @Factory
    public Object[] createLoginTestInstances() {
        return new Object[]{
                new LoginDynamicTest(
                        "TC-F1_Admin_Positive_Chrome",
                        "chrome",
                        "admin",
                        "Sqa2026!",
                        true,
                        "Administrator"
                ),
                new LoginDynamicTest(
                        "TC-F2_Student_Positive_Edge",
                        "edge",
                        "student",
                        "Tedu2026!",
                        true,
                        "Student"
                ),
                new LoginDynamicTest(
                        "TC-F3_QATester_Positive_Chrome",
                        "chrome",
                        "qa_tester",
                        "TestNG@2026",
                        true,
                        "QA Engineer"
                ),
                new LoginDynamicTest(
                        "TC-F4_WrongPassword_Negative_Edge",
                        "edge",
                        "admin",
                        "WrongPassword!",
                        false,
                        "Invalid username or password"
                ),
                new LoginDynamicTest(
                        "TC-F5_UnknownUser_Negative_Chrome",
                        "chrome",
                        "ghost_account",
                        "Sqa2026!",
                        false,
                        "Invalid username or password"
                ),
                new LoginDynamicTest(
                        "TC-F6_EmptyFields_Negative_Edge",
                        "edge",
                        "",
                        "",
                        false,
                        "Username and password are required"
                )
        };
    }
}
