"""
MCP Web Search Server — No API key required.
Uses DuckDuckGo Lite scraping for free web search.

Install:
    pip install mcp

Run:
    python server.py
"""

import json
import re
import urllib.request
import urllib.parse
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("web-search")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}


def _clean(text: str) -> str:
    """Remove HTML tags and whitespace."""
    return re.sub(r"<[^>]+>", "", text).strip()


def _resolve_url(href: str) -> str:
    """Resolve DuckDuckGo redirect URLs."""
    if href.startswith("//duckduckgo.com/l/?") or href.startswith("/l/?"):
        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
        if "uddg" in parsed:
            return parsed["uddg"][0]
    return href


def search_duckduckgo(query: str, num_results: int = 10) -> list[dict]:
    """Search DuckDuckGo Lite and parse results."""
    params = urllib.parse.urlencode({"q": query, "kl": "us-en"})
    url = f"https://lite.duckduckgo.com/lite/?{params}"

    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]

    results = []
    seen = set()

    # Match: <a rel="nofollow" href="URL" class='result-link'>TITLE</a>
    pattern = re.compile(
        r"<a\s+rel=\"nofollow\"\s+href=\"([^\"]+)\"\s+class='result-link'>(.*?)</a>",
        re.DOTALL,
    )

    # Match snippets: <td class='result-snippet'>TEXT</td>
    snippet_pat = re.compile(
        r"<td[^>]*class='result-snippet'[^>]*>(.*?)</td>", re.DOTALL
    )

    links = pattern.findall(html)
    snippets = snippet_pat.findall(html)

    for i, (href, title_raw) in enumerate(links):
        title = _clean(title_raw)
        href = _resolve_url(href)
        snippet = _clean(snippets[i]) if i < len(snippets) else ""

        if "More at" in title:
            continue
        # Skip ads (DDG redirect ad URLs)
        if "duckduckgo.com/y.js" in href or "ad_domain" in href:
            continue
        if href in seen or not href or not title:
            continue

        seen.add(href)
        results.append({"title": title, "url": href, "snippet": snippet})
        if len(results) >= num_results:
            break

    return results if results else [{"message": "No results found. Try different keywords."}]


@mcp.tool()
def web_search(query: str, num_results: int = 10) -> str:
    """
    Search the web using DuckDuckGo (no API key required).

    Args:
        query: The search query string.
        num_results: Number of results to return (default: 10, max: 20).

    Returns:
        JSON string with search results including title, URL, and snippet.
    """
    num_results = min(max(num_results, 1), 20)
    results = search_duckduckgo(query, num_results)
    return json.dumps(results, indent=2, ensure_ascii=False)


@mcp.tool()
def search_news(query: str, num_results: int = 10) -> str:
    """
    Search for news using DuckDuckGo.

    Args:
        query: The news search query string.
        num_results: Number of results to return (default: 10, max: 20).

    Returns:
        JSON string with news results including title, URL, and snippet.
    """
    num_results = min(max(num_results, 1), 20)
    results = search_duckduckgo(f"{query} latest news", num_results)
    return json.dumps(results, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run(transport="stdio")
