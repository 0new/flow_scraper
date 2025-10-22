import requests
from bs4 import BeautifulSoup
import urllib.parse


def google_search(query, num_results=10):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/128.0 Safari/537.36"
        )
    }

    # Encode query string for URL
    query = urllib.parse.quote_plus(query)
    url = f"https://www.google.com/search?q={query}&num={num_results}"

    # Send GET request
    response = requests.get(url, headers=headers)
    print(response.status_code)
    print(response.text[:500])  # Print first 500 chars
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    results = []

    # Each search result is inside a <div class="tF2Cxc">
    for result in soup.select("div.tF2Cxc"):
        title_tag = result.select_one("h3")
        link_tag = result.select_one("a")
        desc_tag = result.select_one("div.VwiC3b")

        title = title_tag.get_text(strip=True) if title_tag else None
        link = link_tag["href"] if link_tag else None
        desc = desc_tag.get_text(" ", strip=True) if desc_tag else None

        if title and link:
            results.append({"title": title, "link": link, "description": desc})

    return results


if __name__ == "__main__":
    query = "ayush singh second brain labs instagram"
    print("before serach")
    results = google_search(query, num_results=10)
    print("after search")

    for i, r in enumerate(results, 1):
        print(f"{i}. {r['title']}")
        print(f"   {r['link']}")
        if r["description"]:
            print(f"   {r['description']}")
        print()
