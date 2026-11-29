# Solution build instructions (for LLMs and coding agents)

This file tells an AI agent, or a person, how to **build this solution from the repository and run the
dashboard locally**, with a check after every step. It assumes no prior context. Follow the steps in
order and stop at the first failed check; the Troubleshooting table covers the known failures.

- *What* the project is and *why*: [`README.md`](README.md).
- Source files, links and licences: [`raw data/README.md`](raw%20data/README.md).
- Shorter human-oriented setup guide: [`SETUP.md`](SETUP.md).

---

## Quick path

```bash
git clone https://github.com/mariam-929/lebanon-food-prices.git
cd lebanon-food-prices
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1 · Git Bash: source .venv/Scripts/activate
python -m pip install -r requirements.txt
python pipeline/build_data.py        # optional: data/ is committed; the rebuild is byte-identical
python tests/smoke_test.py           # last line must be: ALL CHECKS PASSED
python -m streamlit run streamlit_app.py --server.headless true --server.port 8501
# in a second shell:
curl -s http://localhost:8501/_stcore/health   # prints: ok
```

On Windows set `PYTHONIOENCODING=utf-8` before running Python (see Troubleshooting).

---

## 1. What the solution is

```
raw data/  ──►  pipeline/build_data.py  ──►  data/*.csv  ──►  streamlit_app.py + app_pages/  ──►  http://localhost:8501
(source files)  (all cleaning rules)        (12 cleaned       (reads data/ only; no network,
                                              tables)            no keys, no database)
```

| Path | Role |
|---|---|
| `raw data/` | Original downloads (WFP, CAS, FAO, World Bank, UN Comtrade). **Folder name has a space.** Never edited by code. |
| `pipeline/build_data.py` | Reads `raw data/`, writes the 12 tables in `data/`. Deterministic. |
| `data/` | Cleaned CSVs the app reads. Committed, so the app runs without rebuilding. |
| `streamlit_app.py` | Entry point: page config and top navigation (`st.navigation`). |
| `app_pages/overview.py` | Context figures, Lebanon vs neighbouring countries, one tile per audience, background charts. |
| `app_pages/fair_pricing.py` | Four price checks and the inspection shortlist (consumer-protection audience). |
| `app_pages/local_supply.py` | Self-sufficiency, import bills, suppliers, 2022 price spike, priority screen (UNIDO audience). |
| `app_pages/item_profile.py` | Everything about one staple. Selected with `?item=<name>` in the URL. |
| `app_pages/about.py` | Sources, cleaning, limits, downloads. |
| `lib/data.py` | Cached CSV loaders and item-name helpers. |
| `lib/metrics.py` | The checks, scores and their **default settings**. Pure pandas, no Streamlit. |
| `lib/headlines.py` | Titles and sentences written from the data. Pure pandas. |
| `lib/charts.py` | Altair chart builders and the colour palette; `clickable=` makes a chart's rows open item profiles. |
| `lib/nav.py` | Links into the Item profile (they carry `from=<page>`) and the profile's Back link. |
| `tests/smoke_test.py` | Row counts, key numbers, title wording, check logic, every page runs. |

---

## 2. Prerequisites

| Need | Version | Check |
|---|---|---|
| Python | **3.10 or newer** (developed on 3.12; the code uses `X \| None` types) | `python --version` |
| git | any | `git --version` |
| Disk / network | ~300 MB for the environment; network only for `pip install` | |

No API keys, secrets, accounts, databases or internet access are needed to build or run the app.

## 3. Get the code

```bash
git clone https://github.com/mariam-929/lebanon-food-prices.git
cd lebanon-food-prices
```

**Check:** `ls` shows `streamlit_app.py`, `app_pages`, `lib`, `pipeline`, `data`, `raw data`, `tests`.

> On Windows, clone into a short path (e.g. `C:\dev\`). Some raw file paths are long and a deep folder
> makes `git clone` fail with `Filename too long`.

## 4. Create an isolated environment and install

```bash
python -m venv .venv
# activate (pick one):
#   macOS / Linux:       source .venv/bin/activate
#   Windows PowerShell:  .venv\Scripts\Activate.ps1
#   Windows Git Bash:    source .venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

**Check:**
```bash
python -c "import streamlit, pandas, altair, openpyxl; print('ok', streamlit.__version__, pandas.__version__)"
```
Prints `ok` and a Streamlit version of **1.57 or newer**.

## 5. Build the data (optional)

`data/` is committed, so skip this if you only want to run the app. Run it after any change to
`raw data/` or `pipeline/build_data.py`.

```bash
python pipeline/build_data.py
```

**Check:** it prints one line per table, and the row counts match:

| Table | Rows |
|---|---|
| `affordability_yearly.csv` | 9 |
| `cpi_monthly.csv` | 3,620 |
| `fx_monthly.csv` | 176 |
| `imports_by_partner.csv` | 930 |
| `items.csv` | 29 |
| `neighbours_monthly.csv` | 1,450 |
| `prices_governorate_monthly.csv` | 17,063 |
| `prices_national_monthly.csv` | 2,279 |
| `self_sufficiency_yearly.csv` | 90 |
| `trade_yearly.csv` | 548 |
| `unido_screen.csv` | 12 |
| `world_vs_shelf_monthly.csv` | 1,062 |

With the committed raw data the rebuild is **byte-identical**: `git status data/` shows no changes.

## 6. Verify

```bash
python tests/smoke_test.py
```

**Check:** the last line is `ALL CHECKS PASSED` and the exit code is 0 (44 `[PASS]` lines). Lines such as
`missing ScriptRunContext! This warning can be ignored` and `No runtime found, using MemoryCacheStorageManager`
are normal. The test runs every page headlessly with `streamlit.testing.v1.AppTest`; no server or browser is
needed.

## 7. Run the dashboard locally

```bash
python -m streamlit run streamlit_app.py --server.headless true --server.port 8501
```

Leave it running. `--server.headless true` stops Streamlit opening a browser or asking for an email, which
would block a non-interactive agent. Omit it if a person is running it on their own machine.

**Check** (from a second shell):
```bash
curl -s http://localhost:8501/_stcore/health        # prints: ok
```

Pages:

| URL | Should show |
|---|---|
| `http://localhost:8501/` | Title "Lebanon's staples: where to act first", three context figures, the Lebanon-vs-neighbours dot chart, a Fair pricing tile and a Local supply tile |
| `http://localhost:8501/fair_pricing` | A summary row, Checks 1–4, and an inspection shortlist with links |
| `http://localhost:8501/local_supply` | A summary row, self-sufficiency, import bills, suppliers, the 2022 sunflower-oil tile, the priority screen |
| `http://localhost:8501/item_profile?item=Lentils` | The Lentils profile: status row, price history, governorates, neighbours, supply |
| `http://localhost:8501/about` | The sources table, cleaning steps, limits, download buttons |

The pages are rendered in the browser with JavaScript, so `curl` on a page URL returns only the app shell.
To check content without a browser, rely on step 6 (`AppTest` runs every page). With a browser tool, open the
URLs above and wait about 5 seconds for the charts to draw.

To stop the app press `Ctrl+C`, or end the process. To use another port: `--server.port 8502`.

## 8. Deploy publicly (optional, needs a person)

The public app is hosted on Streamlit Community Cloud. Deploying needs the repository owner's GitHub login
in a browser, so an agent cannot do it alone:

1. Sign in at <https://share.streamlit.io> with GitHub.
2. **Create app** → repository `mariam-929/lebanon-food-prices`, branch `main`, main file `streamlit_app.py`.
3. Every push to `main` redeploys the app.

---

## 9. Rules for changing the solution

Follow these so the app, tests and README stay consistent.

- **Never edit `data/` by hand.** Change `pipeline/build_data.py` (or `raw data/`) and rebuild.
- **After a data change**, update the expected row counts and key numbers in `tests/smoke_test.py` and the
  figures in `README.md`, then rerun step 6.
- **Titles are computed, never typed.** Any number or direction word in a title or sentence ("4 times as
  much", "9 of 12", "steady since Jun 2023") must come from `lib/headlines.py`, so a data refresh can't
  make it false. Add a wording test to `tests/smoke_test.py` for any new headline function.
- **Default check settings live in `lib/metrics.py`** (`WORLD_THRESHOLD_PP`, `REGION_RATIO_FLAG`,
  `TREND_THRESHOLD_PCT`, `NEIGHBOUR_RATIO_FLAG`, …). `metrics.default_checks()` runs all four checks at
  those defaults, so the Overview, Fair pricing and Item profile always agree. Don't duplicate thresholds
  in page files.
- **Links to an item** go through `lib/nav.py`: `nav.item_link(item, origin)` for a link, or build the chart
  with `clickable="<param>"` and render it with `nav.clickable_chart(...)`. Both pass `from=<page>` so the
  profile's Back link returns to the right page.
- **Pages are plain scripts** (no wrapper functions). Shared logic goes in `lib/`; `metrics.py` and
  `headlines.py` must not import Streamlit.
- **Chart rules:** one y-axis per chart, colours from `lib/charts.py` (`SLOTS`, `ORIGIN_SCALE`), no
  overlapping labels, about 5 ticks per numeric axis (set in `charts._base`).
- **Wording is diagnostic and economic**: "flag", "worth a closer look", never "overcharging"; no blame on
  governments, importers or retailers; no war framing.
- **New pages** must be registered in `streamlit_app.py` *and* added to the page list in
  `tests/smoke_test.py`.

## 10. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `UnicodeEncodeError` when printing (Windows) | The console is cp1252 and the data has Arabic/French text. Set `PYTHONIOENCODING=utf-8` (PowerShell: `$env:PYTHONIOENCODING="utf-8"`). |
| `Filename too long` during `git clone` (Windows) | Clone into a short path such as `C:\dev\`, or run `git config --global core.longpaths true` first. |
| `ModuleNotFoundError: No module named 'lib'` | Run every command from the repository root, not from `app_pages/`, `tests/` or `pipeline/`. |
| `TypeError: unsupported operand type(s) for \|` | Python is older than 3.10. Use 3.10+. |
| `TypeError` or `StreamlitAPIException` mentioning `bind`, `query_params`, `height` or `delta_arrow` | Streamlit is too old. `python -m pip install -U "streamlit>=1.57"`. |
| `PermissionError` reading an `.xlsx` in `raw data/` | The file is open in Excel (or locked by OneDrive). Close it; the pipeline also falls back to a temp copy for the World Bank file. |
| Dates in `raw data/wfp_food_prices_lbn.csv` look like `15-08-12` | Expected: the file was once saved by Excel. The pipeline parses both `dd-mm-yy` and ISO dates. Don't "fix" it, and don't open raw CSVs in Excel and save. |
| Shell errors on paths with `raw data` | The folder name has a space; quote it: `ls "raw data"`. |
| Port 8501 already in use | Another app is running there. Add `--server.port 8502`. |
| Code changes in `lib/` don't show up in the running app | Streamlit reloads page scripts on save but may keep imported `lib` modules cached. Stop and restart `streamlit run`. |
| Streamlit asks for an email and waits | Add `--server.headless true`. |
| A smoke-test row count fails after rebuilding | `raw data/` or the pipeline changed. If intended, update `EXPECTED_ROWS` in `tests/smoke_test.py`; if not, `git diff` the pipeline. |
