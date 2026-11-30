"""Smoke test: checks the cleaned data against known values and runs every page headlessly.

Run from the repository root:  python tests/smoke_test.py
Exit code 0 = everything passed.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT / "data"
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}{' - ' + detail if detail else ''}")
    if not ok:
        failures.append(name)


# 1. cleaned tables exist and have the expected size
EXPECTED_ROWS = {
    "prices_governorate_monthly.csv": 17_063, "prices_national_monthly.csv": 2_279,
    "world_vs_shelf_monthly.csv": 1_062, "cpi_monthly.csv": 3_620, "fx_monthly.csv": 176,
    "items.csv": 29, "affordability_yearly.csv": 9, "trade_yearly.csv": 548,
    "self_sufficiency_yearly.csv": 90, "unido_screen.csv": 12, "imports_by_partner.csv": 930,
    "neighbours_monthly.csv": 1_450,
}
for f, n in EXPECTED_ROWS.items():
    path = DATA / f
    rows = len(pd.read_csv(path)) if path.exists() else -1
    check(f"data/{f} rows", rows == n, f"got {rows}, expected {n}")

# 2. key numbers quoted in the README
cpi = pd.read_csv(DATA / "cpi_monthly.csv", parse_dates=["month"]).pivot_table(
    index="month", columns="division", values="index_dec2013_100")
food = cpi.loc["2026-08-01", "Food and non-alcoholic beverages"] / cpi.loc["2019-12-01", "Food and non-alcoholic beverages"]
check("food CPI multiple Dec 2019 -> Aug 2026 is ~304", abs(food - 304) < 1, f"{food:.1f}")

nat = pd.read_csv(DATA / "prices_national_monthly.csv", parse_dates=["month"])
sugar = nat[(nat.commodity == "Sugar (white)") & (nat.month == "2026-03-01")].price_usd_std.iloc[0]
check("sugar shelf price Mar 2026 ~ US$0.94/kg (USD recomputed at market rate)", abs(sugar - 0.94) < 0.01, f"{sugar:.3f}")

screen = pd.read_csv(DATA / "unido_screen.csv").set_index("group")
lent = screen.loc["Lentils", "self_sufficiency"]
check("lentil self-sufficiency ~14%", abs(lent - 0.143) < 0.005, f"{lent:.3f}")

# 3. titles are written from the data: feed made-up numbers and check the wording follows them
from lib import headlines as h  # noqa: E402

dec19 = pd.Timestamp("2019-12-01")
check("headline: food x4 vs all -> '4 times as much'", "4 times as much" in h.cpi_headline(304, 76, dec19))
check("headline: food = all -> 'about as fast'", "about as fast" in h.cpi_headline(100, 98, dec19))
check("headline: food < all -> 'more slowly'", "more slowly" in h.cpi_headline(50, 100, dec19))
aff_up = pd.DataFrame({"pct_unable_to_afford": [0.1, 46.0]}, index=[2019, 2025])
aff_dn = pd.DataFrame({"pct_unable_to_afford": [46.0, 30.0]}, index=[2024, 2025])
check("headline: affordability rising -> 'up from'", "46% of people couldn't afford a healthy diet in 2025, up from"
      in h.affordability_headline(aff_up))
check("headline: affordability falling -> 'down from'", "down from" in h.affordability_headline(aff_dn))
chg = pd.DataFrame({"commodity": ["A", "B", "C"], "multiple": [2.0, 0.8, 1.5],
                    "origin_class": ["Mostly local", "Mostly imported", "Mostly local"]})
title, cap = h.usd_change_headline(chg, pd.Timestamp("2021-03-01"), pd.Timestamp("2026-08-01"))
check("headline: US$ change counts the rises", title.startswith("2 of 3 foods cost more"), title)
check("headline: US$ change names the origin that rose most", "Mostly local items rose most" in cap, cap)
fx_s = pd.Series([1500, 20000, 89000, 89500, 89700],
                 index=pd.to_datetime(["2019-12-01", "2022-01-01", "2023-03-01", "2024-01-01", "2026-08-01"]))
check("headline: lira steady since the first month within 5%", h.stable_since(fx_s) == pd.Timestamp("2023-03-01"),
      str(h.stable_since(fx_s)))
check("headline: month gaps grouped", h.month_ranges(pd.to_datetime(["2020-04-01", "2020-05-01", "2026-04-01"]))
      == "Apr–May 2020, Apr 2026")
check("headline: real data still says food rose 4x as much",
      "4 times as much" in h.cpi_headline(food, cpi.loc["2026-08-01", "Consumer price index"]
                                          / cpi.loc["2019-12-01", "Consumer price index"], dec19))

cst = pd.DataFrame({"usd_per_day": [0.87, 4.54]}, index=[2019, 2025])
check("headline: diet cost 4.54 vs 0.87 -> '5.2 times its 2019 cost'",
      h.diet_cost_headline(cst) == "A healthy diet cost about US$4.54 per person per day in 2025, 5.2 times its 2019 cost in dollars",
      h.diet_cost_headline(cst))
check("headline: diet cost falling -> 'less in dollars'",
      "less in dollars" in h.diet_cost_headline(pd.DataFrame({"usd_per_day": [4.0, 3.0]}, index=[2019, 2025])))
aff_real = pd.read_csv(DATA / "affordability_yearly.csv").set_index("year")
fx_real = pd.read_csv(DATA / "fx_monthly.csv", parse_dates=["month"])
rate25 = fx_real[fx_real["month"].dt.year == 2025]["lbp_per_usd"].mean()
diet25 = aff_real.loc[2025, "healthy_diet_lbp_per_day"] / rate25
check("healthy diet 2025 ~ US$4.54 per person per day (README figure)", abs(diet25 - 4.54) < 0.01, f"{diet25:.2f}")

# 4. every page runs without an exception, opened through the app's navigation (pages link to each other,
#    and links only resolve inside the full app)
from streamlit.testing.v1 import AppTest  # noqa: E402

for page in ["app_pages/overview.py", "app_pages/fair_pricing.py", "app_pages/local_supply.py",
             "app_pages/item_profile.py", "app_pages/about.py"]:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=120)
    at.run()
    if page != "app_pages/overview.py":  # the default page
        at.switch_page(page).run()
    errs = [str(e.value)[:200] for e in at.exception]
    check(f"{page} runs", not errs, "; ".join(errs))

# 5. inspection shortlist combines the checks
from lib import metrics  # noqa: E402

sl = metrics.shortlist({"world": {"Rice"}, "region": {"Rice"}, "rising": {"Carrots"}, "neighbours": set()})
check("shortlist: Rice flagged twice comes first",
      sl["item"].tolist() == ["Rice", "Carrots"] and sl["n_checks"].tolist() == [2, 1], str(sl.to_dict("list")))

# 5b. neighbour comparison: ratio to the neighbour median and Lebanon's rank, on made-up prices
m = [pd.Timestamp("2026-08-01")]
fake_nat = pd.DataFrame({"month": m * 2, "commodity": ["Lentils", "Salt"], "std_unit": ["kg", "kg"],
                         "regulated_price": [False, False], "price_usd_std": [2.0, 0.4]})
fake_nb = pd.DataFrame({"month": m * 4, "item": ["Lentils", "Lentils", "Salt", "Salt"], "std_unit": ["kg"] * 4,
                        "country": ["Jordan", "Iraq", "Jordan", "Iraq"], "price_usd_std": [1.0, 1.5, 0.5, 0.6]})
nc = metrics.neighbour_comparison(fake_nat, fake_nb, m).set_index("item")
check("neighbours: Lentils = 2.0 / median(1.0, 1.5) = x1.6, dearest", abs(nc.loc["Lentils", "ratio"] - 1.6) < 1e-9
      and nc.loc["Lentils", "rank"] == 1, str(nc.loc["Lentils", ["ratio", "rank"]].to_dict()))
check("neighbours: Salt cheaper than both -> rank 3", nc.loc["Salt", "rank"] == 3)
_h = h.neighbour_headline(pd.DataFrame({"ratio": [1.6, 1.2, 1.02, 0.7], "rank": [1, 2, 1, 3],
                                                "caveat": ["", "", "", ""]}))
check("neighbours: headline says what the count is ('For 1 of them ... most expensive')",
      _h == "2 of 4 staples cost over 5% more in Lebanon than the neighbour median. For 1 of them, Lebanon is the "
            "most expensive of all countries compared", _h)
_short = pd.DataFrame({"item": ["Rice"], "W": [True], "R": [False], "U": [True], "N": [True], "n_checks": [3]})
_ev = h.shortlist_evidence(_short, {"world": "W", "region": "R", "rising": "U", "neighbours": "N"},
                           pd.DataFrame({"item": ["Rice"], "shelf_change": [16.2], "world_change": [-23.4]}),
                           pd.DataFrame({"item": ["Salt"], "ratio": [1.7], "most_expensive": ["Beirut"], "cheapest": ["Akkar"]}),
                           pd.DataFrame({"item": ["Rice"], "change_pct": [18.0]}),
                           pd.DataFrame({"item": ["Rice"], "ratio": [1.42], "rank": [1]})).iloc[0]
check("shortlist: every check shows its result; one that can't run says why",
      list(_ev.iloc[2:]) == ["shelf +16%, world −23%", "too few governorates priced", "+18% in a year",
                             "+42% vs median (most expensive)"],
      str(list(_ev)))
from lib import charts  # noqa: E402
_keys = {"world": "W", "region": "R", "rising": "U", "neighbours": "N"}
_ev_all = h.shortlist_evidence(_short, _keys, pd.DataFrame({"item": ["Rice"], "shelf_change": [16.2], "world_change": [-23.4]}),
                               pd.DataFrame({"item": ["Salt"], "ratio": [1.7], "most_expensive": ["Beirut"], "cheapest": ["Akkar"]}),
                               pd.DataFrame({"item": ["Rice"], "change_pct": [18.0]}),
                               pd.DataFrame({"item": ["Rice"], "ratio": [1.42], "rank": [1]}))
_sty = charts.shortlist_styled(_ev_all, _short, _keys, h.SHORTLIST_COLUMNS)
_css = _sty._compute().ctx
check("shortlist table: flagged cells start with ⚑ and are red, others grey",
      _sty.data.iloc[0, 2].startswith("⚑ ") and not _sty.data.iloc[0, 3].startswith("⚑")
      and ("color", charts.STATUS_CRITICAL) in _css[(0, 2)] and ("color", charts.INK) in _css[(0, 3)],
      f"{list(_sty.data.iloc[0])} {dict(_css)}")
nb_real = pd.read_csv(DATA / "neighbours_monthly.csv", parse_dates=["month"])
check("neighbours: no Syria or Palestine", not set(nb_real["country"]) & {"Syria", "Palestine", "State of Palestine"},
      str(sorted(nb_real["country"].unique())))
real = metrics.neighbour_comparison(nat, nb_real, metrics.last_months(nat, 12)).set_index("item")
check("neighbours: pasta ~x1.70 the neighbour median (README figure)",
      abs(real.loc["Pasta (spaghetti)", "ratio"] - 1.70) < 0.02, f"{real.loc['Pasta (spaghetti)', 'ratio']:.2f}")

# 6. the item profile opens for every kind of item (world benchmark, multi-item group, assumed ~0% production,
#    regulated price, no supply group, no longer priced)
for item in ["Rice (imported, Egyptian)", "Bulgur (brown)", "Tea", "Bread (pita)", "Apples", "Lentils (red)"]:
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=120)
    at.run()
    at.switch_page("app_pages/item_profile.py").run()
    at.session_state["item"] = item
    at.run()
    errs = [str(e.value)[:200] for e in at.exception]
    picked = at.selectbox(key="item").value
    check(f"item profile: {item}", not errs and picked == item, "; ".join(errs) or f"showing {picked}")

print(f"\n{'ALL CHECKS PASSED' if not failures else f'{len(failures)} CHECK(S) FAILED: ' + ', '.join(failures)}")
sys.exit(1 if failures else 0)
