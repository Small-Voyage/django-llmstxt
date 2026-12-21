"""Settings, read from the LLMSTXT dict in Django settings:

    LLMSTXT = {
        "SITE_URL": "https://www.example.com",      # required: no trailing slash
        "MARKDOWN_PAGES": {"about", "pricing"},       # url names converted from HTML
        "SCOPES": ["/", "/docs/"],                   # paths with their own llms.txt
        "LANGUAGE_PREFIXES": True,                    # /de/... has its own llms.txt
        "NEGOTIATE": True,                            # Accept: text/markdown -> index.md
        "DROP_SELECTORS": [".breadcrumbs"],          # more to cut from the Markdown
        "DROP_LINKS": ["/checkout/"],                # links removed with their text
    }
"""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

DEFAULTS = {
    "SITE_URL": None,
    "MARKDOWN_PAGES": frozenset(),
    "SCOPES": ("/",),
    "LANGUAGE_PREFIXES": True,
    "NEGOTIATE": True,
    "DROP_SELECTORS": (),
    "DROP_LINKS": (),
}


def get(name):
    value = getattr(settings, "LLMSTXT", {}).get(name, DEFAULTS[name])
    if name == "SITE_URL":
        if not value:
            raise ImproperlyConfigured('Set LLMSTXT["SITE_URL"], e.g. "https://www.example.com".')
        return value.rstrip("/")
    return value
