#!/usr/bin/env python3
"""
Fetch ARG economy JSON from the widget API and dump the full comparison structure.
The comparisons array likely contains the region slug that links this economy to its region.
"""

import os, sys, time, json

os.environ.setdefault("HOME", "/tmp")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp/.cache")
os.environ.setdefault("XDG_CONFIG_HOME", "/tmp/.config")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/tmp/pw-browsers")

from playwright.sync_api import sync_playwright

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        bctx = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        page = bctx.new_page()
        
        # Fetch ARG JSON
        url = "https://widgets.weforum.org/future-of-jobs-2025/scorecards/score-card/economy/ARG.json"
        print(f"Fetching {url}...")
        page.goto(url, wait_until="domcontentloaded", timeout=30000)
        time.sleep(2)
        
        text = page.evaluate("() => document.querySelector('pre') ? document.querySelector('pre').textContent : document.body.textContent")
        data = json.loads(text)
        
        # Save full JSON
        with open(os.path.join(OUTPUT_DIR, "economy_ARG_full.json"), 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        # Dump structure with focus on comparisons
        print(f"\nTop keys: {list(data.keys())}")
        print(f"topSection keys: {list(data.get('topSection', {}).keys())}")
        
        ts = data.get('topSection', {})
        for k, v in ts.items():
            if isinstance(v, dict):
                print(f"  topSection.{k}: {v}")
            elif isinstance(v, list):
                print(f"  topSection.{k}: [{len(v)} items]")
                for item in v[:3]:
                    print(f"    {json.dumps(item)[:200]}")
            else:
                print(f"  topSection.{k}: {v}")
        
        # Check sections
        sections = data.get('sections', [])
        print(f"\nSections count: {len(sections)}")
        
        for sec in sections:
            sec_id = sec.get('id', '?')
            sec_title = sec.get('title', '?')
            sub_sections = sec.get('subSections', [])
            print(f"\n  Section: {sec_id} / {sec_title} ({len(sub_sections)} subsections)")
            
            for ss in sub_sections[:2]:
                ss_id = ss.get('id', '?')
                ss_title = ss.get('title', '?')
                entries = ss.get('entries', [])
                print(f"    SubSection: {ss_id} / {ss_title} ({len(entries)} entries)")
                
                for entry in entries[:2]:
                    entry_keys = list(entry.keys())
                    print(f"      Entry keys: {entry_keys}")
                    
                    # Dump entire first entry
                    entry_str = json.dumps(entry, indent=2)
                    if len(entry_str) < 800:
                        print(f"      Full entry: {entry_str}")
                    else:
                        print(f"      Entry snippet: {entry_str[:500]}")
                    
                    # Look for comparisons
                    comps = entry.get('comparisons', [])
                    for comp in comps:
                        print(f"      Comparison: {json.dumps(comp)[:300]}")
                    
                    # Look for any field with region-like content
                    for k, v in entry.items():
                        if isinstance(v, str) and ('region' in v.lower() or 'latin' in v.lower() or 'europe' in v.lower()):
                            print(f"      FOUND REGION REF: {k}={v}")
                        if isinstance(v, dict):
                            for k2, v2 in v.items():
                                if isinstance(v2, str) and ('region' in v2.lower() or 'latin' in v2.lower() or 'europe' in v2.lower()):
                                    print(f"      FOUND REGION REF: {k}.{k2}={v2}")

        browser.close()

    print("\nDone.")


if __name__ == "__main__":
    main()
