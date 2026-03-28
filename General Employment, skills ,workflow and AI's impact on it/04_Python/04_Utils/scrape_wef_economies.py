#!/usr/bin/env python3
"""
WEF Future of Jobs Data Explorer 2025 – Economy Profile Scraper
Scrapes all metric-value pairs for every economy from the Economies section.
Outputs: economies_long.csv (long format) and economies_matrix.csv (wide matrix).
"""

import os, sys, time, random, re, json
import pandas as pd

# ── Environment setup (critical for Playwright) ──
os.environ.setdefault("HOME", "/tmp")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp/.cache")
os.environ.setdefault("XDG_CONFIG_HOME", "/tmp/.config")
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "/tmp/pw-browsers")

from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout

URL = "https://www.weforum.org/publications/the-future-of-jobs-report-2025/future-of-jobs-data-explorer-2025/"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def accept_cookies(page):
    """Close cookie banner if present."""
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
    """Wait for network idle + additional ms."""
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass
    time.sleep(ms / 1000)


def find_widget_frame(page):
    """Find the iframe containing the widget content."""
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
        return None
    return None


def extract_all_metrics(ctx):
    """Extract metrics from current economy profile page using text parsing."""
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

        let section = 'Economy profile';
        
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
            'Labour-market context': 'Labour-market context',
            'Macroeconomic indicators': 'Macroeconomic indicators',
        };

        const skipLines = new Set([
            'INDICATORS', 'min', 'max', 'Regional average', 'Income Group average',
            'Compare', 'Economy', 'Global', 'Net growth', 'Job Growth', 'Job displacement',
            'Net Growth', 'Global net growth', 'Churn', 'NET GROWTH', 'Download pdf',
            'Back to the dashboard', 'Economies', 'Regions', 'Industries',
            'Economy Profile', 'Region Profile', 'Industry Profile',
            'Type any economy', 'Type any region', '-100%', '0', '100%',
        ]);
        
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
                    // Pattern C: Macro/Tech: "Label\nEconomyVal%\nGlobalVal%"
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
    failed_economies = []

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

        # ── 4. Switch to Economies ──
        print("[4] Switching to Economies...")
        
        # Click the main category control to open it
        try:
            ctrl = ctx.locator('[class*="control"]').first
            ctrl.scroll_into_view_if_needed()
            time.sleep(0.3)
            ctrl.click()
            time.sleep(1)
        except Exception as e:
            print(f"  Control click failed: {e}")
            ctx.evaluate("""
                const ctrl = document.querySelector('[class*="5srlyw-control"], [class*="control"]');
                if (ctrl) ctrl.click();
            """)
            time.sleep(1)

        # Check options and click Economies
        cat_options = ctx.evaluate(r"""
        () => {
            const opts = [];
            document.querySelectorAll('[id^="react-select-2-option"]').forEach(el => {
                opts.push({id: el.id, text: el.textContent.trim()});
            });
            if (opts.length === 0) {
                document.querySelectorAll('[role="option"]').forEach(el => {
                    opts.push({id: el.id, text: el.textContent.trim()});
                });
            }
            return opts;
        }
        """)
        print(f"  Category options: {[o['text'] for o in cat_options]}")

        # Click Economies option using JS
        economies_clicked = ctx.evaluate(r"""
        () => {
            const opts = document.querySelectorAll('[role="option"]');
            for (const opt of opts) {
                if (opt.textContent.trim() === 'Economies') {
                    opt.click();
                    return true;
                }
            }
            return false;
        }
        """)
        print(f"  Economies clicked: {economies_clicked}")
        time.sleep(3)
        wait_stable(page, 3000)

        if not economies_clicked:
            # Economies might already be the default - check if we can proceed
            print("  Economies click failed, checking if it's already default...")
            # Try to see if economy dropdown is visible
            has_economy_dropdown = ctx.evaluate("""
                () => {
                    const labels = document.querySelectorAll('.a-level-2-label');
                    for (const l of labels) {
                        if (l.textContent.trim().length > 0) return true;
                    }
                    return false;
                }
            """)
            if not has_economy_dropdown:
                print("  WARNING: Could not confirm Economies mode!")

        # ── 5. Get economy list ──
        print("[5] Getting economy list...")

        # Show the level-2 select container and open the menu
        economy_options = ctx.evaluate(r"""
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
            
            if (!input2) {
                // Fallback: find last combobox that is not the category selector
                for (const inp of inputs) {
                    if (inp.id !== 'react-select-2-input') {
                        input2 = inp;
                    }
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
        
        print(f"  Economies from JS: {economy_options[:10]}... (total: {len(economy_options)})")

        if not economy_options or len(economy_options) == 0:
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

            economy_options = ctx.evaluate(r"""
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
            print(f"  Economies (alt): {economy_options[:10]}... (total: {len(economy_options)})")
            # Close
            page.keyboard.press("Escape")
            time.sleep(0.5)

        if not economy_options:
            print("  ERROR: No economies found!")
            browser.close()
            sys.exit(1)

        # Deduplicate economies
        economies = list(dict.fromkeys(economy_options))
        print(f"\n{'='*60}")
        print(f"ECONOMIES ({len(economies)}):")
        for e in economies:
            print(f"  • {e}")
        print(f"{'='*60}\n")

        # ── 6. Scrape each economy ──
        for idx, economy_name in enumerate(economies):
            economy_name = economy_name.strip()
            if not economy_name:
                continue

            print(f"\n[6.{idx+1}/{len(economies)}] {economy_name}")

            for attempt in range(3):
                try:
                    # Select economy using JavaScript
                    selected = ctx.evaluate(r"""
                    async (targetEconomy) => {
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
                        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                        nativeInputValueSetter.call(targetInput, targetEconomy);
                        targetInput.dispatchEvent(new Event('input', {bubbles: true}));
                        
                        await new Promise(r => setTimeout(r, 500));
                        
                        // Find and click matching option
                        const options = document.querySelectorAll('[role="option"]');
                        for (const opt of options) {
                            if (opt.textContent.trim() === targetEconomy) {
                                opt.click();
                                if (container) container.style.display = 'none';
                                return {ok: true};
                            }
                        }
                        
                        // If no exact match, click first non-category option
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
                    """, economy_name)

                    print(f"  Selection result: {selected}")

                    if not selected.get('ok'):
                        # Fallback: try clicking the label container
                        try:
                            l2 = ctx.locator('.a-level-2-label-container').first
                            l2.scroll_into_view_if_needed()
                            l2.click()
                            time.sleep(1)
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
                            """, economy_name)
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
                            'economy': economy_name,
                            'section': m['section'],
                            'metric_label': ml,
                            'value': m['value'] if m['value'] else '-'
                        })
                    break

                except Exception as e:
                    print(f"  Error ({attempt+1}): {e}")
                    if attempt == 2:
                        all_data.append({
                            'economy': economy_name, 'section': 'ERROR',
                            'metric_label': 'SCRAPING_FAILED', 'value': str(e)[:100]
                        })
                        failed_economies.append(economy_name)
                    time.sleep(2)

            time.sleep(random.uniform(0.5, 1.5))

        browser.close()

    # ── 7. Output ──
    if not all_data:
        print("ERROR: No data!")
        sys.exit(1)

    df_long = pd.DataFrame(all_data)

    long_path = os.path.join(OUTPUT_DIR, "economies_long.csv")
    df_long.to_csv(long_path, index=False, encoding='utf-8-sig')
    print(f"\n[7] Saved: {long_path} ({len(df_long)} rows)")

    df_matrix = df_long.pivot_table(
        index='metric_label', columns='economy', values='value', aggfunc='first'
    ).fillna('-')
    matrix_path = os.path.join(OUTPUT_DIR, "economies_matrix.csv")
    df_matrix.to_csv(matrix_path, encoding='utf-8-sig')
    print(f"[7] Saved: {matrix_path} ({df_matrix.shape})")

    # ── 8. Quality report ──
    print(f"\n{'='*60}")
    print("QUALITY REPORT")
    print(f"{'='*60}")
    unique_economies = df_long['economy'].unique()
    failed_count = len(failed_economies)
    print(f"Total economies: {len(unique_economies)}")
    print(f"Failed economies: {failed_count}")
    if failed_economies:
        print(f"  Failed: {failed_economies}")
    
    for e in unique_economies:
        c = len(df_long[df_long['economy'] == e])
        flag = "OK" if c >= 20 else ("FAIL" if c <= 1 else "LOW")
        print(f"  {e}: {c} metrics [{flag}]")
    
    print(f"\nTotal rows (long): {len(df_long)}")
    print(f"Unique metrics: {df_long['metric_label'].nunique()}")
    print(f"Matrix shape: {df_matrix.shape[0]} rows x {df_matrix.shape[1]} columns")
    
    print(f"\n-- First 10 rows of economies_long.csv --")
    print(df_long.head(10).to_string(index=False))
    
    print(f"\n-- All economies --")
    for e in sorted(unique_economies):
        print(f"  * {e}")


if __name__ == "__main__":
    main()
