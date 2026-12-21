# Changelog

## 0.1.0 (2026-12-21)

First release, on PyPI as `django-llmstxt-kit` (import `django_llmstxt`), taken out of the code that serves [smallvoyage.com](https://www.smallvoyage.com)'s llms.txt files.

- `LlmsTxt` writes llms.txt files in the llmstxt.org layout; `parse` and `validate` read and check them.
- `LlmsTxtView` serves one per language.
- `markdown_pages()` gives the pages in `MARKDOWN_PAGES` a Markdown version at their URL plus `index.md`, converted
  from their own HTML.
- `LlmsTxtMiddleware` adds the `Link:` discovery headers and answers `Accept: text/markdown`.
- `{% llmstxt_links %}` prints the discovery links in a page's `<head>`.
