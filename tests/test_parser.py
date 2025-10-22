from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import json


class HTMLParserTester:
    """Test HTML parsing on locally saved files to verify selectors"""

    def __init__(self, html_file_path):
        self.html_file_path = html_file_path
        self.soup = None
        self.html_content = None

    def load_html(self):
        """Load HTML from file"""
        try:
            with open(self.html_file_path, "r", encoding="utf-8") as f:
                self.html_content = f.read()
            self.soup = BeautifulSoup(self.html_content, "html.parser")
            print(f"✓ Loaded HTML file: {self.html_file_path}")
            print(f"  File size: {len(self.html_content)} characters\n")
            return True
        except FileNotFoundError:
            print(f"✗ File not found: {self.html_file_path}")
            return False
        except Exception as e:
            print(f"✗ Error loading file: {str(e)}")
            return False

    def test_google_selectors(self):
        """Test various Google result selectors"""
        print("=" * 80)
        print("TESTING GOOGLE SELECTORS")
        print("=" * 80)

        selectors = {
            "Main result container": "div.g",
            "Alternative container 1": "div[data-hveid]",
            "Alternative container 2": "div.Gx5Zad",
            "Alternative container 3": "div[jscontroller]",
            "Title (h3)": "h3",
            "Title with class": "h3.LC20lb",
            "Links (a)": "a",
            "Links with h3 parent": "a:has(h3)",
            "Snippet (VwiC3b)": "span.VwiC3b",
            "Snippet (alternative)": "div.s",
            "Snippet (VDgVk)": "div.VDgVk",
            "Snippet (VwiC3b parent)": "div.VwiC3b",
            "Cite/URL display": "cite",
            "Search results area": "div#search",
            "Result stats": "div#result-stats",
            "Main center column": "div#center_col",
            "Result blocks": "div#rso",
        }

        for name, selector in selectors.items():
            elements = self.soup.select(selector)
            print(f"\n{name}: '{selector}'")
            print(f"  Found: {len(elements)} elements")

            if elements and len(elements) > 0:
                # Show first element
                first = elements[0]
                text = first.get_text(strip=True)[:100]
                print(f"  First element text: {text}...")
                print(f"  First element classes: {first.get('class', [])}")

    def test_playwright_selectors(self):
        """Test Playwright-style selectors on the saved HTML"""
        print("\n" + "=" * 80)
        print("TESTING PLAYWRIGHT SELECTORS")
        print("=" * 80)

        pw_selectors = {
            "Search input": 'input[name="q"]',
            "Search textarea": 'textarea[name="q"]',
            "Result divs": "div.g",
            "H3 titles": "div.g h3",
            "Result links": "div.g a",
            "Snippets": "div.g span.VwiC3b",
        }

        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()

        # Load the local HTML file
        page.goto(f"file://{self.html_file_path}")

        for name, selector in pw_selectors.items():
            try:
                elements = page.locator(selector).all()
                print(f"\n{name}: '{selector}'")
                print(f"  Found: {len(elements)} elements")

                if elements:
                    first_text = (
                        elements[0].inner_text()[:100]
                        if elements[0].is_visible()
                        else "[Not visible]"
                    )
                    print(f"  First element: {first_text}...")
            except Exception as e:
                print(f"\n{name}: '{selector}'")
                print(f"  Error: {str(e)}")

        browser.close()
        playwright.stop()

    def extract_all_results(self):
        """Extract results using multiple strategies"""
        print("\n" + "=" * 80)
        print("EXTRACTING RESULTS (Testing Multiple Strategies)")
        print("=" * 80)

        strategies = [
            ("div#rso > div", "RSO children strategy (PRIMARY)"),
            ("h3", "H3-based strategy (FALLBACK)"),
            ("div.g", "Original strategy (DEPRECATED)"),
            ("div[data-hveid]", "Data attribute strategy"),
        ]

        best_results = []
        best_count = 0
        best_strategy = ""

        for selector, name in strategies:
            print(f"\n--- {name}: '{selector}' ---")
            results = []

            if selector == "div#rso > div":
                # RSO children extraction (PRIMARY STRATEGY)
                result_elements = self.soup.select(selector)
                print(f"Found {len(result_elements)} result containers\n")

                for element in result_elements:
                    # Find h3 in container
                    title_elem = element.select_one("h3")
                    if not title_elem:
                        continue

                    title = title_elem.get_text(strip=True)

                    # Link
                    link_elem = element.select_one("a")
                    url = link_elem.get("href", "N/A") if link_elem else "N/A"

                    # Snippet - div.VwiC3b works!
                    snippet = "N/A"
                    snippet_elem = element.select_one("div.VwiC3b")
                    if snippet_elem:
                        snippet = snippet_elem.get_text(strip=True)

                    # Skip if no valid URL
                    if url == "N/A" or url.startswith("#") or "http" not in url:
                        continue

                    idx = len(results) + 1
                    print(f"Result #{idx}:")
                    print(f"  Title: {title}")
                    print(f"  URL: {url}")
                    print(f"  Snippet: {snippet[:100]}...")
                    print()

                    results.append(
                        {
                            "rank": idx,
                            "title": title,
                            "url": url,
                            "snippet": snippet[:150] if snippet != "N/A" else "N/A",
                        }
                    )

            elif selector == "h3":
                # H3-based extraction (FALLBACK)
                h3_elements = self.soup.select("h3")
                print(f"Found {len(h3_elements)} h3 elements\n")

                for h3 in h3_elements:
                    # Find parent link
                    parent_link = h3.find_parent("a")

                    if not parent_link:
                        continue

                    title = h3.get_text(strip=True)
                    url = parent_link.get("href", "N/A")

                    # Find snippet - look in siblings or parent container
                    snippet = "N/A"
                    container = h3.find_parent("div")
                    if container:
                        snippet_elem = container.select_one("div.VwiC3b")
                        if snippet_elem:
                            snippet = snippet_elem.get_text(strip=True)

                    # Skip if no valid URL
                    if url == "N/A" or url.startswith("#") or "http" not in url:
                        continue

                    idx = len(results) + 1
                    print(f"Result #{idx}:")
                    print(f"  Title: {title}")
                    print(f"  URL: {url}")
                    print(f"  Snippet: {snippet[:100]}...")
                    print()

                    results.append(
                        {
                            "rank": idx,
                            "title": title,
                            "url": url,
                            "snippet": snippet[:150] if snippet != "N/A" else "N/A",
                        }
                    )
            else:
                # Container-based extraction
                result_elements = self.soup.select(selector)
                print(f"Found {len(result_elements)} result containers\n")

                for element in result_elements:
                    # Title
                    title_elem = element.select_one("h3")
                    title = title_elem.get_text(strip=True) if title_elem else "N/A"

                    # Link
                    link_elem = element.select_one("a")
                    url = link_elem.get("href", "N/A") if link_elem else "N/A"

                    # Snippet - try multiple selectors
                    snippet = "N/A"
                    for snippet_selector in [
                        "div.VwiC3b",
                        "span.VwiC3b",
                        "div.s",
                        "[data-sncf]",
                    ]:
                        snippet_elem = element.select_one(snippet_selector)
                        if snippet_elem:
                            snippet = snippet_elem.get_text(strip=True)
                            break

                    # Skip if no title or valid URL
                    if (
                        title == "N/A"
                        or url == "N/A"
                        or url.startswith("#")
                        or "http" not in url
                    ):
                        continue

                    idx = len(results) + 1
                    print(f"Result #{idx}:")
                    print(f"  Title: {title}")
                    print(f"  URL: {url}")
                    print(f"  Snippet: {snippet[:100]}...")
                    print()

                    results.append(
                        {
                            "rank": idx,
                            "title": title,
                            "url": url,
                            "snippet": snippet[:150] if snippet != "N/A" else "N/A",
                        }
                    )

            if len(results) > best_count:
                best_count = len(results)
                best_results = results
                best_strategy = f"{name}: {selector}"

        print(f"\n{'=' * 80}")
        print(f"✓ BEST STRATEGY: {best_strategy}")
        print(f"✓ Extracted {best_count} valid results with URLs and snippets")
        print(f"{'=' * 80}")

        return best_results

    def show_structure(self, max_depth=3):
        """Show HTML structure to understand the page layout"""
        print("\n" + "=" * 80)
        print("HTML STRUCTURE ANALYSIS")
        print("=" * 80)

        def print_tree(element, depth=0, max_d=3):
            if depth > max_d:
                return

            indent = "  " * depth
            tag_name = element.name
            classes = element.get("class", [])
            id_attr = element.get("id", "")

            # Format output
            info = f"{indent}<{tag_name}"
            if id_attr:
                info += f" id='{id_attr}'"
            if classes:
                info += f" class='{' '.join(classes[:3])}'"
            info += ">"

            print(info)

            # Only show first few children to avoid clutter
            children = [child for child in element.children if child.name]
            for child in children[:5]:
                print_tree(child, depth + 1, max_d)

        # Find the main search results container
        search_div = self.soup.select_one("div#search")
        if search_div:
            print("Main search container found:\n")
            print_tree(search_div, max_depth=max_depth)
        else:
            print("No div#search found, showing body structure:\n")
            body = self.soup.find("body")
            if body:
                print_tree(body, max_depth=2)

    def find_all_classes(self):
        """Find all unique classes in the HTML"""
        print("\n" + "=" * 80)
        print("ALL CLASSES IN HTML")
        print("=" * 80)

        all_classes = set()
        for element in self.soup.find_all(class_=True):
            all_classes.update(element.get("class", []))

        sorted_classes = sorted(all_classes)
        print(f"Total unique classes: {len(sorted_classes)}\n")

        # Group by first letter for easier reading
        for cls in sorted_classes[:50]:  # Show first 50
            print(f"  .{cls}")

        if len(sorted_classes) > 50:
            print(f"\n  ... and {len(sorted_classes) - 50} more")

    def save_results(self, results, output_file="test_results.json"):
        """Save extracted results to JSON"""
        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"\n✓ Results saved to: {output_file}")
        except Exception as e:
            print(f"\n✗ Error saving results: {str(e)}")


# ============ USAGE ============
def main():
    # Point this to your saved HTML file
    html_file = "/mnt/c/Users/ABHISHEK/Downloads/shubham kumar second brain labs - Google Search (10_21_2025 10：16：45 AM).html"  # Change this to your file path

    tester = HTMLParserTester(html_file)

    if tester.load_html():
        # Run all tests
        tester.test_google_selectors()
        tester.extract_all_results()

        # Uncomment these for deeper analysis:
        # tester.show_structure(max_depth=3)
        # tester.find_all_classes()
        # tester.test_playwright_selectors()  # Requires Playwright


if __name__ == "__main__":
    main()
