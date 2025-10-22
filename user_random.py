from playwright.sync_api import sync_playwright
from datetime import datetime
import json
import time
import random


class PlaywrightSearchTracker:
    """Robust search tracking using Playwright with custom user agents and cookie support"""

    USER_AGENTS = {
        "psp": "Mozilla/4.0 (PSP (PlayStation Portable); 2.00)",
        "android": "Mozilla/5.0 (Linux; Android 11; sdk_gphone_x86 Build/RSR1.240422.006; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/83.0.4103.106 Mobile Safari/537.36 GSA/11.13.8.21.x86",
        "googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "adsbot": "AdsBot-Google (+http://www.google.com/adsbot.html)",
        "desktop": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    }

    def __init__(self, headless=True, user_agent_type="desktop", cookies_file=None):
        self.headless = headless
        self.user_agent_type = user_agent_type
        self.user_agent = self.USER_AGENTS.get(
            user_agent_type, self.USER_AGENTS["desktop"]
        )
        self.cookies_file = cookies_file
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.tracked_requests = []
        self.tracked_responses = []

    def load_cookies(self, cookies_file):
        """Load cookies from a JSON file (Playwright format or Chrome extension format)"""
        try:
            with open(cookies_file, "r") as f:
                cookies = json.load(f)

            # Handle different cookie export formats
            if isinstance(cookies, list):
                # Already in the right format or needs conversion
                playwright_cookies = []
                for cookie in cookies:
                    # Convert from Chrome extension format to Playwright format
                    pw_cookie = {
                        "name": cookie.get("name"),
                        "value": cookie.get("value"),
                        "domain": cookie.get("domain"),
                        "path": cookie.get("path", "/"),
                    }

                    # Add optional fields if they exist
                    if "expirationDate" in cookie:
                        pw_cookie["expires"] = cookie["expirationDate"]
                    if "httpOnly" in cookie:
                        pw_cookie["httpOnly"] = cookie["httpOnly"]
                    if "secure" in cookie:
                        pw_cookie["secure"] = cookie["secure"]
                    if "sameSite" in cookie and cookie["sameSite"] is not None:
                        # Convert Chrome sameSite to Playwright format
                        same_site_map = {
                            "no_restriction": "None",
                            "lax": "Lax",
                            "strict": "Strict",
                            "unspecified": "Lax",
                        }
                        pw_cookie["sameSite"] = same_site_map.get(
                            cookie["sameSite"].lower(), cookie["sameSite"]
                        )

                    playwright_cookies.append(pw_cookie)

                print(f"✓ Loaded {len(playwright_cookies)} cookies from {cookies_file}")
                return playwright_cookies
            else:
                print("✗ Invalid cookie format")
                return []

        except FileNotFoundError:
            print(f"✗ Cookie file not found: {cookies_file}")
            return []
        except json.JSONDecodeError:
            print(f"✗ Invalid JSON in cookie file")
            return []
        except Exception as e:
            print(f"✗ Error loading cookies: {str(e)}")
            return []

    def setup(self):
        """Initialize Playwright browser with custom user agent and cookies"""
        self.playwright = sync_playwright().start()

        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=["--disable-blink-features=AutomationControlled"],
        )

        viewport = self._get_viewport_for_agent()

        self.context = self.browser.new_context(
            user_agent=self.user_agent,
            viewport=viewport,
            locale="en-US",
            timezone_id="America/New_York",
        )

        # Load cookies if provided
        if self.cookies_file:
            cookies = self.load_cookies(self.cookies_file)
            if cookies:
                self.context.add_cookies(cookies)
                print(f"✓ Cookies added to browser context")

        self.page = self.context.new_page()

        # Track network requests and responses
        self.page.on("request", self._on_request)
        self.page.on("response", self._on_response)

        print(f"✓ Browser initialized with user agent: {self.user_agent_type}")

    def save_cookies(self, output_file="cookies_export.json"):
        """Save current browser cookies to a file"""
        try:
            cookies = self.context.cookies()
            with open(output_file, "w") as f:
                json.dump(cookies, f, indent=2)
            print(f"✓ Saved {len(cookies)} cookies to {output_file}")
        except Exception as e:
            print(f"✗ Error saving cookies: {str(e)}")

    def _get_viewport_for_agent(self):
        """Get appropriate viewport based on user agent"""
        if "mobile" in self.user_agent.lower() or "android" in self.user_agent.lower():
            return {"width": 412, "height": 915}
        elif "PSP" in self.user_agent:
            return {"width": 480, "height": 272}
        else:
            return {"width": 1920, "height": 1080}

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

            self.page.goto("https://www.google.com", timeout=30000)
            print("    ✓ Page loaded")
            self.page.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(random.uniform(1, 2))

            # Handle cookie consent if present
            try:
                accept_button = self.page.locator(
                    "button:has-text('Accept all'), button:has-text('I agree'), button:has-text('Reject all')"
                ).first
                if accept_button.is_visible(timeout=2000):
                    accept_button.click()
                    print("    ✓ Clicked cookie consent")
                    time.sleep(1)
            except:
                pass

            # Find search box - try multiple approaches
            search_box = None
            try:
                # Try textarea first (new Google design)
                search_box = self.page.locator('textarea[name="q"]').first
                if search_box.is_visible(timeout=5000):
                    print("    ✓ Found textarea search box")
                else:
                    raise Exception("Textarea not visible")
            except:
                try:
                    # Fallback to input
                    search_box = self.page.locator('input[name="q"]').first
                    search_box.wait_for(state="visible", timeout=5000)
                    print("    ✓ Found input search box")
                except Exception as e:
                    print(f"    ✗ Could not find search box: {str(e)}")
                    # Save screenshot for debugging
                    self.page.screenshot(path="error_screenshot.png")
                    print("    ✓ Saved error screenshot to error_screenshot.png")
                    raise

            # Type the query
            search_box.click()
            time.sleep(0.5)
            search_box.fill("")  # Clear any existing text
            search_box.type(query, delay=random.uniform(50, 150))
            print(f"    ✓ Typed query: {query}")

            # Submit search
            self.page.keyboard.press("Enter")
            print("    ✓ Pressed Enter")

            # Wait for results
            self.page.wait_for_load_state("networkidle", timeout=30000)
            time.sleep(wait_time)
            print("    ✓ Results page loaded")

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
            print(f"    ✗ Error during search: {str(e)}")
            # Save screenshot on error
            try:
                self.page.screenshot(path="error_screenshot.png")
                print("    ✓ Saved error screenshot")
            except:
                pass

            return {
                "method": "google",
                "query": query,
                "status": "error",
                "error": str(e),
                "user_agent": self.user_agent_type,
            }

    def _extract_google_results(self):
        """Extract results from Google using RSO container strategy"""
        results = []

        try:
            # Primary Strategy: div#rso > div (most reliable and gets snippets)
            result_containers = self.page.locator("div#rso > div").all()
            print(f"    Found {len(result_containers)} result containers")

            for idx, container in enumerate(result_containers):
                try:
                    # Check if h3 exists in this container
                    h3_count = container.locator("h3").count()
                    if h3_count == 0:
                        continue

                    h3 = container.locator("h3").first
                    title = h3.inner_text(timeout=2000)

                    # Find link (usually the parent of h3)
                    link = container.locator("a").first
                    url = link.get_attribute("href", timeout=2000) if link else "N/A"

                    # Find snippet - div.VwiC3b works!
                    snippet = "N/A"
                    try:
                        snippet_count = container.locator("div.VwiC3b").count()
                        if snippet_count > 0:
                            snippet_elem = container.locator("div.VwiC3b").first
                            snippet = snippet_elem.inner_text(timeout=2000)
                    except Exception as snippet_err:
                        # Snippet is optional, continue without it
                        pass

                    # Skip if no valid URL or if it's a navigation link
                    if (
                        url
                        and url != "N/A"
                        and not url.startswith("#")
                        and "http" in url
                    ):
                        results.append(
                            {
                                "rank": len(results) + 1,
                                "title": title,
                                "url": url,
                                "snippet": snippet[:150] if snippet != "N/A" else "N/A",
                            }
                        )
                        print(f"      Result {len(results)}: {title[:50]}")

                        # Stop at 10 results
                        if len(results) >= 10:
                            break

                except Exception as e:
                    print(f"      Container {idx} error: {str(e)[:100]}")
                    continue

            # Fallback Strategy: H3-based if RSO strategy fails
            if len(results) < 3:
                print("    Trying fallback strategy: h3 elements")
                try:
                    h3_elements = self.page.locator("h3").all()
                    results = []

                    for h3 in h3_elements[:10]:
                        try:
                            title = h3.inner_text(timeout=2000)

                            # Find parent link
                            parent = h3.locator("xpath=ancestor::a").first
                            url = (
                                parent.get_attribute("href", timeout=2000)
                                if parent
                                else "N/A"
                            )

                            if (
                                url
                                and url != "N/A"
                                and not url.startswith("#")
                                and "http" in url
                            ):
                                results.append(
                                    {
                                        "rank": len(results) + 1,
                                        "title": title,
                                        "url": url,
                                        "snippet": "N/A",
                                    }
                                )
                                print(
                                    f"      Fallback result {len(results)}: {title[:50]}"
                                )
                        except Exception as fallback_err:
                            continue
                except Exception as fallback_error:
                    print(f"    Fallback strategy error: {str(fallback_error)}")

            print(f"    Extracted {len(results)} results")

        except Exception as e:
            print(f"    Error extracting Google results: {str(e)}")

        return results

    def print_summary(self):
        """Print tracking summary"""
        print(f"\n{'=' * 80}")
        print("TRACKING SUMMARY")
        print(f"{'=' * 80}")
        print(f"Total Requests: {len(self.tracked_requests)}")
        print(f"Total Responses: {len(self.tracked_responses)}")

    def close(self):
        """Close browser"""
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()


# ============ EXAMPLE USAGE WITH COOKIES ============
def main():
    # Example: Using exported Google cookies
    print("\n" + "=" * 80)
    print("EXAMPLE: Using exported Google cookies")
    print("=" * 80)

    # Initialize with cookies file
    tracker = PlaywrightSearchTracker(
        headless=False,  # Set to False to see the browser
        user_agent_type="desktop",
        cookies_file="google_cookies.json",  # Your exported cookies file
    )
    tracker.setup()

    try:
        # Perform search with cookies loaded
        result = tracker.search_google("python programming")

        print(f"\n✓ Search completed: {len(result.get('results', []))} results found")
        for r in result.get("results", [])[:5]:
            print(f"  {r.get('rank', '?')}. {r.get('title', 'N/A')[:60]}")

        # Optionally save updated cookies after the session
        tracker.save_cookies("updated_cookies.json")

    finally:
        tracker.close()


if __name__ == "__main__":
    main()
