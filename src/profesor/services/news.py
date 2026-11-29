"""Real English news from official / public-service sources via RSS.

Articles are shown for personal study with a link to the original source.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from datetime import datetime

SOURCES = {
    "bbc_business": ("BBC News - Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    "guardian_business": ("The Guardian - Business", "https://www.theguardian.com/uk/business/rss"),
    "npr_business": ("NPR - Business", "https://feeds.npr.org/1006/rss.xml"),
    "mining": ("MINING.COM - Industry", "https://www.mining.com/feed/"),
    "bbc_tech": ("BBC News - Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    "bbc_world": ("BBC News - World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    "un": ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
    "govuk": ("GOV.UK - Business and industry", "https://www.gov.uk/search/news-and-communications.atom?topic=%2Fbusiness-and-industry"),
}

# Real radio bulletin (advanced listening): NPR News Now, updated every hour.
RADIO_FEEDS = {
    "npr_news_now": ("NPR News Now", "https://feeds.npr.org/500005/podcast.xml"),
}

USER_AGENT = "Mozilla/5.0 (compatible; ProfesorDeLenguas/1.0; personal English study app)"


class NewsError(Exception):
    """A user-presentable error."""


@dataclass
class NewsItem:
    source_id: str
    source: str
    title: str
    link: str
    summary: str
    published: str = ""
    audio_url: str = ""
    paragraphs: list[str] = field(default_factory=list)


def _clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _http_get(url: str, timeout: float = 15.0) -> bytes:
    import httpx

    try:
        r = httpx.get(url, timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT})
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise NewsError(f"Could not download from {url.split('/')[2]}.") from e
    return r.content


def parse_feed(source_id: str, source_name: str, raw: bytes, limit: int = 15) -> list[NewsItem]:
    import feedparser

    parsed = feedparser.parse(raw)
    items: list[NewsItem] = []
    for e in parsed.entries[:limit]:
        title = _clean(e.get("title", ""))
        link = e.get("link", "")
        if not title or not link:
            continue
        summary = _clean(e.get("summary", "") or e.get("description", ""))
        published = ""
        if e.get("published_parsed"):
            published = datetime(*e.published_parsed[:6]).strftime("%Y-%m-%d")
        elif e.get("updated_parsed"):
            published = datetime(*e.updated_parsed[:6]).strftime("%Y-%m-%d")
        audio = ""
        for enc in e.get("enclosures", []) or []:
            if str(enc.get("type", "")).startswith("audio"):
                audio = enc.get("href", "")
                break
        items.append(NewsItem(source_id, source_name, title, link, summary, published, audio))
    return items


def fetch_headlines(source_ids: list[str] | None = None, per_source: int = 8) -> tuple[list[NewsItem], list[str]]:
    """Blocking. Returns (items, errors). One failing source never breaks the others."""
    from concurrent.futures import ThreadPoolExecutor

    ids = [s for s in (source_ids or list(SOURCES)) if s in SOURCES] or list(SOURCES)

    def load(sid: str):
        name, url = SOURCES[sid]
        return parse_feed(sid, name, _http_get(url), per_source)

    items: list[NewsItem] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {sid: pool.submit(load, sid) for sid in ids}
        for sid, fut in futures.items():
            try:
                items.extend(fut.result())
            except Exception:  # noqa: BLE001 - report and continue with other sources
                errors.append(SOURCES[sid][0])
    items.sort(key=lambda i: i.published, reverse=True)
    return items, errors


_BOILERPLATE = re.compile(
    r"(cookie|subscribe|newsletter|sign up|follow us|all rights reserved|copyright|"
    r"click here|advertisement|share this|related topics|image source|getty images|"
    r"skip to|read more|listen to this|download the app)",
    re.I,
)


def extract_paragraphs(raw_html: bytes | str, max_paragraphs: int = 14) -> list[str]:
    """Pull the main article paragraphs out of a news page."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside", "form", "figure", "figcaption"]):
        tag.decompose()
    containers = soup.find_all("article") or [soup.find("main")] or [soup.body]
    containers = [c for c in containers if c is not None] or [soup]
    best: list[str] = []
    for c in containers:
        paras = []
        for p in c.find_all("p"):
            t = _clean(p.get_text(" "))
            if len(t) >= 60 and not _BOILERPLATE.search(t) and t not in paras:
                paras.append(t)
        if len(" ".join(paras)) > len(" ".join(best)):
            best = paras
    return best[:max_paragraphs]


def load_article(item: NewsItem) -> NewsItem:
    """Blocking. Fill item.paragraphs from the article page, falling back to the RSS summary."""
    paragraphs: list[str] = []
    try:
        paragraphs = extract_paragraphs(_http_get(item.link))
    except NewsError:
        paragraphs = []
    if len(" ".join(paragraphs)) < 300 and item.summary:
        paragraphs = paragraphs or [item.summary]
    if not paragraphs:
        raise NewsError("This article could not be loaded. Try another one.")
    item.paragraphs = paragraphs
    return item


def fetch_radio_bulletin(feed_id: str = "npr_news_now") -> NewsItem:
    """Blocking. Latest real radio news bulletin (MP3 URL in audio_url)."""
    name, url = RADIO_FEEDS[feed_id]
    items = [i for i in parse_feed(feed_id, name, _http_get(url), limit=3) if i.audio_url]
    if not items:
        raise NewsError("No radio bulletin available right now.")
    return items[0]


def download_audio(url: str) -> bytes:
    return _http_get(url, timeout=60.0)
