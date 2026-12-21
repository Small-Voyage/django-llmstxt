from django.urls import re_path

from .views import page_markdown


def markdown_pages():
    """The URL pattern for …/index.md of the pages in MARKDOWN_PAGES. Put it
    last, so hand-made index.md views above it win; inside i18n_patterns
    when the pages themselves are there:

        urlpatterns += i18n_patterns(..., markdown_pages())
    """
    return re_path(r"^(?P<page_path>(?:.+/)?)index\.md$", page_markdown, name="llmstxt_page_markdown")
