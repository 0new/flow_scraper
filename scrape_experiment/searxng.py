import httpx
from bs4 import BeautifulSoup
import time
import json
from pathlib import Path
from typing import List, Dict
from urllib.parse import quote_plus, urlencode


class SearchScraper:
    """
    Multi-backend search scraper with fallbacks:
    1. SearXNG (open metasearch - most reliable)
    2. DuckDuckGo HTML
    3. Google (with aggressive anti-bot measures)
    """

    def __init__(
        self, backend: str = "searxng", cookie_file: str = "search_cookies.json"
    ):
        self.backend = backend
        self.cookie_file = Path(cookie_file)
        self.session = httpx.Client(http2=True, follow_redirects=True, timeout=15)
        self.cookies = {}

        # Public SearXNG instances (rotate if one fails)
        self.searxng_instances = [
            "https://search.bus-hit.me",
            "https://searx.be",
            "https://search.mdosch.de",
            "https://search.sapti.me",
            "https://searx.tiekoetter.com",
        ]

        self._load_cookies()
        self._setup_headers()

    def _setup_headers(self):
        """Setup realistic browser headers"""
        self.headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "max-age=0",
            "Sec-Ch-Ua": '"Chromium";v="125", "Not.A/Brand";v="24"',
            "Sec-Ch-Ua-Mobile": "?0",
            "Sec-Ch-Ua-Platform": '"Windows"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
        }

    def _load_cookies(self):
        """Load saved cookies"""
        if self.cookie_file.exists():
            try:
                self.cookies = json.loads(self.cookie_file.read_text())
            except:
                pass

    def _save_cookies(self):
        """Save cookies to file"""
        self.cookie_file.write_text(json.dumps(self.cookies, indent=2))

    def search(
        self, query: str, num_results: int = 10, debug: bool = False
    ) -> List[Dict[str, str]]:
        """
        Search with automatic backend selection and fallbacks
        """
        if self.backend == "searxng":
            return self._search_searxng(query, num_results, debug)
        elif self.backend == "duckduckgo":
            return self._search_duckduckgo(query, num_results, debug)
        elif self.backend == "google":
            return self._search_google(query, num_results, debug)
        else:
            raise ValueError(f"Unknown backend: {self.backend}")

    def _search_searxng(
        self, query: str, num_results: int, debug: bool
    ) -> List[Dict[str, str]]:
        """Search using SearXNG instances (most reliable, no blocking)"""
        for instance in self.searxng_instances:
            try:
                params = {
                    "q": query,
                    "format": "json",
                    "language": "en",
                    "safesearch": "0",
                }

                resp = self.session.get(
                    f"{instance}/search",
                    params=params,
                    headers=self.headers,
                    timeout=10,
                )

                if resp.status_code == 200:
                    data = resp.json()
                    results = []

                    for item in data.get("results", [])[:num_results]:
                        results.append(
                            {
                                "title": item.get("title", ""),
                                "link": item.get("url", ""),
                                "snippet": item.get("content", ""),
                            }
                        )

                    if results:
                        print(f"✅ Used SearXNG instance: {instance}")
                        return results

            except Exception as e:
                if debug:
                    print(f"⚠️  {instance} failed: {e}")
                continue

        print("❌ All SearXNG instances failed, trying DuckDuckGo...")
        return self._search_duckduckgo(query, num_results, debug)

    def _search_duckduckgo(
        self, query: str, num_results: int, debug: bool
    ) -> List[Dict[str, str]]:
        """Search DuckDuckGo HTML (no API key needed)"""
        try:
            params = {
                "q": query,
                "kl": "us-en",
                "t": "h_",
            }

            resp = self.session.get(
                "https://html.duckduckgo.com/html/",
                params=params,
                headers=self.headers,
                data={"q": query, "b": "", "kl": "us-en"},
            )

            if debug:
                with open("debug_ddg.html", "w", encoding="utf-8") as f:
                    f.write(resp.text)

            soup = BeautifulSoup(resp.text, "html.parser")
            results = []

            for result in soup.select(".result")[:num_results]:
                title_tag = result.select_one(".result__a")
                snippet_tag = result.select_one(".result__snippet")

                if title_tag:
                    title = title_tag.get_text(strip=True)
                    link = title_tag.get("href", "")
                    snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

                    # Clean DDG redirect
                    if link.startswith("//duckduckgo.com/l/?"):
                        import re

                        match = re.search(r"uddg=([^&]+)", link)
                        if match:
                            from urllib.parse import unquote

                            link = unquote(match.group(1))

                    if link and not link.startswith("//duckduckgo.com"):
                        results.append(
                            {"title": title, "link": link, "snippet": snippet}
                        )

            print(f"✅ Used DuckDuckGo HTML")
            return results

        except Exception as e:
            if debug:
                print(f"❌ DuckDuckGo failed: {e}")
            return []

    def _search_google(
        self, query: str, num_results: int, debug: bool
    ) -> List[Dict[str, str]]:
        """
        Search Google (aggressive method - likely to be blocked without proxies)
        """
        try:
            # Try mobile.google.com which is less strict
            params = {"q": query, "num": num_results, "hl": "en"}

            cookies = {
                "CONSENT": "YES+cb",
                "SOCS": "CAESEwgDEgk0ODE3Nzk3MjQaAmVuIAEaBgiAo_CmBg",
            }

            # Try mobile version
            resp = self.session.get(
                "https://www.google.com/search",
                params=params,
                headers=self.headers,
                cookies=cookies,
            )

            if debug:
                with open("debug_google.html", "w", encoding="utf-8") as f:
                    f.write(resp.text)
                print(f"💾 Google response saved (status: {resp.status_code})")

            # Check if we got blocked
            if "unusual traffic" in resp.text.lower() or resp.status_code == 429:
                print("🚫 Google blocked the request (use proxy or try other backends)")
                return []

            soup = BeautifulSoup(resp.text, "html.parser")
            results = []

            # Multiple parsing strategies
            for result in soup.select("div.g, div.Gx5Zad"):
                link_tag = result.select_one("a")
                if not link_tag:
                    continue

                title = link_tag.get_text(strip=True)
                link = link_tag.get("href", "")

                snippet_tag = result.select_one(".VwiC3b, .yXK7lf")
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

                if link and not link.startswith("/search"):
                    results.append({"title": title, "link": link, "snippet": snippet})

            return results[:num_results]

        except Exception as e:
            if debug:
                print(f"❌ Google search failed: {e}")
            return []

    def close(self):
        """Close HTTP session"""
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Example usage
if __name__ == "__main__":
    # Try SearXNG first (most reliable, no blocking)
    print("=" * 60)
    print("Testing SearXNG backend (recommended)")
    print("=" * 60 + "\n")

    with SearchScraper(backend="searxng") as scraper:
        query = "ayush singh second brain labs instagram"
        print(f"🔍 Searching: {query}\n")

        results = scraper.search(query, num_results=5)

        if results:
            for i, result in enumerate(results, 1):
                print(f"{i}. {result['title']}")
                print(f"   🔗 {result['link']}")
                if result["snippet"]:
                    print(f"   📝 {result['snippet'][:120]}...")
                print()
        else:
            print("❌ No results found\n")

    time.sleep(2)

    # Test DuckDuckGo as fallback
    print("\n" + "=" * 60)
    print("Testing DuckDuckGo backend")
    print("=" * 60 + "\n")

    with SearchScraper(backend="duckduckgo") as scraper:
        query = "beautiful soup tutorial"
        print(f"🔍 Searching: {query}\n")

        results = scraper.search(query, num_results=5)

        if results:
            for i, result in enumerate(results, 1):
                print(f"{i}. {result['title']}")
                print(f"   🔗 {result['link']}")
                print()
        else:
            print("❌ No results found\n")

    print("\n💡 Tip: Use backend='searxng' for best results (no rate limits!)")
    print("💡 If blocked, try: backend='duckduckgo' or add proxy rotation")
