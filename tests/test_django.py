from django.test import override_settings

from django_llmstxt import validate
from django_llmstxt.convert import html_to_markdown
from django_llmstxt.discovery import llms_path_for
from django_llmstxt.middleware import wants_markdown


def test_llms_txt_view(client):
    response = client.get("/llms.txt")
    assert response.status_code == 200
    assert response["Content-Type"] == "text/markdown; charset=utf-8"
    text = response.content.decode()
    assert text.startswith("# Example\n\n> An example site (en).")
    assert validate(text) == []
    assert "Link" not in response  # no describedby pointing at itself


def test_llms_txt_per_language(client):
    assert "(de)" in client.get("/de/llms.txt").content.decode()


def test_page_markdown(client):
    response = client.get("/about/index.md")
    assert response.status_code == 200
    assert response["Content-Type"] == "text/markdown; charset=utf-8"
    text = response.content.decode()
    assert text.startswith("# About us\n\n> Who runs Example, and why.\n\nURL: https://example.test/about/\n")
    assert "small** and proud" in text
    assert "[contact](https://example.test/contact/)" in text
    assert "[a relative page](https://example.test/about/relative/)" in text
    assert "top" in text and "#top" not in text
    for gone in ("Book now", "decoration", "skip me", "alert", "Click", "footer", "Home", "x.jpg"):
        assert gone not in text, gone
    assert "- One\n- Two" in text
    assert response["Link"] == '<https://example.test/llms.txt>; rel="describedby"'


def test_page_markdown_sees_the_page_path(client):
    # The page's own view gets request.path without index.md.
    response = client.get("/docs/setup/index.md")
    assert response.status_code == 200
    assert response["Link"] == '<https://example.test/docs/llms.txt>; rel="describedby"'


def test_page_markdown_refuses_other_pages(client):
    assert client.get("/contact/index.md").status_code == 404  # not in MARKDOWN_PAGES
    assert client.get("/secret/index.md").status_code == 404  # noindex
    assert client.get("/nowhere/index.md").status_code == 404
    assert client.post("/about/index.md").status_code == 404


def test_html_page_links(client):
    response = client.get("/about/")
    assert response["Link"] == (
        '<https://example.test/about/index.md>; rel="alternate"; type="text/markdown", '
        '<https://example.test/llms.txt>; rel="describedby"'
    )
    html = response.content.decode()
    assert '<link rel="alternate" type="text/markdown" href="https://example.test/about/index.md">' in html
    assert '<link rel="describedby" href="https://example.test/llms.txt">' in html
    assert "accept" in [v.strip().lower() for v in response["Vary"].split(",")]


def test_html_page_without_markdown(client):
    response = client.get("/contact/")
    assert response["Link"] == '<https://example.test/llms.txt>; rel="describedby"'
    assert "alternate" not in response.content.decode()
    assert "accept" not in [v.strip().lower() for v in response.get("Vary", "").split(",")]


def test_handmade_alternate_in_head_is_used(client):
    response = client.get("/handmade/")
    assert response["Link"].startswith('<https://example.test/handmade/index.md>; rel="alternate"')


def test_language_prefix(client):
    response = client.get("/de/about/")
    assert response["Link"] == (
        '<https://example.test/de/about/index.md>; rel="alternate"; type="text/markdown", '
        '<https://example.test/de/llms.txt>; rel="describedby"'
    )


def test_negotiation(client):
    response = client.get("/about/", HTTP_ACCEPT="text/markdown")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/markdown")
    assert response.content.decode().startswith("# About us")
    assert response["Cache-Control"] == "private"
    assert "accept" in [v.strip().lower() for v in response["Vary"].split(",")]
    assert response["Link"] == '<https://example.test/llms.txt>; rel="describedby"'
    handmade = client.get("/handmade/", HTTP_ACCEPT="text/markdown, text/html;q=0.5")
    assert handmade.content == b"# Handmade\n"
    assert "X-Edge-Cache" not in handmade  # the view's own cache marks stay with index.md


def test_negotiation_falls_back_to_html(client):
    browser = client.get("/about/", HTTP_ACCEPT="text/html,application/xhtml+xml,*/*;q=0.8")
    assert browser["Content-Type"].startswith("text/html")
    noindex = client.get("/secret/", HTTP_ACCEPT="text/markdown")
    assert noindex.status_code == 200 and noindex["Content-Type"].startswith("text/html")
    none = client.get("/contact/", HTTP_ACCEPT="text/markdown")
    assert none["Content-Type"].startswith("text/html")


@override_settings(LLMSTXT={"SITE_URL": "https://example.test", "MARKDOWN_PAGES": {"about"}, "NEGOTIATE": False})
def test_negotiation_can_be_switched_off(client):
    assert client.get("/about/", HTTP_ACCEPT="text/markdown")["Content-Type"].startswith("text/html")


def test_wants_markdown():
    class R:
        def __init__(self, accept):
            self.headers = {"Accept": accept}

    assert wants_markdown(R("text/markdown"))
    assert wants_markdown(R("text/markdown, text/html;q=0.9"))
    assert not wants_markdown(R("text/html, text/markdown"))
    assert not wants_markdown(R("text/html, text/markdown;q=0.5"))
    assert not wants_markdown(R("*/*"))
    assert not wants_markdown(R(""))


def test_llms_path_for():
    assert llms_path_for("/") == "/llms.txt"
    assert llms_path_for("/about/") == "/llms.txt"
    assert llms_path_for("/docs/") == "/docs/llms.txt"
    assert llms_path_for("/docs/setup/") == "/docs/llms.txt"
    assert llms_path_for("/de/docs/setup/") == "/de/docs/llms.txt"
    assert llms_path_for("/de/") == "/de/llms.txt"
    assert llms_path_for("/documents/") == "/llms.txt"


def test_html_to_markdown_without_main_or_h1():
    text = html_to_markdown("<html><head><title>Plain</title></head><body><p>Hi</p></body></html>",
                            "https://example.test/plain/")
    assert text == "# Plain\n\nURL: https://example.test/plain/\n\nHi\n"
