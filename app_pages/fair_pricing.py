import pandas as pd
import streamlit as st

from lib import charts, data, headlines, metrics, nav

st.title("Fair pricing", anchor=False)
st.markdown(
    "**Which shelf prices look out of line, and where?** Four checks compare each Lebanese shelf price with something "
    "it should track: the world price, other governorates, its own price a year earlier, and neighbouring countries. "
    "They point inspectors to where to look first. "
    "A flag is a reason to look closer, not proof of overcharging: transport, taxes, packaging or a poor harvest "
    "can all explain a gap."
)
st.caption("For the consumer-protection authority. Each check has its own setting, so you can test whether a "
           "flag depends on one choice.")

summary = st.container()  # filled after the checks run, so it always reflects the current settings
shortlist_box = st.container()  # the page's answer, shown first; filled after the checks below have run
st.subheader("The evidence: four checks", anchor=False)
fmt = lambda m: f"{pd.Timestamp(m):%b %Y}"

# ------------------------------------------------------------------ 1. world vs shelf
with st.container(border=True):
    st.subheader(":material/public: Check 1 · Does the shelf follow the world price?", anchor=False)
    st.caption("For imported staples with a world benchmark: % change in the US-dollar shelf price vs the world price.")
    wvs = data.world_vs_shelf()
    common = wvs.dropna(subset=["world_usd_per_kg", "shelf_usd_per_kg"])
    months = sorted(common["month"].unique())
    c1, c2, c3 = st.columns(3)
    start = c1.selectbox("From", months, index=months.index(metrics.WORLD_START), format_func=fmt, key="w_from")
    end = c2.selectbox("To", months, index=len(months) - 1, format_func=fmt, key="w_to")
    thr = c3.number_input("Flag if shelf beats world by (points)", 5, 100, metrics.WORLD_THRESHOLD_PP, step=5,
                          key="w_thr")
    flags = metrics.world_flags(wvs, pd.Timestamp(start), pd.Timestamp(end), thr)

    if flags.empty:
        world_hits = []
        st.info("No item has both a world and a shelf price in both months. Try a different range.")
    else:
        flags = flags.sort_values("gap_pp", ascending=False)
        # round before display so e.g. -0.4 shows as 0, not "-0"
        flags[["gap_pp", "world_change", "shelf_change"]] = flags[["gap_pp", "world_change", "shelf_change"]].round(0) + 0.0
        flags["status"] = flags["flagged"].map({True: "Investigate", False: "Tracks world price"})
        world_hits = flags.loc[flags["flagged"], "item"].tolist()
        st.dataframe(
            flags[["item", "status", "gap_pp", "world_change", "shelf_change", "benchmark"]],
            hide_index=True,
            column_config={
                "status": st.column_config.TextColumn("Status"),
                "item": "Item",
                "world_change": st.column_config.NumberColumn("World price", format="%+.0f%%"),
                "shelf_change": st.column_config.NumberColumn("Lebanese shelf", format="%+.0f%%"),
                "gap_pp": st.column_config.NumberColumn("Gap (points)", format="%+.0f",
                                                        help="Shelf change minus world change"),
                "benchmark": "World benchmark",
            },
        )
        if world_hits:
            st.warning(f"{len(world_hits)} item(s) flagged: shelf prices moved at least {thr} points more than "
                       "world prices.", icon=":material/flag:")
        item = st.selectbox("Show item", flags["item"].tolist(), key="w_item")
        g = wvs[(wvs["commodity"] == item) & (wvs["month"] >= start) & (wvs["month"] <= end)].copy()
        g0 = g[g["month"] == start].iloc[0]
        g["Lebanese shelf"] = g["shelf_usd_per_kg"] / g0["shelf_usd_per_kg"] * 100
        g["World price"] = g["world_usd_per_kg"] / g0["world_usd_per_kg"] * 100
        long = g.melt(id_vars="month", value_vars=["Lebanese shelf", "World price"], var_name="series",
                      value_name="index").dropna()
        st.altair_chart(charts.lines(long, "month", "index", "series",
                                     {"Lebanese shelf": charts.SLOTS[0], "World price": charts.SLOTS[1]},
                                     f"Index ({fmt(start)} = 100)"))
        note = flags.set_index("item").loc[item, "note"]
        st.caption(f"Both series in US dollars per kg. {note}")
        nav.item_link(item, "fair_pricing", label=f"Everything about {data.short_name(item)}")

# ------------------------------------------------------------------ 2. regional gaps
with st.container(border=True):
    st.subheader(":material/map: Check 2 · Where in Lebanon is the same item dearest?", anchor=False)
    gov = data.governorate()
    months = sorted(gov["month"].unique())
    windows = {"Latest month": 1, f"Last {metrics.REGION_MONTHS} months": metrics.REGION_MONTHS, "Last 12 months": 12}
    default_window = f"Last {metrics.REGION_MONTHS} months"
    c1, c2 = st.columns(2)
    with c1:
        period = st.segmented_control("Period", list(windows), default=default_window, key="r_period")
    ratio_thr = c2.number_input("Flag if dearest ÷ cheapest is at least", 1.1, 3.0, metrics.REGION_RATIO_FLAG,
                                step=0.1, format="%.1f", key="r_thr")
    sel = months[-windows[period or default_window]:]
    gaps = metrics.regional_gaps(gov, sel)
    top_gap = gaps.iloc[0]
    region_hits = gaps.loc[gaps["ratio"] >= ratio_thr, "item"].tolist()
    st.caption(f"Average price per governorate, {fmt(sel[0])} – {fmt(sel[-1])}. Bread excluded (regulated price).")
    gaps["unit"] = gaps["std_unit"].map(data.unit_label)
    gaps["status"] = (gaps["ratio"] >= ratio_thr).map({True: "Investigate", False: "Within range"})
    st.dataframe(
        gaps[["item", "status", "ratio", "most_expensive", "max_price", "cheapest", "min_price", "unit"]],
        hide_index=True,
        column_config={
            "item": "Item",
            "status": "Status",
            "ratio": st.column_config.ProgressColumn("Most ÷ cheapest", format="×%.2f", min_value=1,
                                                     max_value=float(max(2.0, gaps["ratio"].max()))),
            "most_expensive": "Most expensive",
            "max_price": st.column_config.NumberColumn("US$", format="%.2f"),
            "cheapest": "Cheapest",
            "min_price": st.column_config.NumberColumn("US$ ", format="%.2f"),
            "unit": "Unit",
        },
    )
    if region_hits:
        st.warning(f"{len(region_hits)} item(s) flagged: the dearest governorate charges at least ×{ratio_thr:.1f} "
                   "the cheapest.", icon=":material/flag:")
    item = st.selectbox("Show item", gaps["item"].tolist(), key="r_item")
    g = gov[gov["month"].isin(sel) & (gov["commodity"] == item)]
    by_gov = g.groupby("admin1")["price_usd_std"].mean().reset_index()
    unit = data.unit_label(g["std_unit"].iloc[0])
    st.altair_chart(charts.hbars(by_gov, "price_usd_std", "admin1", f"US$ {unit}", value_format=".2f"))
    nav.item_link(item, "fair_pricing", label=f"Everything about {data.short_name(item)}")

# ------------------------------------------------------------------ 3. rising with a stable lira
with st.container(border=True):
    st.subheader(":material/trending_up: Check 3 · What keeps rising while the lira is stable?", anchor=False)
    nat = data.national()
    latest = nat["month"].max()
    fx = data.fx().set_index("month")["lbp_per_usd"]
    steady = headlines.stable_since(fx)
    st.markdown(f"The lira has held at about **{fx.iloc[-1]:,.0f} per dollar since {steady:%b %Y}**, so prices in "
                "dollars should be roughly flat. Items still climbing in dollars are worth a closer look.")
    window_start = latest - pd.DateOffset(months=23)
    if steady > window_start:  # the comparison window includes months when the lira was still moving
        st.warning(f"The lira moved by more than 5% after {window_start:%b %Y}, inside the 24 months this check "
                   "compares, so some of these rises may reflect the currency rather than the shelf.",
                   icon=":material/warning:")
    trend_thr = st.slider("Flag if the 12-month average rose by more than", 0, 50, metrics.TREND_THRESHOLD_PCT,
                          format="%d%%", key="t_thr")
    rc = metrics.rolling_change(nat, latest)
    rc["flag"] = rc["change_pct"] > trend_thr
    st.caption(f"Average US-dollar price over the 12 months to {latest:%b %Y} vs the 12 months before. "
               "Comparing yearly averages removes seasonal swings.")
    nav.clickable_chart(charts.hbars(rc, "change_pct", "item", "% change in average US$ price",
                                     color_field="origin_class", color_scale=charts.ORIGIN_SCALE, value_format="+.0f",
                                     clickable="pick_rising"),
                        key="fp_rising_chart", param="pick_rising", field="item", origin="fair_pricing")
    st.caption("Click a staple's name or its bar to open its profile.")
    flagged = rc[rc["flag"]]
    if len(flagged):
        st.warning("Flagged: " + ", ".join(f"{r.item} ({r.change_pct:+.0f}%)" for r in flagged.itertuples()),
                   icon=":material/flag:")
    else:
        st.success("No item rose above the threshold.", icon=":material/check_circle:")

# ------------------------------------------------------------------ 4. neighbouring countries
with st.container(border=True):
    st.subheader(":material/travel_explore: Check 4 · Is the same staple dearer than next door?", anchor=False)
    nb = data.neighbours()
    countries = sorted(nb["country"].unique())
    c1, c2 = st.columns(2)
    nb_months = c1.segmented_control("Compare over", ["Last 12 months", "Last 6 months", "Last 3 months"],
                                     default="Last 12 months", key="n_period")
    nb_thr = c2.number_input("Flag if Lebanon pays at least × the neighbour median", 1.05, 3.0,
                             metrics.NEIGHBOUR_RATIO_FLAG, step=0.05, format="%.2f", key="n_thr")
    n_m = {"Last 12 months": 12, "Last 6 months": 6, "Last 3 months": 3}[nb_months or "Last 12 months"]
    nb_win = metrics.last_months(nat, n_m)
    cmp = metrics.neighbour_comparison(nat, nb, nb_win)
    nb_hits = cmp.loc[(cmp["ratio"] >= nb_thr) & (cmp["caveat"] == ""), "item"].tolist()
    st.caption(f"Median US-dollar shelf price, {fmt(nb_win[0])} – {fmt(nb_win[-1])}, in Lebanon and in "
               f"{headlines.join_words(countries)} (WFP). Items priced in at least {metrics.NEIGHBOUR_MIN_COUNTRIES} "
               "of these countries. Prices are converted at market exchange rates.")
    if cmp.empty:
        st.info("No staple has prices in enough neighbouring countries for this period.")
    else:
        st.markdown(f"**{headlines.neighbour_headline(cmp)}.**")
        # Items with a caveat (tea's pack size) stay in the table below but not on the chart, where an outlier
        # at ×2.5 squeezes every other staple.
        plot_cmp = cmp[cmp["caveat"] == ""]
        nav.clickable_chart(charts.neighbour_bars(plot_cmp.assign(label=plot_cmp["item"].map(data.short_name)),
                                                  [c for c in countries if c in plot_cmp.columns], label="label",
                                                  clickable="pick_nb", link_field="item",
                                                  units=plot_cmp["std_unit"].map(data.unit_label)),
                            key="fp_nb_chart", param="pick_nb", field="item", origin="fair_pricing")
        left_out = [data.short_name(i) for i in cmp.loc[cmp["caveat"] != "", "item"]]
        st.caption("Each bar: Lebanon's price vs the neighbour median (shaded band = ±5%). Hover a bar for every "
                   "country's price; click a staple's name or bar to open its profile."
                   + (f" Not plotted (see the table): {headlines.join_words(left_out)}." if left_out else ""))
        st.dataframe(
            cmp.assign(status=[("Not flagged: " + c) if c else ("Investigate" if r >= nb_thr else "In line")
                               for r, c in zip(cmp["ratio"], cmp["caveat"])],
                       unit=cmp["std_unit"].map(data.unit_label))[
                ["item", "status", "ratio", "Lebanon", "neighbour_median", "rank", "n_countries", "unit"]],
            hide_index=True,
            column_config={
                "item": "Item", "status": "Status",
                "ratio": st.column_config.NumberColumn("Lebanon ÷ neighbours", format="×%.2f"),
                "Lebanon": st.column_config.NumberColumn("Lebanon US$", format="%.2f"),
                "neighbour_median": st.column_config.NumberColumn("Neighbour median US$", format="%.2f"),
                "rank": st.column_config.NumberColumn("Lebanon's rank", help="1 = most expensive of the countries compared"),
                "n_countries": st.column_config.NumberColumn("Neighbours priced"),
                "unit": "Unit",
            },
        )
        if nb_hits:
            st.warning(f"{len(nb_hits)} item(s) flagged: Lebanon pays at least ×{nb_thr:.2f} the neighbour median.",
                       icon=":material/flag:")
        st.caption("Why prices can differ between countries without anyone overcharging: taxes, subsidies, pack sizes "
                   "(Lebanese prices are mostly for 500–900 g packets) and product varieties. Jordan, Egypt, Iraq and "
                   "Türkiye are compared; Syria and Palestine are left out because their recent prices are distorted by "
                   "currency changes and conflict conditions.")

# ------------------------------------------------------------------ inspection shortlist
check_flags = {
    metrics.CHECKS["world"]: set(world_hits),
    metrics.CHECKS["region"]: set(region_hits),
    metrics.CHECKS["rising"]: set(rc.loc[rc["flag"], "item"]),
    metrics.CHECKS["neighbours"]: set(nb_hits),
}
short = metrics.shortlist(check_flags)
with shortlist_box, st.container(border=True):
    st.subheader(":material/checklist: Inspection shortlist", anchor=False)
    if short.empty:
        st.success("No item is flagged by any check with the current settings.", icon=":material/check_circle:")
    else:
        multi = short[short["n_checks"] > 1]
        st.markdown(f"**{len(short)} staples are worth a closer look"
                    + (f"; {headlines.join_words([data.short_name(i) for i in multi['item']])} by more than one check"
                       if len(multi) else "") + ".** Each check compares the Lebanese shelf price with something it "
                    "should follow. A staple is listed when at least one check finds a gap bigger than its limit:")
        st.markdown(
            f"1. **Shelf vs world price** (imported staples): since {fmt(start)}, the shelf price rose at least "
            f"{thr} points more than the world price of the same commodity.\n"
            f"2. **Gap between governorates:** the dearest governorate charges at least ×{ratio_thr:.1f} the "
            f"cheapest ({(period or default_window).lower()}).\n"
            f"3. **Rising in US$:** with the lira stable, the average US-dollar price of the last 12 months is more "
            f"than {trend_thr}% above the 12 months before.\n"
            f"4. **vs neighbouring countries:** Lebanon pays at least {(nb_thr - 1) * 100:.0f}% more than the median "
            f"of {headlines.join_words(countries)}.")
        keys = {"world": metrics.CHECKS["world"], "region": metrics.CHECKS["region"],
                "rising": metrics.CHECKS["rising"], "neighbours": metrics.CHECKS["neighbours"]}
        ev = headlines.shortlist_evidence(short, keys, flags if len(flags) else pd.DataFrame(), gaps, rc, cmp)
        # every check's result for every listed staple: red ⚑ = a gap past the check's limit, grey = within it
        # (the ⚑ repeats the colour, so the table also reads without colour vision or in print)
        hit = pd.DataFrame({headlines.SHORTLIST_COLUMNS[k]: short[col].to_numpy() for k, col in keys.items()},
                           index=ev.index)
        for col in hit:
            ev[col] = [f"⚑ {t}" if h else t for t, h in zip(ev[col], hit[col])]
        styled = (ev.assign(item=ev["item"].map(data.short_name)).style
                  .apply(lambda _: hit.replace({True: f"color: {charts.STATUS_CRITICAL}; font-weight: 600",
                                                False: f"color: {charts.INK}"}), axis=None, subset=list(hit)))
        st.dataframe(styled, hide_index=True, height=35 * (len(ev) + 1) + 3,
                     column_config={"item": st.column_config.TextColumn("Staple", pinned=True),
                                    "n_checks": st.column_config.NumberColumn("Checks", help="How many of the 4 checks flag it")})
        st.caption("Every check's result for every listed staple: **red ⚑** = a gap bigger than that check's limit, "
                   "grey = within the limit (or the check can't be run for that staple). "
                   "A flag is a reason to look closer, not proof of overcharging. The four checks below show the "
                   "full evidence and let you change each limit.")
        with st.container(horizontal=True):
            for i in short["item"]:
                nav.item_link(i, "fair_pricing", label=data.short_name(i))

# ------------------------------------------------------------------ summary row (top of page)
with summary, st.container(horizontal=True):
    st.metric("On the inspection shortlist", len(short),
              data.short_list(short["item"].head(4).tolist()) + ("…" if len(short) > 4 else ""), delta_color="off",
              delta_arrow="off", border=True, help="Items flagged by at least one check (list at the bottom)")
    st.metric("Check 1 · Beat the world price", len(world_hits), data.short_list(world_hits), delta_color="off",
              delta_arrow="off", border=True, help=f"{fmt(start)} – {fmt(end)}, threshold {thr} points")
    st.metric("Check 2 · Big regional gaps", len(region_hits),
              f"widest: {data.short_name(top_gap['item'])} ×{top_gap.ratio:.1f}", delta_color="off",
              delta_arrow="off", border=True, help=f"Dearest ÷ cheapest governorate at least ×{ratio_thr:.1f}")
    st.metric("Check 3 · Rising with a stable lira", len(flagged), data.short_list(flagged["item"].tolist()),
              delta_color="off", delta_arrow="off", border=True, help=f"Threshold {trend_thr}%")
    st.metric("Check 4 · Dearer than neighbours", len(nb_hits), data.short_list(nb_hits), delta_color="off",
              delta_arrow="off", border=True, help=f"Lebanon at least ×{nb_thr:.2f} the neighbour median")
