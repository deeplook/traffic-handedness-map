#!/usr/bin/env python3
"""
Build a zero-dependency, standalone single-file HTML version of the
"World Traffic Handedness" interactive map,
powered by bundled inline d3-geo + d3-array + topojson-client.

Inputs (in the script's directory, e.g. world-traffic-handedness/):
  - world-traffic-data.json
  - vendor/d3-array.min.js
  - vendor/d3-geo.min.js
  - vendor/topojson-client.min.js

Output:
  - traffic-world-map.html
"""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "world-traffic-data.json"
VENDOR_DIR = BASE_DIR / "vendor"
OUT_PATH = BASE_DIR / "traffic-world-map.html"

REGION_LIST = ["Africa", "Americas", "Antarctica", "Asia", "Europe", "Oceania"]
SIDE_LIST = ["RHT", "LHT", "NA"]
CAT_LIST = ["rht", "rht_switched", "lht", "lht_switched", "na"]
RAIL_LIST = ["rht", "lht", "mixed", "none"]


def build_compact_tuples(countries: list[dict]) -> list[list]:
    """Encode country metadata compactly; polygon geometry comes live from embedded TopoJSON."""
    tuples = []
    for c in countries:
        tuples.append(
            [
                c["id"],
                c["name"],
                1 if c["kind"] == "point" else 0,
                SIDE_LIST.index(c["side1850"]),
                CAT_LIST.index(c["category"]),
                RAIL_LIST.index(c["railInitialSide"]),
                REGION_LIST.index(c["region"]),
                c["switchYear"],
                c["switchReason"],
                c["railNote"],
                [[yr, 1 if s == "LHT" else 0] for yr, s in c["events"]],
                [[yr, RAIL_LIST.index(s), r] for yr, s, r in c["railEvents"]],
                [c["lon"], c["lat"]] if c["kind"] == "point" else None,
            ]
        )
    return tuples


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>World Traffic Handedness</title>
<style>
  :root {
    --bg: #ffffff;
    --bg-subtle: #f5f6f8;
    --bg-card: #ffffff;
    --bg-hover: #eceff3;
    --ocean-center: #edf3fa;
    --ocean-edge: #dce7f5;
    --text: #111827;
    --text-secondary: #4b5563;
    --text-tertiary: #6b7280;
    --border: #d8dee6;
    --border-subtle: #e5e9f0;
    --rht: #2563eb;
    --lht: #d97706;
    --teal: #0891b2;
    --mismatch: #dc2626;
    --na: #64748b;
    --country-border: #000000;
    --muted: #9ca3af;
    --dim: #cbd5e1;
    --primary-bg: #111827;
    --primary-text: #ffffff;
    --radius-sm: 6px;
    --radius-md: 10px;
    --radius-lg: 14px;
    --radius-xl: 16px;
    --metric-tint: 10%;
    --shadow-tip: 0 8px 24px rgba(15, 23, 42, 0.14);
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }

  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) {
      --bg: #0f1115;
      --bg-subtle: #171a21;
      --bg-card: #13161c;
      --bg-hover: #212631;
      --ocean-center: #162033;
      --ocean-edge: #0d1422;
      --text: #f3f4f6;
      --text-secondary: #9ca3af;
      --text-tertiary: #6b7280;
      --border: #2a303d;
      --border-subtle: #1f242f;
      --rht: #3b82f6;
      --lht: #f59e0b;
      --teal: #06b6d4;
      --mismatch: #f87171;
      --na: #6b7280;
      --country-border: #ffffff;
      --muted: #4b5563;
      --dim: #2a3140;
      --primary-bg: #f3f4f6;
      --primary-text: #111827;
      --metric-tint: 15%;
      --shadow-tip: 0 10px 28px rgba(0, 0, 0, 0.45);
    }
  }

  :root[data-theme="dark"] {
    --bg: #0f1115;
    --bg-subtle: #171a21;
    --bg-card: #13161c;
    --bg-hover: #212631;
    --ocean-center: #162033;
    --ocean-edge: #0d1422;
    --text: #f3f4f6;
    --text-secondary: #9ca3af;
    --text-tertiary: #6b7280;
    --border: #2a303d;
    --border-subtle: #1f242f;
    --rht: #3b82f6;
    --lht: #f59e0b;
    --teal: #06b6d4;
    --mismatch: #f87171;
    --na: #6b7280;
    --country-border: #ffffff;
    --muted: #4b5563;
    --dim: #2a3140;
    --primary-bg: #f3f4f6;
    --primary-text: #111827;
    --shadow-tip: 0 10px 28px rgba(0, 0, 0, 0.45);
  }

  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-sans);
    line-height: 1.5;
    -webkit-font-smoothing: antialiased;
  }

  .container {
    max-width: 1240px;
    margin: 0 auto;
    padding: 28px 20px 64px;
  }

  header.page-header {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    justify-content: space-between;
    gap: 16px;
    padding-bottom: 20px;
    border-bottom: 1px solid var(--border-subtle);
    margin-bottom: 28px;
  }
  header.page-header h1 {
    margin: 0 0 8px;
    font-size: clamp(1.55rem, 2.6vw, 2.15rem);
    letter-spacing: -0.02em;
    line-height: 1.18;
  }
  header.page-header p.subtitle {
    margin: 0;
    max-width: 780px;
    color: var(--text-secondary);
    font-size: 0.98rem;
  }
  .header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  a.btn {
    font-family: inherit;
    font-size: 0.85rem;
    font-weight: 500;
    border-radius: var(--radius-sm);
    text-decoration: none;
    cursor: pointer;
    transition: background 120ms ease, border-color 120ms ease, color 120ms ease;
  }
  a.btn svg {
    display: block;
    flex-shrink: 0;
  }

  .section { margin-bottom: 36px; }
  .section.collapsed { margin-bottom: 18px; }
  .section h2 { margin: 0 0 6px; font-size: 1.25rem; letter-spacing: -0.01em; }
  .section.collapsed h2 { margin-bottom: 0; }
  .section-toggle {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 2px 6px 2px 0;
    margin: 0;
    border: none;
    background: transparent;
    color: inherit;
    font: inherit;
    letter-spacing: inherit;
    text-align: left;
    cursor: pointer;
    border-radius: var(--radius-sm);
    transition: color 120ms ease;
  }
  .section-toggle:hover { color: var(--rht); }
  .section-toggle:focus-visible {
    outline: 2px solid var(--rht);
    outline-offset: 2px;
  }
  .section-chevron {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    flex-shrink: 0;
    color: var(--text-secondary);
    transition: transform 160ms ease, color 120ms ease;
  }
  .section-toggle:hover .section-chevron { color: var(--rht); }
  .section.collapsed .section-chevron { transform: rotate(-90deg); }
  .section.collapsed > .section-body { display: none; }
  .section p.caption { margin: 0 0 14px; color: var(--text-secondary); font-size: 0.9rem; }
  .prose { margin: 0 0 16px; color: var(--text-secondary); font-size: 0.95rem; max-width: 960px; }

  button {
    font-family: inherit;
    font-size: 0.86rem;
    font-weight: 500;
    border-radius: var(--radius-sm);
    cursor: pointer;
    transition: background 120ms ease, border-color 120ms ease, color 120ms ease, box-shadow 120ms ease, transform 100ms ease;
  }
  .btn {
    border: 1px solid color-mix(in srgb, var(--border) 82%, var(--text-tertiary));
    background: var(--bg-card);
    color: var(--text);
    padding: 6px 12px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    white-space: nowrap;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
  }
  .btn:hover {
    background: var(--bg-hover);
    border-color: color-mix(in srgb, var(--rht) 58%, var(--border));
    box-shadow: 0 2px 5px rgba(15, 23, 42, 0.12);
  }
  .btn:active { transform: translateY(0.5px); }
  .btn.primary {
    background: var(--rht);
    color: #ffffff;
    border-color: var(--rht);
    font-weight: 600;
    box-shadow: 0 2px 6px color-mix(in srgb, var(--rht) 32%, transparent);
  }
  .btn.primary:hover {
    background: color-mix(in srgb, var(--rht) 88%, #000000);
    border-color: color-mix(in srgb, var(--rht) 88%, #000000);
    color: #ffffff;
  }
  .btn.quiet {
    background: color-mix(in srgb, var(--bg-card) 82%, var(--bg-subtle));
    border-color: var(--border);
    color: var(--text);
    padding: 5px 10px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
  }
  .btn.quiet:hover {
    background: var(--bg-card);
    border-color: color-mix(in srgb, var(--rht) 55%, var(--border));
    color: var(--text);
    box-shadow: 0 2px 4px rgba(15, 23, 42, 0.10);
  }
  .btn.icon-btn {
    padding: 5px 10px;
    font-family: var(--font-mono);
    font-size: 0.92rem;
    font-weight: 600;
    line-height: 1.1;
  }

  .segmented {
    display: inline-flex;
    flex-wrap: wrap;
    gap: 5px;
    background: color-mix(in srgb, var(--bg-subtle) 82%, var(--border-subtle));
    border: 1px solid var(--border);
    padding: 4px;
    border-radius: var(--radius-md);
    box-shadow: inset 0 1px 2px rgba(15, 23, 42, 0.05);
  }
  .segmented button {
    border: 1px solid color-mix(in srgb, var(--border) 68%, transparent);
    background: color-mix(in srgb, var(--bg-card) 74%, transparent);
    color: var(--text);
    font-weight: 500;
    padding: 6px 12px;
    border-radius: 7px;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .segmented button:hover {
    background: var(--bg-card);
    border-color: color-mix(in srgb, var(--rht) 55%, var(--border));
    color: var(--text);
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.10);
  }
  .segmented button:active { transform: translateY(0.5px); }
  .segmented button.active {
    background: var(--rht);
    color: #ffffff;
    border-color: var(--rht);
    font-weight: 600;
    box-shadow: 0 2px 6px color-mix(in srgb, var(--rht) 35%, transparent);
  }
  .segmented button.active:hover {
    background: color-mix(in srgb, var(--rht) 90%, #000000);
    border-color: color-mix(in srgb, var(--rht) 90%, #000000);
    color: #ffffff;
  }
  .segmented .count {
    font-family: var(--font-mono);
    font-size: 0.76rem;
    color: var(--text-secondary);
    background: color-mix(in srgb, var(--bg-subtle) 85%, var(--border));
    padding: 1px 6px;
    border-radius: 999px;
  }
  .segmented button.active .count {
    color: #ffffff;
    background: rgba(255, 255, 255, 0.22);
  }

  .metrics {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 12px;
  }
  @media (max-width: 820px) {
    .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  .metric-card {
    position: relative;
    overflow: hidden;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    padding: 17px 16px 14px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
  }
  .metric-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: var(--metric-bar, var(--border));
  }
  .metric-card--rht {
    --metric-accent: var(--rht);
    --metric-bar: var(--rht);
    background: color-mix(in srgb, var(--rht) var(--metric-tint), var(--bg-card));
    border-color: color-mix(in srgb, var(--rht) 38%, var(--border));
  }
  .metric-card--lht {
    --metric-accent: var(--lht);
    --metric-bar: var(--lht);
    background: color-mix(in srgb, var(--lht) var(--metric-tint), var(--bg-card));
    border-color: color-mix(in srgb, var(--lht) 40%, var(--border));
  }
  .metric-card--teal {
    --metric-accent: var(--teal);
    --metric-bar: var(--teal);
    background: color-mix(in srgb, var(--teal) var(--metric-tint), var(--bg-card));
    border-color: color-mix(in srgb, var(--teal) 38%, var(--border));
  }
  .metric-card--na {
    --metric-accent: var(--na);
    --metric-bar: var(--na);
    background: color-mix(in srgb, var(--na) var(--metric-tint), var(--bg-card));
    border-color: color-mix(in srgb, var(--na) 40%, var(--border));
  }
  .metric-card--mismatch {
    --metric-accent: var(--mismatch);
    --metric-bar: linear-gradient(90deg, var(--mismatch) 0% 82%, var(--teal) 82% 100%);
    background: color-mix(in srgb, var(--mismatch) var(--metric-tint), var(--bg-card));
    border-color: color-mix(in srgb, var(--mismatch) 38%, var(--border));
  }
  .metric-card--switched {
    --metric-bar: repeating-linear-gradient(
      45deg,
      var(--rht) 0 5px,
      color-mix(in srgb, var(--bg) 55%, transparent) 5px 7px,
      var(--lht) 7px 12px,
      color-mix(in srgb, var(--bg) 55%, transparent) 12px 14px
    );
    background: repeating-linear-gradient(
      45deg,
      color-mix(in srgb, var(--rht) var(--metric-tint), var(--bg-card)) 0 9px,
      color-mix(in srgb, var(--bg-card) 96%, var(--rht)) 9px 12px,
      color-mix(in srgb, var(--lht) var(--metric-tint), var(--bg-card)) 12px 21px,
      color-mix(in srgb, var(--bg-card) 96%, var(--lht)) 21px 24px
    );
    border-color: color-mix(in srgb, var(--rht) 28%, color-mix(in srgb, var(--lht) 28%, var(--border)));
  }
  .metric-card--all {
    --metric-bar: linear-gradient(90deg, var(--rht) 0% 70.6%, var(--lht) 70.6% 99.1%, var(--na) 99.1% 100%);
    background: linear-gradient(
      155deg,
      color-mix(in srgb, var(--ocean-center) 72%, var(--bg-card)),
      color-mix(in srgb, var(--ocean-edge) 52%, var(--bg-card))
    );
    border-color: color-mix(in srgb, var(--na) 38%, var(--border));
  }
  .metric-val {
    font-size: 1.65rem;
    font-weight: 600;
    letter-spacing: -0.02em;
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }
  .metric-card--rht .metric-val,
  .metric-card--lht .metric-val,
  .metric-card--teal .metric-val,
  .metric-card--mismatch .metric-val {
    color: color-mix(in srgb, var(--metric-accent) 78%, var(--text));
  }
  .metric-card--na .metric-val {
    color: color-mix(in srgb, var(--na) 45%, var(--text));
  }
  .metric-label { font-size: 0.84rem; font-weight: 600; color: var(--text); margin-top: 4px; }
  .metric-detail { font-size: 0.78rem; color: var(--text-secondary); margin-top: 2px; }

  .controls-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 10px;
  }
  .controls-group {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  select, input[type="text"] {
    font-family: inherit;
    font-size: 0.85rem;
    background: var(--bg-card);
    color: var(--text);
    border: 1px solid color-mix(in srgb, var(--border) 82%, var(--text-tertiary));
    border-radius: var(--radius-sm);
    padding: 6px 10px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.06);
    transition: border-color 120ms ease, box-shadow 120ms ease;
  }
  select { cursor: pointer; }
  select:hover {
    border-color: color-mix(in srgb, var(--rht) 55%, var(--border));
    box-shadow: 0 2px 4px rgba(15, 23, 42, 0.10);
  }
  select:focus, input[type="text"]:focus {
    outline: 2px solid var(--rht);
    outline-offset: 1px;
  }

  .timeline-box {
    background: var(--bg-subtle);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    padding: 12px 16px;
    margin-top: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .timeline-top { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
  .year-readout { min-width: 92px; display: inline-flex; align-items: baseline; gap: 6px; }
  .year-num { font-family: var(--font-mono); font-size: 1.45rem; font-weight: 600; }
  .year-tag { font-size: 0.78rem; color: var(--text-secondary); }
  .timeline-slider { flex: 1 1 220px; accent-color: var(--rht); cursor: pointer; }
  .timeline-milestones-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    padding-top: 8px;
    border-top: 1px solid var(--border-subtle);
  }
  .milestones-label {
    font-size: 0.76rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--text-tertiary);
    margin-right: 2px;
  }
  .milestones { display: flex; flex-wrap: wrap; gap: 5px; }
  .milestone-chip {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 4px 10px;
    font-size: 0.79rem;
    font-weight: 500;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--bg-card);
    color: var(--text-secondary);
    cursor: pointer;
    transition: background 140ms ease, border-color 140ms ease, color 140ms ease, transform 120ms ease;
  }
  .milestone-chip:hover {
    border-color: color-mix(in srgb, var(--rht) 55%, var(--border));
    color: var(--text);
    background: color-mix(in srgb, var(--rht) 7%, var(--bg-card));
  }
  .milestone-chip.active {
    background: var(--rht);
    border-color: var(--rht);
    color: #ffffff;
    font-weight: 600;
  }
  .timeline-summary {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px 14px;
    padding: 8px 12px;
    border-radius: var(--radius-md);
    background: color-mix(in srgb, var(--rht) 6%, var(--bg-card));
    border: 1px solid color-mix(in srgb, var(--rht) 20%, var(--border));
    font-size: 0.84rem;
    color: var(--text-secondary);
    line-height: 1.4;
  }
  .timeline-summary strong { color: var(--text); }
  .timeline-summary-split {
    display: inline-flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    font-family: var(--font-mono);
    font-size: 0.8rem;
  }
  .split-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-weight: 600;
    color: var(--text);
  }
  .split-dot {
    width: 8px;
    height: 8px;
    border-radius: 2px;
    display: inline-block;
  }
  .timeline-strip {
    font-size: 0.86rem;
    color: var(--text-secondary);
    padding-top: 2px;
    line-height: 1.48;
    min-height: 36px;
  }
  .timeline-strip strong { color: var(--text); }

  .rail-twist-banner {
    margin-top: 12px;
    padding: 13px 16px;
    border-radius: var(--radius-lg);
    background: color-mix(in srgb, var(--mismatch) 7%, var(--bg-card));
    border: 1px solid color-mix(in srgb, var(--mismatch) 28%, var(--border));
    border-left: 4px solid var(--mismatch);
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px 16px;
  }
  .rail-twist-banner.is-active {
    background: color-mix(in srgb, var(--rht) 6%, var(--bg-card));
    border-color: color-mix(in srgb, var(--rht) 28%, var(--border));
    border-left-color: var(--rht);
  }
  .rail-twist-text {
    flex: 1 1 360px;
    font-size: 0.88rem;
    line-height: 1.48;
    color: var(--text-secondary);
  }
  .rail-twist-text strong { color: var(--text); }
  .rail-twist-btn {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 7px 14px;
    border-radius: var(--radius-md);
    border: 1px solid var(--mismatch);
    background: var(--mismatch);
    color: #ffffff;
    font-size: 0.84rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: opacity 140ms ease, transform 120ms ease;
  }
  .rail-twist-btn:hover { opacity: 0.92; transform: translateY(-1px); }
  .rail-twist-banner.is-active .rail-twist-btn {
    background: var(--bg-card);
    color: var(--text);
    border-color: var(--border);
  }

  .legend {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px 16px;
    margin: 10px 0 12px;
    font-size: 0.81rem;
    color: var(--text-secondary);
  }
  .legend-item { display: inline-flex; align-items: center; gap: 7px; }
  .legend-swatch {
    display: inline-block;
    width: 20px;
    height: 13px;
    border-radius: 3px;
    border: 1px solid color-mix(in srgb, var(--country-border) 35%, transparent);
    flex-shrink: 0;
  }
  .legend-swatch.swatch-rht { background-color: var(--rht); }
  .legend-swatch.swatch-lht { background-color: var(--lht); }
  .legend-swatch.swatch-teal { background-color: var(--teal); }
  .legend-swatch.swatch-mismatch { background-color: var(--mismatch); }
  .legend-swatch.swatch-na { background-color: var(--na); }
  .legend-swatch.hatched {
    background-image: repeating-linear-gradient(
      -45deg,
      transparent,
      transparent 3px,
      color-mix(in srgb, var(--bg) 55%, transparent) 3px,
      color-mix(in srgb, var(--bg) 55%, transparent) 4.8px
    );
  }

  .map-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius-xl);
    padding: 14px;
    position: relative;
  }
  .map-stage {
    position: relative;
    overflow: hidden;
    border-radius: var(--radius-md);
    background: var(--bg-subtle);
  }
  .map-svg {
    width: 100%;
    height: auto;
    display: block;
    touch-action: none;
    user-select: none;
    cursor: grab;
  }
  .map-svg.dragging { cursor: grabbing; }
  .map-country {
    cursor: pointer;
    vector-effect: non-scaling-stroke;
    shape-rendering: geometricPrecision;
  }
  .map-overlay-controls {
    position: absolute;
    right: 10px;
    bottom: 10px;
    display: flex;
    gap: 5px;
    z-index: 5;
  }
  .map-overlay-controls .btn {
    background: color-mix(in srgb, var(--bg-card) 94%, transparent);
    backdrop-filter: blur(4px);
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.16);
  }
  .map-hint {
    position: absolute;
    left: 12px;
    bottom: 10px;
    font-size: 0.75rem;
    color: var(--text-tertiary);
    pointer-events: none;
    background: color-mix(in srgb, var(--bg-card) 82%, transparent);
    padding: 3px 8px;
    border-radius: 6px;
  }
  .detail-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border-subtle);
    min-height: 46px;
    font-size: 0.88rem;
    color: var(--text-secondary);
  }
  .detail-bar strong { color: var(--text); }

  .tooltip {
    position: fixed;
    z-index: 50;
    pointer-events: none;
    background: var(--bg-card);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: var(--radius-md);
    padding: 9px 12px;
    font-size: 0.82rem;
    line-height: 1.4;
    max-width: 340px;
    box-shadow: var(--shadow-tip);
    display: none;
  }
  .tooltip-title { font-weight: 600; font-size: 0.88rem; margin-bottom: 3px; }
  .tooltip-meta { color: var(--text-secondary); }

  .grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; }
  @media (max-width: 860px) { .grid-2 { grid-template-columns: 1fr; } }

  .reason-col h3 { margin: 0 0 10px; font-size: 0.98rem; }
  .reason-list {
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    background: var(--bg-card);
    overflow: hidden;
  }
  .reason-item {
    display: grid;
    grid-template-columns: 92px 1fr;
    gap: 12px;
    padding: 12px 14px;
    border-bottom: 1px solid var(--border-subtle);
    font-size: 0.86rem;
  }
  .reason-item:last-child { border-bottom: none; }
  .reason-lead {
    font-weight: 600;
    color: var(--text-tertiary);
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding-top: 2px;
  }
  .reason-title { font-weight: 600; color: var(--text); margin-bottom: 3px; }
  .reason-detail { color: var(--text-secondary); line-height: 1.42; }

  .bars-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .bar-row-head { display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 4px; }
  .bar-row-head span:last-child { font-family: var(--font-mono); font-size: 0.78rem; color: var(--text-secondary); }
  .bar-track { height: 14px; border-radius: 7px; overflow: hidden; display: flex; background: var(--bg-subtle); }
  .bar-seg { height: 100%; }

  .table-wrap {
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    background: var(--bg-card);
    overflow-x: auto;
  }
  table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
  th, td { padding: 9px 12px; text-align: left; border-bottom: 1px solid var(--border-subtle); vertical-align: top; }
  tr:last-child td { border-bottom: none; }
  th { font-weight: 600; color: var(--text-secondary); background: var(--bg-subtle); white-space: nowrap; }
  th.sortable { cursor: pointer; user-select: none; }
  th.sortable:hover { color: var(--text); }
  th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
  tbody tr:hover td { background: var(--bg-subtle); }
  .status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    white-space: nowrap;
    border: 1px solid var(--border);
    background: var(--bg-subtle);
    color: var(--text);
  }
  .status-dot {
    width: 8px;
    height: 8px;
    border-radius: 999px;
    flex-shrink: 0;
  }

  .search-row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 12px; }
  .search-input { width: min(420px, 100%); }

  .link-cards {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 10px;
    margin-bottom: 14px;
  }
  .link-card {
    position: relative;
    display: block;
    text-decoration: none;
    background: color-mix(in srgb, var(--bg-subtle) 55%, var(--bg-card));
    border: 1px solid color-mix(in srgb, var(--border) 88%, var(--text-tertiary));
    border-left: 3px solid color-mix(in srgb, var(--na) 45%, var(--border));
    border-radius: var(--radius-md);
    padding: 12px 32px 12px 14px;
    color: var(--text);
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
    transition: border-color 140ms ease, background 140ms ease, box-shadow 140ms ease, transform 140ms ease;
  }
  .link-card::after {
    content: "\2197";
    position: absolute;
    top: 12px;
    right: 12px;
    font-size: 0.85rem;
    line-height: 1;
    color: var(--text-tertiary);
    transition: color 140ms ease, transform 140ms ease;
  }
  .link-card:hover {
    border-color: color-mix(in srgb, var(--rht) 55%, var(--border));
    border-left-color: var(--rht);
    background: color-mix(in srgb, var(--rht) 5%, var(--bg-card));
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.10);
    transform: translateY(-1px);
  }
  .link-card:hover::after {
    color: var(--rht);
    transform: translate(1px, -1px);
  }
  .link-card-title { font-weight: 600; font-size: 0.88rem; margin-bottom: 3px; line-height: 1.35; }
  .link-card-site { font-size: 0.78rem; color: var(--text-secondary); font-family: var(--font-mono); }

  .callout {
    background: var(--bg-subtle);
    border: 1px solid var(--border);
    border-left: 3px solid var(--rht);
    border-radius: var(--radius-md);
    padding: 12px 16px;
    font-size: 0.86rem;
    color: var(--text-secondary);
    line-height: 1.5;
  }
  .callout strong { color: var(--text); }

  .case-studies-block {
    margin-top: 22px;
    padding-top: 18px;
    border-top: 1px solid var(--border-subtle);
  }
  .case-studies-block h3 {
    margin: 0 0 12px;
    font-size: 1rem;
    font-weight: 600;
    color: var(--text);
  }
  .case-study-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
    gap: 14px;
  }
  .case-study-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-top: 3px solid var(--rht);
    border-radius: var(--radius-lg);
    padding: 15px 16px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
  }
  .case-study-card.is-rtl {
    border-top-color: var(--lht);
  }
  .case-study-head {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    justify-content: space-between;
    gap: 6px;
  }
  .case-study-title {
    font-weight: 700;
    font-size: 0.95rem;
    color: var(--text);
  }
  .case-study-badge {
    font-family: var(--font-mono);
    font-size: 0.74rem;
    font-weight: 600;
    padding: 2px 7px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--rht) 12%, var(--bg-subtle));
    color: var(--rht);
  }
  .case-study-card.is-rtl .case-study-badge {
    background: color-mix(in srgb, var(--lht) 14%, var(--bg-subtle));
    color: var(--lht);
  }
  .case-study-body {
    margin: 0;
    font-size: 0.85rem;
    line-height: 1.52;
    color: var(--text-secondary);
    flex: 1;
  }
  .case-study-footer {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding-top: 8px;
    border-top: 1px solid var(--border-subtle);
    font-size: 0.8rem;
  }
  .case-study-link {
    color: var(--rht);
    text-decoration: none;
    font-weight: 500;
  }
  .case-study-link:hover { text-decoration: underline; }
  .case-study-jump {
    padding: 3px 9px;
    font-size: 0.77rem;
    font-weight: 500;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--bg-subtle);
    color: var(--text);
    cursor: pointer;
    transition: border-color 140ms ease, background 140ms ease;
  }
  .case-study-jump:hover {
    border-color: var(--rht);
    background: color-mix(in srgb, var(--rht) 8%, var(--bg-subtle));
  }

  .takeaways-card {
    background: color-mix(in srgb, var(--rht) 4%, var(--bg-card));
    border: 1px solid var(--border);
    border-left: 4px solid var(--rht);
    border-radius: var(--radius-lg);
    padding: 18px 22px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
  }
  .takeaways-list {
    margin: 0;
    padding: 0 0 0 20px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    font-size: 0.9rem;
    line-height: 1.55;
    color: var(--text-secondary);
  }
  .takeaways-list li::marker { color: var(--rht); }
  .takeaways-list strong { color: var(--text); }
</style>
</head>
<body>
<div class="container">
  <header class="page-header">
    <div>
      <h1>World Traffic Handedness</h1>
      <p class="subtitle">
        In 1850 — decades before automobiles, when roads belonged to horse-drawn carriages, carts, and riders — most of
        the world kept to the left. Today most drives on the right, except for trains, which often never switched. Explore
        211 jurisdictions across an 1850–2026 playable timeline, mainline rail networks, and the 28 road-vs.-rail
        mismatches.
      </p>
    </div>
    <div class="header-actions">
      <a class="btn" href="https://github.com/deeplook/world-traffic-handedness" target="_blank" rel="noopener noreferrer" aria-label="View source on GitHub">
        <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
          <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/>
        </svg>
        <span>GitHub</span>
      </a>
      <button id="themeToggle" class="btn" type="button" aria-label="Toggle light or dark theme">Toggle theme</button>
    </div>
  </header>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span>Global overview</span></button></h2>
    <div class="section-body">
    <p class="prose">
      <strong>In 1850, left-hand road traffic held the global majority</strong> across the 209 road-network jurisdictions
      (110 LHT vs. 99 RHT, alongside 2 Antarctic territories with no public road network). Over the next 176 years, 55
      jurisdictions switched roads from left to right while only 5 switched from right to left, shifting today's map to
      149 RHT (71.3%) vs. 60 LHT (28.7%), with 2 Antarctic territories marked N/A in grey. Mainline railways tell a
      strikingly different story: 27 right-hand-road countries — including France, Switzerland, Italy, Belgium, Portugal,
      Sweden, China, South Korea, and Argentina — still run trains on the left, while Indonesia is the only country in
      the world with left-hand roads and right-hand mainline trains.
    </p>
    <div id="metricsGrid" class="metrics"></div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span>Interactive world map</span></button></h2>
    <div class="section-body">
    <p id="mapCaption" class="caption"></p>

    <div class="controls-bar">
      <div class="controls-group">
        <div id="layerSwitcher" class="segmented" role="tablist" aria-label="Map layer"></div>
        <div id="projSwitcher" class="segmented" role="tablist" aria-label="Map projection"></div>
        <button id="spinBtn" class="btn" type="button" style="display:none;">&#8635; Spin</button>
      </div>
      <div class="controls-group">
        <label for="zoomSelect" style="font-size:0.84rem;color:var(--text-secondary);">Zoom to region</label>
        <select id="zoomSelect" aria-label="Zoom to region">
          <option value="WORLD">World</option>
          <option value="EUROPE">Europe</option>
          <option value="NORTH_AMERICA">North America</option>
          <option value="SOUTH_AMERICA">South America</option>
          <option value="AFRICA">Africa</option>
          <option value="MIDDLE_EAST">Middle East</option>
          <option value="ASIA">Asia</option>
          <option value="OCEANIA">Oceania</option>
          <option value="ANTARCTICA">Antarctica</option>
        </select>
        <button id="resetZoomBtn" class="btn quiet" type="button" style="display:none;">Reset to World</button>
        <label for="regionSelect" style="font-size:0.84rem;color:var(--text-secondary);">Filter region</label>
        <select id="regionSelect" aria-label="Filter by region">
          <option value="ALL">All regions</option>
          <option value="Africa">Africa</option>
          <option value="Americas">Americas</option>
          <option value="Antarctica">Antarctica</option>
          <option value="Asia">Asia</option>
          <option value="Europe">Europe</option>
          <option value="Oceania">Oceania</option>
        </select>
        <button id="resetBtn" class="btn quiet" type="button" style="display:none;">Reset filters</button>
      </div>
    </div>

    <div id="filterPills" class="segmented" style="margin-bottom:4px;"></div>
    <div id="legendBar" class="legend"></div>

    <div class="map-card">
      <div class="map-stage">
        <svg id="worldMap" class="map-svg" viewBox="0 0 960 500" role="img" aria-label="World map of road and rail traffic handedness">
          <defs>
            <radialGradient id="ocean-grad" cx="42%" cy="38%" r="65%">
              <stop offset="0%" stop-color="var(--ocean-center)" />
              <stop offset="100%" stop-color="var(--ocean-edge)" />
            </radialGradient>
            <pattern id="hatch-rht" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="6" height="6" fill="var(--rht)" />
              <line x1="0" y1="0" x2="0" y2="6" stroke="var(--bg)" stroke-width="1.9" stroke-opacity="0.5" />
            </pattern>
            <pattern id="hatch-lht" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="6" height="6" fill="var(--lht)" />
              <line x1="0" y1="0" x2="0" y2="6" stroke="var(--bg)" stroke-width="1.9" stroke-opacity="0.5" />
            </pattern>
            <pattern id="hatch-mixed" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="6" height="6" fill="var(--teal)" />
              <line x1="0" y1="0" x2="0" y2="6" stroke="var(--bg)" stroke-width="1.9" stroke-opacity="0.55" />
            </pattern>
          </defs>
          <g id="viewportGroup">
            <path id="spherePath" fill="url(#ocean-grad)" stroke="var(--border)" stroke-width="1" />
            <path id="graticulePath" fill="none" stroke="var(--border-subtle)" stroke-width="0.6" stroke-opacity="0.7" />
            <g id="polyLayer"></g>
            <g id="pointLayer"></g>
          </g>
        </svg>
        <div id="mapHint" class="map-hint">Scroll to zoom · Drag to pan · Double-click to reset</div>
        <div class="map-overlay-controls">
          <button id="zoomInBtn" class="btn icon-btn" type="button" aria-label="Zoom in">+</button>
          <button id="zoomOutBtn" class="btn icon-btn" type="button" aria-label="Zoom out">&minus;</button>
          <button id="zoomResetOverlayBtn" class="btn icon-btn" type="button" aria-label="Reset view">Reset</button>
        </div>
      </div>
      <div id="detailBar" class="detail-bar"></div>
    </div>

    <div id="timelineBox" class="timeline-box">
      <div class="timeline-top">
        <button id="playBtn" class="btn primary" type="button">&#9654; Play</button>
        <div class="year-readout">
          <span id="yearNum" class="year-num">2026</span>
          <span id="yearTag" class="year-tag">Today</span>
        </div>
        <input id="yearSlider" class="timeline-slider" type="range" min="1850" max="2026" step="1" value="2026" aria-label="Timeline year" />
      </div>
      <div class="timeline-milestones-row">
        <span class="milestones-label">Jump to:</span>
        <div id="milestoneBar" class="milestones"></div>
      </div>
      <div id="timelineSummary" class="timeline-summary" aria-live="polite"></div>
      <div id="timelineStrip" class="timeline-strip"></div>
    </div>

    <div id="railTwistBanner" class="rail-twist-banner">
      <div id="railTwistText" class="rail-twist-text"></div>
      <button id="railTwistBtn" class="rail-twist-btn" type="button"></button>
    </div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span>Why roads switched — and why rail often didn't</span></button></h2>
    <div class="section-body">
    <p class="caption">Historical drivers behind the 60 national road switches and 28 road-vs.-rail mismatches.</p>
    <div class="grid-2">
      <div class="reason-col">
        <h3>Why countries switched roads (60 switches)</h3>
        <div class="reason-list">
          <div class="reason-item">
            <div class="reason-lead">Neighbors</div>
            <div>
              <div class="reason-title">Cross-border harmonization &amp; LHD car fleets</div>
              <div class="reason-detail">Sweden (1967, Dagen H), Iceland (1968), Gibraltar (1929), Belize (1961), Gambia (1965), Bahrain &amp; UAE (1966–67), Sierra Leone (1971), Nigeria (1972), Sudan (1973), Ghana (1974), and Yemen (1977) aligned with neighbouring RHT states.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">War</div>
            <div>
              <div class="reason-title">Imperial collapse, occupation &amp; annexation</div>
              <div class="reason-detail">Post-Austria-Hungary unification (1918–26), WWII German annexation/occupation (Austria 1938, Czechia 1939, Slovakia 1939–41, Hungary 1941), and Indonesian annexation of Timor-Leste (1976, R→L).</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Post-WWII</div>
            <div>
              <div class="reason-title">US influence, vehicle imports &amp; decolonization</div>
              <div class="reason-detail">China, Taiwan, and North &amp; South Korea adopted RHT in 1946 (following the Philippines' post-Battle of Manila switch in 1945–46); Canadian provinces (1920–47), Panama (1943), and Argentina, Paraguay, and Uruguay (1945) harmonized across the Americas.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">WWI</div>
            <div>
              <div class="reason-title">Colonial handovers to LHT Commonwealth rule (R→L)</div>
              <div class="reason-detail">Nauru (1918), Papua New Guinea (1918–20), and Namibia (1920) switched R→L after German colonies passed to Australia and South Africa.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Economics</div>
            <div>
              <div class="reason-title">Used-car markets &amp; political decree</div>
              <div class="reason-detail">Samoa switched R→L in 2009 to import cheaper RHD cars from Australia, New Zealand &amp; Japan; Myanmar's 1970 L→R switch was ordered by military ruler Ne Win.</div>
            </div>
          </div>
        </div>
      </div>

      <div class="reason-col">
        <h3>Why rail often differs from roads (28 mismatches)</h3>
        <div class="reason-list">
          <div class="reason-item">
            <div class="reason-lead">19th c.</div>
            <div>
              <div class="reason-title">British railway engineering exports</div>
              <div class="reason-detail">Early double-track railways in France, Belgium, Italy, Switzerland, Portugal, Argentina, Uruguay, Egypt, and India were built by British engineers using LHT standards — and kept LHT even where roads drove right.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Cost</div>
            <div>
              <div class="reason-title">Prohibitive cost of resignaling vs. road signs</div>
              <div class="reason-detail">Switching roads requires new signs and markings; reversing railways requires rebuilding mechanical/electronic signals, switches, and station platforms. Sweden (1967), Nigeria (1972), and Myanmar (1970) left trains on the left.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Borders</div>
            <div>
              <div class="reason-title">Colonial &amp; border legacies inside single countries</div>
              <div class="reason-detail">Alsace–Moselle in France runs RHT (German-built 1871–1918) while the rest of France runs LHT; Austria gradually converted Austro-Hungarian LHT lines to RHT; Indonesia runs RHT trains built by Dutch engineers alongside LHT roads.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Metros</div>
            <div>
              <div class="reason-title">Urban metros often diverge from national rail</div>
              <div class="reason-detail">Paris Métro, mainland Chinese metros, and non-Korail Seoul Metro lines run RHT while their national mainlines run LHT. Conversely, Madrid and Bilbao Metros still run LHT even though Spain's roads switched to RHT in 1924.</div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="case-studies-block">
      <h3>Three turning points up close</h3>
      <div class="case-study-grid">
        <article class="case-study-card">
          <div class="case-study-head">
            <div class="case-study-title">Sweden, 1967 — <em>Dagen H</em></div>
            <span class="case-study-badge">L→R · 3 Sep 1967</span>
          </div>
          <p class="case-study-body">
            Despite 83% voting to keep left-hand traffic in a 1955 referendum, more than 90% of Swedish cars were
            already left-hand drive and all land neighbours drove on the right. On Sunday, 3 September 1967,
            non-essential traffic stopped nationwide; vehicles halted at 04:50, crossed to the right, and resumed at
            05:00. Crews uncovered roughly 350,000 replaced signs and put over 1,000 new right-door buses into service —
            while Sweden's railways and Stockholm metro stayed on the left.
          </p>
          <div class="case-study-footer">
            <a class="case-study-link" href="https://en.wikipedia.org/wiki/Dagen_H" target="_blank" rel="noopener noreferrer">Wikipedia: Dagen H &#8599;</a>
            <button type="button" class="case-study-jump" data-jump-year="1967">Jump to 1967 on map</button>
          </div>
        </article>

        <article class="case-study-card is-rtl">
          <div class="case-study-head">
            <div class="case-study-title">Okinawa, 1978 — <em>730</em></div>
            <span class="case-study-badge">R→L · 30 Jul 1978</span>
          </div>
          <p class="case-study-body">
            Switched to right-hand traffic under US administration in June 1945, Okinawa returned to Japanese rule in
            1972 yet kept driving on the right for six more years. To unify Japan under one national rule, all
            non-emergency traffic was halted for eight hours overnight on 29–30 July 1978 while crews uncovered
            pre-installed left-hand signs by 06:00. Japan spent roughly $150 million converting 4,200 km of roads,
            replacing about 1,000 buses and 5,000 taxis, and adjusting headlights on 300,000 vehicles.
          </p>
          <div class="case-study-footer">
            <a class="case-study-link" href="https://en.wikipedia.org/wiki/730_(transport)" target="_blank" rel="noopener noreferrer">Wikipedia: 730 (transport) &#8599;</a>
            <button type="button" class="case-study-jump" data-jump-year="1978">Jump to 1978 on map</button>
          </div>
        </article>

        <article class="case-study-card is-rtl">
          <div class="case-study-head">
            <div class="case-study-title">Samoa, 2009 — Back to the left</div>
            <span class="case-study-badge">R→L · 7 Sep 2009</span>
          </div>
          <p class="case-study-body">
            Samoa drove on the right from German colonial rule in 1900, even after New Zealand took over in 1914. At
            06:00 on Monday, 7 September 2009, it switched back to the left so households could import cheaper
            right-hand-drive used vehicles from Australia, New Zealand, and Japan instead of costlier US models.
            Despite protests by roughly 18,000 residents over existing LHD fleets and bus doors, a two-day public
            holiday (7–8 September) and reduced speed limits (35 to 25 mph) eased the transition.
          </p>
          <div class="case-study-footer">
            <a class="case-study-link" href="https://en.wikipedia.org/wiki/Transport_in_Samoa" target="_blank" rel="noopener noreferrer">Wikipedia: Transport in Samoa &#8599;</a>
            <button type="button" class="case-study-jump" data-jump-year="2009">Jump to 2009 on map</button>
          </div>
        </article>
      </div>
    </div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span>Beyond land: shipping and airways</span></button></h2>
    <div class="section-body">
    <p class="caption">Unlike roads and railways, international sea lanes and airspace follow unified global right-hand rules.</p>
    <div class="grid-2">
      <div class="reason-col">
        <h3>Maritime shipping &amp; waterways (globally right-hand)</h3>
        <div class="reason-list">
          <div class="reason-item">
            <div class="reason-lead">COLREGs</div>
            <div>
              <div class="reason-title">Starboard-side channels &amp; port-to-port passing</div>
              <div class="reason-detail">Standardized worldwide under the IMO's 1972 International Regulations for Preventing Collisions at Sea (Rules 9, 10, and 14): vessels keep to the starboard (right) side of narrow channels and traffic separation schemes and pass port-to-port when meeting head-on — even in left-hand-driving countries like the UK and Japan.</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Inland</div>
            <div>
              <div class="reason-title">Rivers &amp; canals keep right on both sides of the Channel</div>
              <div class="reason-detail">Inland waterways follow the same right-hand rule everywhere: Great Britain's River Thames and UK narrowboat canals keep right and pass port-to-port just like continental European waterways under CEVNI rules. Local exceptions reflect currents and tides rather than road handedness — such as the Rhine and Danube's <em>blaue Tafel</em> (blue board) for upstream barges to pass starboard-to-starboard, or rowing crews hugging sheltered banks on the tidal Thames while powered craft keep right in the main fairway.</div>
            </div>
          </div>
        </div>
      </div>

      <div class="reason-col">
        <h3>Aviation &amp; airways (right-hand + vertical separation)</h3>
        <div class="reason-list">
          <div class="reason-item">
            <div class="reason-lead">ICAO</div>
            <div>
              <div class="reason-title">Right-hand avoidance &amp; semicircular cruising levels</div>
              <div class="reason-detail">Under ICAO Annex 2 (Rules of the Air), aircraft approaching head-on both alter course to the right and overtake on the right. Along cruising airways, opposite-direction traffic is separated vertically by the semicircular rule (eastbound at odd thousands of feet, westbound at even thousands).</div>
            </div>
          </div>
          <div class="reason-item">
            <div class="reason-lead">Airports</div>
            <div>
              <div class="reason-title">Right-hand holds, left-hand circuits &amp; port boarding</div>
              <div class="reason-detail">Standard holding patterns use right-hand turns, while standard airport traffic circuits use left-hand turns so the captain in the left seat (and passenger boarding on the left, inherited from the maritime port side) has a clear view of the runway.</div>
            </div>
          </div>
        </div>
      </div>
    </div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span id="regionalHeading">Regional breakdown</span></button></h2>
    <div class="section-body">
    <p class="caption">Adapts automatically to the active map layer and timeline year.</p>
    <div class="grid-2">
      <div id="regionalBars" class="bars-card"></div>
      <div class="table-wrap"><table id="regionalTable"></table></div>
    </div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span id="tableHeading">Country and territory list</span></button></h2>
    <div class="section-body">
    <p class="caption">Synced with the active layer, filters, and region selector. Click any column header to sort; search matches country names, switch years, road reasons, and rail notes.</p>
    <div class="search-row">
      <input id="searchInput" class="search-input" type="text" placeholder="Search country, year, road reason, or rail note (e.g. Alsace, Metro, Dutch, Samoa)…" aria-label="Search countries" />
      <span id="tableCount" style="font-size:0.84rem;color:var(--text-secondary);"></span>
    </div>
    <div class="table-wrap"><table id="countryTable"></table></div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span>Key takeaways</span></button></h2>
    <div class="section-body">
    <div class="takeaways-card">
      <ul class="takeaways-list">
        <li><strong>Right-hand roads lead today:</strong> 149 of 209 road-network jurisdictions (71.3%) drive on the right vs. 60 (28.7%) on the left, mostly concentrated in Commonwealth, island, and former British/Japanese-sphere territories.</li>
        <li><strong>A century-long shift from left to right:</strong> In 1850 left-hand traffic held the majority (110 LHT vs. 99 RHT); since then, 55 jurisdictions switched left-to-right (including Sweden's 1967 <em>Dagen H</em>) while only 5 switched right-to-left.</li>
        <li><strong>Railways often diverge from roads:</strong> 27 right-hand-road countries — including France, Italy, Switzerland, Belgium, Sweden, China, and Argentina — still run mainline trains on the left, whereas Indonesia is the sole left-hand-road country with right-hand mainline rail (and Austria &amp; Spain remain mixed).</li>
        <li><strong>Unmapped road networks stay neutral:</strong> Antarctica and the French Southern and Antarctic Lands have no public road networks and appear in neutral slate grey (<code>N/A</code>) alongside jurisdictions without double-track mainline rail.</li>
      </ul>
    </div>
    </div>
  </section>

  <section class="section">
    <h2><button type="button" class="section-toggle" aria-expanded="true"><span class="section-chevron" aria-hidden="true"><svg width="11" height="11" viewBox="0 0 12 12" fill="currentColor"><path d="M2.2 3.6h7.6L6 9.2Z"/></svg></span><span>References and data sources</span></button></h2>
    <div class="section-body">
    <div class="link-cards">
      <a class="link-card" href="https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic" target="_blank" rel="noopener">
        <div class="link-card-title">Wikipedia — Left- and right-hand traffic (Roads &amp; Rail)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/Dagen_H" target="_blank" rel="noopener noreferrer">
        <div class="link-card-title">Wikipedia — Dagen H (Sweden's 3 September 1967 switch to RHT)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/730_(transport)" target="_blank" rel="noopener noreferrer">
        <div class="link-card-title">Wikipedia — 730 (Okinawa's 30 July 1978 return to LHT)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/Transport_in_Samoa" target="_blank" rel="noopener noreferrer">
        <div class="link-card-title">Wikipedia — Transport in Samoa (7 September 2009 switch to LHT)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/H-dagurinn" target="_blank" rel="noopener noreferrer">
        <div class="link-card-title">Wikipedia — H-dagurinn (Iceland's 26 May 1968 switch to RHT)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/Double-track_railway#Handedness" target="_blank" rel="noopener">
        <div class="link-card-title">Wikipedia — Double-track railway (Handedness)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/List_of_countries_by_rail_transport_network_size" target="_blank" rel="noopener">
        <div class="link-card-title">Wikipedia — List of countries by rail transport network size</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json" target="_blank" rel="noopener">
        <div class="link-card-title">Natural Earth 110m World Countries TopoJSON (world-atlas@2)</div>
        <div class="link-card-site">cdn.jsdelivr.net</div>
      </a>
      <a class="link-card" href="https://raw.githubusercontent.com/google/dspl/master/samples/google/canonical/countries.csv" target="_blank" rel="noopener">
        <div class="link-card-title">Google DSPL Canonical ISO 3166-1 Country Centroids</div>
        <div class="link-card-site">github.com/google/dspl</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/International_Regulations_for_Preventing_Collisions_at_Sea" target="_blank" rel="noopener">
        <div class="link-card-title">Wikipedia — International Regulations for Preventing Collisions at Sea (IMO COLREGs)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://en.wikipedia.org/wiki/Flight_level" target="_blank" rel="noopener">
        <div class="link-card-title">Wikipedia — Flight level (ICAO semicircular cruising-level rule)</div>
        <div class="link-card-site">en.wikipedia.org</div>
      </a>
      <a class="link-card" href="https://d3js.org/d3-geo" target="_blank" rel="noopener">
        <div class="link-card-title">D3-geo — Geographic Projections &amp; Spherical Geometry (bundled inline)</div>
        <div class="link-card-site">d3js.org</div>
      </a>
    </div>
    <div class="callout">
      <strong>Methodology:</strong> This standalone page embeds the full Natural Earth 110m TopoJSON (all 177
      polygons, including Antarctica and the French Southern and Antarctic Lands) plus 34 verified ISO-centroid
      circular markers (211 total, covering all 195 UN-recognized sovereign countries and 16 territories), projected
      live in the browser
      with bundled offline <code>d3-geo</code> (Natural Earth I, Equal Earth, and 3D Orthographic Globe) and
      <code>topojson-client</code>. Rail handedness reflects national double-track mainline railways: jurisdictions
      with no railway or only short single-track/industrial spurs are marked "No mainline / single-track", while
      Austria and Spain are marked "Mixed". Multi-switch road timelines (Timor-Leste, Uruguay) flip at each recorded
      year; multi-year transitions (Canada 1920–47, Austria 1921–38) flip at completion with the full span noted.
      The 1850 baseline back-projects each jurisdiction's earliest documented pre-switch or colonial-era convention,
      since many regions (including much of sub-Saharan Africa) had no formal codified road-traffic statute in 1850.
    </div>
    </div>
  </section>

  <footer style="margin-top:8px;padding-top:14px;border-top:1px solid var(--border-subtle);font-size:0.8rem;color:var(--text-tertiary);">
    Created with Grok Bot · December 21, 2026
  </footer>
</div>

<div id="tooltip" class="tooltip" role="status" aria-live="polite"></div>

<script>
__VENDOR_JS__
</script>
<script>
(function () {
  "use strict";

  const W = 960;
  const H = 500;
  const REGIONS = ["Africa", "Americas", "Antarctica", "Asia", "Europe", "Oceania"];
  const SIDES = ["RHT", "LHT", "NA"];
  const CATEGORIES = ["rht", "rht_switched", "lht", "lht_switched", "na"];
  const RAIL_SIDES = ["rht", "lht", "mixed", "none"];
  const MIN_YEAR = 1850;
  const MAX_YEAR = 2026;
  const MILESTONES = [
    { year: 1850, label: "1850 Baseline", note: "Left-hand traffic holds the global majority (110 LHT vs. 99 RHT) before Finland (1858) and Belgium (1899) begin the modern wave of L→R switches." },
    { year: 1928, label: "1928 Portugal & Brazil", note: "Seven jurisdictions — Portugal, Brazil, and five Portuguese territories — switch L→R in 1928, the largest single-year wave on the map." },
    { year: 1938, label: "1938 Austria", note: "Austria completes its gradual 1921–38 L→R transition after annexation by Germany, kicking off Central Europe's 1938–41 realignment (Czechia 1939, Hungary & Slovakia 1941)." },
    { year: 1945, label: "1945 Southern Cone", note: "Argentina (10 June), Paraguay, and Uruguay (2 September) switch L→R in 1945 to harmonize road traffic across the Americas." },
    { year: 1946, label: "1946 China & Korea", note: "Post-WWII wave across East Asia: China (1 January), South Korea (1 April), North Korea, Taiwan, and the Philippines (following its 1945 Battle of Manila order) adopt RHT." },
    { year: 1967, label: "1967 Sweden (Dagen H)", note: "At 05:00 on 3 September 1967, Sweden switches L→R in Dagen H (joined by Bahrain in 1967), while Swedish railways and the Stockholm metro stay on the left." },
    { year: 2009, label: "2009 Samoa", note: "At 06:00 on 7 September 2009, Samoa switches R→L to import cheaper right-hand-drive used cars from Australia, New Zealand, and Japan — the most recent national switch." },
    { year: 2026, label: "2026 Today", note: "149 RHT (71.3%) vs. 60 LHT (28.7%) across 209 road jurisdictions, plus 2 Antarctic territories in neutral grey." }
  ];
  const RAIL_MILESTONES = [
    { year: 1850, label: "1850 Baseline", note: "Early double-track railways built by British engineers spread left-hand rail across Europe, South America, and Asia." },
    { year: 1900, label: "1900 Mainlines", note: "Most national double-track rail networks are locked into their original handedness by signaling and station layouts." },
    { year: 1946, label: "1946 Post-WWII", note: "China and South Korea switch roads to the right while keeping mainline railways on the left." },
    { year: 1967, label: "1967 Sweden", note: "Sweden switches road traffic to the right in Dagen H, but leaves national railways and the Stockholm metro on the left." },
    { year: 2010, label: "2010 Philippines", note: "The Philippines becomes one of the rare modern cases of a national railway switching sides (L→R) to match its roads." },
    { year: 2026, label: "2026 Today", note: "83 RHT · 53 LHT · 2 mixed (Austria, Spain) · 73 no double-track mainline." }
  ];

  // Region presets: target lon/lat center + flat zoom + globe zoom
  const REGION_PRESETS = {
    WORLD:         { label: "World",         lon: 10,   lat: 15,  flatK: 1.0,  globeK: 1.0 },
    EUROPE:        { label: "Europe",        lon: 12,   lat: 52,  flatK: 3.4,  globeK: 2.35 },
    NORTH_AMERICA: { label: "North America", lon: -98,  lat: 42,  flatK: 2.1,  globeK: 1.65 },
    SOUTH_AMERICA: { label: "South America", lon: -60,  lat: -20, flatK: 1.95, globeK: 1.65 },
    AFRICA:        { label: "Africa",        lon: 20,   lat: 2,   flatK: 1.85, globeK: 1.55 },
    MIDDLE_EAST:   { label: "Middle East",   lon: 44,   lat: 27,  flatK: 3.7,  globeK: 2.5 },
    ASIA:          { label: "Asia",          lon: 102,  lat: 24,  flatK: 2.05, globeK: 1.65 },
    OCEANIA:       { label: "Oceania",       lon: 142,  lat: -22, flatK: 2.2,  globeK: 1.85 },
    ANTARCTICA:    { label: "Antarctica",    lon: 0,    lat: -82, flatK: 2.0,  globeK: 1.45 }
  };

  const TOPOLOGY = __TOPO_JSON__;
  const RAW_COUNTRIES = __DATA_JSON__;

  // Decode 177 GeoJSON country features via bundled topojson-client
  const GEO_FEATURES = topojson.feature(TOPOLOGY, TOPOLOGY.objects.countries).features;
  const FEATURE_BY_ID = new Map();
  GEO_FEATURES.forEach(function (f) {
    const cid = (f.properties && f.properties.cid) || f.id;
    FEATURE_BY_ID.set(String(cid), f);
  });

  const GRATICULE = d3.geoGraticule().step([30, 30])();
  const SPHERE = { type: "Sphere" };

  const COUNTRIES = RAW_COUNTRIES.map(function (t) {
    const category2026 = CATEGORIES[t[4]];
    const roadSideNow = category2026 === "na" ? "NA" : (category2026 === "lht" || category2026 === "lht_switched") ? "LHT" : "RHT";
    const railInitialSide = RAIL_SIDES[t[5]];
    const events = t[10].map(function (ev) { return { year: ev[0], toSide: ev[1] === 1 ? "LHT" : "RHT" }; });
    const railEvents = t[11].map(function (rev) { return { year: rev[0], toSide: RAIL_SIDES[rev[1]], reason: rev[2] }; });
    const isPoint = t[2] === 1;
    return {
      id: t[0],
      name: t[1],
      kind: isPoint ? "point" : "poly",
      sideStart: SIDES[t[3]] || "RHT",
      roadSideNow: roadSideNow,
      category2026: category2026,
      railInitialSide: railInitialSide,
      railEvents: railEvents,
      region: REGIONS[t[6]],
      switchYear: t[7],
      switchReason: t[8],
      railNote: t[9],
      events: events,
      lon: isPoint ? t[12][0] : 0,
      lat: isPoint ? t[12][1] : 0,
      feature: isPoint ? null : FEATURE_BY_ID.get(String(t[0])) || null
    };
  });

  const state = {
    layer: "ROADS",
    proj: "NATURAL_EARTH", // NATURAL_EARTH | EQUAL_EARTH | GLOBE
    year: MAX_YEAR,
    isPlaying: false,
    timerId: null,
    roadFilter: "ALL",
    railFilter: "ALL",
    compareFilter: "ALL",
    regionFilter: "ALL",
    zoomRegion: "WORLD",
    search: "",
    hoveredId: null,
    pinnedId: null,
    sortCol: 0,
    sortAsc: true,
    // Flat pan/zoom transform
    flatK: 1,
    flatTx: 0,
    flatTy: 0,
    // 3D Globe rotation [lambda, phi] and zoom
    globeRot: [-10, -15],
    globeK: 1,
    spinning: false,
    spinRaf: null,
    animRaf: null
  };

  function esc(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function evaluateAtYear(c, year) {
    let side = c.sideStart;
    let lastDir = null;
    let eventNow = null;
    for (let i = 0; i < c.events.length; i++) {
      const ev = c.events[i];
      if (ev.year <= year) {
        lastDir = ev.toSide === "RHT" ? "L→R" : "R→L";
        side = ev.toSide;
        if (ev.year === year) eventNow = ev;
      }
    }
    let rail = c.railInitialSide;
    let railSwitched = false;
    let railEventNow = null;
    for (let j = 0; j < c.railEvents.length; j++) {
      const rev = c.railEvents[j];
      if (rev.year <= year) {
        rail = rev.toSide;
        railSwitched = true;
        if (rev.year === year) railEventNow = rev;
      }
    }
    let compareAtYear = "none";
    if (rail === "mixed") compareAtYear = "mixed";
    else if (rail === "rht" && side === "RHT") compareAtYear = "both_rht";
    else if (rail === "lht" && side === "LHT") compareAtYear = "both_lht";
    else if (rail === "lht" && side === "RHT") compareAtYear = "road_r_rail_l";
    else if (rail === "rht" && side === "LHT") compareAtYear = "road_l_rail_r";

    return Object.assign({}, c, {
      sideAtYear: side,
      switchedByYear: lastDir !== null,
      switchDirByYear: lastDir,
      switchingNow: eventNow !== null,
      eventNow: eventNow,
      railAtYear: rail,
      railSwitchedByYear: railSwitched,
      railSwitchingNow: railEventNow !== null,
      railEventNow: railEventNow,
      compareAtYear: compareAtYear
    });
  }

  function formatRoadLabel(side) {
    if (side === "RHT") return "Right-hand (RHT)";
    if (side === "LHT") return "Left-hand (LHT)";
    return "N/A (no public roads)";
  }

  function formatRoadHistory(c) {
    if (c.sideAtYear === "NA") {
      return c.switchReason || "No public road network";
    }
    if (c.switchedByYear && c.switchDirByYear) {
      const yr = c.switchYear ? " (" + c.switchYear + ")" : "";
      return c.switchReason ? c.switchDirByYear + yr + " — " + c.switchReason : c.switchDirByYear + yr;
    }
    if (c.events.length > 0) {
      const nextEv = c.events[0];
      const nextDir = nextEv.toSide === "RHT" ? "L→R" : "R→L";
      return "Not yet switched (later " + nextDir + " in " + (c.switchYear || nextEv.year) + ")";
    }
    if (c.switchReason) return "No national switch — " + c.switchReason;
    return "No national switch";
  }

  function formatRailLabel(side) {
    if (side === "rht") return "Right-hand (RHT)";
    if (side === "lht") return "Left-hand (LHT)";
    if (side === "mixed") return "Mixed mainline";
    return "No mainline / single-track";
  }

  function formatCompareLabel(st) {
    if (st === "road_r_rail_l") return "Mismatch: Road RHT / Rail LHT";
    if (st === "road_l_rail_r") return "Mismatch: Road LHT / Rail RHT";
    if (st === "both_rht") return "Match: Both Right-hand";
    if (st === "both_lht") return "Match: Both Left-hand";
    if (st === "mixed") return "Mixed mainline rail";
    return "N/A / No mainline rail";
  }

  function getCountryFill(c) {
    if (state.layer === "ROADS") {
      if (c.sideAtYear === "NA") return "var(--na)";
      if (c.sideAtYear === "RHT") return c.switchedByYear ? "url(#hatch-rht)" : "var(--rht)";
      return c.switchedByYear ? "url(#hatch-lht)" : "var(--lht)";
    }
    if (state.layer === "RAIL") {
      if (c.railAtYear === "rht") return c.railSwitchedByYear ? "url(#hatch-rht)" : "var(--rht)";
      if (c.railAtYear === "lht") return c.railSwitchedByYear ? "url(#hatch-lht)" : "var(--lht)";
      if (c.railAtYear === "mixed") return "var(--teal)";
      return "var(--na)";
    }
    if (c.compareAtYear === "road_r_rail_l") return "var(--mismatch)";
    if (c.compareAtYear === "road_l_rail_r") return "var(--teal)";
    if (c.compareAtYear === "both_rht") return "var(--rht)";
    if (c.compareAtYear === "both_lht") return "var(--lht)";
    if (c.compareAtYear === "mixed") return "url(#hatch-mixed)";
    return "var(--na)";
  }

  function legendSwatch(variant, hatched) {
    return (
      '<span class="legend-swatch swatch-' + variant + (hatched ? " hatched" : "") + '" aria-hidden="true"></span>'
    );
  }

  // DOM refs
  const themeToggle = document.getElementById("themeToggle");
  const metricsGrid = document.getElementById("metricsGrid");
  const mapCaption = document.getElementById("mapCaption");
  const layerSwitcher = document.getElementById("layerSwitcher");
  const projSwitcher = document.getElementById("projSwitcher");
  const spinBtn = document.getElementById("spinBtn");
  const zoomSelect = document.getElementById("zoomSelect");
  const resetZoomBtn = document.getElementById("resetZoomBtn");
  const regionSelect = document.getElementById("regionSelect");
  const resetBtn = document.getElementById("resetBtn");
  const timelineBox = document.getElementById("timelineBox");
  const playBtn = document.getElementById("playBtn");
  const yearNum = document.getElementById("yearNum");
  const yearTag = document.getElementById("yearTag");
  const yearSlider = document.getElementById("yearSlider");
  const milestoneBar = document.getElementById("milestoneBar");
  const timelineSummary = document.getElementById("timelineSummary");
  const timelineStrip = document.getElementById("timelineStrip");
  const railTwistBanner = document.getElementById("railTwistBanner");
  const railTwistText = document.getElementById("railTwistText");
  const railTwistBtn = document.getElementById("railTwistBtn");
  const filterPills = document.getElementById("filterPills");
  const legendBar = document.getElementById("legendBar");
  const worldMap = document.getElementById("worldMap");
  const viewportGroup = document.getElementById("viewportGroup");
  const spherePath = document.getElementById("spherePath");
  const graticulePath = document.getElementById("graticulePath");
  const polyLayer = document.getElementById("polyLayer");
  const pointLayer = document.getElementById("pointLayer");
  const mapHint = document.getElementById("mapHint");
  const zoomInBtn = document.getElementById("zoomInBtn");
  const zoomOutBtn = document.getElementById("zoomOutBtn");
  const zoomResetOverlayBtn = document.getElementById("zoomResetOverlayBtn");
  const detailBar = document.getElementById("detailBar");
  const regionalHeading = document.getElementById("regionalHeading");
  const regionalBars = document.getElementById("regionalBars");
  const regionalTable = document.getElementById("regionalTable");
  const tableHeading = document.getElementById("tableHeading");
  const searchInput = document.getElementById("searchInput");
  const tableCount = document.getElementById("tableCount");
  const countryTable = document.getElementById("countryTable");
  const tooltip = document.getElementById("tooltip");

  // Create reusable SVG nodes once
  const SVG_NS = "http://www.w3.org/2000/svg";
  const pathNodes = new Map();
  const pointNodes = new Map();

  COUNTRIES.forEach(function (c) {
    if (c.kind === "poly") {
      const p = document.createElementNS(SVG_NS, "path");
      p.setAttribute("stroke-linejoin", "round");
      p.setAttribute("stroke-linecap", "round");
      p.setAttribute("vector-effect", "non-scaling-stroke");
      p.setAttribute("class", "map-country");
      p.dataset.id = c.id;
      polyLayer.appendChild(p);
      pathNodes.set(c.id, p);
    } else {
      const g = document.createElementNS(SVG_NS, "g");
      g.setAttribute("class", "map-country");
      g.dataset.id = c.id;

      const ring = document.createElementNS(SVG_NS, "circle");
      ring.setAttribute("fill", "none");
      ring.setAttribute("stroke", "var(--country-border)");
      ring.setAttribute("vector-effect", "non-scaling-stroke");
      ring.style.display = "none";

      const hit = document.createElementNS(SVG_NS, "circle");
      hit.setAttribute("fill", "transparent");

      const dot = document.createElementNS(SVG_NS, "circle");
      dot.setAttribute("vector-effect", "non-scaling-stroke");

      g.appendChild(ring);
      g.appendChild(hit);
      g.appendChild(dot);
      pointLayer.appendChild(g);
      pointNodes.set(c.id, { g: g, ring: ring, hit: hit, dot: dot });
    }
  });

  // Projection builders (via bundled d3-geo)
  const BASE_GLOBE_R = 230;
  function getActiveProjection() {
    if (state.proj === "EQUAL_EARTH") {
      return d3.geoEqualEarth().fitExtent([[14, 14], [W - 14, H - 14]], SPHERE);
    }
    if (state.proj === "GLOBE") {
      return d3.geoOrthographic()
        .translate([W / 2, H / 2])
        .scale(BASE_GLOBE_R * state.globeK)
        .rotate([state.globeRot[0], state.globeRot[1], 0])
        .clipAngle(90);
    }
    return d3.geoNaturalEarth1().fitExtent([[14, 14], [W - 14, H - 14]], SPHERE);
  }

  let currentEvaluated = [];
  let currentMatchingIds = new Set();
  let lastEvaluatedMap = new Map();
  let lastProjectedMode = "";

  function stopSpin() {
    state.spinning = false;
    if (state.spinRaf !== null) { cancelAnimationFrame(state.spinRaf); state.spinRaf = null; }
    spinBtn.classList.remove("primary");
  }

  function startSpin() {
    stopAnim();
    state.spinning = true;
    spinBtn.classList.add("primary");
    let lastTs = performance.now();
    function tick(now) {
      if (!state.spinning || state.proj !== "GLOBE") { stopSpin(); return; }
      const dt = Math.min(50, now - lastTs);
      lastTs = now;
      state.globeRot[0] = ((state.globeRot[0] + dt * 0.014 + 540) % 360) - 180;
      projectGeometry();
      state.spinRaf = requestAnimationFrame(tick);
    }
    state.spinRaf = requestAnimationFrame(tick);
  }

  function stopAnim() {
    if (state.animRaf !== null) { cancelAnimationFrame(state.animRaf); state.animRaf = null; }
  }

  function clampFlatPan() {
    if (state.flatK <= 1.001) { state.flatK = 1; state.flatTx = 0; state.flatTy = 0; return; }
    const minTx = W - W * state.flatK;
    const minTy = H - H * state.flatK;
    state.flatTx = Math.max(minTx, Math.min(0, state.flatTx));
    state.flatTy = Math.max(minTy, Math.min(0, state.flatTy));
  }

  function applyZoomPatterns(z) {
    const step = (6 / z).toFixed(3);
    const sw = (1.9 / z).toFixed(3);
    ["hatch-rht", "hatch-lht", "hatch-mixed"].forEach(function (pid) {
      const pat = document.getElementById(pid);
      if (!pat) return;
      pat.setAttribute("width", step);
      pat.setAttribute("height", step);
      const rect = pat.querySelector("rect");
      if (rect) { rect.setAttribute("width", step); rect.setAttribute("height", step); }
      const line = pat.querySelector("line");
      if (line) { line.setAttribute("y2", step); line.setAttribute("stroke-width", sw); }
    });
  }

  // Re-project SVG paths & point markers using d3-geo
  function projectGeometry() {
    const projection = getActiveProjection();
    const pathGen = d3.geoPath(projection);
    const isGlobe = state.proj === "GLOBE";
    const z = isGlobe ? state.globeK : state.flatK;

    if (isGlobe) {
      viewportGroup.removeAttribute("transform");
    } else {
      clampFlatPan();
      viewportGroup.setAttribute("transform", "translate(" + state.flatTx.toFixed(2) + "," + state.flatTy.toFixed(2) + ") scale(" + state.flatK.toFixed(4) + ")");
    }

    spherePath.setAttribute("d", pathGen(SPHERE) || "");
    spherePath.setAttribute("stroke-width", (1.0 / (isGlobe ? 1 : z)).toFixed(3));
    graticulePath.setAttribute("d", pathGen(GRATICULE) || "");
    graticulePath.setAttribute("stroke-width", (0.6 / (isGlobe ? 1 : z)).toFixed(3));

    const needsPaths = isGlobe || lastProjectedMode !== state.proj;
    if (needsPaths) {
      COUNTRIES.forEach(function (c) {
        if (c.kind === "poly" && c.feature) {
          const node = pathNodes.get(c.id);
          const d = pathGen(c.feature);
          if (d) {
            node.setAttribute("d", d);
            node.style.display = "inline";
          } else {
            node.style.display = "none";
          }
        }
      });
      lastProjectedMode = state.proj;
    }

    // Update 34 microstate circular markers (hide far hemisphere on 3D Globe)
    const centerLonLat = isGlobe ? [-state.globeRot[0], -state.globeRot[1]] : null;
    COUNTRIES.forEach(function (c) {
      if (c.kind !== "point") return;
      const entry = pointNodes.get(c.id);
      if (isGlobe && d3.geoDistance([c.lon, c.lat], centerLonLat) > Math.PI / 2 - 0.02) {
        entry.g.style.display = "none";
        return;
      }
      const pt = projection([c.lon, c.lat]);
      if (!pt || !Number.isFinite(pt[0]) || !Number.isFinite(pt[1])) {
        entry.g.style.display = "none";
        return;
      }
      entry.g.style.display = "inline";
      const sx = pt[0].toFixed(2);
      const sy = pt[1].toFixed(2);
      entry.ring.setAttribute("cx", sx); entry.ring.setAttribute("cy", sy);
      entry.hit.setAttribute("cx", sx);  entry.hit.setAttribute("cy", sy);
      entry.dot.setAttribute("cx", sx);  entry.dot.setAttribute("cy", sy);
    });

    // Update zoom-scaled patterns & strokes
    const strokeScale = isGlobe ? 1 : z;
    applyZoomPatterns(strokeScale);
    styleMapFeatures(strokeScale);
    updateZoomControlsUI();
  }

  function styleMapFeatures(strokeScale) {
    const raisedPolys = [];
    currentEvaluated.forEach(function (c) {
      const isMatch = currentMatchingIds.has(c.id);
      const isHover = state.hoveredId === c.id;
      const isPin = state.pinnedId === c.id;
      const hlNow = state.layer === "ROADS" ? c.switchingNow : state.layer === "RAIL" ? c.railSwitchingNow : (c.switchingNow || c.railSwitchingNow);
      const fill = isMatch ? getCountryFill(c) : "var(--dim)";
      const stroke = "var(--country-border)";
      const strokeOpacity = (hlNow || isHover || isPin || isMatch) ? "1" : "0.35";

      if (c.kind === "poly") {
        const node = pathNodes.get(c.id);
        node.setAttribute("fill", fill);
        node.setAttribute("fill-opacity", isMatch ? (isHover || isPin || hlNow ? "1" : "0.94") : "0.22");
        node.setAttribute("stroke", stroke);
        node.setAttribute("stroke-opacity", strokeOpacity);
        const baseSw = hlNow ? 2.1 : (isHover || isPin ? 1.7 : 0.6);
        node.setAttribute("stroke-width", baseSw.toFixed(2));
        if (hlNow || isHover || isPin) raisedPolys.push(node);
      } else {
        const entry = pointNodes.get(c.id);
        const hitR = (7.5 / strokeScale).toFixed(2);
        const dotR = ((isHover || isPin ? 4.8 : 3.8) / strokeScale).toFixed(2);
        const baseSw = hlNow ? 2.0 : (isHover || isPin ? 1.6 : 0.85);
        entry.ring.style.display = (hlNow && isMatch) ? "inline" : "none";
        entry.ring.setAttribute("r", hitR);
        entry.ring.setAttribute("stroke", stroke);
        entry.ring.setAttribute("stroke-width", "1.6");
        entry.hit.setAttribute("r", hitR);
        entry.dot.setAttribute("r", dotR);
        entry.dot.setAttribute("fill", fill);
        entry.dot.setAttribute("fill-opacity", isMatch ? "1" : "0.22");
        entry.dot.setAttribute("stroke", stroke);
        entry.dot.setAttribute("stroke-opacity", strokeOpacity);
        entry.dot.setAttribute("stroke-width", baseSw.toFixed(2));
      }
    });
    raisedPolys.forEach(function (node) {
      polyLayer.appendChild(node);
    });
  }

  function updateZoomControlsUI() {
    const isZoomed = state.proj === "GLOBE" ? (state.globeK > 1.02 || state.zoomRegion !== "WORLD") : (state.flatK > 1.02 || state.zoomRegion !== "WORLD");
    resetZoomBtn.style.display = isZoomed ? "inline-flex" : "none";
    spinBtn.style.display = state.proj === "GLOBE" ? "inline-flex" : "none";
    mapHint.textContent = state.proj === "GLOBE"
      ? "Drag to spin 3D globe · Scroll to zoom · Double-click to reset"
      : "Scroll to zoom · Drag to pan · Double-click to reset";
  }

  function animateToRegion(key) {
    stopSpin();
    stopAnim();
    state.zoomRegion = key;
    zoomSelect.value = key;
    const preset = REGION_PRESETS[key] || REGION_PRESETS.WORLD;

    if (state.proj === "GLOBE") {
      const startLon = state.globeRot[0];
      const startLat = state.globeRot[1];
      const startK = state.globeK;
      const targetLon = -preset.lon;
      const targetLat = -preset.lat;
      const targetK = preset.globeK;
      // Shortest angular path for longitude
      let dLon = ((targetLon - startLon + 540) % 360) - 180;
      const t0 = performance.now();
      const dur = 480;
      function step(now) {
        const u = Math.min(1, (now - t0) / dur);
        const e = 1 - Math.pow(1 - u, 3);
        state.globeRot = [startLon + dLon * e, startLat + (targetLat - startLat) * e];
        state.globeK = startK + (targetK - startK) * e;
        projectGeometry();
        if (u < 1) state.animRaf = requestAnimationFrame(step);
        else state.animRaf = null;
      }
      state.animRaf = requestAnimationFrame(step);
    } else {
      const proj = getActiveProjection();
      const pt = key === "WORLD" ? [W / 2, H / 2] : (proj([preset.lon, preset.lat]) || [W / 2, H / 2]);
      const targetK = preset.flatK;
      const targetTx = key === "WORLD" ? 0 : (W / 2 - pt[0] * targetK);
      const targetTy = key === "WORLD" ? 0 : (H / 2 - pt[1] * targetK);
      const startK = state.flatK, startTx = state.flatTx, startTy = state.flatTy;
      const t0 = performance.now();
      const dur = 360;
      function stepFlat(now) {
        const u = Math.min(1, (now - t0) / dur);
        const e = 1 - Math.pow(1 - u, 3);
        state.flatK = startK + (targetK - startK) * e;
        state.flatTx = startTx + (targetTx - startTx) * e;
        state.flatTy = startTy + (targetTy - startTy) * e;
        projectGeometry();
        if (u < 1) state.animRaf = requestAnimationFrame(stepFlat);
        else state.animRaf = null;
      }
      state.animRaf = requestAnimationFrame(stepFlat);
    }
  }

  function zoomByFactor(factor, clientX, clientY) {
    stopAnim();
    if (state.proj === "GLOBE") {
      state.globeK = Math.max(0.85, Math.min(4.2, state.globeK * factor));
      projectGeometry();
      return;
    }
    const rect = worldMap.getBoundingClientRect();
    const sx = clientX !== undefined ? ((clientX - rect.left) / rect.width) * W : W / 2;
    const sy = clientY !== undefined ? ((clientY - rect.top) / rect.height) * H : H / 2;
    const oldK = state.flatK;
    const newK = Math.max(1, Math.min(8, oldK * factor));
    const wx = (sx - state.flatTx) / oldK;
    const wy = (sy - state.flatTy) / oldK;
    state.flatK = newK;
    state.flatTx = sx - wx * newK;
    state.flatTy = sy - wy * newK;
    projectGeometry();
  }

  // Pointer drag (spin globe or pan flat map) + wheel zoom
  let dragActive = false;
  let dragMoved = false;
  let dragStartX = 0, dragStartY = 0;
  let dragOrigRot = [0, 0];
  let dragOrigTx = 0, dragOrigTy = 0;

  worldMap.addEventListener("pointerdown", function (e) {
    if (e.button !== 0) return;
    stopSpin();
    stopAnim();
    dragActive = true;
    dragMoved = false;
    dragStartX = e.clientX;
    dragStartY = e.clientY;
    dragOrigRot = [state.globeRot[0], state.globeRot[1]];
    dragOrigTx = state.flatTx;
    dragOrigTy = state.flatTy;
    worldMap.classList.add("dragging");
  });

  window.addEventListener("pointermove", function (e) {
    if (!dragActive) return;
    const dx = e.clientX - dragStartX;
    const dy = e.clientY - dragStartY;
    if (Math.hypot(dx, dy) > 4) dragMoved = true;
    if (!dragMoved) return;
    tooltip.style.display = "none";

    if (state.proj === "GLOBE") {
      const sens = 0.28 / state.globeK;
      state.globeRot = [
        ((dragOrigRot[0] + dx * sens + 540) % 360) - 180,
        Math.max(-80, Math.min(80, dragOrigRot[1] - dy * sens))
      ];
      projectGeometry();
    } else if (state.flatK > 1.001) {
      const rect = worldMap.getBoundingClientRect();
      state.flatTx = dragOrigTx + (dx / rect.width) * W;
      state.flatTy = dragOrigTy + (dy / rect.height) * H;
      projectGeometry();
    }
  });

  window.addEventListener("pointerup", function () {
    if (!dragActive) return;
    dragActive = false;
    worldMap.classList.remove("dragging");
  });

  worldMap.addEventListener("wheel", function (e) {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
    zoomByFactor(factor, e.clientX, e.clientY);
  }, { passive: false });

  worldMap.addEventListener("dblclick", function () {
    animateToRegion("WORLD");
  });

  zoomInBtn.addEventListener("click", function () { zoomByFactor(1.35); });
  zoomOutBtn.addEventListener("click", function () { zoomByFactor(1 / 1.35); });
  zoomResetOverlayBtn.addEventListener("click", function () { animateToRegion("WORLD"); });
  resetZoomBtn.addEventListener("click", function () { animateToRegion("WORLD"); });
  zoomSelect.addEventListener("change", function () { animateToRegion(zoomSelect.value); });
  spinBtn.addEventListener("click", function () {
    if (state.spinning) stopSpin();
    else startSpin();
  });

  // Theme toggle
  function updateThemeLabel() {
    const cur = document.documentElement.getAttribute("data-theme");
    const isDark = cur === "dark" || (!cur && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
    themeToggle.textContent = isDark ? "Light mode" : "Dark mode";
  }
  themeToggle.addEventListener("click", function () {
    const cur = document.documentElement.getAttribute("data-theme");
    const isDark = cur === "dark" || (!cur && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.setAttribute("data-theme", isDark ? "light" : "dark");
    updateThemeLabel();
  });
  updateThemeLabel();

  // Timeline playback
  function stopPlayback() {
    if (state.timerId !== null) { clearInterval(state.timerId); state.timerId = null; }
    state.isPlaying = false;
  }
  function startPlayback() {
    if (state.year >= MAX_YEAR) state.year = MIN_YEAR;
    state.isPlaying = true;
    state.timerId = setInterval(function () {
      if (state.year >= MAX_YEAR) { stopPlayback(); render(); return; }
      state.year += 1;
      render();
    }, 135);
    render();
  }
  playBtn.addEventListener("click", function () {
    if (state.isPlaying) { stopPlayback(); render(); }
    else startPlayback();
  });
  yearSlider.addEventListener("input", function () {
    stopPlayback();
    state.year = Number(yearSlider.value);
    render();
  });
  regionSelect.addEventListener("change", function () { state.regionFilter = regionSelect.value; render(); });
  searchInput.addEventListener("input", function () { state.search = searchInput.value; render(); });
  resetBtn.addEventListener("click", function () {
    state.roadFilter = "ALL";
    state.railFilter = "ALL";
    state.compareFilter = "ALL";
    state.regionFilter = "ALL";
    state.search = "";
    state.pinnedId = null;
    regionSelect.value = "ALL";
    searchInput.value = "";
    render();
  });

  // Hover & click tooltips
  function showTooltip(c, clientX, clientY) {
    tooltip.innerHTML =
      '<div class="tooltip-title">' + esc(c.name) + ' <span class="tooltip-meta">(' + esc(c.region) + ")</span></div>" +
      '<div><strong>Road (' + state.year + "):</strong> " + esc(formatRoadLabel(c.sideAtYear)) + "</div>" +
      '<div class="tooltip-meta">' + esc(formatRoadHistory(c)) + "</div>" +
      '<div style="margin-top:4px;"><strong>Rail (' + state.year + "):</strong> " + esc(formatRailLabel(c.railAtYear)) + "</div>" +
      (c.railNote ? '<div class="tooltip-meta">' + esc(c.railNote) + "</div>" : "");
    tooltip.style.display = "block";
    const pad = 14;
    const rect = tooltip.getBoundingClientRect();
    let left = clientX + pad;
    let top = clientY + pad;
    if (left + rect.width > window.innerWidth - 10) left = clientX - rect.width - pad;
    if (top + rect.height > window.innerHeight - 10) top = clientY - rect.height - pad;
    tooltip.style.left = Math.max(8, left) + "px";
    tooltip.style.top = Math.max(8, top) + "px";
  }

  worldMap.addEventListener("mousemove", function (e) {
    if (dragActive && dragMoved) return;
    const target = e.target.closest(".map-country");
    if (!target) {
      if (state.hoveredId !== null) {
        state.hoveredId = null;
        tooltip.style.display = "none";
        renderDetailBar();
        styleMapFeatures(state.proj === "GLOBE" ? 1 : state.flatK);
      }
      return;
    }
    const id = target.dataset.id;
    const c = lastEvaluatedMap.get(id);
    if (c) {
      if (state.hoveredId !== id) {
        state.hoveredId = id;
        renderDetailBar();
        styleMapFeatures(state.proj === "GLOBE" ? 1 : state.flatK);
      }
      showTooltip(c, e.clientX, e.clientY);
    }
  });

  worldMap.addEventListener("mouseleave", function () {
    if (state.hoveredId !== null) {
      state.hoveredId = null;
      renderDetailBar();
      styleMapFeatures(state.proj === "GLOBE" ? 1 : state.flatK);
    }
    tooltip.style.display = "none";
  });

  worldMap.addEventListener("click", function (e) {
    if (dragMoved) return;
    const target = e.target.closest(".map-country");
    if (!target) return;
    const id = target.dataset.id;
    state.pinnedId = state.pinnedId === id ? null : id;
    renderDetailBar();
    styleMapFeatures(state.proj === "GLOBE" ? 1 : state.flatK);
  });

  function renderDetailBar() {
    const activeId = state.hoveredId || state.pinnedId;
    const active = activeId ? lastEvaluatedMap.get(activeId) : null;
    if (active) {
      detailBar.innerHTML =
        '<div><div><strong>' + esc(active.name) + "</strong> · " + esc(active.region) +
        (active.kind === "point" ? " · Point marker" : "") +
        (state.layer === "COMPARE" ? " · " + esc(formatCompareLabel(active.compareAtYear)) : "") +
        "</div><div><strong>Road (" + state.year + "):</strong> " + esc(formatRoadLabel(active.sideAtYear)) +
        " — " + esc(formatRoadHistory(active)) + " &nbsp;|&nbsp; <strong>Rail (" + state.year + "):</strong> " +
        esc(formatRailLabel(active.railAtYear)) + (active.railNote ? " — " + esc(active.railNote) : "") + "</div></div>" +
        (state.pinnedId ? '<button id="clearPinBtn" class="btn quiet" type="button">Clear selection</button>' : "");
      const clearBtn = document.getElementById("clearPinBtn");
      if (clearBtn) {
        clearBtn.addEventListener("click", function () {
          state.pinnedId = null;
          renderDetailBar();
          styleMapFeatures(state.proj === "GLOBE" ? 1 : state.flatK);
        });
      }
    } else {
      detailBar.innerHTML =
        "<span>Hover or click any country or circular island marker to inspect both its Road and Rail handedness. Showing " +
        currentMatchingIds.size + " of " + COUNTRIES.length + " mapped jurisdictions.</span>";
    }
  }

  function render() {
    currentEvaluated = COUNTRIES.map(function (c) { return evaluateAtYear(c, state.year); });
    lastEvaluatedMap = new Map();
    currentEvaluated.forEach(function (c) { lastEvaluatedMap.set(c.id, c); });

    let rhtU = 0, rhtS = 0, lhtU = 0, lhtS = 0, naTotal = 0;
    let rRht = 0, rLht = 0, rMix = 0, rNone = 0, rSw = 0, bothRht = 0, bothLht = 0, rRl = 0, lRr = 0;
    const switchingNow = [];
    const railSwitchingNow = [];

    currentEvaluated.forEach(function (c) {
      if (c.sideAtYear === "RHT") { if (c.switchedByYear) rhtS++; else rhtU++; }
      else if (c.sideAtYear === "LHT") { if (c.switchedByYear) lhtS++; else lhtU++; }
      else { naTotal++; }
      if (c.switchingNow) switchingNow.push(c);
      if (c.railAtYear === "rht") rRht++;
      else if (c.railAtYear === "lht") rLht++;
      else if (c.railAtYear === "mixed") rMix++;
      else rNone++;
      if (c.railSwitchedByYear) rSw++;
      if (c.railSwitchingNow) railSwitchingNow.push(c);
      if (c.compareAtYear === "both_rht") bothRht++;
      else if (c.compareAtYear === "both_lht") bothLht++;
      else if (c.compareAtYear === "road_r_rail_l") rRl++;
      else if (c.compareAtYear === "road_l_rail_r") lRr++;
    });

    const rhtTotal = rhtU + rhtS;
    const lhtTotal = lhtU + lhtS;
    const swTotal = rhtS + lhtS;
    const rhtPct = ((rhtTotal / COUNTRIES.length) * 100).toFixed(1);
    const lhtPct = ((lhtTotal / COUNTRIES.length) * 100).toFixed(1);
    const railCounts = {
      total: COUNTRIES.length, rht: rRht, lht: rLht, mixed: rMix, none: rNone, railSwitched: rSw,
      bothRht: bothRht, bothLht: bothLht, matchTotal: bothRht + bothLht,
      roadRRailL: rRl, roadLRailR: lRr, mismatchTotal: rRl + lRr, otherTotal: rMix + rNone
    };

    const q = state.search.trim().toLowerCase();
    currentMatchingIds = new Set();
    currentEvaluated.forEach(function (c) {
      if (state.layer === "ROADS") {
        if (state.roadFilter === "RHT" && c.sideAtYear !== "RHT") return;
        if (state.roadFilter === "LHT" && c.sideAtYear !== "LHT") return;
        if (state.roadFilter === "NA" && c.sideAtYear !== "NA") return;
        if (state.roadFilter === "SWITCHED_ALL" && !c.switchedByYear) return;
        if (state.roadFilter === "SWITCHED_LR" && !(c.sideAtYear === "RHT" && c.switchedByYear)) return;
        if (state.roadFilter === "SWITCHED_RL" && !(c.sideAtYear === "LHT" && c.switchedByYear)) return;
      } else if (state.layer === "RAIL") {
        if (state.railFilter !== "ALL" && c.railAtYear !== state.railFilter) return;
      } else {
        if (state.compareFilter === "MISMATCH_ALL" && c.compareAtYear !== "road_r_rail_l" && c.compareAtYear !== "road_l_rail_r") return;
        if (state.compareFilter === "road_r_rail_l" && c.compareAtYear !== "road_r_rail_l") return;
        if (state.compareFilter === "road_l_rail_r" && c.compareAtYear !== "road_l_rail_r") return;
        if (state.compareFilter === "MATCH_ALL" && c.compareAtYear !== "both_rht" && c.compareAtYear !== "both_lht") return;
        if (state.compareFilter === "mixed" && c.compareAtYear !== "mixed") return;
        if (state.compareFilter === "none" && c.compareAtYear !== "none") return;
      }
      if (state.regionFilter !== "ALL" && c.region !== state.regionFilter) return;
      if (q && !c.name.toLowerCase().includes(q) && !c.switchReason.toLowerCase().includes(q) && !c.switchYear.toLowerCase().includes(q) && !c.railNote.toLowerCase().includes(q)) return;
      currentMatchingIds.add(c.id);
    });

    const filtered = currentEvaluated.filter(function (c) { return currentMatchingIds.has(c.id); });

    const hasFilter =
      (state.layer === "ROADS" && state.roadFilter !== "ALL") ||
      (state.layer === "RAIL" && state.railFilter !== "ALL") ||
      (state.layer === "COMPARE" && state.compareFilter !== "ALL") ||
      state.regionFilter !== "ALL" ||
      q.length > 0;
    resetBtn.style.display = hasFilter ? "inline-flex" : "none";

    // Metrics
    let metrics = [];
    if (state.layer === "ROADS") {
      const totalAll = Math.max(1, COUNTRIES.length);
      const rhtStop = ((rhtTotal / totalAll) * 100).toFixed(2);
      const lhtStop = (((rhtTotal + lhtTotal) / totalAll) * 100).toFixed(2);
      const allBar = "--metric-bar: linear-gradient(90deg, var(--rht) 0% " + rhtStop + "%, var(--lht) " + rhtStop + "% " + lhtStop + "%, var(--na) " + lhtStop + "% 100%);";
      metrics = [
        { v: rhtTotal, l: "Right-hand roads (" + state.year + ")", d: rhtPct + "% · " + rhtU + " unchanged, " + rhtS + " switched L→R", cls: "metric-card--rht" },
        { v: lhtTotal, l: "Left-hand roads (" + state.year + ")", d: lhtPct + "% · " + lhtU + " unchanged, " + lhtS + " switched R→L", cls: "metric-card--lht" },
        { v: swTotal, l: "Switched roads by " + state.year, d: rhtS + " L→R · " + lhtS + " R→L", cls: "metric-card--switched" },
        { v: COUNTRIES.length, l: "Mapped jurisdictions", d: "177 polygons · 34 markers · " + naTotal + " N/A (grey)", cls: "metric-card--all", style: allBar }
      ];
    } else if (state.layer === "RAIL") {
      metrics = [
        { v: railCounts.rht, l: "Right-hand rail (" + state.year + ")", d: ((railCounts.rht / railCounts.total) * 100).toFixed(1) + "% · " + railCounts.railSwitched + " switched by " + state.year, cls: "metric-card--rht" },
        { v: railCounts.lht, l: "Left-hand rail (" + state.year + ")", d: ((railCounts.lht / railCounts.total) * 100).toFixed(1) + "% of " + railCounts.total + " mapped", cls: "metric-card--lht" },
        { v: railCounts.mixed, l: "Mixed mainline rail", d: "Austria & Spain (regional splits)", cls: "metric-card--teal" },
        { v: railCounts.none, l: "No mainline / single-track", d: "No railway or single-track / urban-only", cls: "metric-card--na" }
      ];
    } else {
      const mmSplit = railCounts.mismatchTotal > 0 && railCounts.roadLRailR > 0
        ? Math.min(88, Math.max(12, (railCounts.roadRRailL / railCounts.mismatchTotal) * 100)).toFixed(1)
        : "100";
      const mmBar = "--metric-bar: linear-gradient(90deg, var(--mismatch) 0% " + mmSplit + "%, var(--teal) " + mmSplit + "% 100%);";
      metrics = [
        { v: railCounts.mismatchTotal, l: "Mismatches in " + state.year, d: railCounts.roadRRailL + " Road R / Rail L · " + railCounts.roadLRailR + " Road L / Rail R", cls: "metric-card--mismatch", style: mmBar },
        { v: railCounts.bothRht, l: "Both Right-hand (" + state.year + ")", d: "Roads and mainline rail align on right", cls: "metric-card--rht" },
        { v: railCounts.bothLht, l: "Both Left-hand (" + state.year + ")", d: "Roads and mainline rail align on left", cls: "metric-card--lht" },
        { v: railCounts.otherTotal, l: "Mixed or no mainline", d: railCounts.mixed + " mixed · " + railCounts.none + " no mainline rail", cls: "metric-card--na" }
      ];
    }
    metricsGrid.innerHTML = metrics.map(function (m) {
      const cls = "metric-card" + (m.cls ? " " + m.cls : "");
      const styleAttr = m.style ? ' style="' + m.style + '"' : "";
      return '<div class="' + cls + '"' + styleAttr + '><div class="metric-val">' + esc(m.v) + '</div><div class="metric-label">' + esc(m.l) + '</div><div class="metric-detail">' + esc(m.d) + "</div></div>";
    }).join("");

    mapCaption.textContent =
      state.layer === "ROADS"
        ? "Solid fill = no switch yet by the selected year; diagonal hatch = switched on or before the selected year. Countries switching in the exact year are outlined in bold."
        : state.layer === "RAIL"
          ? "Mainline double-track railway handedness across all " + COUNTRIES.length + " mapped jurisdictions. Hover or click any country for regional exceptions and metro splits."
          : "Highlights jurisdictions where road traffic and mainline railways run on opposite sides in the selected year (coral = Road RHT / Rail LHT; teal = Road LHT / Rail RHT).";

    // Layer switcher
    const layers = [
      { id: "ROADS", label: "Roads (1850–2026)" },
      { id: "RAIL", label: "Rail networks" },
      { id: "COMPARE", label: "Road vs. Rail", count: railCounts.mismatchTotal }
    ];
    layerSwitcher.innerHTML = layers.map(function (l) {
      return '<button type="button" class="' + (state.layer === l.id ? "active" : "") + '" data-layer="' + l.id + '">' +
        esc(l.label) + (l.count !== undefined ? ' <span class="count">' + l.count + "</span>" : "") + "</button>";
    }).join("");
    layerSwitcher.querySelectorAll("button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        stopPlayback();
        state.layer = btn.dataset.layer;
        state.sortCol = 0;
        state.sortAsc = true;
        render();
      });
    });

    // Projection switcher
    const projs = [
      { id: "NATURAL_EARTH", label: "Natural Earth" },
      { id: "EQUAL_EARTH", label: "Equal Earth" },
      { id: "GLOBE", label: "3D Globe" }
    ];
    projSwitcher.innerHTML = projs.map(function (p) {
      return '<button type="button" class="' + (state.proj === p.id ? "active" : "") + '" data-proj="' + p.id + '">' + esc(p.label) + "</button>";
    }).join("");
    projSwitcher.querySelectorAll("button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (state.proj === btn.dataset.proj) return;
        stopSpin();
        stopAnim();
        state.proj = btn.dataset.proj;
        lastProjectedMode = "";
        if (state.zoomRegion !== "WORLD") {
          animateToRegion(state.zoomRegion);
        } else {
          projectGeometry();
        }
        render();
      });
    });

    // Filter pills
    let pills = [], curFilter = "ALL";
    if (state.layer === "ROADS") {
      curFilter = state.roadFilter;
      pills = [
        { v: "ALL", l: "All", c: COUNTRIES.length },
        { v: "RHT", l: "Right-hand", c: rhtTotal },
        { v: "LHT", l: "Left-hand", c: lhtTotal },
        { v: "NA", l: "N/A", c: naTotal },
        { v: "SWITCHED_ALL", l: "All switched", c: swTotal },
        { v: "SWITCHED_LR", l: "L→R", c: rhtS },
        { v: "SWITCHED_RL", l: "R→L", c: lhtS }
      ];
    } else if (state.layer === "RAIL") {
      curFilter = state.railFilter;
      pills = [
        { v: "ALL", l: "All", c: railCounts.total },
        { v: "rht", l: "Right-hand rail", c: railCounts.rht },
        { v: "lht", l: "Left-hand rail", c: railCounts.lht },
        { v: "mixed", l: "Mixed", c: railCounts.mixed },
        { v: "none", l: "No mainline", c: railCounts.none }
      ];
    } else {
      curFilter = state.compareFilter;
      pills = [
        { v: "ALL", l: "All", c: railCounts.total },
        { v: "MISMATCH_ALL", l: "All mismatches", c: railCounts.mismatchTotal },
        { v: "road_r_rail_l", l: "Road R / Rail L", c: railCounts.roadRRailL },
        { v: "road_l_rail_r", l: "Road L / Rail R", c: railCounts.roadLRailR },
        { v: "MATCH_ALL", l: "Matches", c: railCounts.matchTotal },
        { v: "mixed", l: "Mixed", c: railCounts.mixed },
        { v: "none", l: "N/A / No rail", c: railCounts.none }
      ];
    }
    filterPills.innerHTML = pills.map(function (p) {
      return '<button type="button" class="' + (curFilter === p.v ? "active" : "") + '" data-f="' + p.v + '">' +
        esc(p.l) + ' <span class="count">' + p.c + "</span></button>";
    }).join("");
    filterPills.querySelectorAll("button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        if (state.layer === "ROADS") state.roadFilter = btn.dataset.f;
        else if (state.layer === "RAIL") state.railFilter = btn.dataset.f;
        else state.compareFilter = btn.dataset.f;
        render();
      });
    });

    // Legend
    let legHtml = "";
    if (state.layer === "ROADS") {
      legHtml =
        '<span class="legend-item">' + legendSwatch("rht", false) + "Right-hand (" + rhtU + ")</span>" +
        '<span class="legend-item">' + legendSwatch("rht", true) + "Switched L→R (" + rhtS + ")</span>" +
        '<span class="legend-item">' + legendSwatch("lht", false) + "Left-hand (" + lhtU + ")</span>" +
        '<span class="legend-item">' + legendSwatch("lht", true) + "Switched R→L (" + lhtS + ")</span>" +
        '<span class="legend-item">' + legendSwatch("na", false) + "N/A — no public roads (" + naTotal + ")</span>";
    } else if (state.layer === "RAIL") {
      legHtml =
        '<span class="legend-item">' + legendSwatch("rht", false) + "Right-hand rail (" + railCounts.rht + ")</span>" +
        '<span class="legend-item">' + legendSwatch("lht", false) + "Left-hand rail (" + railCounts.lht + ")</span>" +
        '<span class="legend-item">' + legendSwatch("teal", false) + "Mixed mainline (" + railCounts.mixed + ")</span>" +
        '<span class="legend-item">' + legendSwatch("na", false) + "No mainline / single-track (" + railCounts.none + ")</span>";
    } else {
      legHtml =
        '<span class="legend-item">' + legendSwatch("mismatch", false) + "Road R / Rail L (" + railCounts.roadRRailL + ")</span>" +
        '<span class="legend-item">' + legendSwatch("teal", false) + "Road L / Rail R (" + railCounts.roadLRailR + ")</span>" +
        '<span class="legend-item">' + legendSwatch("rht", false) + "Both RHT (" + railCounts.bothRht + ")</span>" +
        '<span class="legend-item">' + legendSwatch("lht", false) + "Both LHT (" + railCounts.bothLht + ")</span>" +
        '<span class="legend-item">' + legendSwatch("teal", false) + "Mixed rail (" + railCounts.mixed + ")</span>" +
        '<span class="legend-item">' + legendSwatch("na", false) + "N/A / No mainline (" + railCounts.none + ")</span>";
    }
    legHtml +=
      '<span class="legend-item"><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true" style="flex-shrink:0"><circle cx="7" cy="7" r="4.5" fill="none" stroke="var(--country-border)" stroke-width="1.2"/></svg>Microstates &amp; islands (34)</span>';
    legendBar.innerHTML = legHtml;

    // Project & style map + detail bar
    projectGeometry();
    renderDetailBar();

    // Universal 1850–2026 Timeline Bar
    timelineBox.style.display = "flex";
    playBtn.innerHTML = state.isPlaying ? "&#9646;&#9646; Pause" : "&#9654; Play";
    yearNum.textContent = String(state.year);
    yearTag.textContent = state.year === MAX_YEAR ? "Today" : "";
    yearSlider.value = String(state.year);
    const activeMilestones = state.layer === "RAIL" ? RAIL_MILESTONES : MILESTONES;
    const matchedMilestone = activeMilestones.find(function (m) { return m.year === state.year; }) || null;
    milestoneBar.innerHTML = activeMilestones.map(function (m) {
      return '<button type="button" class="milestone-chip' + (state.year === m.year ? " active" : "") + '" data-yr="' + m.year + '">' + esc(m.label) + "</button>";
    }).join("");
    milestoneBar.querySelectorAll("button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        stopPlayback();
        state.year = Number(btn.dataset.yr);
        render();
      });
    });

    // Live narrative summary bar (stays synced while scrubbing)
    if (state.layer === "ROADS") {
      const rhtDelta = rhtTotal - 99;
      const deltaStr = rhtDelta === 0 ? "1850 baseline" : (rhtDelta > 0 ? "+" + rhtDelta : String(rhtDelta)) + " RHT vs. 1850";
      const leadStatus = rhtTotal > lhtTotal ? "Right-hand majority" : (lhtTotal > rhtTotal ? "Left-hand majority" : "Even split");
      timelineSummary.innerHTML =
        '<span><strong>' + state.year + ' — ' + leadStatus + ':</strong> ' +
        (switchingNow.length > 0
          ? switchingNow.length + ' national ' + (switchingNow.length === 1 ? 'switch' : 'switches') + ' this year (' + esc(switchingNow.map(function (c) { return c.name; }).slice(0, 4).join(", ")) + (switchingNow.length > 4 ? " +" + (switchingNow.length - 4) + " more" : "") + ').'
          : (state.year === 1978 ? 'Okinawa Prefecture (Japan) returns R→L in 730 (30 July).' : esc(deltaStr) + '.')) +
        '</span>' +
        '<span class="timeline-summary-split">' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--rht)"></span>' + rhtTotal + ' RHT (' + rhtPct + '%)</span>' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--lht)"></span>' + lhtTotal + ' LHT (' + lhtPct + '%)</span>' +
        '</span>';

      if (switchingNow.length > 0) {
        timelineStrip.innerHTML =
          (matchedMilestone ? "<strong>" + esc(matchedMilestone.label) + ":</strong> " + esc(matchedMilestone.note) + "<br>" : "") +
          "<strong>Road switches in " + state.year + ":</strong> " +
          switchingNow.map(function (c) {
            const dir = c.eventNow && c.eventNow.toSide === "RHT" ? "L→R" : "R→L";
            return esc(c.name) + " (" + dir + (c.switchReason ? " — " + esc(c.switchReason) : "") + ")";
          }).join(" · ");
      } else if (matchedMilestone) {
        timelineStrip.innerHTML = "<strong>" + esc(matchedMilestone.label) + ":</strong> " + esc(matchedMilestone.note);
      } else if (state.year === 1978) {
        timelineStrip.innerHTML =
          "<strong>Okinawa 730 (30 July 1978):</strong> Okinawa Prefecture switches back from right-hand to left-hand traffic six years after reversion from US administration to Japan (Japan as a whole stayed LHT).";
      } else {
        const prevMilestone = activeMilestones.filter(function (m) { return m.year < state.year; }).slice(-1)[0];
        timelineStrip.innerHTML =
          "<strong>In " + state.year + ":</strong> No national road switch recorded in this exact year." +
          (prevMilestone ? " Most recent milestone: <strong>" + esc(prevMilestone.label) + "</strong>." : "");
      }
    } else if (state.layer === "RAIL") {
      timelineSummary.innerHTML =
        '<span><strong>Railways in ' + state.year + ':</strong> Unlike roads, double-track mainlines rarely switch sides due to resignaling costs.</span>' +
        '<span class="timeline-summary-split">' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--rht)"></span>' + railCounts.rht + ' RHT</span>' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--lht)"></span>' + railCounts.lht + ' LHT</span>' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--teal)"></span>' + railCounts.mixed + ' mixed</span>' +
        '</span>';
      if (railSwitchingNow.length > 0) {
        timelineStrip.innerHTML =
          "<strong>Rail switches in " + state.year + ":</strong> " +
          railSwitchingNow.map(function (c) {
            const dir = c.railEventNow && c.railEventNow.toSide === "rht" ? "L→R" : "R→L";
            return esc(c.name) + " (" + dir + " — " + esc(c.railEventNow.reason) + ")";
          }).join(" · ");
      } else if (matchedMilestone) {
        timelineStrip.innerHTML = "<strong>" + esc(matchedMilestone.label) + ":</strong> " + esc(matchedMilestone.note);
      } else {
        timelineStrip.innerHTML =
          "<strong>Rail in " + state.year + ":</strong> " + railCounts.rht + " RHT · " + railCounts.lht + " LHT · " +
          railCounts.mixed + " mixed · " + railCounts.none + " no mainline. No recorded national rail switch in " +
          state.year + " (Philippines switched L→R in 2010).";
      }
    } else {
      timelineSummary.innerHTML =
        '<span><strong>Road vs. Rail in ' + state.year + ':</strong> ' + railCounts.mismatchTotal + ' jurisdictions run roads and mainline trains on opposite sides.</span>' +
        '<span class="timeline-summary-split">' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--mismatch)"></span>' + railCounts.mismatchTotal + ' mismatches</span>' +
        '<span class="split-pill"><span class="split-dot" style="background:var(--rht)"></span>' + railCounts.matchTotal + ' matches</span>' +
        '</span>';
      if (switchingNow.length > 0 || railSwitchingNow.length > 0) {
        const items = switchingNow.map(function (c) {
          const dir = c.eventNow && c.eventNow.toSide === "RHT" ? "L→R" : "R→L";
          return esc(c.name) + " road " + dir + " (" + esc(formatCompareLabel(c.compareAtYear)) + ")";
        }).concat(railSwitchingNow.map(function (c) {
          const dir = c.railEventNow && c.railEventNow.toSide === "rht" ? "L→R" : "R→L";
          return esc(c.name) + " rail " + dir + " (" + esc(formatCompareLabel(c.compareAtYear)) + ")";
        }));
        timelineStrip.innerHTML = "<strong>Changes in " + state.year + ":</strong> " + items.join(" · ");
      } else {
        timelineStrip.innerHTML =
          "<strong>Road vs. Rail in " + state.year + ":</strong> " + railCounts.mismatchTotal + " mismatches (" +
          railCounts.roadRRailL + " Road R / Rail L · " + railCounts.roadLRailR + " Road L / Rail R) vs. " +
          railCounts.matchTotal + " matches. Scrub 1850–2026 to watch mismatches emerge as countries switched roads without resignaling railways.";
      }
    }

    // Rail mismatch second-act callout banner
    if (state.layer === "COMPARE") {
      railTwistBanner.classList.add("is-active");
      railTwistText.innerHTML =
        "<strong>Second act — the railway twist:</strong> You are viewing the <strong>" + railCounts.mismatchTotal +
        " jurisdictions</strong> where roads and mainline trains disagree (" + railCounts.roadRRailL +
        " drive right with left-hand trains, plus Indonesia on the reverse).";
      railTwistBtn.textContent = "← Back to Roads timeline";
    } else {
      railTwistBanner.classList.remove("is-active");
      railTwistText.innerHTML =
        "<strong>The railway twist:</strong> Roads largely switched to the right. Railways mostly didn't — <strong>28 jurisdictions still disagree</strong> (27 drive right with left-hand mainline trains, plus Indonesia on the reverse).";
      railTwistBtn.textContent = "Explore the 28 Road vs. Rail mismatches →";
    }

    // Regional breakdown
    const regRows = REGIONS.map(function (reg) {
      let rhtRoad = 0, lhtRoad = 0, naRoad = 0, swRoad = 0, rhtRail = 0, lhtRail = 0, mixRail = 0, noRail = 0, match = 0, mismatch = 0;
      currentEvaluated.forEach(function (c) {
        if (c.region !== reg) return;
        if (c.sideAtYear === "RHT") rhtRoad++;
        else if (c.sideAtYear === "LHT") lhtRoad++;
        else naRoad++;
        if (c.switchedByYear) swRoad++;
        if (c.railAtYear === "rht") rhtRail++;
        else if (c.railAtYear === "lht") lhtRail++;
        else if (c.railAtYear === "mixed") mixRail++;
        else noRail++;
        if (c.compareAtYear === "both_rht" || c.compareAtYear === "both_lht") match++;
        else if (c.compareAtYear === "road_r_rail_l" || c.compareAtYear === "road_l_rail_r") mismatch++;
      });
      const roadTot = rhtRoad + lhtRoad;
      const tot = roadTot + naRoad;
      return {
        region: reg, total: tot, rhtRoad: rhtRoad, lhtRoad: lhtRoad, naRoad: naRoad, swRoad: swRoad,
        lhtRoadShare: roadTot ? Math.round((lhtRoad / roadTot) * 100) + "%" : "—",
        rhtRail: rhtRail, lhtRail: lhtRail, mixRail: mixRail, noRail: noRail,
        match: match, mismatch: mismatch
      };
    });

    regionalHeading.textContent =
      state.layer === "ROADS"
        ? "Regional breakdown — Roads (" + state.year + ")"
        : state.layer === "RAIL"
          ? "Regional breakdown — Mainline rail (" + state.year + ")"
          : "Regional breakdown — Road vs. Rail (" + state.year + ")";

    regionalBars.innerHTML = regRows.map(function (r) {
      let segs = [], label = "";
      if (state.layer === "ROADS") {
        segs = [{ v: r.rhtRoad, c: "var(--rht)" }, { v: r.lhtRoad, c: "var(--lht)" }, { v: r.naRoad, c: "var(--na)" }];
        label = r.naRoad > 0 && r.rhtRoad === 0 && r.lhtRoad === 0
          ? r.naRoad + " N/A"
          : r.rhtRoad + " RHT · " + r.lhtRoad + " LHT" + (r.naRoad > 0 ? " · " + r.naRoad + " N/A" : "");
      } else if (state.layer === "RAIL") {
        segs = [{ v: r.rhtRail, c: "var(--rht)" }, { v: r.lhtRail, c: "var(--lht)" }, { v: r.mixRail, c: "var(--teal)" }, { v: r.noRail, c: "var(--na)" }];
        label = r.rhtRail + " R · " + r.lhtRail + " L · " + r.noRail + " none";
      } else {
        segs = [{ v: r.match, c: "var(--rht)" }, { v: r.mismatch, c: "var(--mismatch)" }, { v: r.mixRail, c: "var(--teal)" }, { v: r.noRail, c: "var(--na)" }];
        label = r.match + " match · " + r.mismatch + " mismatch" + (r.noRail > 0 ? " · " + r.noRail + " N/A" : "");
      }
      return (
        '<div><div class="bar-row-head"><span>' + esc(r.region) + "</span><span>" + esc(label) + '</span></div>' +
        '<div class="bar-track">' +
        segs.map(function (s) {
          const pct = r.total ? (s.v / r.total) * 100 : 0;
          return pct > 0 ? '<div class="bar-seg" style="width:' + pct.toFixed(2) + "%;background:" + s.c + '"></div>' : "";
        }).join("") +
        "</div></div>"
      );
    }).join("");

    if (state.layer === "ROADS") {
      regionalTable.innerHTML =
        "<thead><tr><th>Region</th><th class='num'>Right-hand</th><th class='num'>Left-hand</th><th class='num'>N/A</th><th class='num'>Switched</th><th class='num'>LHT share</th></tr></thead><tbody>" +
        regRows.map(function (r) {
          return "<tr><td>" + esc(r.region) + "</td><td class='num'>" + r.rhtRoad + "</td><td class='num'>" + r.lhtRoad + "</td><td class='num'>" + r.naRoad + "</td><td class='num'>" + r.swRoad + "</td><td class='num'>" + r.lhtRoadShare + "</td></tr>";
        }).join("") + "</tbody>";
    } else if (state.layer === "RAIL") {
      regionalTable.innerHTML =
        "<thead><tr><th>Region</th><th class='num'>RHT rail</th><th class='num'>LHT rail</th><th class='num'>Mixed</th><th class='num'>No mainline</th></tr></thead><tbody>" +
        regRows.map(function (r) {
          return "<tr><td>" + esc(r.region) + "</td><td class='num'>" + r.rhtRail + "</td><td class='num'>" + r.lhtRail + "</td><td class='num'>" + r.mixRail + "</td><td class='num'>" + r.noRail + "</td></tr>";
        }).join("") + "</tbody>";
    } else {
      regionalTable.innerHTML =
        "<thead><tr><th>Region</th><th class='num'>Matches</th><th class='num'>Mismatches</th><th class='num'>Mixed</th><th class='num'>No mainline</th></tr></thead><tbody>" +
        regRows.map(function (r) {
          return "<tr><td>" + esc(r.region) + "</td><td class='num'>" + r.match + "</td><td class='num'>" + r.mismatch + "</td><td class='num'>" + r.mixRail + "</td><td class='num'>" + r.noRail + "</td></tr>";
        }).join("") + "</tbody>";
    }

    // Country table
    tableHeading.textContent =
      state.layer === "ROADS"
        ? "Country & territory list — Roads (" + state.year + ")"
        : state.layer === "RAIL"
          ? "Country & territory list — Rail networks (" + state.year + ")"
          : "Country & territory list — Road vs. Rail (" + state.year + ")";
    tableCount.textContent = "Showing " + filtered.length + " of " + COUNTRIES.length;

    function badgeHtml(label, colorVar) {
      return '<span class="status-badge"><span class="status-dot" style="background:' + colorVar + '"></span>' + esc(label) + "</span>";
    }

    let cols = [], rows = [];
    if (state.layer === "ROADS") {
      cols = ["Country / Territory", "Road (" + state.year + ")", "Road switch history / N/A reason", "Mainline rail", "Region"];
      rows = filtered.map(function (c) {
        const roadTxt = c.sideAtYear === "RHT" ? "Right-hand" : c.sideAtYear === "LHT" ? "Left-hand" : "N/A";
        const roadColor = c.sideAtYear === "RHT" ? "var(--rht)" : c.sideAtYear === "LHT" ? "var(--lht)" : "var(--na)";
        return {
          cells: [
            c.kind === "point" ? c.name + " (marker)" : c.name,
            roadTxt,
            formatRoadHistory(c),
            formatRailLabel(c.railAtYear),
            c.region
          ],
          badgeColor: roadColor
        };
      });
    } else if (state.layer === "RAIL") {
      cols = ["Country / Territory", "Mainline rail (" + state.year + ")", "Rail notes / reason", "Road (" + state.year + ")", "Region"];
      rows = filtered.map(function (c) {
        const railTxt = formatRailLabel(c.railAtYear);
        const railColor = c.railAtYear === "rht" ? "var(--rht)" : c.railAtYear === "lht" ? "var(--lht)" : c.railAtYear === "mixed" ? "var(--teal)" : "var(--na)";
        const roadTxt = c.sideAtYear === "RHT" ? "Right-hand" : c.sideAtYear === "LHT" ? "Left-hand" : "N/A";
        return {
          cells: [
            c.kind === "point" ? c.name + " (marker)" : c.name,
            railTxt,
            c.railNote || (c.railAtYear === "none" ? "No mainline / double-track railway" : "Matches road handedness"),
            roadTxt,
            c.region
          ],
          badgeColor: railColor
        };
      });
    } else {
      cols = ["Country / Territory", "Road vs. Rail (" + state.year + ")", "Road / Rail", "Notes / reason", "Region"];
      rows = filtered.map(function (c) {
        const railShort = c.railAtYear === "rht" ? "RHT" : c.railAtYear === "lht" ? "LHT" : c.railAtYear === "mixed" ? "Mixed" : "None";
        const roadShort = c.sideAtYear === "NA" ? "N/A" : c.sideAtYear;
        const cmpColor = c.compareAtYear === "road_r_rail_l" ? "var(--mismatch)"
          : (c.compareAtYear === "road_l_rail_r" || c.compareAtYear === "mixed") ? "var(--teal)"
          : c.compareAtYear === "both_rht" ? "var(--rht)"
          : c.compareAtYear === "both_lht" ? "var(--lht)"
          : "var(--na)";
        const noteTxt = c.sideAtYear === "NA"
          ? [c.switchReason, c.railNote].filter(Boolean).join(" ")
          : (c.railNote || (c.switchReason ? "Road: " + c.switchReason : "—"));
        return {
          cells: [
            c.kind === "point" ? c.name + " (marker)" : c.name,
            formatCompareLabel(c.compareAtYear),
            roadShort + " / " + railShort,
            noteTxt,
            c.region
          ],
          badgeColor: cmpColor
        };
      });
    }

    rows.sort(function (a, b) {
      const cmp = a.cells[state.sortCol].localeCompare(b.cells[state.sortCol]);
      return state.sortAsc ? cmp : -cmp;
    });

    countryTable.innerHTML =
      "<thead><tr>" +
      cols.map(function (col, idx) {
        const arrow = state.sortCol === idx ? (state.sortAsc ? " ▲" : " ▼") : "";
        return '<th class="sortable" data-col="' + idx + '">' + esc(col) + arrow + "</th>";
      }).join("") +
      "</tr></thead><tbody>" +
      (rows.length > 0
        ? rows.map(function (r) {
            return "<tr>" + r.cells.map(function (cell, idx) {
              return "<td>" + (idx === 1 ? badgeHtml(cell, r.badgeColor) : esc(cell)) + "</td>";
            }).join("") + "</tr>";
          }).join("")
        : '<tr><td colspan="5" style="color:var(--text-secondary);">No mapped jurisdictions match the current filter combination.</td></tr>') +
      "</tbody>";

    countryTable.querySelectorAll("th.sortable").forEach(function (th) {
      th.addEventListener("click", function () {
        const idx = Number(th.dataset.col);
        if (state.sortCol === idx) state.sortAsc = !state.sortAsc;
        else { state.sortCol = idx; state.sortAsc = true; }
        render();
      });
    });
  }

  document.querySelectorAll(".section-toggle").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const sec = btn.closest(".section");
      if (!sec) return;
      const collapsed = sec.classList.toggle("collapsed");
      btn.setAttribute("aria-expanded", collapsed ? "false" : "true");
    });
  });

  // Second-act Road vs. Rail CTA button
  railTwistBtn.addEventListener("click", function () {
    stopPlayback();
    if (state.layer === "COMPARE") {
      state.layer = "ROADS";
    } else {
      state.layer = "COMPARE";
      state.year = MAX_YEAR;
    }
    state.sortCol = 0;
    state.sortAsc = true;
    render();
    const mapEl = document.getElementById("worldMap");
    if (mapEl) mapEl.scrollIntoView({ behavior: "smooth", block: "center" });
  });

  // Case study "Jump to year on map" buttons
  document.querySelectorAll(".case-study-jump").forEach(function (btn) {
    btn.addEventListener("click", function () {
      stopPlayback();
      state.layer = "ROADS";
      state.year = Number(btn.dataset.jumpYear);
      render();
      const mapEl = document.getElementById("worldMap");
      if (mapEl) mapEl.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  });

  render();
})();
</script>
</body>
</html>
"""


def main() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    tuples = build_compact_tuples(data["countries"])

    vendor_parts = []
    for fname in ("d3-array.min.js", "d3-geo.min.js", "topojson-client.min.js"):
        vendor_parts.append((VENDOR_DIR / fname).read_text(encoding="utf-8"))
    vendor_js = "\n".join(vendor_parts).replace("</" + "script>", "<\\/" + "script>")

    topo_json = json.dumps(data["topology"], ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    data_json = json.dumps(tuples, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    html = (
        HTML_TEMPLATE
        .replace("__VENDOR_JS__", vendor_js)
        .replace("__TOPO_JSON__", topo_json)
        .replace("__DATA_JSON__", data_json)
    )
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes, {len(tuples)} jurisdictions + D3-geo bundled inline)")


if __name__ == "__main__":
    main()

