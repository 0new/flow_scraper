from playwright.sync_api import sync_playwright
from datetime import datetime
import json
import time
import random


class PlaywrightSearchTracker:
    """Robust search tracking using Playwright with custom user agents and search methods"""

    # User agents provided + generated variants
    USER_AGENTS = {
        "psp": "Mozilla/4.0 (PSP (PlayStation Portable); 2.00)",
        "android": "Mozilla/5.0 (Linux; Android 11; sdk_gphone_x86 Build/RSR1.240422.006; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/83.0.4103.106 Mobile Safari/537.36 GSA/11.13.8.21.x86",
        "googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "adsbot": "AdsBot-Google (+http://www.google.com/adsbot.html)",
        "desktop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "lynx": "Lynx/2.8.9 libwww-FM/2.14 SSL-MM/1.4 OpenSSL/1.1.1",
        "lynx_alt": "Lynx/2.9.0 libwww-FM/2.15 SSL-MM/1.5 OpenSSL/2.3.5",
        "safari_mac": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
        "firefox_linux": "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "chrome_mobile": "Mozilla/5.0 (Linux; Android 13; SM-S901B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    }

    @staticmethod
    def generate_random_user_agent():
        """Generate randomized user agent similar to TypeScript version"""
        lynx_version = f"Lynx/{2 + random.randint(0, 1)}.{8 + random.randint(0, 2)}.{random.randint(0, 2)}"
        libwww_version = (
            f"libwww-FM/{2 + random.randint(0, 1)}.{13 + random.randint(0, 3)}"
        )
        ssl_mm_version = f"SSL-MM/{1 + random.randint(0, 1)}.{3 + random.randint(0, 3)}"
        openssl_version = f"OpenSSL/{1 + random.randint(0, 2)}.{random.randint(0, 5)}.{random.randint(0, 10)}"

        return f"{lynx_version} {libwww_version} {ssl_mm_version} {openssl_version}"

    @staticmethod
    def generate_chrome_user_agent():
        """Generate randomized Chrome user agent"""
        chrome_version = f"{random.randint(110, 125)}.0.{random.randint(1000, 9999)}.{random.randint(10, 200)}"
        return f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_version} Safari/537.36"

    @staticmethod
    def generate_firefox_user_agent():
        """Generate randomized Firefox user agent"""
        firefox_version = random.randint(115, 122)
        return f"Mozilla/5.0 (X11; Linux x86_64; rv:{firefox_version}.0) Gecko/20100101 Firefox/{firefox_version}.0"

    @staticmethod
    def generate_android_user_agent():
        """Generate randomized Android user agent"""
        android_version = random.randint(10, 14)
        chrome_version = f"{random.randint(110, 125)}.0.{random.randint(1000, 9999)}.{random.randint(10, 200)}"
        devices = ["SM-G991B", "SM-G781B", "Pixel 7", "Pixel 6a", "SM-S901B"]
        device = random.choice(devices)
        return f"Mozilla/5.0 (Linux; Android {android_version}; {device}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_version} Mobile Safari/537.36"

    # Search endpoints/methods
    SEARCH_ENDPOINTS = {
        "google": "https://www.google.com",
        "duckduckgo": "https://www.duckduckgo.com",
        "duckduckgo_lite": "https://lite.duckduckgo.com/lite/",
    }

    def __init__(self, headless=True, user_agent_type="desktop"):
        self.headless = headless
        self.user_agent_type = user_agent_type
        self.user_agent = self.USER_AGENTS.get(
            user_agent_type, self.USER_AGENTS["desktop"]
        )
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.tracked_requests = []
        self.tracked_responses = []

    def setup(self):
        """Initialize Playwright browser with custom user agent"""
        self.playwright = sync_playwright().start()

        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=["--disable-blink-features=AutomationControlled"],
        )

        # Determine viewport based on user agent
        viewport = self._get_viewport_for_agent()

        self.context = self.browser.new_context(
            user_agent=self.user_agent,
            viewport=viewport,
            locale="en-US",
            timezone_id="America/New_York",
        )

        self.page = self.context.new_page()

        # Track network requests and responses
        self.page.on("request", self._on_request)
        self.page.on("response", self._on_response)

        print(f"✓ Browser initialized with user agent: {self.user_agent_type}")

    def _get_viewport_for_agent(self):
        """Get appropriate viewport based on user agent"""
        if "mobile" in self.user_agent.lower() or "android" in self.user_agent.lower():
            return {"width": 412, "height": 915}  # Mobile
        elif "PSP" in self.user_agent:
            return {"width": 480, "height": 272}  # PSP
        elif "Macintosh" in self.user_agent or "Mac" in self.user_agent:
            return {"width": 1440, "height": 900}  # Mac
        elif "Lynx" in self.user_agent:
            return {"width": 80, "height": 24}  # Terminal-based browser
        else:
            return {"width": 1920, "height": 1080}  # Desktop

    def _on_request(self, request):
        """Intercept and track requests"""
        self.tracked_requests.append(
            {
                "url": request.url,
                "method": request.method,
                "timestamp": datetime.now().isoformat(),
                "resource_type": request.resource_type,
            }
        )

    def _on_response(self, response):
        """Intercept and track responses"""
        self.tracked_responses.append(
            {
                "url": response.url,
                "status": response.status,
                "timestamp": datetime.now().isoformat(),
            }
        )

    def search_google(self, query, wait_time=3):
        """Search on Google.com"""
        try:
            print(f"\n  📍 Searching Google: {query}")

            self.page.goto("https://www.google.com")
            self.page.wait_for_load_state("networkidle")
            time.sleep(random.uniform(1, 2))

            # Find search box - handle different selectors
            search_box = None
            try:
                search_box = self.page.locator('textarea[name="q"]')
                if not search_box.is_visible():
                    search_box = self.page.locator('input[name="q"]')
            except:
                search_box = self.page.locator('input[name="q"]')

            search_box.click()
            search_box.type(query, delay=random.uniform(50, 150))
            self.page.keyboard.press("Enter")

            self.page.wait_for_load_state("networkidle")
            time.sleep(wait_time)

            results = self._extract_google_results()

            return {
                "method": "google",
                "query": query,
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "results": results,
                "user_agent": self.user_agent_type,
            }

        except Exception as e:
            return {
                "method": "google",
                "query": query,
                "status": "error",
                "error": str(e),
                "user_agent": self.user_agent_type,
            }

    def search_duckduckgo(self, query, wait_time=3):
        """Search on DuckDuckGo standard"""
        try:
            print(f"\n  📍 Searching DuckDuckGo: {query}")

            self.page.goto(f"https://www.duckduckgo.com/")
            self.page.wait_for_load_state("networkidle")
            time.sleep(random.uniform(1, 2))

            # Find search box
            search_box = self.page.locator('input[name="q"]')
            search_box.click()
            search_box.type(query, delay=random.uniform(50, 150))
            self.page.keyboard.press("Enter")

            self.page.wait_for_load_state("networkidle")
            time.sleep(wait_time)

            results = self._extract_duckduckgo_results()

            return {
                "method": "duckduckgo",
                "query": query,
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "results": results,
                "user_agent": self.user_agent_type,
            }

        except Exception as e:
            return {
                "method": "duckduckgo",
                "query": query,
                "status": "error",
                "error": str(e),
                "user_agent": self.user_agent_type,
            }

    def search_google_lite(self, query, wait_time=2):
        """Search on lite.google.com (lightweight version)"""
        try:
            print(f"\n  📍 Searching Google Lite: {query}")

            self.page.goto(f"https://lite.google.com/search?q={query}")
            self.page.wait_for_load_state("networkidle")
            time.sleep(wait_time)

            results = self._extract_google_lite_results()

            return {
                "method": "google_lite",
                "query": query,
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "results": results,
                "user_agent": self.user_agent_type,
            }

        except Exception as e:
            return {
                "method": "google_lite",
                "query": query,
                "status": "error",
                "error": str(e),
                "user_agent": self.user_agent_type,
            }
        """Search on lite.duckduckgo.com"""
        try:
            print(f"\n  📍 Searching DuckDuckGo Lite: {query}")

            self.page.goto(f"https://lite.duckduckgo.com/lite/?q={query}")
            self.page.wait_for_load_state("networkidle")
            time.sleep(wait_time)

            results = self._extract_duckduckgo_results()

            return {
                "method": "duckduckgo_lite",
                "query": query,
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "results": results,
                "user_agent": self.user_agent_type,
            }

        except Exception as e:
            return {
                "method": "duckduckgo_lite",
                "query": query,
                "status": "error",
                "error": str(e),
                "user_agent": self.user_agent_type,
            }

    def _extract_google_results(self):
        """Extract results from Google"""
        results = []
        try:
            result_elements = self.page.locator("div.g").all()

            for idx, element in enumerate(result_elements[:10]):
                try:
                    title_elem = element.locator("h3").first
                    title = title_elem.inner_text() if title_elem else "N/A"

                    link_elem = element.locator("a").first
                    url = link_elem.get_attribute("href") if link_elem else "N/A"

                    snippet_elem = element.locator("span.VwiC3b, div.s").first
                    snippet = snippet_elem.inner_text() if snippet_elem else "N/A"

                    results.append(
                        {
                            "rank": idx + 1,
                            "title": title,
                            "url": url,
                            "snippet": snippet[:150] if snippet != "N/A" else "N/A",
                        }
                    )
                except:
                    continue
        except Exception as e:
            print(f"    ⚠️  Error extracting Google results: {str(e)}")

        return results

    def _extract_google_lite_results(self):
        """Extract results from Google Lite"""
        results = []
        try:
            # Google Lite uses different HTML structure
            result_elements = self.page.locator("a").all()

            for idx, element in enumerate(result_elements[:10]):
                try:
                    text = element.inner_text()
                    url = element.get_attribute("href")

                    if url and text and not url.startswith("/"):
                        results.append(
                            {"rank": idx + 1, "title": text[:100], "url": url}
                        )
                except:
                    continue
        except Exception as e:
            print(f"    ⚠️  Error extracting Google Lite results: {str(e)}")

        return results

    def _extract_duckduckgo_results(self):
        """Extract results from DuckDuckGo Lite"""
        results = []
        try:
            # DuckDuckGo Lite uses tr elements for results
            result_rows = self.page.locator("tr").all()

            rank = 1
            for row in result_rows:
                try:
                    link = row.locator("a").first
                    if link:
                        title = link.inner_text()
                        url = link.get_attribute("href")

                        results.append({"rank": rank, "title": title[:100], "url": url})
                        rank += 1

                        if rank > 10:
                            break
                except:
                    continue
        except Exception as e:
            print(f"    ⚠️  Error extracting DuckDuckGo results: {str(e)}")

        return results

    def compare_methods(self, query):
        """Compare all search methods with current user agent"""
        print(f"\n{'=' * 80}")
        print(f"Comparing search methods for: '{query}'")
        print(f"User Agent: {self.user_agent_type}")
        print(f"{'=' * 80}")

        results = []

        # Test all methods
        result_google = self.search_google(query)
        results.append(result_google)
        time.sleep(random.uniform(2, 4))

        result_ddg = self.search_duckduckgo(query)
        results.append(result_ddg)
        time.sleep(random.uniform(2, 4))

        result_ddg_lite = self.search_duckduckgo_lite(query)
        results.append(result_ddg_lite)

        return results

    def track_rankings_multiagent(
        self, queries, output_file="rankings_multiagent.json"
    ):
        """Track rankings using all user agents"""

        print(f"\n{'=' * 80}")
        print(
            f"MULTI-AGENT TRACKING - {len(queries)} queries x {len(self.USER_AGENTS)} agents"
        )
        print(f"{'=' * 80}")

        all_results = []

        for ua_type in self.USER_AGENTS.keys():
            print(f"\n🔄 Switching to user agent: {ua_type}")
            self.close()

            self.user_agent_type = ua_type
            self.user_agent = self.USER_AGENTS[ua_type]
            self.setup()

            for query in queries:
                result = self.search_google(query)
                all_results.append(result)
                time.sleep(random.uniform(2, 5))

        self._save_results(all_results, output_file)
        return all_results

    def _save_results(self, results, filename):
        """Save results to JSON"""
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"\n✓ Results saved to: {filename}")
        except Exception as e:
            print(f"\n✗ Error saving results: {str(e)}")

    def print_summary(self):
        """Print tracking summary"""
        print(f"\n{'=' * 80}")
        print("TRACKING SUMMARY")
        print(f"{'=' * 80}")
        print(f"Total Requests: {len(self.tracked_requests)}")
        print(f"Total Responses: {len(self.tracked_responses)}")

        print("\n📊 Request Types:")
        request_types = {}
        for req in self.tracked_requests:
            rtype = req["resource_type"]
            request_types[rtype] = request_types.get(rtype, 0) + 1

        for rtype, count in sorted(
            request_types.items(), key=lambda x: x[1], reverse=True
        ):
            print(f"  {rtype}: {count}")

    def close(self):
        """Close browser"""
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()


# ============ EXAMPLE USAGE ============
def main():
    # Example 1: Single user agent with all search methods
    print("\n" + "=" * 80)
    print("EXAMPLE 1: Android user agent with all search methods")
    print("=" * 80)
    print("Methods: Google, DuckDuckGo, DuckDuckGo Lite")
    print("=" * 80)

    tracker = PlaywrightSearchTracker(headless=True, user_agent_type="android")
    tracker.setup()

    try:
        results = tracker.compare_methods("artificial intelligence")

        for result in results:
            print(
                f"\n✓ {result['method'].upper()}: {len(result.get('results', []))} results found"
            )
            for r in result.get("results", [])[:3]:
                print(f"  {r.get('rank', '?')}. {r.get('title', 'N/A')[:60]}")

        tracker.print_summary()
    finally:
        tracker.close()

    # Example 2: Multi-agent tracking
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Multi-agent ranking tracking")
    print("=" * 80)

    tracker = PlaywrightSearchTracker(headless=True, user_agent_type="desktop")
    tracker.setup()

    try:
        queries = ["python programming", "machine learning"]
        tracker.track_rankings_multiagent(queries)
    finally:
        tracker.close()

    # Example 3: Individual user agents
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Testing all available user agents")
    print("=" * 80)

    for ua_type in [
        "desktop",
        "android",
        "psp",
        "lynx",
        "safari_mac",
        "firefox_linux",
        "chrome_mobile",
    ]:
        print(f"\nTesting {ua_type}...")
        tracker = PlaywrightSearchTracker(headless=True, user_agent_type=ua_type)
        tracker.setup()

        try:
            result = tracker.search_google("AI trends 2025")
            status = "✓" if result["status"] == "success" else "✗"
            print(f"  {status} Results: {len(result.get('results', []))}")
        finally:
            tracker.close()

        time.sleep(1)


if __name__ == "__main__":
    main()
