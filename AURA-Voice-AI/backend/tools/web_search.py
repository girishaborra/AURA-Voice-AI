"""Web search tool (DuckDuckGo, no API key needed)."""


def web_search(query: str, max_results: int = 3) -> dict:
    query = query.strip()[:200]
    if not query:
        return {"error": "Search query is empty."}
    try:
        from ddgs import DDGS
    except ImportError:
        return {"error": "Web search package is not installed. Run: pip install ddgs"}

    try:
        results = DDGS().text(query, max_results=max_results)
    except Exception as err:
        return {"error": "Search failed: " + str(err)}

    return {
        "query": query,
        "results": [
            {"title": r.get("title"), "snippet": r.get("body"), "url": r.get("href")}
            for r in (results or [])
        ],
    }
