# -*- coding: utf-8 -*-
"""Test the FlexShop UI with Playwright."""
from playwright.sync_api import sync_playwright
import sys
import io

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_flexshop_ui():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        print("=" * 60)
        print("TESTING FLEXSHOP UI")
        print("=" * 60)

        # Test 1: Dashboard loads
        print("\n[TEST 1] Loading Dashboard...")
        page.goto('http://localhost:3000')
        page.wait_for_load_state('networkidle')
        page.screenshot(path='test_dashboard.png', full_page=True)

        dashboard_heading = page.locator('h1:has-text("Dashboard")')
        print(f"  [{'OK' if dashboard_heading.count() > 0 else 'FAIL'}] Dashboard heading found")

        demo_button = page.locator('button:has-text("Quick Demo")')
        print(f"  [{'OK' if demo_button.count() > 0 else 'FAIL'}] Quick Demo button found")

        health_indicator = page.locator('text=System Healthy')
        print(f"  [{'OK' if health_indicator.count() > 0 else 'WARN'}] System Healthy indicator")

        # Test 2: Quick Demo
        print("\n[TEST 2] Running Quick Demo...")
        if demo_button.count() > 0:
            demo_button.click()
            page.wait_for_timeout(6000)  # Wait for simulation to complete
            page.wait_for_load_state('networkidle')
            page.screenshot(path='test_simulation.png', full_page=True)

            if '/simulation' in page.url:
                print("  [OK] Navigated to Simulation page")

                # Check for simulation name
                sim_name = page.locator('h1:has-text("Quick Demo")')
                print(f"  [{'OK' if sim_name.count() > 0 else 'WARN'}] Quick Demo simulation title")

                # Check for completed status
                completed = page.locator('text=COMPLETED')
                running = page.locator('text=RUNNING')
                if completed.count() > 0:
                    print("  [OK] Simulation completed")
                elif running.count() > 0:
                    print("  [OK] Simulation running")
                    page.wait_for_timeout(5000)  # Wait more

                # Check for statistics
                stats_visible = page.locator('text=Completed').count() > 0
                print(f"  [{'OK' if stats_visible else 'WARN'}] Statistics visible")
            else:
                print(f"  [FAIL] Did not navigate - URL: {page.url}")

        # Test 3: Navigate to Statistics via sidebar
        print("\n[TEST 3] Statistics page (via sidebar)...")
        stats_link = page.locator('a:has-text("Statistics"), nav >> text=Statistics').first
        if stats_link.count() > 0:
            stats_link.click()
            page.wait_for_timeout(2000)
            page.wait_for_load_state('networkidle')
        else:
            page.goto('http://localhost:3000/statistics')
            page.wait_for_load_state('networkidle')

        page.screenshot(path='test_statistics.png', full_page=True)

        # Check for statistics content
        stats_heading = page.locator('h1:has-text("Statistics")')
        no_stats = page.locator('text=No Statistics Available')

        if stats_heading.count() > 0:
            print("  [OK] Statistics page loaded")

            # Check for insights
            insights = page.locator('text=Simulation Insights')
            print(f"  [{'OK' if insights.count() > 0 else 'WARN'}] Insights section")

            # Check for recommendations
            recs = page.locator('text=Recommendations')
            print(f"  [{'OK' if recs.count() > 0 else 'WARN'}] Recommendations section")

            # Check for charts
            charts = page.locator('text=Learning Curves')
            print(f"  [{'OK' if charts.count() > 0 else 'WARN'}] Learning Curves chart")
        elif no_stats.count() > 0:
            print("  [INFO] No Statistics - simulation context lost on navigation")
        else:
            print("  [FAIL] Statistics page not loaded")

        # Test 4: Configuration page
        print("\n[TEST 4] Configuration page...")
        config_link = page.locator('a:has-text("Configuration"), nav >> text=Configuration').first
        if config_link.count() > 0:
            config_link.click()
            page.wait_for_timeout(1000)
            page.wait_for_load_state('networkidle')

        page.screenshot(path='test_configuration.png', full_page=True)

        config_title = page.locator('h1:has-text("Configuration")')
        print(f"  [{'OK' if config_title.count() > 0 else 'FAIL'}] Configuration page loaded")

        # Check for learning settings
        learning = page.locator('text=Learning Settings')
        print(f"  [{'OK' if learning.count() > 0 else 'WARN'}] Learning Settings section")

        # Test 5: Journal page
        print("\n[TEST 5] Journal page...")
        journal_link = page.locator('a:has-text("Journal"), nav >> text=Journal').first
        if journal_link.count() > 0:
            journal_link.click()
            page.wait_for_timeout(1000)
            page.wait_for_load_state('networkidle')

        page.screenshot(path='test_journal.png', full_page=True)

        journal_title = page.locator('h1:has-text("Event Journal")')
        no_log = page.locator('text=No Event Log')

        if journal_title.count() > 0:
            print("  [OK] Journal page with events")
        elif no_log.count() > 0:
            print("  [OK] Journal page (no simulation selected)")
        else:
            print("  [FAIL] Journal page not loaded")

        print("\n" + "=" * 60)
        print("UI TESTING COMPLETE")
        print("=" * 60)
        print("\nScreenshots saved:")
        print("  - test_dashboard.png")
        print("  - test_simulation.png")
        print("  - test_statistics.png")
        print("  - test_configuration.png")
        print("  - test_journal.png")

        browser.close()

if __name__ == "__main__":
    test_flexshop_ui()
