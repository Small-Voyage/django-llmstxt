"""{% load llmstxt %}{% llmstxt_links %} in a page's <head>: the llms.txt
that covers the page (rel="describedby") and, for the pages in
MARKDOWN_PAGES, their Markdown version (rel="alternate")."""

from django import template
from django.utils.html import format_html

from ..discovery import llms_url_for, markdown_url_for

register = template.Library()


@register.simple_tag(takes_context=True)
def llmstxt_links(context):
    request = context.get("request")
    if request is None:
        return ""
    html = format_html('<link rel="describedby" href="{}">', llms_url_for(request.path))
    alternate = markdown_url_for(request)
    if alternate:
        html = format_html('<link rel="alternate" type="text/markdown" href="{}">\n{}', alternate, html)
    return html
