import altair as alt
import pandas as pd
import streamlit as st

from lib import charts, data, headlines, metrics, nav

nav.back_link()  # back to the page the reader came from
st.title("Item profile", anchor=False)
st.markdown("Everything the dashboard knows about **one staple**: its price, how it compares with world prices and "
            "across Lebanon, and how much of it Lebanon grows.")

nat = data.national()
last_priced = nat.groupby("commodity")["month"].max()
items = sorted(last_priced[last_priced >= "2021-01-01"].index)
# Bound to the URL (?item=...), so the Fair pricing and Local supply pages can link straight to an item.
item = st.selectbox("Staple", items, index=items.index("Lentils") if "Lentils" in items else 0, key="item",
                    bind="query-params")
name = data.short_name(item)

g = nat[nat["commodity"] == item].sort_values("month")
meta = g.iloc[-1]
unit = data.unit_label(meta["std_unit"])
latest, data_end = g["month"].max(), nat["month"].max()
current = latest >= data_end - pd.DateOffset(months=11)
fmt = lambda m: f"{pd.Timestamp(m):%b %Y}"

st.caption(f"{meta['category'].capitalize()} · {meta['origin_class']} · prices {unit} · last priced {fmt(latest)}"
           + (" · price set by the government, so excluded from the checks" if meta["regulated_price"] else ""))
if not current:
    st.info(f"WFP stopped pricing {item} after {fmt(latest)}, so the fair-pricing checks don't apply. "
            "Its price history is still shown.", icon=":material/history:")

# ------------------------------------------------------------------ status row: the four checks for this item
wvs, gov, nb = data.world_vs_shelf(), data.governorate(), data.neighbours()
res = metrics.default_checks(nat, gov, wvs, nb)  # Fair pricing defaults
world_end = res["world_end"]
wf = res["world"][res["world"]["item"] == item] if len(res["world"]) else res["world"]
region_months = sorted(gov["month"].unique())[-metrics.REGION_MONTHS:]
gp = res["gaps"][res["gaps"]["item"] == item]
rc = res["rising"][res["rising"]["item"] == item]
nbc = res["neighbours"][res["neighbours"]["item"] == item]
nb_win = metrics.last_months(nat, metrics.NEIGHBOUR_MONTHS)
group = data.item_group(item)
screen = data.unido_screen().set_index("group")

prev = g[g["month"] == latest - pd.DateOffset(months=12)]
with st.container(horizontal=True):
    st.metric(f"Shelf price, {fmt(latest)}", f"US$ {meta['price_usd_std']:.2f}",
              f"{(meta['price_usd_std'] / prev['price_usd_std'].iloc[0] - 1) * 100:+.0f}% on a year earlier"
              if len(prev) else "no price a year earlier", delta_color="off", delta_arrow="off", border=True,
              help=f"National median, US$ {unit}, at the parallel-market rate")
    if len(wf):
        r = wf.iloc[0]
        st.metric("Check 1 · vs world price", "Investigate" if r.flagged else "Tracks world price",
                  f"shelf {r.shelf_change:+.0f}% vs world {r.world_change:+.0f}%", delta_color="off", delta_arrow="off",
                  border=True, help=f"{fmt(metrics.WORLD_START)} – {fmt(world_end)}, flag at "
                                    f"{metrics.WORLD_THRESHOLD_PP} points (Fair pricing defaults)")
    else:
        st.metric("Check 1 · vs world price", "No benchmark", "no comparable world price", delta_color="off",
                  delta_arrow="off", border=True)
    if len(gp):
        r = gp.iloc[0]
        st.metric("Check 2 · regional gap", f"×{r.ratio:.2f}" + (" · flagged" if r.ratio >= metrics.REGION_RATIO_FLAG else ""),
                  f"{r.most_expensive} vs {r.cheapest}", delta_color="off", delta_arrow="off", border=True,
                  help=f"Dearest ÷ cheapest governorate, {fmt(region_months[0])} – {fmt(region_months[-1])}; "
                       f"flag at ×{metrics.REGION_RATIO_FLAG}")
    else:
        st.metric("Check 2 · regional gap", "n/a", "too few governorates priced recently", delta_color="off",
                  delta_arrow="off", border=True)
    if len(rc):
        r = rc.iloc[0]
        st.metric("Check 3 · 12-month change", f"{r.change_pct:+.0f}%" + (" · flagged" if r.change_pct > metrics.TREND_THRESHOLD_PCT else ""),
                  "average US$ price vs the year before", delta_color="off", delta_arrow="off", border=True,
                  help=f"Flag above {metrics.TREND_THRESHOLD_PCT}%")
    else:
        st.metric("Check 3 · 12-month change", "n/a", "not enough recent prices", delta_color="off", delta_arrow="off",
                  border=True)
    if len(nbc):
        r = nbc.iloc[0]
        flagged = r.ratio >= metrics.NEIGHBOUR_RATIO_FLAG and not r.caveat
        st.metric("Check 4 · vs neighbours", f"×{r.ratio:.2f}" + (" · flagged" if flagged else ""),
                  f"most expensive of {r.n_countries + 1} countries" if r["rank"] == 1 else f"rank {r['rank']} of {r.n_countries + 1}",
                  delta_color="off", delta_arrow="off", border=True,
                  help=f"Lebanon ÷ neighbour median, {fmt(nb_win[0])} – {fmt(nb_win[-1])}; flag at "
                       f"×{metrics.NEIGHBOUR_RATIO_FLAG}" + (f". Not flagged: {r.caveat}" if r.caveat else ""))
    else:
        st.metric("Check 4 · vs neighbours", "n/a", "too few neighbours price it", delta_color="off",
                  delta_arrow="off", border=True)
    if group:
        st.metric("Grown in Lebanon", f"{screen.loc[group, 'self_sufficiency']:.0%}",
                  f"{group}" + (" (assumed)" if str(screen.loc[group, "self_sufficiency_basis"]).startswith("Assumed") else ""),
                  delta_color="off", delta_arrow="off", border=True, help=screen.loc[group, "self_sufficiency_basis"])

# ------------------------------------------------------------------ price history
base = pd.Timestamp("2019-12-01")
w = wvs[(wvs["commodity"] == item) & (wvs["month"] >= "2019-01-01")]
with st.container(border=True):
    head = st.container()
    hist = g[g["month"] >= "2019-01-01"]
    # Compare with Dec 2019 (pre-crisis); items WFP started pricing later are compared with their first month.
    ref = hist[hist["month"] >= base].head(1)
    if len(ref) and ref["month"].iloc[0] < latest:
        head.subheader(headlines.price_vs_base(name, meta["price_usd_std"] / ref["price_usd_std"].iloc[0],
                                               ref["month"].iloc[0]), anchor=False)
    else:
        head.subheader(f"{name}: shelf price in US dollars", anchor=False)
    if w["world_usd_per_kg"].notna().any() and w["shelf_usd_per_kg"].notna().any():
        bench = w["benchmark"].iloc[0]
        long = w.rename(columns={"shelf_usd_per_kg": "Lebanese shelf", "world_usd_per_kg": f"World ({bench})"}).melt(
            id_vars="month", value_vars=["Lebanese shelf", f"World ({bench})"], var_name="series", value_name="usd").dropna()
        head.caption(f"US dollars per kg, at the parallel-market rate. The gap between the lines covers transport, "
                     "duties, packaging and margins, plus any difference between the world benchmark and the product "
                     f"on the shelf. {w['note'].dropna().iloc[0] if w['note'].notna().any() else ''}")
        st.altair_chart(charts.lines(long, "month", "usd", "series",
                                     {"Lebanese shelf": charts.SLOTS[0], f"World ({bench})": charts.SLOTS[1]},
                                     "US$ per kg", y_format=".2f"))
    else:
        head.caption(f"National median, US$ {unit}, at the parallel-market rate. No comparable world price.")
        hist = hist.assign(series="Lebanese shelf")
        st.altair_chart(charts.lines(hist, "month", "price_usd_std", "series", {"Lebanese shelf": charts.SLOTS[0]},
                                     f"US$ {unit}", y_format=".2f"))

# ------------------------------------------------------------------ across Lebanon
with st.container(border=True):
    gg = gov[(gov["commodity"] == item) & gov["month"].isin(region_months)]
    by_gov = gg.groupby("admin1")["price_usd_std"].mean().reset_index()
    if by_gov["admin1"].nunique() >= 2:
        hi, lo = by_gov.loc[by_gov["price_usd_std"].idxmax()], by_gov.loc[by_gov["price_usd_std"].idxmin()]
        st.subheader(f"{name}: dearest in {hi.admin1}, ×{hi.price_usd_std / lo.price_usd_std:.2f} the price in "
                     f"{lo.admin1}", anchor=False)
        st.caption(f"Average US$ {unit} per governorate, {fmt(region_months[0])} – {fmt(region_months[-1])}.")
        st.altair_chart(charts.hbars(by_gov, "price_usd_std", "admin1", f"US$ {unit}", value_format=".2f"))
    else:
        st.subheader(f"{name} across Lebanon", anchor=False)
        st.info(f"No governorate prices for {item} in {fmt(region_months[0])} – {fmt(region_months[-1])}.")

# ------------------------------------------------------------------ neighbouring countries
nbi = nb[(nb["item"] == item) & nb["month"].isin(nb_win)].groupby("country")["price_usd_std"].median()
if len(nbi):
    with st.container(border=True):
        leb = g[g["month"].isin(nb_win)]["price_usd_std"].median()
        by_c = pd.concat([pd.Series({"Lebanon": leb}), nbi]).dropna().rename("usd").rename_axis("country").reset_index()
        others = by_c[by_c["country"] != "Lebanon"]
        if pd.notna(leb) and len(others):
            dearer = int((others["usd"] < leb).sum())
            st.subheader(f"{name}: dearer in Lebanon than in {dearer} of {len(others)} neighbouring countries"
                         if dearer else f"{name}: cheaper in Lebanon than in every neighbouring country priced",
                         anchor=False)
        else:
            st.subheader(f"{name} in neighbouring countries", anchor=False)
        st.caption(f"Median US$ {unit}, {fmt(nb_win[0])} – {fmt(nb_win[-1])} (WFP, market exchange rates). Taxes, "
                   "subsidies, pack sizes and varieties differ between countries."
                   + (f" {metrics.PACK_SIZE_CAVEAT[item]}." if item in metrics.PACK_SIZE_CAVEAT else ""))
        by_c["who"] = by_c["country"].map(lambda c: "Lebanon" if c == "Lebanon" else "Neighbouring country")
        st.altair_chart(charts.hbars(by_c, "usd", "country", f"US$ {unit}", color_field="who",
                                     color_scale=alt.Scale(domain=["Lebanon", "Neighbouring country"],
                                                           range=[charts.SLOTS[0], charts.MUTED]), value_format=".2f"))

# ------------------------------------------------------------------ supply
with st.container(border=True):
    if group:
        row = screen.loc[group]
        y0, y1 = headlines.bill_years(screen.reset_index().columns)
        b0, b1 = row[headlines.bill_column(y0)], row[headlines.bill_column(y1)]
        if str(row.self_sufficiency_basis).startswith("Assumed"):
            st.subheader(f"{group}: Lebanon records almost no local production and imports nearly all of it",
                         anchor=False)
        else:
            st.subheader(f"{group}: Lebanon grows {row.self_sufficiency:.0%} of what it uses", anchor=False)
        members = [item] + [i for i in data.group_items(group) if i != item]
        shorts = [data.short_name(i) for i in members]
        if len(members) > 1:
            # Short names drop the variety ("Lentils (red)" -> "Lentils"), so keep full names when they'd repeat.
            listed = shorts if len(set(shorts)) == len(shorts) else members
            st.caption(f"Trade and production figures cover the whole group ({headlines.join_words(listed)}).")
        with st.container(horizontal=True):
            st.metric(f"Import bill, {y1}", f"US$ {b1 / 1e6:,.0f}M",
                      f"{(b1 / b0 - 1) * 100:+.0f}% vs {y0}" if b0 and pd.notna(b0) else f"no {y0} figure",
                      delta_color="off", delta_arrow="off", border=True, help="UN Comtrade")
            if pd.notna(row.top_supplier):
                st.metric("Main supplier", row.top_supplier, f"{row.top_supplier_share:.0%} of import value",
                          delta_color="off", delta_arrow="off", border=True)
        partners = data.partners()
        if partners is not None:
            shares = metrics.supplier_shares(partners, str(row.hs6_codes).split("; "))
            if len(shares):
                st.altair_chart(charts.hbars(shares, "share", "country", "Share of import value",
                                             value_format=".0%", sort=shares["country"].tolist()))
    else:
        st.subheader(f"{name} is not in the local-supply screen", anchor=False)
        st.caption("No matching trade code was mapped for this item, so there are no import or production figures.")

with st.container(horizontal=True):
    st.page_link("app_pages/fair_pricing.py", label="Fair pricing checks", icon=":material/policy:")
    st.page_link("app_pages/local_supply.py", label="Local supply screen", icon=":material/agriculture:")
