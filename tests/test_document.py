import pytest

from django_llmstxt import LlmsTxt, markdown_path, one_line, parse, strip_repeated_name, validate


def example():
    doc = LlmsTxt("Acme", "Acme makes rockets.", base_url="https://acme.test/")
    doc.info = "Some background.\n\n### Notes\n\n- plain list items are fine here"
    doc.section("Docs", "Start here.").add("Quick start", "docs/start/index.md", "install and launch").add(
        "API", "docs/api/index.md"
    )
    doc.section("Optional").add("Changelog", "changelog/index.md", "every release")
    return doc


def test_render_follows_the_layout():
    assert example().render() == (
        "# Acme\n\n"
        "> Acme makes rockets.\n\n"
        "Base URL: https://acme.test/\n\n"
        "Some background.\n\n### Notes\n\n- plain list items are fine here\n\n"
        "## Docs\n\nStart here.\n\n"
        "- [Quick start](docs/start/index.md): install and launch\n"
        "- [API](docs/api/index.md)\n\n"
        "## Optional\n\n"
        "- [Changelog](changelog/index.md): every release\n"
    )


def test_rendered_file_parses_and_validates():
    text = example().render()
    parsed = parse(text)
    assert parsed["title"] == "Acme"
    assert parsed["summary"] == "Acme makes rockets."
    assert parsed["base_url"] == "https://acme.test/"
    assert list(parsed["sections"]) == ["Docs", "Optional"]
    assert parsed["sections"]["Docs"][0] == {"title": "Quick start", "url": "docs/start/index.md", "desc": "install and launch"}
    assert parsed["sections"]["Docs"][1]["desc"] is None
    assert validate(text) == []


def test_link_text_and_url_cannot_break_the_grammar():
    doc = LlmsTxt("T", "S")
    doc.section("S").add("Tours [2027]", "tours/a b (x)/index.md", "two\nlines")
    line = doc.render().splitlines()[-1]
    assert line == "- [Tours (2027)](tours/a%20b%20%28x%29/index.md): two lines"
    assert parse(doc.render())["sections"]["S"][0]["url"] == "tours/a%20b%20%28x%29/index.md"


def test_title_and_summary_are_required():
    with pytest.raises(ValueError):
        LlmsTxt("", "s").render()
    with pytest.raises(ValueError):
        LlmsTxt("t", " ").render()


def test_h2_in_free_text_is_refused():
    doc = LlmsTxt("t", "s", info="## Not allowed")
    with pytest.raises(ValueError):
        doc.render()


def test_validate_finds_problems():
    text = "No title\n\n## Docs\n\n### Inner\n\n- not a link\n"
    problems = validate(text)
    assert any("H1" in p for p in problems)
    assert any("blockquote" in p for p in problems)
    assert any("contains a heading" in p for p in problems)
    assert any("no links" in p for p in problems)
    assert any("not a link" in p for p in problems)


def test_one_line():
    assert one_line("  <p>Hello\n  world</p> ") == "Hello world"
    text = "First sentence is here. " + "word " * 60
    assert one_line(text, 40) == "First sentence is here."
    cut = one_line("alpha beta gamma delta epsilon zeta eta theta", 20)
    assert cut.endswith("…") and len(cut) <= 21 and " " not in cut[-2:]


def test_strip_repeated_name():
    assert strip_repeated_name("Acme Pro: a tool for launches.", "Acme Pro") == "A tool for launches."
    assert strip_repeated_name("A tool.", "Acme Pro") == "A tool."


def test_markdown_path():
    assert markdown_path("/") == "index.md"
    assert markdown_path("/docs/setup/") == "docs/setup/index.md"
    assert markdown_path("/docs/setup") == "docs/setup/index.md"
