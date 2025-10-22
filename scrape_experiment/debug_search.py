from playwright.sync_api import sync_playwright
from datetime import datetime
import json
import time
import random


def debug_google_search():
    """Debug version that saves HTML for analysis"""
    
    print("\n" + "=" * 80)
    print("DEBUG: Google Search Result Extraction")
    print("=" * 80)
    
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(
        headless=False,
        args=["--disable-blink-features=AutomationControlled"]
    )
    
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        viewport={"width": 1920, "height": 1080},
        locale="en-US",
        timezone_id="America/New_York"
    )
    
    # Load cookies if available
    try:
        with open("google_cookies.json", "r") as f:
            cookies = json.load(f)
        context.add_cookies(cookies)
        print("Cookies loaded")
    except:
        print("No cookies loaded")
    
    page = context.new_page()
    
    try:
        # Search Google
        query = "python programming"
        print(f"\n📍 Searching: {query}")
        
        page.goto("https://www.google.com", timeout=30000)
        print("✓ Page loaded")
        page.wait_for_load_state("networkidle", timeout=30000)
        time.sleep(random.uniform(1, 2))
        
        # Handle cookie consent
        try:
            accept_button = page.locator("button:has-text('Accept all'), button:has-text('I agree'), button:has-text('Reject all')").first
            if accept_button.is_visible(timeout=2000):
                accept_button.click()
                print("✓ Clicked cookie consent")
                time.sleep(1)
        except:
            pass
        
        # Find and use search box
        search_box = None
        try:
            search_box = page.locator('textarea[name="q"]').first
            if search_box.is_visible(timeout=5000):
                print("✓ Found textarea search box")
        except:
            try:
                search_box = page.locator('input[name="q"]').first
                search_box.wait_for(state="visible", timeout=5000)
                print("✓ Found input search box")
            except Exception as e:
                print(f"✗ Could not find search box: {str(e)}")
                page.screenshot(path="error_screenshot.png")
                raise
        
        # Perform search
        search_box.click()
        time.sleep(0.5)
        search_box.fill("")
        search_box.type(query, delay=random.uniform(50, 150))
        print(f"✓ Typed query: {query}")
        
        page.keyboard.press("Enter")
        print("✓ Pressed Enter")
        
        # Wait for results
        page.wait_for_load_state("networkidle", timeout=30000)
        time.sleep(3)
        print("✓ Results page loaded")
        
        # Save HTML for analysis
        html_content = page.content()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        html_filename = f"google_results_{timestamp}.html"
        with open(html_filename, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"✓ Saved HTML to: {html_filename}")
        
        # Test different selector strategies
        print("\n" + "=" * 80)
        print("TESTING SELECTOR STRATEGIES")
        print("=" * 80)
        
        strategies = [
            ("div#rso > div", "RSO children (PRIMARY)"),
            ("div#rso div.g", "RSO with .g class"),
            ("div.g", "Just .g class"),
            ("h3", "H3 elements"),
            ("div[data-hveid]", "Data attribute"),
        ]
        
        for selector, name in strategies:
            try:
                elements = page.locator(selector).all()
                print(f"\n{name}: '{selector}'")
                print(f"  Found: {len(elements)} elements")
                
                # Try to extract from first few
                results_count = 0
                for i, elem in enumerate(elements[:5]):
                    try:
                        # Check for h3
                        h3_count = elem.locator("h3").count()
                        if h3_count > 0:
                            h3 = elem.locator("h3").first
                            title = h3.inner_text(timeout=1000)
                            
                            # Get link
                            link = elem.locator("a").first
                            url = link.get_attribute("href", timeout=1000) if link else "N/A"
                            
                            # Get snippet
                            snippet = "N/A"
                            snippet_count = elem.locator("div.VwiC3b").count()
                            if snippet_count > 0:
                                snippet_elem = elem.locator("div.VwiC3b").first
                                snippet = snippet_elem.inner_text(timeout=1000)
                            
                            if url and url != "N/A" and not url.startswith("#") and "http" in url:
                                results_count += 1
                                print(f"    ✓ Result {results_count}: {title[:60]}")
                    except:
                        continue
                
                print(f"  Valid results extracted: {results_count}")
            except Exception as e:
                print(f"\n{name}: '{selector}'")
                print(f"  Error: {str(e)}")
        
        # Final extraction using PRIMARY strategy
        print("\n" + "=" * 80)
        print("FINAL EXTRACTION (Using Primary Strategy)")
        print("=" * 80)
        
        result_containers = page.locator("div#rso > div").all()
        print(f"Found {len(result_containers)} result containers\n")
        
        results = []
        for idx, container in enumerate(result_containers):
            try:
                h3_count = container.locator("h3").count()
                if h3_count == 0:
                    continue
                
                h3 = container.locator("h3").first
                title = h3.inner_text(timeout=2000)
                
                link = container.locator("a").first
                url = link.get_attribute("href", timeout=2000) if link else "N/A"
                
                snippet = "N/A"
                snippet_count = container.locator("div.VwiC3b").count()
                if snippet_count > 0:
                    snippet_elem = container.locator("div.VwiC3b").first
                    snippet = snippet_elem.inner_text(timeout=2000)
                
                if url and url != "N/A" and not url.startswith("#") and "http" in url:
                    results.append({
                        "rank": len(results) + 1,
                        "title": title,
                        "url": url,
                        "snippet": snippet[:150] if snippet != "N/A" else "N/A"
                    })
                    print(f"✓ Result {len(results)}: {title[:60]}")
                    
                    if len(results) >= 10:
                        break
            except Exception as e:
                print(f"Container {idx} error: {str(e)[:100]}")
                continue
        
        print(f"\n✓ Total extracted: {len(results)} results")
        
        # Save results
        results_filename = f"google_results_{timestamp}.json"
        with open(results_filename, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"✓ Saved results to: {results_filename}")
        
        # Keep browser open for inspection
        print("\n" + "=" * 80)
        print("Browser will stay open for 10 seconds for inspection...")
        print(f"Analyze the HTML with: python test_parser.py (update path to {html_filename})")
        print("=" * 80)
        time.sleep(10)
        
    finally:
        context.close()
        browser.close()
        playwright.stop()


if __name__ == "__main__":
    debug_google_search()


