#!/usr/bin/env python3
"""
Read the Australia economy profile page and extract ALL text visible,
specifically focusing on finding any region/geographic label.
Also check the HTML of the comparison bar/tooltip area.
"""

import os, sys, time, json

os.environ.setdefault("HOME", "/tmp")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp/.cache")
os.environ.setdefault("XDG_CONFIG_HOME", "/tmp/.config")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/tmp/pw-browsers")

from playwright.sync_api import sync_playwright

def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        )
        
        # Go directly to the widget with Australia
        url = "https://widgets.weforum.org/future-of-jobs-2025/scorecards/index.html#scorecard1=economy&filter1=AUS"
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(5)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except:
            pass
        time.sleep(3)
        
        # Get ALL text from the page
        all_text = page.evaluate("() => document.body.innerText")
        lines = [l.strip() for l in all_text.split('\n') if l.strip()]
        
        print("=== All visible text on Australia profile ===")
        for i, line in enumerate(lines):
            # Highlight any line that might contain region info
            is_region = any(r in line.lower() for r in ['region', 'asia', 'pacific', 'oceania', 'average', 'eastern'])
            marker = " <<<" if is_region else ""
            print(f"  [{i:3d}] {line}{marker}")
        
        # Also check for SVG text elements
        svg_texts = page.evaluate("""() => {
            const texts = [];
            document.querySelectorAll('text').forEach(t => {
                if (t.textContent.trim()) texts.push(t.textContent.trim());
            });
            return texts;
        }""")
        print(f"\n=== SVG text elements: {svg_texts}")
        
        # Check tooltip/legend elements
        legends = page.evaluate("""() => {
            const items = [];
            document.querySelectorAll('.legend, [class*="legend"], [class*="comparison"], [class*="average"]').forEach(el => {
                items.push({tag: el.tagName, class: el.className, text: el.textContent.trim().substring(0, 200)});
            });
            return items;
        }""")
        print(f"\n=== Legend/comparison elements: {json.dumps(legends, indent=2)}")
        
        # Take a screenshot
        page.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "australia_profile.png"))
        print("\nScreenshot saved as australia_profile.png")
        
        browser.close()


if __name__ == "__main__":
    main()
