"""Titles and sentences written from the data, so they stay true when the data is refreshed.

Rule: a title may state a finding, but every number and every direction word in it ("faster", "most",
"stable") is computed here. Wording changes with the result instead of going stale. No Streamlit imports,
so the smoke test can check the wording against made-up data.
"""
import re

import pandas as pd


def month_ranges(months: list[pd.Timestamp]) -> str:
    """[Apr 2020, May 2020, Apr 2026] -> 'Apr–May 2020, Apr 2026'."""
    months = sorted(pd.Timestamp(m) for m in months)
    runs: list[list[pd.Timestamp]] = []
    for m in months:
        if runs and m == runs[-1][-1] + pd.DateOffset(months=1):
            runs[-1].append(m)
        else:
            runs.append([m])
    out = []
    for r in runs:
        a, b = r[0], r[-1]
        if a == b:
            out.append(f"{a:%b %Y}")
        elif a.year == b.year:
            out.append(f"{a:%b}–{b:%b %Y}")
        else:
            out.append(f"{a:%b %Y}–{b:%b %Y}")
    return ", ".join(out)


def missing_months(s: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> list[pd.Timestamp]:
    """Months between start and end where a monthly series (indexed by month) has no value."""
    full = pd.date_range(start, end, freq="MS")
    return [m for m in full if m not in s.index or pd.isna(s.get(m))]


def stable_since(rate: pd.Series, tolerance: float = 0.05) -> pd.Timestamp:
    """First month of the latest run in which the rate stayed within ±tolerance of its latest value."""
    rate = rate.dropna().sort_index()
    latest = rate.iloc[-1]
    since = rate.index[-1]
    for month, v in rate.iloc[::-1].items():
        if abs(v / latest - 1) > tolerance:
            break
        since = month
    return since


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def rank_phrase(rank: int) -> str:
    """1 -> 'the fastest-rising', 2 -> 'the 2nd fastest-rising'."""
    return "the fastest-rising" if rank == 1 else f"the {ordinal(rank)} fastest-rising"


def cpi_headline(food_x: float, all_x: float, since: pd.Timestamp) -> str:
    r = food_x / all_x
    if r >= 1.5:
        return f"Since {since:%b %Y}, food prices rose {r:.0f} times as much as prices overall" if r >= 2.5 else \
               f"Since {since:%b %Y}, food prices rose {r:.1f} times as much as prices overall"
    if r > 1.1:
        return f"Since {since:%b %Y}, food prices rose faster than prices overall"
    if r >= 0.9:
        return f"Since {since:%b %Y}, food prices rose about as fast as prices overall"
    return f"Since {since:%b %Y}, food prices rose more slowly than prices overall"


def affordability_headline(aff: pd.DataFrame) -> str:
    """aff indexed by year with pct_unable_to_afford."""
    y1, y0 = aff.index.max(), aff.index.min()
    p1, p0 = aff.loc[y1, "pct_unable_to_afford"], aff.loc[y0, "pct_unable_to_afford"]
    verb = "up from" if p1 > p0 else "down from" if p1 < p0 else "the same as"
    return f"{p1:.0f}% of people couldn't afford a healthy diet in {y1}, {verb} {p0:.1f}% in {y0}"


def usd_change_headline(chg: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp) -> tuple[str, str]:
    """chg has commodity, multiple (end ÷ start US$ price) and origin_class. Returns (title, caption)."""
    n, up = len(chg), int((chg["multiple"] > 1).sum())
    if up == n:
        title = f"All {n} foods cost more in dollars in {end:%b %Y} than in {start:%b %Y}"
    elif up == 0:
        title = f"All {n} foods cost less in dollars in {end:%b %Y} than in {start:%b %Y}"
    else:
        title = f"{up} of {n} foods cost more in dollars in {end:%b %Y} than in {start:%b %Y}"
    top = chg.loc[chg["multiple"].idxmax()]
    by_origin = chg.groupby("origin_class")["multiple"].median().sort_values(ascending=False)
    caption = (f"Shelf price in US dollars at the parallel-market rate, {end:%b %Y} ÷ {start:%b %Y}. Biggest rise: "
               f"{top.commodity} (×{top.multiple:.1f}).")
    if len(by_origin) > 1:
        caption += f" {by_origin.index[0]} items rose most (median ×{by_origin.iloc[0]:.1f})."
    return title, caption


def diet_cost_headline(cost: pd.DataFrame, base_year: int = 2019) -> str:
    """cost indexed by year with usd_per_day. 'A healthy diet cost about US$4.54 per person per day in 2025,
    5.2 times its 2019 cost in dollars' (wording follows the direction of the change)."""
    y1 = cost.index.max()
    v1 = cost.loc[y1, "usd_per_day"]
    head = f"A healthy diet cost about US${v1:.2f} per person per day in {y1}"
    if base_year not in cost.index or base_year == y1:
        return head
    r = v1 / cost.loc[base_year, "usd_per_day"]
    if r >= 1.1:
        return head + f", {r:.1f} times its {base_year} cost in dollars"
    if r > 0.9:
        return head + f", about the same in dollars as in {base_year}"
    return head + f", less in dollars than in {base_year}"


def price_vs_base(name: str, multiple: float, base: pd.Timestamp) -> str:
    """'Lentils: 1.8 times the Dec 2019 price, in dollars'. 'Name: ...' form avoids singular/plural verbs."""
    if multiple >= 1.1:
        return f"{name}: {multiple:.1f} times the {base:%b %Y} price, in dollars"
    if multiple > 0.9:
        return f"{name}: about the same dollar price as in {base:%b %Y}"
    return f"{name}: cheaper in dollars than in {base:%b %Y} (×{multiple:.2f})"


def neighbour_headline(cmp: pd.DataFrame) -> str:
    """'9 of 12 staples cost over 5% more in Lebanon than the neighbour median. For 5 of them, Lebanon is the most
    expensive of all countries compared'. Second sentence names what the 5 are (a reviewer asked "5 what?").
    Items with a pack-size caveat are left out of the count; within ±5% counts as level, not dearer."""
    c = cmp[cmp["caveat"] == ""] if "caveat" in cmp else cmp
    n, dearer, top = len(c), int((c["ratio"] > 1.05).sum()), int(((c["rank"] == 1) & (c["ratio"] > 1.05)).sum())
    if dearer == 0:
        return f"None of {n} staples costs more than 5% above the neighbour median in Lebanon"
    head = (f"All {n} staples compared cost over 5% more in Lebanon than the neighbour median" if dearer == n else
            f"{dearer} of {n} staples cost over 5% more in Lebanon than the neighbour median")
    return head + (f". For {top} of them, Lebanon is the most expensive of all countries compared" if top else "")


def years_label(years) -> str:
    """[2022, 2023, 2024] -> '2022-24'; [2024] -> '2024'."""
    ys = sorted({int(y) for y in years})
    if not ys:
        return ""
    if ys[0] == ys[-1]:
        return str(ys[0])
    return f"{ys[0]}-{str(ys[-1])[-2:]}" if str(ys[0])[:2] == str(ys[-1])[:2] else f"{ys[0]}-{ys[-1]}"


def bill_years(columns) -> tuple[int, int]:
    """Years of the import-bill columns in unido_screen, e.g. ('import_bill_2019_usd', 'import_bill_2024_usd') -> (2019, 2024)."""
    ys = sorted(int(m.group(1)) for c in columns if (m := re.fullmatch(r"import_bill_(\d{4})_usd", c)))
    return ys[0], ys[-1]


def bill_column(year: int) -> str:
    return f"import_bill_{year}_usd"


def join_words(items: list[str]) -> str:
    """['a', 'b', 'c'] -> 'a, b and c'."""
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1] if items else ""


SHORTLIST_COLUMNS = {"world": "1 · Shelf vs world price", "region": "2 · Gap between governorates",
                     "rising": "3 · Rising in US$", "neighbours": "4 · vs neighbouring countries"}


def _signed(v: float) -> str:
    return f"+{v:.0f}%" if round(v) > 0 else f"−{abs(v):.0f}%" if round(v) < 0 else "0%"


def shortlist_evidence(short: pd.DataFrame, labels: dict[str, str], world: pd.DataFrame, gaps: pd.DataFrame,
                       rising: pd.DataFrame, cmp: pd.DataFrame) -> pd.DataFrame:
    """The inspection shortlist with every check's result for every listed item, flagged or not, so a reader sees
    *why* an item is listed ("shelf +16%, world −23%") and how close the other checks came ("+3% in a year").
    `labels` maps a check key (world, region, rising, neighbours) to its column in `short`; returns columns item,
    n_checks and SHORTLIST_COLUMNS' names. A check that can't be run for an item says why (e.g. "no world price");
    which cells are flags is in `short`'s check columns."""
    w = world.set_index("item") if len(world) else pd.DataFrame()
    g, r, c = gaps.set_index("item"), rising.set_index("item"), cmp.set_index("item")
    text = {
        "world": lambda i: (f"shelf {_signed(w.loc[i, 'shelf_change'])}, world {_signed(w.loc[i, 'world_change'])}"
                            if i in w.index else "no world price"),
        "region": lambda i: (f"×{g.loc[i, 'ratio']:.1f} ({g.loc[i, 'most_expensive']} vs {g.loc[i, 'cheapest']})"
                             if i in g.index else "too few governorates priced"),
        "rising": lambda i: f"{_signed(r.loc[i, 'change_pct'])} in a year" if i in r.index else "no recent prices",
        "neighbours": lambda i: ("not compared: pack sizes differ" if i in c.index and c.get("caveat", pd.Series(dtype=str)).get(i) else
                                 f"{_signed((c.loc[i, 'ratio'] - 1) * 100)} vs median"
                                 + (" (most expensive)" if c.loc[i, "rank"] == 1 else "")
                                 if i in c.index else "not priced next door"),
    }
    out = short[["item", "n_checks"]].copy()
    for key in labels:
        out[SHORTLIST_COLUMNS[key]] = [text[key](i) for i in short["item"]]
    return out
