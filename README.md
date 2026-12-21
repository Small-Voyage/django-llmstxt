# django-llmstxt

[llms.txt](https://llmstxt.org) files, Markdown versions of pages and the llmstxt.org discovery links for Django sites.

Built and used in production at [Small Voyage](https://www.smallvoyage.com), which serves an
[llms.txt](https://www.smallvoyage.com/llms.txt) in six languages and a Markdown version of every page in its sitemap.

## What it does

- **Writes llms.txt files** that follow the llmstxt.org layout (H1, blockquote summary, optional `Base URL:`, free text,
  then `##` sections of `- [name](url): notes` links), and refuses to write one that breaks it.
- **Reads and checks them**: `parse()` uses the grammar of the llmstxt.org reference parser and `validate()` lists what is
  wrong, so a test can fail before a broken file goes live.
- **Gives pages a Markdown version** at their own URL plus `index.md` (`/about/` → `/about/index.md`), converted from the
  page's own rendered HTML: its `<main>`, without navigation, scripts, forms, images or hidden elements.
- **Answers `Accept: text/markdown`** on those pages with the Markdown version, as a new response marked
  `Cache-Control: private` and `Vary: Accept`, so a CDN that ignores `Vary` never hands it to browsers. If your CDN
  caches HTML, let requests with `Accept: text/markdown` through to the origin.
- **Adds the discovery links**: `<link rel="alternate" type="text/markdown">` and `<link rel="describedby">` in the
  page's `<head>`, and the same as an HTTP `Link:` header, which also reaches the Markdown files themselves.
- **Knows which llms.txt covers a page**: the most specific one, so `/docs/setup/` points at `/docs/llms.txt` when
  `/docs/` has its own file, and `/de/docs/setup/` at `/de/docs/llms.txt`.

## Install

```bash
pip install django-llmstxt-kit
```

The package is `django-llmstxt-kit` on PyPI (PyPI refuses `django-llmstxt` as too similar to an older, unrelated
`django-llms-txt`); the import name is `django_llmstxt`.

Python 3.10+ and Django 4.2+.

```python
# settings.py
INSTALLED_APPS = [..., "django_llmstxt"]

MIDDLEWARE = [
    ...,
    "django.middleware.locale.LocaleMiddleware",  # if you use i18n_patterns
    "django_llmstxt.middleware.LlmsTxtMiddleware",
    ...,
]

LLMSTXT = {
    "SITE_URL": "https://www.example.com",   # required, no trailing slash
    "MARKDOWN_PAGES": {"about", "pricing", "blog:post"},  # url names that get an index.md
}
```

## Write your llms.txt

```python
# views.py
from django_llmstxt import LlmsTxt, one_line
from django_llmstxt.views import LlmsTxtView

from .models import Post


class SiteLlmsTxt(LlmsTxtView):
    def build(self, request, language):
        doc = LlmsTxt(
            "Example",
            "Example sells handmade bicycles and ships them across Europe.",
            base_url="https://www.example.com/",
        )
        doc.info = "Every link below is the Markdown version of a page."
        doc.section("Company").add("About us", "about/index.md", "who builds the bicycles and where")
        posts = doc.section("Guides", "How to choose, fit and look after a bicycle.")
        for post in Post.objects.published():
            posts.add(post.title, f"blog/{post.slug}/index.md", one_line(post.summary))
        doc.section("Optional").add("Press", "press/index.md")
        return doc
```

```python
# urls.py
from django_llmstxt.urls import markdown_pages

urlpatterns = [
    path("llms.txt", SiteLlmsTxt.as_view()),
    ...,
    markdown_pages(),  # last: …/index.md for the pages in MARKDOWN_PAGES
]
```

With `i18n_patterns`, put both inside it: `build` gets the active language, and `/de/llms.txt` and
`/de/about/index.md` work like the English ones.

Links point to each page's Markdown version, as llmstxt.org recommends, relative to the `Base URL`.
`markdown_path("/blog/x/")` gives `blog/x/index.md`. A section named `Optional` holds what an agent can skip when its
context is short. Keep the file small enough for an agent to read whole; a big group of pages under one path can have
its own file (see `SCOPES` below).

## Template tag

```django
{% load llmstxt %}
<head>
  ...
  {% llmstxt_links %}
</head>
```

Prints the `describedby` link on every page and the `alternate` link on the pages in `MARKDOWN_PAGES`. Needs the
`request` context processor. A page with a hand-written Markdown view can print its own
`<link rel="alternate" type="text/markdown" href="…">`; the middleware finds it in the `<head>` and copies it into the
`Link:` header.

## Hand-written Markdown versions

Conversion from HTML suits company, policy and article pages. For a page whose structure matters (a product with
prices, a timetable), write the Markdown yourself and route it before `markdown_pages()`:

```python
from django_llmstxt.views import markdown_response

def product_md(request, slug):
    product = get_object_or_404(Product, slug=slug)
    return markdown_response(render_to_string("product.md", {"product": product}))

path("products/<slug:slug>/index.md", product_md),
```

Content negotiation and the `Link:` headers work for these too.

## Settings

All in the `LLMSTXT` dict.

| Key | Default | What it does |
|---|---|---|
| `SITE_URL` | required | The site's origin, used in every absolute link. |
| `MARKDOWN_PAGES` | empty | URL names (or `namespace:name`) whose `index.md` is converted from their HTML. Anything else answers 404 there, so a checkout or account page never gets one. |
| `SCOPES` | `["/"]` | Paths that have their own llms.txt. The most specific one covers a page. |
| `LANGUAGE_PREFIXES` | `True` | A path starting with a code from `LANGUAGES` (`/de/…`) is covered by that language's own llms.txt. |
| `NEGOTIATE` | `True` | Answer `Accept: text/markdown` (preferred over `text/html`) with the page's Markdown version. |
| `DROP_SELECTORS` | `[]` | More CSS selectors to remove before conversion (`".breadcrumbs"`, `".cookie-banner"`). |
| `DROP_LINKS` | `[]` | A link whose `href` contains one of these is removed together with its text (`"/checkout/"`). |

Elements with `hidden`, `aria-hidden="true"` or `data-llmstxt-skip` are always left out. A page whose
`<meta name="robots">` or `X-Robots-Tag` says `noindex` gets no Markdown version.

## Test your file

```python
from django_llmstxt import parse, validate

def test_llms_txt(client):
    text = client.get("/llms.txt").content.decode()
    assert validate(text) == []
    for section in parse(text)["sections"].values():
        for link in section:
            assert client.get("/" + link["url"]).status_code == 200, link["url"]
```

## Development

```bash
uv sync
uv run pytest
```

Releases: bump `version` in `pyproject.toml`, add the changes to `CHANGELOG.md`, then publish a GitHub release tagged
`vX.Y.Z`; the `release` workflow tests, builds and uploads it to PyPI.

## License

MIT. Made by [Small Voyage](https://www.smallvoyage.com), small-group tours of Turkey.
