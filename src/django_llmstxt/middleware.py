import copy
import re

from django.http import HttpResponse
from django.urls import Resolver404, resolve
from django.utils.cache import patch_vary_headers

from . import conf
from .discovery import is_markdown_page, llms_url_for, markdown_url_for

_ALTERNATE_RE = re.compile(
    rb"<link\b(?=[^>]*\brel=[\"']alternate[\"'])(?=[^>]*\btype=[\"']text/markdown[\"'])[^>]*\bhref=[\"']([^\"']+)[\"']",
    re.IGNORECASE,
)


def _quality(accept, media_type):
    """The q-value `accept` gives `media_type` (exact, type/* or */*)."""
    best, best_rank = 0.0, -1
    major = media_type.split("/")[0]
    for item in accept.split(","):
        parts = [p.strip() for p in item.split(";")]
        kind = parts[0].lower()
        rank = 2 if kind == media_type else 1 if kind == f"{major}/*" else 0 if kind == "*/*" else -1
        if rank < 0 or rank < best_rank:
            continue
        q = 1.0
        for param in parts[1:]:
            if param.lower().startswith("q="):
                try:
                    q = float(param[2:])
                except ValueError:
                    q = 0.0
        best, best_rank = q, rank
    return best


def wants_markdown(request):
    """Whether the client prefers text/markdown to text/html."""
    accept = request.headers.get("Accept", "")
    if "markdown" not in accept.lower():
        return False
    return _quality(accept, "text/markdown") > _quality(accept, "text/html")


class LlmsTxtMiddleware:
    """llmstxt.org discovery and content negotiation.

    - An HTML page gets a `Link:` header with its Markdown version
      (rel="alternate"; type="text/markdown") when it has one, and the
      llms.txt that covers it (rel="describedby"). A Markdown response gets
      the latter.
    - With NEGOTIATE on, a request for a page that prefers text/markdown in
      its Accept header is answered with the page's index.md, when there is
      one; such pages vary on Accept."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if conf.get("NEGOTIATE") and request.method in ("GET", "HEAD") and request.path_info.endswith("/"):
            response = self._negotiate(request)
            if response is not None:
                return response
        return self._add_links(request, self.get_response(request))

    def _has_markdown(self, path_info):
        try:
            markdown = resolve(path_info + "index.md")
        except Resolver404:
            return False
        if markdown.url_name != "llmstxt_page_markdown":
            return True  # a hand-made index.md view
        try:
            return is_markdown_page(resolve(path_info))
        except Resolver404:
            return False

    def _negotiate(self, request):
        try:
            if not self._has_markdown(request.path_info):
                return None
        except Exception:  # noqa: BLE001 - a URLconf error is the page's problem, not ours
            return None
        if not wants_markdown(request):
            request._llmstxt_vary = True
            return None
        # A copy: when there is no Markdown after all (a noindex page), the
        # page itself is still to be served from the untouched request.
        inner = copy.copy(request)
        inner.path += "index.md"
        inner.path_info += "index.md"
        response = self.get_response(inner)
        if response.status_code != 200 or not response.get("Content-Type", "").startswith("text/markdown"):
            request._llmstxt_vary = True
            return None
        # A new response, so nothing that let a cache keep the index.md
        # (an edge-cache header, a long max-age) comes along: this one sits
        # at the page's own address, and a cache that ignores Vary: Accept
        # would hand it to browsers.
        markdown = HttpResponse(response.content, content_type=response["Content-Type"])
        for header in ("Content-Language", "Link"):
            if response.has_header(header):
                markdown[header] = response[header]
        markdown["Cache-Control"] = "private"
        patch_vary_headers(markdown, ("Accept",))
        return self._add_links(request, markdown)

    def _add_links(self, request, response):
        if getattr(request, "_llmstxt_vary", False):
            patch_vary_headers(response, ("Accept",))
        if response.status_code != 200 or getattr(response, "streaming", False):
            return response
        if request.path.endswith("llms.txt"):
            return response
        content_type = response.get("Content-Type", "")
        links = []
        if content_type.startswith("text/html"):
            content = response.content
            head_end = content.find(b"</head>")
            found = _ALTERNATE_RE.search(content, 0, head_end if head_end > 0 else len(content))
            alternate = found.group(1).decode() if found else markdown_url_for(request)
            if alternate:
                links.append(f'<{alternate}>; rel="alternate"; type="text/markdown"')
        elif not content_type.startswith("text/markdown"):
            return response
        existing = response.get("Link", "")
        if "describedby" not in existing:
            links.append(f'<{llms_url_for(request.path)}>; rel="describedby"')
        if links:
            response["Link"] = ", ".join(([existing] if existing else []) + links)
        return response
