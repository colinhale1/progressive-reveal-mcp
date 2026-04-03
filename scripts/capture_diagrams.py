"""
Capture article diagrams and code blocks as consistent, cropped PNG images.

Run: python scripts/capture_diagrams.py
Output: docs/images/
"""

from pathlib import Path
from playwright.sync_api import sync_playwright

DOCS_DIR = Path(__file__).parent.parent / "docs"
OUTPUT_DIR = DOCS_DIR / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CAPTURES = [
    {
        "html": DOCS_DIR / "article-diagrams.html",
        "selector": ".diagram-frame",
        "names": [
            "diagram-1-api-vs-mcp",
            "diagram-2-progressive-reveal-flow",
            "diagram-3-validation-gates",
            "diagram-4-context-churn",
            "diagram-5-architecture-comparison",
            "diagram-6-full-architecture",
            "diagram-7-research-citations",
        ],
    },
    {
        "html": DOCS_DIR / "article-code.html",
        "selector": ".code-frame",
        "names": [
            "code-1-validation-example",
            "code-2-setup-and-run",
        ],
    },
]


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(
            viewport={"width": 1200, "height": 900},
            device_scale_factor=2,
        )

        for group in CAPTURES:
            html_path = group["html"]
            print(f"\n{html_path.name}")

            page.goto(f"file://{html_path.resolve()}")
            page.wait_for_load_state("networkidle")

            frames = page.query_selector_all(group["selector"])
            print(f"  Found {len(frames)} frames")

            for i, frame in enumerate(frames):
                name = group["names"][i] if i < len(group["names"]) else f"frame-{i+1}"
                output_path = OUTPUT_DIR / f"{name}.png"

                frame.screenshot(path=str(output_path))

                box = frame.bounding_box()
                w = int(box["width"]) if box else 0
                h = int(box["height"]) if box else 0
                print(f"  Saved {output_path.name} ({w}x{h})")

        browser.close()
        print(f"\nDone — all images saved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
