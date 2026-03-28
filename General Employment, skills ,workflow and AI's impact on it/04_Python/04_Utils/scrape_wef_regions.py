#!/usr/bin/env python3
"""
WEF Future of Jobs Data Explorer 2025 – Region Profile Scraper (v4)
Uses JavaScript evaluate() to interact with React-select dropdowns,
since the search inputs are hidden and can't be interacted with via Playwright locators.
"""

import os, sys, time, random, re, json
import pandas as pd

os.environ.setdefault("HOME", "/tmp")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp/.cache")
os.environ.setdefault("XDG_CONFIG_HOME", "/tmp/.config")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/tmp/pw-browsers")

from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout

URL = "https://www.weforum.org/publications/the-future-of-jobs-report-2025/future-of-jobs-data-explorer-2025/"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def accept_cookies(page):
    for sel in ["button:has-text('Accept')", "#truste-consent-button",
                "button:has-text('Accept cookies')", "button:has-text('I agree')"]:
        try:
            btn = page.locator(sel).first
            if btn.is_visible(timeout=2000):
                btn.click()
                print(f"  [cookie] Clicked: {sel}")
                time.sleep(1.5)
                return
        except Exception:
            continue


def wait_stable(page, ms=2000):
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass
    time.sleep(ms / 1000)


def find_widget_frame(page):
    """Find the frame with widget content."""
    for frame in page.frames:
        if frame == page.main_frame:
            continue
        try:
            has = frame.evaluate("""
                document.querySelector('[id^="react-select"], .o-score-card-internal, .m-country-profile') !== null
            """)
            if has:
                return frame
        except Exception:
            pass
    # Check main page
    has = page.evaluate("""
        document.querySelector('[id^="react-select"], .o-score-card-internal, .m-country-profile') !== null
    """)
    if has:
        return None  # use main page
    return None


def js_click_react_select_option(ctx, option_text):
    """
    Use JavaScript to show the level-2 select, find and click the target option.
    The .m-level-2-select-container has display:none by default.
    We need to:
    1. Show it (display:block)
    2. Click the option
    3. Or simulate React-select behavior via dispatchEvent
    """
    result = ctx.evaluate(r"""
    (targetText) => {
        // Step 1: Show the hidden select container
        const selectContainer = document.querySelector('.m-level-2-select-container');
        if (selectContainer) {
            selectContainer.style.display = 'block';
        }

        // Step 2: Focus the input to trigger menu opening
        const inputs = document.querySelectorAll('input[role="combobox"]');
        let targetInput = null;
        for (const inp of inputs) {
            if (inp.id && inp.id.includes('react-select-') && inp.id !== 'react-select-2-input') {
                targetInput = inp;
            }
        }
        
        if (targetInput) {
            targetInput.focus();
            // Dispatch events to open menu
            targetInput.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
            targetInput.dispatchEvent(new FocusEvent('focus', {bubbles: true}));
        }

        return {found: !!targetInput, inputId: targetInput ? targetInput.id : null};
    }
    """, option_text)
    return result


def extract_all_metrics(ctx):
    """Extract metrics from current profile page using text parsing."""
    raw = ctx.evaluate(r"""
    () => {
        const results = [];
        const seen = new Set();
        const clean = s => (s || '').replace(/\s+/g, ' ').trim();

        function addR(section, label, value) {
            label = clean(label);
            value = clean(value);
            if (!label || label.length < 3 || label.length > 250) return;
            if (!value) value = '-';
            if (value.length > 200) return;
            
            const skipSet = new Set([
                'INDICATORS', 'min', 'max', 'Regional average', 'Income Group average',
                'Compare', 'Economy', 'Global', 'Net growth', 'Job Growth', 'Job displacement',
                'Net Growth', 'Global net growth', 'Churn', 'NET GROWTH', 'Download pdf',
                'Back to the dashboard', 'Economies', 'Regions', 'Industries',
                'Economy Profile', 'Region Profile', 'Industry Profile',
                'Type any economy', 'Type any region', 'Five-year structural labour-force churn',
                'Shares of core skills which will change', 'Share of organizations with DEI priorities',
                'Share of organizations running AI programmes'
            ]);
            if (skipSet.has(label) || skipSet.has(value)) return;
            
            const key = section + '|' + label;
            if (seen.has(key)) return;
            seen.add(key);
            results.push({section, label, value});
        }

        const body = document.body.innerText;
        const lines = body.split('\n').map(l => l.trim()).filter(l => l.length > 0);

        let section = 'Region profile';
        
        const sectionMarkers = {
            'Contextual indicators': 'Contextual indicators',
            'Jobs and Skills outlook': 'Jobs and Skills outlook',
            'Trend outlook': 'Trend outlook',
            'Macrotrends driving business transformation': 'Macrotrends',
            'Technology trends driving business transformation': 'Technology trends',
            'Technology trends': 'Technology trends',
            'Jobs outlook': 'Jobs outlook',
            'Key roles for business transformation': 'Jobs outlook',
            'Skills outlook': 'Skills outlook',
            'Key skills for business transformation': 'Skills outlook',
            'Workforce strategies': 'Workforce strategies',
            'Barriers to transformation': 'Barriers to transformation',
        };

        const skipLines = new Set([
            'INDICATORS', 'min', 'max', 'Regional average', 'Income Group average',
            'Compare', 'Economy', 'Global', 'Net growth', 'Job Growth', 'Job displacement',
            'Net Growth', 'Global net growth', 'Churn', 'NET GROWTH', 'Download pdf',
            'Back to the dashboard', 'Economies', 'Regions', 'Industries',
            'Economy Profile', 'Region Profile', 'Industry Profile',
            'Type any economy', 'Type any region', '-100%', '0', '100%',
        ]);
        
        // Also skip numbered items like "1.", "2.", etc.
        const isNumberedItem = s => /^\d{1,2}\.$/.test(s);

        const skipPatterns = [
            /^Share of organizations surveyed/i,
            /^Roles most selected/i,
            /^Skills most selected/i,
        ];

        let i = 0;
        while (i < lines.length) {
            const line = lines[i];

            // Update section
            for (const [marker, sec] of Object.entries(sectionMarkers)) {
                if (line === marker || line === marker + ' ') {
                    section = sec;
                }
            }

            // Skip noise
            if (skipLines.has(line) || isNumberedItem(line) || 
                skipPatterns.some(p => p.test(line)) || line.length > 250) {
                i++;
                continue;
            }

            // Pattern A: "Label\n(year)\nValue"
            if (i + 2 < lines.length && /^\(\d{4}\)$/.test(lines[i+1])) {
                const label = line + ' ' + lines[i+1];
                const val = lines[i+2];
                if (/^[\d.,]+[%$]?$/.test(val) || val === 'NA' || val === '-') {
                    addR(section, label, val);
                    i += 3;
                    continue;
                }
            }

            // Pattern B: "Label\nValue" (simple)
            if (i + 1 < lines.length) {
                const next = lines[i+1];
                const isVal = /^[\d.,]+[%$]?$/.test(next) || next === 'NA' || next === '-' || next === 'N/A';
                const isLabel = line.length > 3 && !/^[\d.,]+[%$]?$/.test(line) && !skipLines.has(line) && !isNumberedItem(line);

                if (isVal && isLabel) {
                    // Pattern C: Macro/Tech: "Label\nRegionVal%\nGlobalVal%"
                    if ((section === 'Macrotrends' || section === 'Technology trends') && i + 2 < lines.length) {
                        const v2 = lines[i+2];
                        if (/^\d+%$/.test(next) && /^\d+%$/.test(v2)) {
                            addR(section, line, next);
                            addR(section, line + ' (Global)', v2);
                            i += 3;
                            continue;
                        }
                    }
                    addR(section, line, next);
                    i += 2;
                    continue;
                }
            }

            // Pattern D: Jobs/Skills outlook descriptive labels
            if ((section === 'Jobs and Skills outlook') && i + 1 < lines.length) {
                const next = lines[i+1];
                if (/^\d+%$/.test(next) && line.length > 5 && !/^\d/.test(line)) {
                    addR(section, line, next);
                    if (i + 3 < lines.length && lines[i+2] === 'Global' && /^\d+%$/.test(lines[i+3])) {
                        addR(section, line + ' (Global)', lines[i+3]);
                        i += 4;
                    } else {
                        i += 2;
                    }
                    continue;
                }
            }

            // Pattern E: Roles/Skills list items
            if ((section === 'Jobs outlook' || section === 'Skills outlook') && line.length > 5 && !/^\d/.test(line)) {
                if (i + 1 < lines.length) {
                    const next = lines[i+1];
                    if (/^\d+$/.test(next)) {
                        addR(section, line, next);
                        i += 2;
                        continue;
                    }
                }
            }

            // Pattern F: Workforce strategies / Barriers - "Label\nValue%"
            if ((section === 'Workforce strategies' || section === 'Barriers to transformation') && i + 1 < lines.length) {
                const next = lines[i+1];
                if (/^\d+%$/.test(next) && line.length > 5 && !/^\d/.test(line)) {
                    addR(section, line, next);
                    if (i + 2 < lines.length && /^\d+%$/.test(lines[i+2])) {
                        addR(section, line + ' (Global)', lines[i+2]);
                        i += 3;
                    } else {
                        i += 2;
                    }
                    continue;
                }
            }

            i++;
        }

        return results;
    }
    """)
    return raw


def main():
    all_data = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"
        ])
        bctx = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = bctx.new_page()

        # ── 1. Open ──
        print("[1] Opening page...")
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        wait_stable(page, 5000)

        # ── 2. Cookies ──
        print("[2] Cookie banner...")
        accept_cookies(page)
        wait_stable(page, 2000)

        # ── 3. Find widget ──
        print("[3] Finding widget...")
        frame = find_widget_frame(page)
        ctx = frame if frame else page
        print(f"  Context: {'iframe' if frame else 'main page'}")
        wait_stable(page, 1000)

        # ── 4. Switch to Regions ──
        print("[4] Switching to Regions...")
        
        # Click the main category control to open it
        try:
            ctrl = ctx.locator('[class*="control"]').first
            ctrl.scroll_into_view_if_needed()
            time.sleep(0.3)
            ctrl.click()
            time.sleep(1)
        except Exception as e:
            print(f"  Control click failed: {e}")
            # Fallback: JS click
            ctx.evaluate("""
                const ctrl = document.querySelector('[class*="5srlyw-control"], [class*="control"]');
                if (ctrl) ctrl.click();
            """)
            time.sleep(1)

        # Check options and click Regions
        cat_options = ctx.evaluate(r"""
        () => {
            const opts = [];
            document.querySelectorAll('[id^="react-select-2-option"]').forEach(el => {
                opts.push({id: el.id, text: el.textContent.trim()});
            });
            // If no react-select-2 options, check all
            if (opts.length === 0) {
                document.querySelectorAll('[role="option"]').forEach(el => {
                    opts.push({id: el.id, text: el.textContent.trim()});
                });
            }
            return opts;
        }
        """)
        print(f"  Category options: {[o['text'] for o in cat_options]}")

        # Click Regions option using JS
        regions_clicked = ctx.evaluate(r"""
        () => {
            const opts = document.querySelectorAll('[role="option"]');
            for (const opt of opts) {
                if (opt.textContent.trim() === 'Regions') {
                    opt.click();
                    return true;
                }
            }
            return false;
        }
        """)
        print(f"  Regions clicked: {regions_clicked}")
        time.sleep(3)
        wait_stable(page, 3000)

        if not regions_clicked:
            print("  ERROR: Could not switch to Regions!")
            browser.close()
            sys.exit(1)

        # ── 5. Get region list ──
        print("[5] Getting region list...")

        # Show the level-2 select container and open the menu
        region_options = ctx.evaluate(r"""
        () => {
            // Show the hidden select container
            const container = document.querySelector('.m-level-2-select-container');
            if (container) container.style.display = 'block';
            
            // Find the input for the level-2 select and trigger menu open
            const inputs = document.querySelectorAll('input[role="combobox"]');
            let input2 = null;
            for (const inp of inputs) {
                if (inp.id && inp.id !== 'react-select-2-input' && inp.closest('.m-level-2-select-container')) {
                    input2 = inp;
                    break;
                }
            }
            
            if (input2) {
                input2.focus();
                input2.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
            }
            
            // Wait and collect (options should appear after event)
            return new Promise(resolve => {
                setTimeout(() => {
                    const opts = [];
                    document.querySelectorAll('[role="option"]').forEach(el => {
                        const t = el.textContent.trim();
                        if (t && !['Economies', 'Regions', 'Industries'].includes(t)) {
                            opts.push(t);
                        }
                    });
                    // Hide container back
                    if (container) container.style.display = 'none';
                    resolve(opts);
                }, 500);
            });
        }
        """)
        
        print(f"  Regions from JS: {region_options}")

        if not region_options or len(region_options) == 0:
            # Alternative: click the level-2 label to reveal dropdown
            print("  Trying alternative approach...")
            try:
                l2 = ctx.locator('.a-level-2-label-container, .o-level-2-selector-container').first
                l2.scroll_into_view_if_needed()
                time.sleep(0.3)
                l2.click()
                time.sleep(1.5)
            except Exception:
                ctx.locator('.a-dropdown-arrow').first.click()
                time.sleep(1.5)

            region_options = ctx.evaluate(r"""
            () => {
                const opts = [];
                document.querySelectorAll('[role="option"]').forEach(el => {
                    const t = el.textContent.trim();
                    if (t && !['Economies', 'Regions', 'Industries'].includes(t)) {
                        opts.push(t);
                    }
                });
                return opts;
            }
            """)
            print(f"  Regions (alt): {region_options}")
            # Close
            page.keyboard.press("Escape")
            time.sleep(0.5)

        if not region_options:
            print("  ERROR: No regions found!")
            browser.close()
            sys.exit(1)

        # Deduplicate regions (dropdown may return duplicates)
        regions = list(dict.fromkeys(region_options))
        print(f"\n{'='*60}")
        print(f"REGIONS ({len(regions)}):")
        for r in regions:
            print(f"  • {r}")
        print(f"{'='*60}\n")

        # ── 6. Scrape each region ──
        for idx, region_name in enumerate(regions):
            region_name = region_name.strip()
            if not region_name:
                continue

            print(f"\n[6.{idx+1}/{len(regions)}] {region_name}")

            for attempt in range(3):
                try:
                    # Select region using JavaScript
                    # 1. Show the hidden container
                    # 2. Trigger menu open
                    # 3. Click the matching option
                    selected = ctx.evaluate(r"""
                    async (targetRegion) => {
                        // Show container
                        const container = document.querySelector('.m-level-2-select-container');
                        if (container) container.style.display = 'block';
                        
                        await new Promise(r => setTimeout(r, 300));
                        
                        // Find and focus the input
                        const inputs = document.querySelectorAll('input[role="combobox"]');
                        let targetInput = null;
                        for (const inp of inputs) {
                            if (inp.closest('.m-level-2-select-container')) {
                                targetInput = inp;
                                break;
                            }
                        }
                        
                        if (!targetInput) {
                            // Try last combobox that's not react-select-2
                            for (const inp of inputs) {
                                if (inp.id !== 'react-select-2-input') {
                                    targetInput = inp;
                                }
                            }
                        }
                        
                        if (!targetInput) return {ok: false, error: 'no input found'};
                        
                        // Focus and open menu
                        targetInput.focus();
                        targetInput.dispatchEvent(new MouseEvent('mousedown', {bubbles: true}));
                        
                        await new Promise(r => setTimeout(r, 500));
                        
                        // Type to filter
                        // Clear existing value
                        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                        nativeInputValueSetter.call(targetInput, targetRegion);
                        targetInput.dispatchEvent(new Event('input', {bubbles: true}));
                        
                        await new Promise(r => setTimeout(r, 500));
                        
                        // Find and click matching option
                        const options = document.querySelectorAll('[role="option"]');
                        for (const opt of options) {
                            if (opt.textContent.trim() === targetRegion) {
                                opt.click();
                                if (container) container.style.display = 'none';
                                return {ok: true};
                            }
                        }
                        
                        // If no exact match, click first option
                        if (options.length > 0) {
                            let firstNonCat = null;
                            for (const opt of options) {
                                const t = opt.textContent.trim();
                                if (!['Economies', 'Regions', 'Industries'].includes(t)) {
                                    firstNonCat = opt;
                                    break;
                                }
                            }
                            if (firstNonCat) {
                                firstNonCat.click();
                                if (container) container.style.display = 'none';
                                return {ok: true, note: 'clicked first match'};
                            }
                        }
                        
                        if (container) container.style.display = 'none';
                        return {ok: false, error: 'option not found', optCount: options.length};
                    }
                    """, region_name)

                    print(f"  Selection result: {selected}")

                    if not selected.get('ok'):
                        # Fallback: try clicking the label container
                        try:
                            l2 = ctx.locator('.a-level-2-label-container').first
                            l2.scroll_into_view_if_needed()
                            l2.click()
                            time.sleep(1)
                            # Now options should be visible, click via JS
                            ctx.evaluate(r"""
                            (target) => {
                                const opts = document.querySelectorAll('[role="option"]');
                                for (const opt of opts) {
                                    if (opt.textContent.trim() === target) {
                                        opt.click();
                                        return;
                                    }
                                }
                            }
                            """, region_name)
                        except Exception:
                            pass

                    time.sleep(random.uniform(1.5, 2.5))
                    wait_stable(page, 2500)

                    # Verify
                    current = ctx.evaluate("""
                        () => {
                            const el = document.querySelector('.a-level-2-label');
                            return el ? el.textContent.trim() : '';
                        }
                    """)
                    print(f"  Profile: {current}")

                    # Extract metrics
                    metrics = extract_all_metrics(ctx)
                    print(f"  Metrics: {len(metrics)}")

                    if len(metrics) < 5 and attempt < 2:
                        print(f"  Low count! Retrying... ({attempt+1})")
                        time.sleep(3)
                        continue

                    for m in metrics[:3]:
                        print(f"    {m['section']} | {m['label']} = {m['value']}")

                    # Dedup labels
                    label_counts = {}
                    for m in metrics:
                        label_counts[m['label']] = label_counts.get(m['label'], 0) + 1

                    for m in metrics:
                        ml = m['label']
                        if label_counts.get(ml, 0) > 1:
                            ml = f"{m['section']} – {m['label']}"
                        all_data.append({
                            'region': region_name,
                            'section': m['section'],
                            'metric_label': ml,
                            'value': m['value'] if m['value'] else '-'
                        })
                    break

                except Exception as e:
                    print(f"  Error ({attempt+1}): {e}")
                    if attempt == 2:
                        all_data.append({
                            'region': region_name, 'section': 'ERROR',
                            'metric_label': 'SCRAPING_FAILED', 'value': str(e)[:100]
                        })
                    time.sleep(2)

            time.sleep(random.uniform(0.3, 1.0))

        browser.close()

    # ── 7. Output ──
    if not all_data:
        print("ERROR: No data!")
        sys.exit(1)

    df_long = pd.DataFrame(all_data)

    long_path = os.path.join(OUTPUT_DIR, "regions_long.csv")
    df_long.to_csv(long_path, index=False, encoding='utf-8-sig')
    print(f"\n[7] Saved: {long_path} ({len(df_long)} rows)")

    df_matrix = df_long.pivot_table(
        index='metric_label', columns='region', values='value', aggfunc='first'
    ).fillna('-')
    matrix_path = os.path.join(OUTPUT_DIR, "regions_matrix.csv")
    df_matrix.to_csv(matrix_path, encoding='utf-8-sig')
    print(f"[7] Saved: {matrix_path} ({df_matrix.shape})")

    print(f"\n{'='*60}")
    print("QUALITY REPORT")
    print(f"{'='*60}")
    unique_regions = df_long['region'].unique()
    print(f"Total regions: {len(unique_regions)}")
    for r in unique_regions:
        c = len(df_long[df_long['region'] == r])
        flag = "OK" if c >= 20 else "LOW"
        print(f"  {r}: {c} metrics [{flag}]")
    print(f"\nTotal rows: {len(df_long)}")
    print(f"Unique metrics: {df_long['metric_label'].nunique()}")
    print(f"\n-- First 10 rows --")
    print(df_long.head(10).to_string(index=False))
    print(f"\n-- All regions --")
    for r in sorted(unique_regions):
        print(f"  * {r}")


if __name__ == "__main__":
    main()
