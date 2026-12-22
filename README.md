# World Traffic Handedness

[![GitHub Pages](https://github.com/deeplook/world-traffic-handedness/actions/workflows/pages.yml/badge.svg)](https://github.com/deeplook/world-traffic-handedness/actions/workflows/pages.yml)
[![Live Map](https://img.shields.io/badge/live-deeplook.github.io%2Fworld--traffic--handedness-blue)](https://deeplook.github.io/world-traffic-handedness/)
[![License](https://img.shields.io/github/license/deeplook/world-traffic-handedness?logo=github)](LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=flat&logo=buy-me-a-coffee&logoColor=black)](https://www.buymeacoffee.com/deeplook)

An interactive world map and 3D globe exploring right-hand vs. left-hand road and rail traffic across 211 jurisdictions (including Antarctica and the French Southern and Antarctic Lands) from 1850 to 2026.

**Live interactive map:** [deeplook.github.io/world-traffic-handedness](https://deeplook.github.io/world-traffic-handedness/)

## Features

- **211 jurisdictions:** All 177 Natural Earth country polygons (including Antarctica and the French Southern and Antarctic Lands, styled in unified medium grey with N/A reasons) plus 34 microstate and island markers.
- **3 interactive layers:**
  - **Roads:** Right-hand vs. left-hand driving, highlighting the 60 jurisdictions that switched sides historically.
  - **Rail networks:** Mainline double-track running direction (RHT, LHT, mixed, or no mainline rail).
  - **Road vs. Rail:** Highlights countries where road traffic and mainline rail run on opposite sides (such as France, Belgium, Italy, Switzerland, Sweden, and Indonesia).
- **1850–2026 timeline:** Interactive year slider with play/pause animation and historical context for major transitions (including Sweden's *Dagen H* in 1967, Iceland in 1968, and Samoa in 2009).
- **3 live geographic projections:** Switch between **Natural Earth**, **Equal Earth**, and an interactive **3D Globe** (drag to spin, auto-rotate toggle, ocean shading, 30° graticule, and automatic far-hemisphere culling for point markers).
- **Pan, zoom, and region presets:** Drag panning, mouse-wheel zoom, `+` / `−` / `Reset` controls, and 9 region presets (including Antarctica).
- **100% self-contained offline HTML:** `traffic-world-map.html` (~266 KB) bundles the Natural Earth topology, all jurisdiction data, and `d3-geo`, `d3-array`, and `topojson-client` inline with zero external network requests.

## Repository Layout

- `prepare_map_data.py` — Parses the Natural Earth topology, country centroids, and Wikipedia snapshots into `world-traffic-data.json`.
- `build_standalone_html.py` — Bundles `world-traffic-data.json` and `vendor/*.js` into the standalone `traffic-world-map.html`.
- `traffic-world-map.html` — Generated single-file interactive map (also deployed as `index.html` on GitHub Pages).
- `world-traffic-data.json` — Compiled dataset for all 211 jurisdictions.
- `countries-110m.json`, `countries-centroids.csv`, `wikipedia-*.wikitext` — Source geometry and reference snapshots.
- `vendor/` — Bundled minified `d3-geo`, `d3-array`, and `topojson-client` libraries.
- `.github/workflows/pages.yml` — GitHub Actions workflow that rebuilds, verifies, and deploys the map to GitHub Pages on every push to `main`.

## Local Rebuild

Requires Python 3.12+ (standard library only — no external Python packages needed):

```sh
python3 prepare_map_data.py
python3 build_standalone_html.py
```

Then open `traffic-world-map.html` directly in any browser.

## Data Sources & Libraries

- **Geometry & centroids:** [Natural Earth 110m](https://www.naturalearthdata.com/) via `world-atlas@2` (`countries-110m.json`) and [Google DSPL](https://developers.google.com/public-data/docs/canonical/countries_csv) canonical ISO country centroids (`countries-centroids.csv`).
- **Traffic handedness & rail data:** Wikipedia (*Left- and right-hand traffic*, *Double-track railway*, and *List of countries by rail transport network size*).
- **Maritime & aviation context:** IMO COLREGs, UNECE CEVNI, and ICAO Annex 2.
- **Mapping libraries (bundled offline):** [d3-geo](https://github.com/d3/d3-geo), [d3-array](https://github.com/d3/d3-array), and [topojson-client](https://github.com/topojson/topojson-client).

## License

MIT License — see [LICENSE](LICENSE) for details.
