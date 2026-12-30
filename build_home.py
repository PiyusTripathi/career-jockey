"""Build the file-open entry point from the same HTML fragments as Django."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"


def render():
    def section(match):
        return (TEMPLATES / match[1]).read_text(encoding="utf8")

    page = (TEMPLATES / "index.html").read_text(encoding="utf8")
    page = re.sub(r'{% if live_catalogue %}.*?{% else %}(.*?){% endif %}', r'\1', page)
    return re.sub(r'{% include "([a-z]+\.html)" %}', section, page)


if __name__ == "__main__":
    (ROOT / "index.html").write_text(render(), encoding="utf8", newline="\n")
