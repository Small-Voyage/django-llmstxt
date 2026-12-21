from django.conf.urls.i18n import i18n_patterns
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import path

from django_llmstxt import LlmsTxt
from django_llmstxt.urls import markdown_pages
from django_llmstxt.views import LlmsTxtView, markdown_response


class SiteLlmsTxt(LlmsTxtView):
    def build(self, request, language):
        doc = LlmsTxt("Example", f"An example site ({language}).", base_url="https://example.test/")
        doc.info = "### How to read this\n\nEvery link is a Markdown version."
        doc.section("Pages", "The company pages.").add("About", "about/index.md", "who we are")
        return doc


def about(request):
    return render(request, "about.html", {"path": request.path})


def secret(request):
    return render(request, "secret.html")


def docs_page(request, slug):
    return render(request, "about.html", {"path": request.path})


def contact(request):
    return render(request, "about.html", {"path": request.path})


def handmade(request):
    return HttpResponse('<html><head><link rel="alternate" type="text/markdown" '
                        'href="https://example.test/handmade/index.md"></head><body>Hi</body></html>')


def handmade_md(request):
    response = markdown_response("# Handmade\n")
    response["X-Edge-Cache"] = "1"
    return response


urlpatterns = i18n_patterns(
    path("llms.txt", SiteLlmsTxt.as_view(), name="llms_txt"),
    path("about/", about, name="about"),
    path("secret/", secret, name="secret"),
    path("contact/", contact, name="contact"),
    path("docs/<slug:slug>/", docs_page, name="docs_page"),
    path("handmade/", handmade, name="handmade"),
    path("handmade/index.md", handmade_md, name="handmade_md"),
    markdown_pages(),
    prefix_default_language=False,
)
