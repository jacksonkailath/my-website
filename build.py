"""
build.py turns your content into your website.

    content.md  +  template.html   ->   public/index.html

Run it after every change to content.md:

    python build.py
"""

import datetime
import html
import re
import shutil
import sys
from pathlib import Path

try:
    import markdown
except ImportError:
    print("❌ This project needs the markdown package, and it isn't installed yet.")
    print("   Install everything the project needs with:  pip install -r requirements.txt")
    sys.exit(1)

ROOT = Path(__file__).parent
CONTENT_FILE = ROOT / "content.md"
TEMPLATE_FILE = ROOT / "template.html"
OUTPUT_DIR = ROOT / "public"

# The sections content.md must have, in any order.
REQUIRED_SECTIONS = ["About", "Projects", "Links"]

# Your photo can be any of these. Put it next to content.md.
PHOTO_NAMES = ["photo.jpg", "photo.jpeg", "photo.png", "photo.webp"]


def fail(message):
    """Stop the build with a clear message."""
    print(f"❌ {message}")
    sys.exit(1)


def read_content():
    """Split content.md into: name, tagline and one block of text per '## ' section."""
    if not CONTENT_FILE.exists():
        fail("Couldn't find content.md. It should sit next to build.py.")

    name = None
    intro_lines = []
    sections = {}
    current = None

    for line in CONTENT_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif line.startswith("# ") and name is None and current is None:
            name = line[2:].strip()
        elif current is None:
            intro_lines.append(line)
        else:
            sections[current].append(line)

    if not name:
        fail('content.md should start with your name, like this:  # Priya Sharma')

    # Match section names without caring about capitals ("## about" works too).
    by_lower = {title.lower(): "\n".join(lines).strip() for title, lines in sections.items()}
    for required in REQUIRED_SECTIONS:
        if required.lower() not in by_lower:
            fail(f'Couldn\'t find "## {required}" in content.md. Check the spelling of that heading.')

    known = [s.lower() for s in REQUIRED_SECTIONS]
    for title in sections:
        if title.lower() not in known:
            print(f'⚠️  content.md has a section build.py doesn\'t use yet: "## {title}"')

    tagline = " ".join(l.strip() for l in intro_lines if l.strip())
    return name, tagline, by_lower


def inline(text):
    """Markdown for one line (bold, italics, links) without wrapping it in <p>."""
    rendered = markdown.markdown(text).strip()
    if rendered.startswith("<p>") and rendered.endswith("</p>"):
        rendered = rendered[3:-4]
    return rendered


def list_items(block):
    """Return the text of each '- ' line in a section."""
    return [line.strip()[2:].strip() for line in block.splitlines() if line.strip().startswith("- ")]


def split_url(item):
    """'Some text | https://...'  ->  ('Some text', 'https://...')"""
    if " | " in item:
        text, url = item.rsplit(" | ", 1)
        return text.strip(), url.strip()
    return item.strip(), ""


def link_attrs(url):
    """External links open in a new tab; email links don't."""
    safe = html.escape(url, quote=True)
    if url.startswith("http"):
        return f'href="{safe}" target="_blank" rel="noopener"'
    return f'href="{safe}"'


def build_projects(block):
    rows = []
    for item in list_items(block):
        text, url = split_url(item)
        match = re.match(r"\*\*(.+?)\*\*\s*[:\-–—]?\s*(.*)", text)
        if match:
            title, description = match.group(1), match.group(2)
        elif ":" in text:
            title, description = text.split(":", 1)
        else:
            title, description = text, ""

        title_html = html.escape(title.strip())
        if url:
            title_html = f"<a {link_attrs(url)}>{title_html}</a>"
        rows.append(
            '      <li class="project">\n'
            f'        <h3 class="project-title">{title_html}</h3>\n'
            f'        <p class="project-text">{inline(description.strip())}</p>\n'
            "      </li>"
        )
    if not rows:
        print('⚠️  "## Projects" has no items. Add lines that start with "- ".')
    return "\n".join(rows)


def build_links(block):
    rows = []
    for item in list_items(block):
        label, url = split_url(item)
        if not url:
            print(f'⚠️  The link "{label}" has no address. Write it like:  - GitHub | https://github.com/you')
            continue
        rows.append(f"      <li><a {link_attrs(url)}>{html.escape(label)}</a></li>")
    return "\n".join(rows)


def find_photo():
    for photo_name in PHOTO_NAMES:
        if (ROOT / photo_name).exists():
            return photo_name
    return None


def main():
    name, tagline, sections = read_content()

    if not TEMPLATE_FILE.exists():
        fail("Couldn't find template.html. It should sit next to build.py.")
    page = TEMPLATE_FILE.read_text(encoding="utf-8")

    OUTPUT_DIR.mkdir(exist_ok=True)

    photo = find_photo()
    if photo:
        shutil.copy(ROOT / photo, OUTPUT_DIR / photo)
        photo_html = f'<img class="photo" src="{photo}" alt="Photo of {html.escape(name)}" width="160" height="160">'
    else:
        print("⚠️  No photo found. Add photo.jpg next to content.md to show one.")
        photo_html = ""

    values = {
        "name": html.escape(name),
        "tagline": inline(tagline),
        "tagline_text": html.escape(re.sub(r"[*_`]", "", tagline)),
        "photo": photo_html,
        "about": markdown.markdown(sections["about"]),
        "projects": build_projects(sections["projects"]),
        "links": build_links(sections["links"]),
        "year": str(datetime.date.today().year),
    }
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)

    for leftover in sorted(set(re.findall(r"\{\{(\w+)\}\}", page))):
        print(f"⚠️  template.html has {{{{{leftover}}}}}, but build.py doesn't fill it in.")

    (OUTPUT_DIR / "index.html").write_text(page, encoding="utf-8")
    print("✅ Site built: public/index.html")
    print("   Preview it:  python -m http.server 8000 -d public")


if __name__ == "__main__":
    main()