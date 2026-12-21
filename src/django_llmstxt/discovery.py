"""Which llms.txt covers a page, and where a page's Markdown version is.

llmstxt.org: a file covers the URLs under its own path, and the most
specific file applies. With SCOPES = ["/", "/docs/"], /docs/setup/ is
covered by /docs/llms.txt and /pricing/ by /llms.txt. With
LANGUAGE_PREFIXES, /de/docs/setup/ is covered by /de/docs/llms.txt.
"""

from django.conf import settings

from . import conf


def _language_prefix(path):
    """'/de' for '/de/docs/', '' when the path has no language prefix."""
    if not conf.get("LANGUAGE_PREFIXES"):
        return ""
    first = path.lstrip("/").split("/", 1)[0]
    codes = {code.lower() for code, _name in getattr(settings, "LANGUAGES", ())}
    return f"/{first}" if first and first.lower() in codes else ""


def llms_path_for(path):
    """The path of the llms.txt that covers `path`."""
    prefix = _language_prefix(path)
    rest = path[len(prefix):] or "/"
    scopes = sorted((s if s.endswith("/") else s + "/" for s in conf.get("SCOPES")), key=len, reverse=True)
    for scope in scopes:
        if rest.startswith(scope):
            return f"{prefix}{scope}llms.txt"
    return f"{prefix}/llms.txt"


def llms_url_for(path):
    return conf.get("SITE_URL") + llms_path_for(path)


def is_markdown_page(match):
    """Whether the page a URL resolved to gets its Markdown version from
    its HTML (its url name, or namespaced name, is in MARKDOWN_PAGES)."""
    if match is None:
        return False
    names = conf.get("MARKDOWN_PAGES")
    return bool(match.url_name) and (match.url_name in names or match.view_name in names)


def markdown_url_for(request):
    """The absolute URL of the Markdown version of the page being served,
    for the pages in MARKDOWN_PAGES; None for every other page."""
    if not request.path.endswith("/") or not is_markdown_page(getattr(request, "resolver_match", None)):
        return None
    return f"{conf.get('SITE_URL')}{request.path}index.md"
