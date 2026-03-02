"""fetch_news.py — Retrieve articles from NewsAPI for topics and stock tickers."""

import os
from newsapi import NewsApiClient

# Maps ambiguous or short tickers to unambiguous search queries.
# Single-letter tickers and ETF symbols need extra context to return useful results.
_TICKER_QUERIES: dict[str, str] = {
    "VTI":  "VTI Vanguard Total Stock Market ETF",
    "QQQM": "QQQM Invesco Nasdaq ETF",
    "JPM":  "JPMorgan Chase",
    "VDC":  "VDC Vanguard Consumer Staples ETF",
    "VGI":  "VGI Vanguard Global Multi-Factor ETF",
    "AAPL": "Apple AAPL stock",
    "VXUS": "VXUS Vanguard Total International Stock ETF",
    "DAL":  "Delta Air Lines",
    "DIS":  "Disney stock",
    "INTC": "Intel stock",
    "SBUX": "Starbucks",
    "D":    "Dominion Energy stock",
    "CSX":  "CSX railroad stock",
}


def _ticker_query(ticker: str) -> str:
    """Return the best search query for a given ticker symbol."""
    return _TICKER_QUERIES.get(ticker, f"{ticker} stock")


def _parse_articles(response: dict, limit: int) -> list[dict]:
    """Extract and normalise article dicts from a NewsAPI response."""
    articles = []
    for article in response.get("articles", [])[:limit]:
        articles.append({
            "title":       article.get("title") or "Untitled",
            "description": article.get("description") or "",
            "url":         article.get("url") or "",
            "source":      (article.get("source") or {}).get("name") or "Unknown",
        })
    return articles


def fetch_articles(
    topics: list[str],
    articles_per_topic: int,
    sources: list[str] | None = None,
) -> dict[str, list[dict]]:
    """
    Fetch recent articles for each topic.

    If `sources` is provided, results are filtered to those NewsAPI source IDs.
    Falls back to unfiltered results if a source-filtered query returns nothing.
    """
    client = NewsApiClient(api_key=os.environ["NEWS_API_KEY"])
    results: dict[str, list[dict]] = {}

    for topic in topics:
        articles = _query(client, topic, articles_per_topic, sources)
        results[topic] = articles

    return results


def fetch_stock_articles(
    tickers: list[str],
    articles_per_ticker: int,
    sources: list[str] | None = None,
) -> dict[str, list[dict]]:
    """
    Fetch recent news for each stock ticker.

    Results are keyed by ticker symbol. Uses curated search queries to avoid
    spurious matches on short or ambiguous ticker symbols.

    If `sources` is provided, results are filtered to those NewsAPI source IDs.
    Falls back to unfiltered results if a source-filtered query returns nothing.
    """
    client = NewsApiClient(api_key=os.environ["NEWS_API_KEY"])
    results: dict[str, list[dict]] = {}

    for ticker in tickers:
        query = _ticker_query(ticker)
        articles = _query(client, query, articles_per_ticker, sources)
        results[ticker] = articles

    return results


def _query(
    client: NewsApiClient,
    q: str,
    limit: int,
    sources: list[str] | None,
) -> list[dict]:
    """Run a NewsAPI get_everything query, falling back to no source filter if needed."""
    kwargs = dict(q=q, language="en", sort_by="publishedAt", page_size=limit)

    if sources:
        response = client.get_everything(**kwargs, sources=",".join(sources))
        articles = _parse_articles(response, limit)
        if articles:
            return articles
        # Preferred sources had no coverage — retry without the filter
        print(f"  No results from preferred sources for '{q}', trying all sources…")

    response = client.get_everything(**kwargs)
    return _parse_articles(response, limit)
