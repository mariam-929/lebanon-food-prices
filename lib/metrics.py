"""Flag and score computations, kept free of Streamlit so they can be tested and reused."""
import numpy as np
import pandas as pd

# Default settings, shared by the Overview summary and the drill-down pages so both report the same result.
WORLD_START = pd.Timestamp("2024-03-01")  # first month after the lira stabilised with world data for all items
WORLD_THRESHOLD_PP = 20                   # flag if the shelf moved this many points more than the world price
TREND_THRESHOLD_PCT = 15                  # flag if the 12-month average US$ price rose more than this
REGION_MONTHS = 3                         # governorate comparison window
REGION_RATIO_FLAG = 1.5                   # flag if the dearest governorate is at least this multiple of the cheapest
NEIGHBOUR_MONTHS = 12                     # neighbour comparison window (latest months of Lebanese prices)
NEIGHBOUR_RATIO_FLAG = 1.25              # flag if Lebanon pays at least this multiple of the neighbour median
NEIGHBOUR_MIN_COUNTRIES = 2              # compare only items priced in at least this many neighbouring countries
# Lebanese prices for these items are small branded packs while neighbours report loose per-kg prices, so the
# comparison overstates Lebanon. Shown, but never flagged.
PACK_SIZE_CAVEAT = {"Tea": "Lebanon's price is for 160 g branded packets; neighbours report loose tea per kg"}
DEFAULT_WEIGHTS = {"import_dependence": 3, "import_bill": 2, "volatility": 1, "concentration": 2}


def world_flags(wvs: pd.DataFrame, start: pd.Timestamp, end: pd.Timestamp, threshold_pp: float) -> pd.DataFrame:
    """% change of world vs shelf USD/kg between two months. Flag when the shelf moved
    `threshold_pp` points more (up) than the world benchmark."""
    rows = []
    for item, g in wvs.groupby("commodity"):
        g = g.set_index("month")
        if start not in g.index or end not in g.index:
            continue
        w0, w1 = g.loc[start, "world_usd_per_kg"], g.loc[end, "world_usd_per_kg"]
        s0, s1 = g.loc[start, "shelf_usd_per_kg"], g.loc[end, "shelf_usd_per_kg"]
        if pd.isna([w0, w1, s0, s1]).any():
            continue
        wc, sc = (w1 / w0 - 1) * 100, (s1 / s0 - 1) * 100
        rows.append(dict(item=item, benchmark=g["benchmark"].iloc[0], world_change=wc, shelf_change=sc,
                         gap_pp=sc - wc, shelf_end=s1, world_end=w1, flagged=(sc - wc) >= threshold_pp,
                         note=g["note"].iloc[0] if isinstance(g["note"].iloc[0], str) else ""))
    return pd.DataFrame(rows)


def regional_gaps(gov: pd.DataFrame, months: list[pd.Timestamp]) -> pd.DataFrame:
    """Most vs least expensive governorate per item, using the average over `months`."""
    sub = gov[gov["month"].isin(months) & ~gov["regulated_price"]]
    avg = sub.groupby(["commodity", "origin_class", "std_unit", "admin1"])["price_usd_std"].mean().reset_index()
    rows = []
    for (item, origin, unit), g in avg.groupby(["commodity", "origin_class", "std_unit"]):
        if g["admin1"].nunique() < 4:
            continue
        hi, lo = g.loc[g["price_usd_std"].idxmax()], g.loc[g["price_usd_std"].idxmin()]
        rows.append(dict(item=item, origin_class=origin, std_unit=unit, ratio=hi.price_usd_std / lo.price_usd_std,
                         most_expensive=hi.admin1, max_price=hi.price_usd_std,
                         cheapest=lo.admin1, min_price=lo.price_usd_std, n_governorates=g["admin1"].nunique()))
    return pd.DataFrame(rows).sort_values("ratio", ascending=False)


def rolling_change(nat: pd.DataFrame, end: pd.Timestamp) -> pd.DataFrame:
    """Average USD price over the 12 months to `end` vs the 12 months before. Comparing 12-month
    averages removes seasonal swings (e.g. cabbage is ~45% cheaper in summer)."""
    cur = pd.date_range(end - pd.DateOffset(months=11), end, freq="MS")
    prev = pd.date_range(end - pd.DateOffset(months=23), end - pd.DateOffset(months=12), freq="MS")
    d = nat[~nat["regulated_price"]]
    a = d[d["month"].isin(cur)].groupby("commodity")["price_usd_std"].agg(["mean", "count"])
    b = d[d["month"].isin(prev)].groupby("commodity")["price_usd_std"].agg(["mean", "count"])
    t = a.join(b, lsuffix="_cur", rsuffix="_prev").dropna()
    t = t[(t["count_cur"] >= 9) & (t["count_prev"] >= 9)]  # need most months in both windows
    t["change_pct"] = (t["mean_cur"] / t["mean_prev"] - 1) * 100
    meta = d.drop_duplicates("commodity").set_index("commodity")[["origin_class", "std_unit"]]
    return t.join(meta).reset_index().rename(columns={"commodity": "item"}).sort_values("change_pct", ascending=False)


FACTORS = {
    "import_dependence": "Import dependence",
    "import_bill": "Import bill (2024)",
    "volatility": "Shelf-price volatility",
    "concentration": "Supplier concentration",
}


def priority_scores(screen: pd.DataFrame, weights: dict[str, float]) -> pd.DataFrame:
    """Weighted 0-100 screening score. Each factor min-max scaled across groups; missing factors are
    left out of that group's weighted average (and reported)."""
    s = screen.copy()
    raw = pd.DataFrame({
        "import_dependence": 1 - s["self_sufficiency"].clip(0, 1),
        "import_bill": np.log10(s["import_bill_2024_usd"].clip(lower=1)),
        "volatility": s["shelf_volatility_pct"],
        "concentration": s["supplier_hhi"],
    })
    scaled = (raw - raw.min()) / (raw.max() - raw.min()).replace(0, np.nan)
    w = pd.Series(weights, dtype=float)
    present = scaled.notna()
    weighted = (scaled.fillna(0) * w).sum(axis=1)
    denom = (present * w).sum(axis=1).replace(0, np.nan)
    s["score"] = weighted / denom * 100
    s["missing_factors"] = present.apply(lambda r: ", ".join(FACTORS[k] for k, ok in r.items() if not ok and w[k] > 0), axis=1)
    for k in FACTORS:
        s[f"scaled_{k}"] = scaled[k]
    return s.sort_values("score", ascending=False)


def supplier_shares(partners: pd.DataFrame, hs6_codes: list[str], top_n: int = 6) -> pd.DataFrame:
    """Share of import value by partner country for a set of HS6 codes; countries beyond `top_n` become 'Other'."""
    p = partners[partners["cmdCode"].astype(str).str.zfill(6).isin(hs6_codes)]
    share = (p.groupby("partnerDesc")["primaryValue"].sum() / p["primaryValue"].sum()).sort_values(ascending=False)
    top = share.head(top_n)
    if len(share) > top_n:
        top["Other"] = share.iloc[top_n:].sum()
    return top.rename("share").rename_axis("country").reset_index()


def shortlist(flags: dict[str, set[str]]) -> pd.DataFrame:
    """One row per item flagged by at least one check. `flags` maps a check label to the items it flagged.
    Sorted by number of checks flagged, then by name."""
    items = sorted(set().union(*flags.values())) if flags else []
    out = pd.DataFrame([{"item": i, **{k: i in v for k, v in flags.items()}} for i in items],
                       columns=["item", *flags])
    out["n_checks"] = out[list(flags)].sum(axis=1).astype(int)
    return out.sort_values(["n_checks", "item"], ascending=[False, True]).reset_index(drop=True)


def neighbour_comparison(nat: pd.DataFrame, nb: pd.DataFrame, months: list[pd.Timestamp],
                         min_countries: int = NEIGHBOUR_MIN_COUNTRIES) -> pd.DataFrame:
    """Median US$ price per item over `months`: Lebanon vs each neighbouring country. One row per item with
    the neighbour median, Lebanon's ratio to it and Lebanon's rank (1 = dearest of all countries priced)."""
    leb = (nat[nat["month"].isin(months) & ~nat["regulated_price"]]
           .groupby(["commodity", "std_unit"])["price_usd_std"].median().rename("Lebanon").reset_index()
           .rename(columns={"commodity": "item"}))
    by_c = nb[nb["month"].isin(months)].groupby(["item", "std_unit", "country"])["price_usd_std"].median().unstack()
    countries = list(by_c.columns)
    t = leb.merge(by_c.reset_index(), on=["item", "std_unit"])
    t["n_countries"] = t[countries].notna().sum(axis=1)
    t = t[t["n_countries"] >= min_countries].copy()
    t["neighbour_median"] = t[countries].median(axis=1)
    t["ratio"] = t["Lebanon"] / t["neighbour_median"]
    t["rank"] = 1 + (t[countries].gt(t["Lebanon"], axis=0)).sum(axis=1)
    t["caveat"] = t["item"].map(PACK_SIZE_CAVEAT).fillna("")
    return t.sort_values("ratio", ascending=False).reset_index(drop=True)


CHECKS = {"world": "Check 1 · world", "region": "Check 2 · regions", "rising": "Check 3 · rising",
          "neighbours": "Check 4 · neighbours"}


def last_months(nat: pd.DataFrame, n: int) -> list[pd.Timestamp]:
    end = nat["month"].max()
    return list(pd.date_range(end - pd.DateOffset(months=n - 1), end, freq="MS"))


def default_checks(nat: pd.DataFrame, gov: pd.DataFrame, wvs: pd.DataFrame, nb: pd.DataFrame) -> dict:
    """All four checks at their default settings: the same results the Fair pricing page shows on arrival."""
    world_end = wvs.dropna(subset=["world_usd_per_kg", "shelf_usd_per_kg"])["month"].max()
    world = world_flags(wvs, WORLD_START, world_end, WORLD_THRESHOLD_PP)
    gaps = regional_gaps(gov, sorted(gov["month"].unique())[-REGION_MONTHS:])
    rising = rolling_change(nat, nat["month"].max())
    cmp = neighbour_comparison(nat, nb, last_months(nat, NEIGHBOUR_MONTHS))
    flags = {
        CHECKS["world"]: set(world.loc[world["flagged"], "item"]) if len(world) else set(),
        CHECKS["region"]: set(gaps.loc[gaps["ratio"] >= REGION_RATIO_FLAG, "item"]),
        CHECKS["rising"]: set(rising.loc[rising["change_pct"] > TREND_THRESHOLD_PCT, "item"]),
        CHECKS["neighbours"]: set(cmp.loc[(cmp["ratio"] >= NEIGHBOUR_RATIO_FLAG) & (cmp["caveat"] == ""), "item"]),
    }
    return dict(world=world, world_end=world_end, gaps=gaps, rising=rising, neighbours=cmp, flags=flags)
