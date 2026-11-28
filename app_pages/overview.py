import pandas as pd
import streamlit as st

from lib import charts, data, headlines, metrics

# Every claim in a title or sentence below is computed (lib/headlines.py), so a data refresh can't leave it stale.
cpi = data.cpi()
piv = cpi.pivot_table(index="month", columns="division", values="index_dec2013_100")
base, last = pd.Timestamp("2019-12-01"), piv.index.max()
FOOD, ALL = "Food and non-alcoholic beverages", "Consumer price index"
food_x = piv.loc[last, FOOD] / piv.loc[base, FOOD]
all_x = piv.loc[last, ALL] / piv.loc[base, ALL]
# Rank among the 12 main CAS divisions only (the file also holds sub-indices such as old/new rent).
growth = (piv.loc[last, data.CPI_DIVISIONS] / piv.loc[base, data.CPI_DIVISIONS]).dropna().sort_values(ascending=False)
food_rank = list(growth.index).index(FOOD) + 1
ahead = data.CPI_LABELS[growth.index[0]] if food_rank > 1 else ""
fx = data.fx().set_index("month")["lbp_per_usd"]
fx_x = fx.iloc[-1] / fx.loc[base]
fx_steady = headlines.stable_since(fx)
aff = data.affordability().set_index("year")
aff_year = aff.index.max()
nat = data.national()

st.title("Lebanon's staples: where to act first", anchor=False)
st.markdown(
    f"Since {base:%b %Y}, food has been {headlines.rank_phrase(food_rank)} of Lebanon's {len(growth)} spending "
    f"categories{' (behind ' + ahead + ')' if ahead else ''}, and {aff.loc[aff_year, 'pct_unable_to_afford']:.0f}% of people couldn't afford a healthy diet in "
    f"{aff_year}. This dashboard looks at two levers: **fair pricing** (are shelf prices following costs?) and "
    "**local supply** (which imported staples could be produced at home?)."
)
st.caption("Scope: incomes are the other half of affordability, and this dashboard does not cover them. "
           "It covers the two levers its audiences can act on.  \n"
           f"Data to: shelf prices {nat['month'].max():%b %Y} · consumer prices {last:%b %Y} · "
           f"affordability {aff_year}.")

# ------------------------------------------------------------------ context strip
with st.container(horizontal=True):
    st.metric("Food prices since Dec 2019", f"×{food_x:,.0f}", f"vs ×{all_x:,.0f} for all prices",
              delta_color="off", delta_arrow="off", border=True,
              help=f"CAS consumer price index, Dec 2019 to {last:%b %Y}")
    st.metric("Can't afford a healthy diet", f"{aff.loc[aff.index.max(), 'pct_unable_to_afford']:.0f}%",
              f"was {aff.loc[2019, 'pct_unable_to_afford']:.1f}% in 2019", delta_color="off", delta_arrow="off",
              border=True, help=f"FAO, {aff.index.max()} · {aff.loc[aff.index.max(), 'million_unable_to_afford']:.1f} million people")
    st.metric("Lira per US dollar", f"{fx.iloc[-1]:,.0f}",
              f"×{fx_x:,.0f} since {base:%b %Y} · steady since {fx_steady:%b %Y}", delta_color="off",
              delta_arrow="off", border=True,
              help=f"Parallel-market rate (WFP / World Bank), {fx.index[-1]:%b %Y}. 'Steady' = within ±5% of today's rate.")

# ------------------------------------------------------------------ one tile per audience
# Same default settings as the drill-down pages, so the numbers here match what the pages show on arrival.
gov, wvs, nb = data.governorate(), data.world_vs_shelf(), data.neighbours()
res = metrics.default_checks(nat, gov, wvs, nb)
flags, cmp = res["flags"], res["neighbours"]
short = metrics.shortlist(flags)
nb_win = metrics.last_months(nat, metrics.NEIGHBOUR_MONTHS)
countries = sorted(nb["country"].unique())

screen = data.unido_screen()
scored = metrics.priority_scores(screen, metrics.DEFAULT_WEIGHTS)
top3 = scored.head(3)
ss = screen.set_index("group")["self_sufficiency"]
ss_basis = screen.set_index("group")["self_sufficiency_basis"]
bill_y0, bill_y1 = headlines.bill_years(screen.columns)


# ------------------------------------------------------------------ lead finding: Lebanon vs its neighbours
with st.container(border=True):
    st.subheader(headlines.neighbour_headline(cmp), anchor=False)
    st.caption(f"Median US-dollar shelf price, {nb_win[0]:%b %Y} – {nb_win[-1]:%b %Y}, as a multiple of the median in "
               f"{headlines.join_words(countries)} (WFP, market exchange rates). Taxes, subsidies, pack sizes and "
               "varieties differ between countries, so a gap is a reason to look closer, not proof of overcharging."
               + "".join(f" {data.short_name(i)}: {c}." for i, c in zip(cmp["item"], cmp["caveat"]) if c))
    st.altair_chart(charts.neighbour_dots(cmp.assign(item=cmp["item"].map(data.short_name)),
                                          [c for c in countries if c in cmp.columns]))

left, right = st.columns(2)
with left.container(border=True, height="stretch"):
    st.subheader(":material/policy: Fair pricing", anchor=False)
    st.caption("For the consumer-protection authority · *Which shelf prices aren't following costs, and where?*")
    with st.container(horizontal=True):
        st.metric("On the inspection shortlist", len(short), data.short_list(short["item"].head(3).tolist())
                  + ("…" if len(short) > 3 else ""), delta_color="off", delta_arrow="off",
                  help="Items flagged by at least one of the four checks (default settings)")
        for key, label in [("neighbours", "Dearer than neighbours"), ("world", "Beat the world price")]:
            hits = sorted(flags[metrics.CHECKS[key]])
            st.metric(label, len(hits), data.short_list(hits), delta_color="off", delta_arrow="off")
    st.page_link("app_pages/fair_pricing.py", label=f"Open the checks and the inspection shortlist ({len(short)} items)",
                 icon=":material/arrow_forward:")

with right.container(border=True, height="stretch"):
    st.subheader(":material/agriculture: Local supply", anchor=False)
    st.caption("For UNIDO and production planners · *Which imported staples could local production replace?*")
    with st.container(horizontal=True):
        st.metric("Top candidate", top3.iloc[0]["group"], f"then {', '.join(top3['group'].iloc[1:])}",
                  delta_color="off", delta_arrow="off", help="Priority screen with default weights")
        st.metric(f"Their {bill_y1} import bill", f"US$ {top3[headlines.bill_column(bill_y1)].sum() / 1e6:,.0f}M",
                  "top 3 candidates combined", delta_color="off", delta_arrow="off", help="UN Comtrade")
        st.metric("Lentils grown in Lebanon", f"{ss['Lentils']:.0%}",
                  f"chickpeas {ss['Chickpeas']:.0%} · wheat {ss['Wheat products']:.0%}", delta_color="off",
                  delta_arrow="off", help=f"Share of consumption produced locally ({ss_basis['Lentils']})")
    st.page_link("app_pages/local_supply.py", label="Open the local-supply screen", icon=":material/arrow_forward:")

# ------------------------------------------------------------------ background
st.subheader("Background: how food got this expensive", anchor=False)

with st.container(border=True):
    st.subheader(headlines.cpi_headline(food_x, all_x, base), anchor=False)
    gaps_cpi = headlines.missing_months(piv[FOOD].dropna(), base, last)
    st.caption(f"Consumer price index, multiple of its {base:%B %Y} level (log scale), to {last:%b %Y}."
               + (f" Gaps in the food line are months CAS did not publish ({headlines.month_ranges(gaps_cpi)})."
                  if gaps_cpi else ""))
    extra = st.pills("Compare with", ["Transportation", "Health", "Actual rent", "Water,electricity,gas and other fuels",
                                      "Education", "Communication"], selection_mode="multi",
                     default=["Transportation", "Actual rent"], key="cpi_extra")
    shown = ["Food and non-alcoholic beverages", "Consumer price index"] + list(extra)
    colors = {d: charts.SLOTS[i] for i, d in enumerate(
        ["Food and non-alcoholic beverages", "Consumer price index", "Transportation", "Health", "Actual rent",
         "Water,electricity,gas and other fuels", "Education", "Communication"])}
    rebased = (piv.loc[piv.index >= "2019-12-01", shown] / piv.loc[base, shown]).reset_index().melt(
        id_vars="month", var_name="division", value_name="multiple")
    rebased["division"] = rebased["division"].replace({"Consumer price index": "All prices (CPI)",
                                                       "Food and non-alcoholic beverages": "Food"})
    colors = {{"Consumer price index": "All prices (CPI)", "Food and non-alcoholic beverages": "Food"}.get(k, k): v
              for k, v in colors.items() if k in shown}
    st.altair_chart(charts.lines(rebased, "month", "multiple", "division", colors, "× Dec 2019 level", log=True,
                                 y_format=",.0f"))

with st.container(border=True):
    usd_head = st.container()  # title is written after the reader picks the months
    months = sorted(nat["month"].unique())
    c1, c2 = st.columns(2)
    start = c1.selectbox("From", months, index=months.index(pd.Timestamp("2021-03-01")),
                         format_func=lambda m: f"{pd.Timestamp(m):%b %Y}", key="ov_from")
    end = c2.selectbox("To", months, index=len(months) - 1, format_func=lambda m: f"{pd.Timestamp(m):%b %Y}",
                       key="ov_to")
    a = nat[nat["month"] == start].set_index("commodity")
    b = nat[nat["month"] == end].set_index("commodity")
    chg = (b["price_usd_std"] / a["price_usd_std"]).dropna().rename("multiple").reset_index()
    chg = chg.merge(b[["origin_class"]].reset_index(), on="commodity")
    if chg.empty:
        usd_head.subheader("US-dollar price change by food", anchor=False)
        st.info("No items were priced in both months. Pick a different range.")
    else:
        title, caption = headlines.usd_change_headline(chg, pd.Timestamp(start), pd.Timestamp(end))
        usd_head.subheader(title, anchor=False)
        usd_head.caption(caption)
        st.altair_chart(charts.hbars(chg, "multiple", "commodity", "× price in US dollars", color_field="origin_class",
                                     color_scale=charts.ORIGIN_SCALE, value_format=".1f"))

with st.container(border=True):
    st.subheader(headlines.affordability_headline(aff), anchor=False)
    st.caption(f"Share of people unable to afford a healthy diet, {aff.index.min()}–{aff_year} (FAO).")
    st.altair_chart(charts.vbars(data.affordability(), "year", "pct_unable_to_afford", "% of population",
                                 y_format=".0f"))
