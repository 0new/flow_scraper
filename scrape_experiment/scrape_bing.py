import requests
import json


def search_web(query, num_results=10):
    """
    Search using a reliable web search API
    """
    try:
        print(f"Searching for: {query}\n")

        # Using Brave Search API (free tier available)
        # Or use requests to access other sources

        # Method 1: Try using Google's cached/API method
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        # Using a different approach - Bing Search API alternative
        url = "https://www.bing.com/search"
        params = {"q": query, "count": num_results}

        response = requests.get(url, params=params, headers=headers, timeout=10)
        response.raise_for_status()

        from bs4 import BeautifulSoup

        soup = BeautifulSoup(response.text, "html.parser")

        results = []

        # Bing result structure
        for item in soup.select("li.b_algo"):
            title_tag = item.select_one("h2 a")
            desc_tag = item.select_one("p")

            if title_tag:
                title = title_tag.get_text(strip=True)
                link = title_tag.get("href", "")
                desc = desc_tag.get_text(strip=True) if desc_tag else ""

                if title and link:
                    results.append({"title": title, "link": link, "description": desc})

                    if len(results) >= num_results:
                        break

        return results

    except Exception as e:
        print(f"Error occurred: {e}")
        return []


if __name__ == "__main__":
    query = "ayush singh second brain labs instagram"
    results = search_web(query, num_results=10)

    print(f"Found {len(results)} results:\n")

    for i, r in enumerate(results, 1):
        print(f"{i}. {r['title']}")
        print(f"   Link: {r['link']}")
        if r["description"]:
            print(f"   Description: {r['description']}")
        print()
