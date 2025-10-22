import httpx
from bs4 import BeautifulSoup
import time
import json
from pathlib import Path
from typing import List, Dict
from urllib.parse import quote_plus


class GoogleScraper:
    def __init__(self, cookie_file: str = "google_nid.json"):
        self.base_url = "https://www.google.com/search"
        # Alternative: use Google Lite directly
        # self.base_url = "https://lite.duckduckgo.com/lite/"  # DDG as backup
        self.session = httpx.Client(http2=True, follow_redirects=True)
        self.cookie_file = Path(cookie_file)
        self.nid_cookie = None
        self.request_count = 0
        self.max_requests_per_session = 100  # Stay under 120/hour limit

        # Load saved cookie if exists
        self._load_cookie()

        # Real Chrome 125 headers with proper ordering (Google checks this!)
        self.headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "max-age=0",
            "Sec-Ch-Ua": '"Google Chrome";v="125", "Chromium";v="125", "Not.A/Brand";v="24"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        }

    def _load_cookie(self):
        """Load saved NID cookie from file"""
        if self.cookie_file.exists():
            try:
                data = json.loads(self.cookie_file.read_text())
                self.nid_cookie = data.get("nid")
                self.request_count = data.get("count", 0)
                if self.nid_cookie:
                    print(
                        f"📂 Loaded existing NID cookie (used {self.request_count} times)"
                    )
            except Exception as e:
                print(f"⚠️  Could not load cookie: {e}")

    def _save_cookie(self):
        """Save NID cookie to file for reuse"""
        if self.nid_cookie:
            data = {
                "nid": self.nid_cookie,
                "count": self.request_count,
                "last_used": time.time(),
            }
            self.cookie_file.write_text(json.dumps(data, indent=2))

    def search(
        self, query: str, num_results: int = 10, debug: bool = False
    ) -> List[Dict[str, str]]:
        """
        Scrape Google search results using the low-tech route

        Args:
            query: Search query string
            num_results: Number of results to fetch (default 10)
            debug: If True, save HTML response for debugging

        Returns:
            List of dicts with 'title', 'link', 'snippet'
        """
        # Check if we need to rotate (exceeded request limit)
        if self.request_count >= self.max_requests_per_session:
            print(
                f"⚠️  Reached {self.request_count} requests. Consider rotating IP/session."
            )
            # In production: reset session, rotate proxy, get new NID

        params = {
            "q": query,
            "gbv": "1",  # Old mobile HTML version
            "nfpr": "1",  # No personalization
            "num": num_results,
            "hl": "en",  # Force English results
        }

        try:
            # Make request with sticky cookie if we have one
            cookies = {}
            if self.nid_cookie:
                cookies["NID"] = self.nid_cookie

            # Add some basic Google cookies that look more legitimate
            cookies.update(
                {
                    "CONSENT": "YES+",
                    "SOCS": "CAESEwgDEgk0ODE3Nzk3MjQaAmVuIAEaBgiAo_CmBg",
                }
            )

            resp = self.session.get(
                self.base_url,
                params=params,
                headers=self.headers,
                cookies=cookies,
                follow_redirects=True,
                timeout=15,
            )

            # Store NID cookie for future requests (sticky session)
            if "NID" in resp.cookies:
                if not self.nid_cookie:
                    print(f"🍪 Got NID cookie: {resp.cookies['NID'][:20]}...")
                self.nid_cookie = resp.cookies["NID"]

            self.request_count += 1

            resp.raise_for_status()

            # Debug mode: save HTML
            if debug:
                with open("debug_google.html", "w", encoding="utf-8") as f:
                    f.write(resp.text)
                print(
                    f"💾 Saved HTML to debug_google.html (status: {resp.status_code})"
                )

            # Parse results
            results = self._parse_results(resp.text)

            # Save cookie after successful request
            self._save_cookie()

            return results

        except Exception as e:
            print(f"Error scraping Google: {e}")
            return []

    def _parse_results(self, html: str) -> List[Dict[str, str]]:
        """Parse Google's old mobile HTML format"""
        soup = BeautifulSoup(html, "html.parser")
        results = []

        # Debug: Save HTML to file for inspection
        # with open('debug_google.html', 'w', encoding='utf-8') as f:
        #     f.write(html)

        # Strategy 1: Look for 'ZINbbc' class (common in gbv=1)
        for result in soup.select("div.ZINbbc"):
            try:
                link_tag = result.find("a")
                if not link_tag:
                    continue

                title_tag = result.find("div", class_="BNeawe vvjwJb AP7Wnd")
                snippet_tag = result.find("div", class_="BNeawe s3v9rd AP7Wnd")

                title = (
                    title_tag.get_text(strip=True)
                    if title_tag
                    else link_tag.get_text(strip=True)
                )
                link = link_tag.get("href", "")
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

                # Clean up Google redirect URLs
                if link.startswith("/url?q="):
                    link = link.split("/url?q=")[1].split("&")[0]

                if title and link and not link.startswith("/search"):
                    results.append({"title": title, "link": link, "snippet": snippet})
            except Exception as e:
                continue

        # Strategy 2: Look for standard result containers
        if not results:
            for result_div in soup.find_all("div", class_="g"):
                try:
                    link_tag = result_div.find("a")
                    if not link_tag:
                        continue

                    title = link_tag.get_text(strip=True)
                    link = link_tag.get("href", "")

                    snippet_tag = result_div.find(
                        "span", class_="st"
                    ) or result_div.find("div", class_="st")
                    snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

                    if title and link:
                        results.append(
                            {"title": title, "link": link, "snippet": snippet}
                        )
                except Exception as e:
                    continue

        # Strategy 3: More aggressive - find all links with /url?q=
        if not results:
            for link in soup.find_all("a", href=True):
                href = link.get("href", "")
                if "/url?q=" in href and "google.com" not in href:
                    try:
                        # Extract actual URL
                        actual_url = href.split("/url?q=")[1].split("&")[0]
                        title = link.get_text(strip=True)

                        # Get snippet from parent container
                        parent = link.find_parent("div")
                        snippet = ""
                        if parent:
                            snippet_parts = parent.find_all(text=True)
                            snippet = " ".join(
                                [s.strip() for s in snippet_parts if s.strip()]
                            )[:200]

                        if actual_url and title and len(title) > 5:
                            results.append(
                                {"title": title, "link": actual_url, "snippet": snippet}
                            )
                    except Exception:
                        continue

        return results

    def reset_session(self):
        """Reset session when rotating IP or after hitting rate limit"""
        print("🔄 Resetting session (new NID cookie will be obtained)")
        self.session.close()
        self.session = httpx.Client(http2=True)
        self.nid_cookie = None
        self.request_count = 0
        # Delete saved cookie file
        if self.cookie_file.exists():
            self.cookie_file.unlink()

    def close(self):
        """Close the HTTP session"""
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Example usage
if __name__ == "__main__":
    with GoogleScraper() as scraper:
        query = "python web scraping"
        print(f"Searching for: {query}\n")

        # Enable debug to see what HTML we're getting
        results = scraper.search(query, num_results=10, debug=True)

        if results:
            for i, result in enumerate(results, 1):
                print(f"{i}. {result['title']}")
                print(f"   {result['link']}")
                if result["snippet"]:
                    print(f"   {result['snippet'][:150]}...")
                print()
        else:
            print("❌ No results found or parsing failed")
            print("💡 Check debug_google.html to see the actual HTML returned")

        # Demonstrate multiple searches with sticky session
        time.sleep(2)  # Respectful delay

        print("\n" + "=" * 50 + "\n")
        query2 = "beautiful soup tutorial"
        print(f"Searching for: {query2}\n")

        results2 = scraper.search(query2, num_results=5)

        if results2:
            for i, result in enumerate(results2, 1):
                print(f"{i}. {result['title']}")
                print(f"   {result['link']}")
                print()
        else:
            print("❌ No results found")
