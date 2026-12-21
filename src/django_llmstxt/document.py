"""Writing, reading and checking llms.txt files (https://llmstxt.org).

An llms.txt file is Markdown in a fixed order:

    # Title
    > One-line summary
    Base URL: https://example.com/          (optional)
    Free text: paragraphs, lists, ### headings (optional)
    ## Section
    Optional one-paragraph summary of the section.
    - [Name](url): notes

`LlmsTxt` writes one; `parse` reads one the way the llmstxt.org reference
parser does; `validate` lists what is wrong with one.
"""

import re
from dataclasses import dataclass, field
from urllib.parse import quote

__all__ = ["Link", "LlmsTxt", "Section", "markdown_path", "one_line", "parse", "strip_repeated_name", "validate"]


def one_line(text, limit=240):
    """Text on a single line, cut at a sentence or word boundary so it is at
    most `limit` characters long (plus an ellipsis when cut mid-sentence).
    HTML tags are removed."""
    text = " ".join(re.sub(r"<[^>]+>", " ", text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = cut.rfind(". ")
    if stop > limit // 2:
        return cut[: stop + 1]
    space = cut.rfind(" ")
    return (cut[:space] if space > 0 else cut).rstrip(",;:") + "…"


def strip_repeated_name(notes, name):
    """Notes that open by repeating the link's own name ("Acme Pro: a tool
    for…") lose the repeat, since the name is already the link text."""
    for sep in (": ", " – ", " — ", " - ", ", "):
        if notes.lower().startswith((name + sep).lower()):
            rest = notes[len(name) + len(sep):].strip()
            return rest[:1].upper() + rest[1:] if rest else notes
    return notes


def markdown_path(path):
    """The Markdown version of a page, relative to the site root:
    "/docs/setup/" -> "docs/setup/index.md", "/" -> "index.md"."""
    path = path.lstrip("/")
    if path and not path.endswith("/"):
        path += "/"
    return path + "index.md"


def _link_text(text):
    # The reference parser reads a link title up to the first "]".
    return " ".join(str(text).replace("[", "(").replace("]", ")").split())


def _link_url(url):
    # ...and its URL up to the first ")"; whitespace would end it too.
    return quote(str(url).strip(), safe=":/?#@!$&'*+,;=%~-._")


@dataclass
class Link:
    title: str
    url: str
    notes: str = ""

    def render(self):
        line = f"- [{_link_text(self.title)}]({_link_url(self.url)})"
        notes = " ".join(str(self.notes or "").split())
        return f"{line}: {notes}" if notes else line


@dataclass
class Section:
    title: str
    summary: str = ""
    links: list = field(default_factory=list)

    def add(self, title, url, notes=""):
        """Add a link; returns the section, so calls can be chained."""
        self.links.append(Link(title, url, notes))
        return self

    def render(self):
        lines = [f"## {one_line(self.title, 200)}", ""]
        if self.summary:
            summary = " ".join(str(self.summary).split())
            if summary.startswith("#"):
                raise ValueError(f"A section summary cannot be a heading: {summary!r}")
            lines += [summary, ""]
        lines += [link.render() for link in self.links]
        return "\n".join(lines).rstrip("\n")


class LlmsTxt:
    """An llms.txt file.

        doc = LlmsTxt("Acme", "Acme makes rockets.", base_url="https://acme.test/")
        doc.info = "Every link is the Markdown version of a page."
        doc.section("Docs").add("Quick start", "docs/start/index.md", "install and first launch")
        doc.section("Optional").add("Changelog", "changelog/index.md")
        text = doc.render()

    A section named "Optional" holds what an agent may skip when its context
    is short (llmstxt.org)."""

    def __init__(self, title, summary, base_url=None, info=""):
        self.title = title
        self.summary = summary
        self.base_url = base_url
        self.info = info
        self.sections = []

    def section(self, title, summary=""):
        """A new section at the end of the file."""
        section = Section(title, summary)
        self.sections.append(section)
        return section

    def render(self):
        title = one_line(self.title, 200)
        summary = " ".join(str(self.summary or "").split())
        if not title:
            raise ValueError("An llms.txt file needs a title (its H1).")
        if not summary:
            raise ValueError("An llms.txt file needs a summary (its blockquote).")
        parts = [f"# {title}", f"> {summary}"]
        if self.base_url:
            parts.append(f"Base URL: {self.base_url}")
        info = str(self.info or "").strip()
        if info:
            if re.search(r"(?m)^##(?!#)", info) or re.search(r"(?m)^# ", info):
                raise ValueError("The free text of an llms.txt file may use ### headings, not # or ##.")
            parts.append(info)
        parts += [section.render() for section in self.sections]
        return "\n\n".join(parts) + "\n"

    def __str__(self):
        return self.render()


_LINK_RE = re.compile(r"-\s*\[(?P<title>[^\]]+)\]\((?P<url>[^\)]+)\)(?::\s*(?P<desc>.*))?")
_HEAD_RE = re.compile(
    r"^#\s*(?P<title>.+?$)"
    r"(?:\n+^>\s*(?P<summary>.+?$)$)?"
    r"(?:\n+^Base URL:\s*(?P<base_url>https?://\S+)[ \t]*$)?"
    r"(?:\n+(?P<info>.*))?",
    re.MULTILINE | re.DOTALL,
)


def parse(text):
    """Read an llms.txt file with the grammar of the llmstxt.org reference
    parser. Returns a dict: title, summary, base_url, info (each None when
    missing) and sections, an ordered dict of section title -> list of
    {"title", "url", "desc"}. A file this reads wrongly is read wrongly by
    the tools that follow the spec."""
    head, *rest = re.split(r"^##\s+(.*?$)", text, flags=re.MULTILINE)
    sections = {}
    for name, body in zip(rest[0::2], rest[1::2]):
        sections[name] = [
            m.groupdict() for line in re.split(r"\n+", body.strip()) if (m := _LINK_RE.search(line))
        ]
    found = _HEAD_RE.search(head.strip())
    parsed = found.groupdict() if found else {"title": None, "summary": None, "base_url": None, "info": None}
    parsed["sections"] = sections
    return parsed


def validate(text):
    """What is wrong with an llms.txt file, as a list of sentences; empty
    when nothing is."""
    problems = []
    if not re.match(r"\s*# \S", text):
        problems.append("The file does not start with an H1 title.")
    parsed = parse(text)
    if not parsed.get("summary"):
        problems.append("There is no blockquote summary right after the title.")
    head, *rest = re.split(r"^##\s+(.*?$)", text, flags=re.MULTILINE)
    if len(re.findall(r"(?m)^# ", head)) > 1:
        problems.append("There is more than one H1.")
    for name, body in zip(rest[0::2], rest[1::2]):
        if re.search(r"(?m)^#{1,6} ", body):
            problems.append(f"Section {name!r} contains a heading; headings below ## belong in the free text only.")
        links = [line for line in body.splitlines() if line.lstrip().startswith("- ")]
        good = [line for line in links if _LINK_RE.search(line)]
        if not good:
            problems.append(f"Section {name!r} has no links.")
        for line in links:
            if not _LINK_RE.search(line):
                problems.append(f"Section {name!r} has a list item that is not a link: {line.strip()!r}")
    return problems
