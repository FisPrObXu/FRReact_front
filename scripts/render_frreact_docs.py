"""Build the five current English PDF guides with Microsoft Edge."""

from pathlib import Path

from render_manual_pdf import build_html, render_pdf

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
TARGETS = {
    "user-guide": "User guide",
    "quick-start": "Quick start",
    "parameters": "Parameter reference",
    "checklist": "Manual verification",
    "validation": "Example walkthrough",
}


def main() -> None:
    for stem, title in TARGETS.items():
        page = DOCS / (stem + ".render.html")
        output = DOCS / (stem + ".pdf")
        content = build_html(DOCS / (stem + ".md"), title, "CT Data Preprocessing Front-end for the FRReact Platform")
        try:
            page.write_text(content, encoding="utf-8")
            render_pdf(page, output)
        finally:
            page.unlink(missing_ok=True)
        print(output.name, output.stat().st_size)


if __name__ == "__main__":
    main()
