"""A rendered HTML page cut down to the Markdown an agent needs."""

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from markdownify import markdownify

#: Never part of a text version: scripts, controls, media and navigation.
DROP_TAGS = ("script", "style", "noscript", "svg", "form", "button", "input", "select", "textarea",
             "iframe", "video", "audio", "nav", "dialog", "template", "img", "picture", "source",
             "canvas", "map")

#: Hidden or marked-to-skip elements.
DROP_SELECTORS = ('[aria-hidden="true"]', "[hidden]", "[data-llmstxt-skip]")

_INLINE = ("span", "strong", "b", "em", "i", "small", "time", "code")


def html_to_markdown(html, page_url, drop_selectors=(), drop_links=()):
    """The page's <main> (or <body>) as Markdown under an H1, with the
    page's meta description as the blockquote and its URL.

    `page_url` is the HTML page's absolute URL; relative links resolve
    against it. `drop_selectors` are CSS selectors removed on top of the
    defaults; a link whose href contains one of `drop_links` is removed
    with its text (a checkout button, say)."""
    soup = BeautifulSoup(html, "html.parser")
    meta = soup.find("meta", attrs={"name": "description"})
    description = " ".join((meta.get("content") or "").split()) if meta else ""
    main = soup.find("main") or soup.body or soup
    for tag in main.find_all(DROP_TAGS):
        tag.decompose()
    for selector in (*DROP_SELECTORS, *drop_selectors):
        for tag in main.select(selector):
            tag.decompose()

    h1 = main.find("h1")
    title = " ".join(h1.get_text(" ").split()) if h1 else ""
    if h1:
        h1.decompose()
    if not title and soup.title:
        title = " ".join(soup.title.get_text(" ").split())

    # Inline pieces that CSS sets apart ("Day 1" above "Arrival") would run
    # together as text: give each a trailing space when a tag follows it.
    for tag in main.find_all(_INLINE):
        if tag.next_sibling is not None and getattr(tag.next_sibling, "name", None):
            tag.insert_after(" ")

    for a in main.find_all("a"):
        href = (a.get("href") or "").strip()
        if href and any(part in href for part in drop_links):
            a.decompose()
        elif not href or href.startswith(("#", "javascript:")):
            a.unwrap()
        else:
            a["href"] = urljoin(page_url, href)

    body = markdownify(str(main), heading_style="ATX", bullets="-", strip=["img"])
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()

    lines = [f"# {title}" if title else f"# {page_url}", ""]
    if description:
        lines += [f"> {description}", ""]
    lines += [f"URL: {page_url}", ""]
    if body:
        lines.append(body)
    return "\n".join(lines).rstrip("\n") + "\n"
