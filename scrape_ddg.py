import requests
from urllib.parse import quote


def duckduckgo_search(query, num_results=10):
    """
    Search DuckDuckGo using their API - no browser needed
    """
    try:
        # DuckDuckGo API endpoint
        params = {"q": query, "format": "json"}

        print(f"Searching for: {query}\n")
        response = requests.get(
            "https://api.duckduckgo.com/", params=params, timeout=10
        )
        response.raise_for_status()
        data = response.json()

        results = []

        # Get results from RelatedTopics
        for item in data.get("RelatedTopics", []):
            if "FirstURL" in item and "Text" in item:
                results.append(
                    {
                        "title": item["Text"],
                        "link": item["FirstURL"],
                        "description": item.get("Result", ""),
                    }
                )

                if len(results) >= num_results:
                    break

        return results

    except Exception as e:
        print(f"Error occurred: {e}")
        return []


if __name__ == "__main__":
    query = "ayush singh second brain labs instagram"
    results = duckduckgo_search(query, num_results=10)

    print(f"Found {len(results)} results:\n")

    for i, r in enumerate(results, 1):
        print(f"{i}. {r['title']}")
        print(f"   Link: {r['link']}")
        if r["description"]:
            print(f"   Description: {r['description']}")
        print()
