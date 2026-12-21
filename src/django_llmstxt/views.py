import re

from django.http import Http404, HttpResponse
from django.urls import Resolver404, resolve
from django.utils.translation import get_language
from django.views import View

from . import conf
from .convert import html_to_markdown
from .discovery import is_markdown_page

MARKDOWN = "text/markdown; charset=utf-8"

_NOINDEX_RE = re.compile(
    rb"<meta\b(?=[^>]*\bname=[\"']robots[\"'])(?=[^>]*\bcontent=[\"'][^\"']*noindex)[^>]*>", re.IGNORECASE
)


def markdown_response(text, status=200):
    return HttpResponse(text, content_type=MARKDOWN, status=status)


class LlmsTxtView(View):
    """Serves an llms.txt file. Subclass it and write `build`:

        class SiteLlmsTxt(LlmsTxtView):
            def build(self, request, language):
                doc = LlmsTxt("Acme", "Acme makes rockets.", base_url="https://acme.test/")
                doc.section("Docs").add("Quick start", "docs/start/index.md")
                return doc

    `build` returns an LlmsTxt or a string. `language` is the active
    language (get_language()), so the same view serves every language when
    it sits inside i18n_patterns."""

    def build(self, request, language):
        raise NotImplementedError("Write build(request, language) in a subclass of LlmsTxtView.")

    def get(self, request, *args, **kwargs):
        document = self.build(request, get_language())
        return markdown_response(str(document))


def page_markdown(request, page_path=""):
    """…/index.md of a page whose url name is in MARKDOWN_PAGES: the page's
    own view is called, and its HTML cut down to Markdown. Any other page,
    and a page marked noindex, answers 404."""
    if request.method not in ("GET", "HEAD"):
        raise Http404
    suffix = "index.md"
    html_path_info = request.path_info[: -len(suffix)]
    html_path = request.path[: -len(suffix)]
    try:
        match = resolve(html_path_info)
    except Resolver404:
        raise Http404
    if not is_markdown_page(match):
        raise Http404

    # The page's view sees the request as if it had asked for the page.
    saved = request.path, request.path_info, getattr(request, "resolver_match", None)
    request.path, request.path_info, request.resolver_match = html_path, html_path_info, match
    try:
        response = match.func(request, *match.args, **match.kwargs)
        if hasattr(response, "render") and not getattr(response, "is_rendered", True):
            response.render()
    finally:
        request.path, request.path_info, request.resolver_match = saved

    if response.status_code != 200 or not response.get("Content-Type", "").startswith("text/html"):
        raise Http404
    if _NOINDEX_RE.search(response.content) or "noindex" in response.get("X-Robots-Tag", "").lower():
        raise Http404
    charset = getattr(response, "charset", None) or "utf-8"
    text = html_to_markdown(
        response.content.decode(charset, errors="replace"),
        conf.get("SITE_URL") + html_path,
        drop_selectors=conf.get("DROP_SELECTORS"),
        drop_links=conf.get("DROP_LINKS"),
    )
    return markdown_response(text)
