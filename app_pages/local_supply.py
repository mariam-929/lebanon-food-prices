import altair as alt
import pandas as pd
import streamlit as st

from lib import charts, data, headlines, metrics, nav

screen = data.unido_screen()
bill_y0, bill_y1 = headlines.bill_years(screen.columns)
_ss = screen.dropna(subset=["self_sufficiency"])
_assumed = _ss["self_sufficiency_basis"].str.startswith("Assumed")
low = _ss[~_assumed & (_ss["self_sufficiency"] < 0.25)].sort_values("self_sufficiency")["group"].str.lower().tolist()
none_grown = _ss[_assumed]["group"].str.lower().tolist()

st.title("Local supply", anchor=False)
exposure = []
if low:
    exposure.append(f"grows less than a quarter of the {headlines.join_words(low)} it eats")
if none_grown:
    exposure.append(f"records almost no local production of {headlines.join_words(none_grown)}")
st.markdown(
    "**Which imported staples could local production replace?** "
    + (f"Lebanon {' and '.join(exposure)}. " if exposure else "")
    + "This page ranks staples by how exposed Lebanon is to importing them, to help choose **which value chains "
    "deserve a local-production feasibility study**."
)
st.caption("For UNIDO and production planners. It screens priorities; it does not show that local production "
           "would be cheaper (public production-cost data stops in 2019).")

summary = st.container()  # filled after the priority screen runs, so it follows the chosen weights

# ------------------------------------------------------------------ the answer: priority screen
partners = data.partners()  # also used by the supplier tile below
with st.container(border=True):
    st.subheader(":material/checklist: Priority screen: which staples to study first", anchor=False)
    st.caption("The evidence for each factor is in the charts below. Adjust how much each factor matters. Each factor is scaled 0–1 across staples; the score is the "
               "weighted average. Staples missing a factor are scored on the factors they have.")
    dw = metrics.DEFAULT_WEIGHTS
    with st.container(horizontal=True):
        w = {
            "import_dependence": st.slider("Import dependence", 0, 5, dw["import_dependence"], key="w_dep",
                                           help="1 − share produced locally"),
            "import_bill": st.slider("Import bill", 0, 5, dw["import_bill"], key="w_bill",
                                     help=f"{bill_y1} import value (log scale)"),
            "volatility": st.slider("Price volatility", 0, 5, dw["volatility"], key="w_vol",
                                    help="Month-to-month swings in the US$ shelf price since Jan 2023"),
            "concentration": st.slider("Supplier concentration", 0, 5, dw["concentration"], key="w_hhi",
                                       help=f"Herfindahl index of import origins, {headlines.years_label(partners['refYear']) if partners is not None else ''}: high = few suppliers"),
        }
    scored = None
    if sum(w.values()) == 0:
        st.info("Set at least one weight above zero.")
    else:
        scored = metrics.priority_scores(screen, w)
        scored["grown_pct"] = scored["self_sufficiency"] * 100
        scored["imports_m"] = scored[headlines.bill_column(bill_y1)] / 1e6
        scored["top_share_pct"] = scored["top_supplier_share"] * 100
        # Streamlit shows a missing number as "None"; columns with gaps (tomato paste's self-sufficiency, potatoes' and
        # cabbage's suppliers) are written as text with "–" instead. The table is already sorted by score.
        pct = lambda s: s.map(lambda v: "–" if pd.isna(v) else f"{v:.0f}%")
        table = scored[["group", "score", "grown_pct", "imports_m", "top_supplier", "top_share_pct", "missing_factors"]]
        table = table.assign(grown_pct=pct(table["grown_pct"]), top_share_pct=pct(table["top_share_pct"]),
                             top_supplier=table["top_supplier"].fillna("–"),
                             missing_factors=table["missing_factors"].fillna(""))
        st.dataframe(
            table,
            hide_index=True,
            column_config={
                "group": "Staple",
                "score": st.column_config.ProgressColumn("Priority score", format="%.0f", min_value=0, max_value=100),
                "grown_pct": st.column_config.TextColumn("Grown locally", alignment="right"),
                "imports_m": st.column_config.NumberColumn(f"Imports {bill_y1}", format="$%.0fM"),
                "top_supplier": "Main supplier",
                "top_share_pct": st.column_config.TextColumn("Main supplier share", alignment="right"),
                "missing_factors": "Not scored on",
            },
        )
        top = scored.head(3)["group"].tolist()
        # The screen ranks import exposure only; say which leaders have no local production base at all.
        no_base = [g for g in top if str(screen.set_index("group").loc[g, "self_sufficiency_basis"]).startswith("Assumed")]
        caveat = (f" {headlines.join_words(no_base)} {'has' if len(no_base) == 1 else 'have'} no recorded production in "
                  "Lebanon, so a feasibility study would first ask whether "
                  f"{'it' if len(no_base) == 1 else 'they'} could be grown or made here." if no_base else "")
        st.markdown(f"With these weights, the staples most exposed to imports are **{headlines.join_words(top)}**. "
                    f"The screen measures exposure, not whether local production is possible.{caveat} "
                    "Open a staple to see its prices and suppliers together:")
        with st.container(horizontal=True):
            for grp in top:
                for i in data.group_items(grp):
                    nav.item_link(i, "local_supply", label=data.short_name(i))

st.subheader("The evidence", anchor=False)

with st.container(border=True):
    st.subheader(":material/agriculture: How much of each staple Lebanon grows itself", anchor=False)
    st.caption(f"Production ÷ (production + imports − exports); basis: {screen['self_sufficiency_basis'].mode().iloc[0]}. "
               "Grey bars are assumed ~0% because FAOSTAT records no domestic production.")
    ss = screen.dropna(subset=["self_sufficiency"]).copy()
    ss["basis"] = ss["self_sufficiency_basis"].str.startswith("Assumed").map({True: "Assumed", False: "Measured"})
    ss_order = ss.sort_values("self_sufficiency")["group"].tolist()
    chart = alt.Chart(ss).mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
        # no gridlines: every bar carries its own value label
        x=alt.X("self_sufficiency:Q", title="Share produced in Lebanon", axis=alt.Axis(format=".0%", grid=False),
                scale=alt.Scale(domain=[0, 1])),
        y=alt.Y("group:N", sort=ss_order, title=None, axis=charts.link_axis()),
        color=alt.Color("basis:N", scale=alt.Scale(domain=["Measured", "Assumed"], range=[charts.SLOTS[0], charts.MUTED]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("group:N", title="Staple"), alt.Tooltip("self_sufficiency:Q", title="Share grown in Lebanon", format=".0%"),
                 alt.Tooltip("self_sufficiency_basis:N", title="Basis")],
    )
    ss["label"] = ss.apply(lambda r: f"{r.self_sufficiency:.0%}" + (" (assumed)" if r.basis == "Assumed" else ""), axis=1)
    text = alt.Chart(ss).mark_text(align="left", dx=4, color=charts.INK).encode(
        x="self_sufficiency:Q", y=alt.Y("group:N", sort=ss_order), text="label:N")
    links, params = charts.link_labels(ss, "group", ss_order, "pick_ss")
    nav.clickable_chart(charts._base(alt.layer(chart.mark_bar(cornerRadiusEnd=4, height={"band": 0.7}, cursor="pointer"),
                                               text, links).add_params(*params), 30 * len(ss)),
                        key="ls_ss_chart", param="pick_ss", field="group", origin="local_supply", groups=True)
    st.caption("Click a staple's name or its bar to open its profile.")

with st.container(border=True):
    st.subheader(":material/payments: What Lebanon spends importing them", anchor=False)
    st.caption("Import value in US$ million, UN Comtrade (Lebanon's own customs reports).")
    y0, y1 = str(bill_y0), str(bill_y1)
    bills = screen.melt(id_vars="group", value_vars=[headlines.bill_column(bill_y0), headlines.bill_column(bill_y1)],
                        var_name="year", value_name="usd")
    bills["year"] = bills["year"].map({headlines.bill_column(bill_y0): y0, headlines.bill_column(bill_y1): y1})
    bills["usd_m"] = bills["usd"] / 1e6
    order = screen.sort_values(headlines.bill_column(bill_y1), ascending=False)["group"].tolist()
    # Explicit point padding: without it the first and last rows sit on the plot edge and their labels get squeezed.
    dots = alt.Chart(bills).encode(y=alt.Y("group:N", sort=order, title=None, scale=alt.Scale(type="point", padding=0.6),
                                           axis=charts.link_axis()))
    rule = dots.mark_rule(color=charts.MUTED, strokeWidth=2).encode(x="min(usd_m):Q", x2="max(usd_m):Q")
    pts = dots.mark_circle(size=110, opacity=1).encode(
        x=alt.X("usd_m:Q", title="US$ million"),
        color=alt.Color("year:N", scale=alt.Scale(domain=[y0, y1], range=[charts.SLOTS[1], charts.SLOTS[0]]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("group:N", title="Staple"), alt.Tooltip("year:N", title="Year"),
                 alt.Tooltip("usd_m:Q", format=",.1f", title="US$ million")],
    )
    links, params = charts.link_labels(bills, "group", order, "pick_bill")
    nav.clickable_chart(charts._base(alt.layer(rule, pts.mark_circle(size=110, opacity=1, cursor="pointer"),
                                               links).add_params(*params), 30 * len(order)),
                        key="ls_bill_chart", param="pick_bill", field="group", origin="local_supply", groups=True)
    st.caption("Click a staple's name or its dots to open its profile.")

if partners is not None:
    with st.container(border=True):
        st.subheader(":material/public: Where imports come from", anchor=False)
        groups = screen.dropna(subset=["top_supplier"])["group"].tolist()
        g = st.selectbox("Staple", groups, key="p_group")
        codes = screen.set_index("group").loc[g, "hs6_codes"].split("; ")
        df = metrics.supplier_shares(partners, codes)
        st.caption(f"Share of import value, {headlines.years_label(partners['refYear'])} combined (UN Comtrade).")
        st.altair_chart(charts.hbars(df, "share", "country", "Share of imports", value_format=".0%",
                                     sort=df["country"].tolist()))  # largest first, "Other" last
        with st.container(horizontal=True):
            for i in data.group_items(g):
                nav.item_link(i, "local_supply", label=f"{data.short_name(i)} profile")

# ------------------------------------------------------------------ the 2022 world price spike
# Sunflower oil is the clean case: a long shelf series and a world benchmark. Wheat flour is left out: its shelf price
# rose far more than the world price in 2022 for local reasons this data cannot separate.
SPIKE_ITEM, SPIKE_GROUP = "Oil (sunflower)", "Sunflower oil"
wvs = data.world_vs_shelf()
sp = wvs[(wvs["commodity"] == SPIKE_ITEM) & wvs["month"].between("2021-01-01", "2023-12-01")].set_index("month")
if len(sp) and pd.Timestamp("2022-01-01") in sp.index:
    with st.container(border=True):
        j22 = sp.loc["2022-01-01"]
        peak = sp.loc["2022-01-01":"2022-12-01", "world_usd_per_kg"].idxmax()
        w_up = sp.loc[peak, "world_usd_per_kg"] / j22.world_usd_per_kg - 1
        s_up = sp.loc[peak, "shelf_usd_per_kg"] / j22.shelf_usd_per_kg - 1
        end = sp.index.max()
        w_dn = sp.loc[end, "world_usd_per_kg"] / sp.loc[peak, "world_usd_per_kg"] - 1
        s_dn = sp.loc[end, "shelf_usd_per_kg"] / sp.loc[peak, "shelf_usd_per_kg"] - 1
        st.subheader(f":material/bolt: When the world price of sunflower oil rose {w_up:.0%} in early 2022, "
                     f"the Lebanese shelf price rose {s_up:.0%} over the same months", anchor=False)
        row = screen.set_index("group").loc[SPIKE_GROUP]
        st.caption(f"US-dollar price per kg, January 2022 = 100. World price: {sp['benchmark'].iloc[0]}. "
                   f"Between {peak:%b %Y} and {end:%b %Y} the world price moved {w_dn:+.0%} and the shelf {s_dn:+.0%}. "
                   f"Lebanon grows {row.self_sufficiency:.0%} of the sunflower oil it uses, and {row.top_supplier} "
                   f"supplied {row.top_supplier_share:.0%} of its imports "
                   f"({headlines.years_label(partners['refYear']) if partners is not None else ''}), so there is little "
                   "local supply to soften a world price spike.")
        idx = sp[["world_usd_per_kg", "shelf_usd_per_kg"]].div(j22[["world_usd_per_kg", "shelf_usd_per_kg"]]) * 100
        long = idx.rename(columns={"world_usd_per_kg": "World price", "shelf_usd_per_kg": "Lebanese shelf"})                   .reset_index().melt(id_vars="month", var_name="series", value_name="index").dropna()
        st.altair_chart(charts.lines(long, "month", "index", "series",
                                     {"Lebanese shelf": charts.SLOTS[0], "World price": charts.SLOTS[1]},
                                     "Index (Jan 2022 = 100)"))
        nav.item_link(SPIKE_ITEM, "local_supply", label="Sunflower oil profile")

# ------------------------------------------------------------------ summary row (top of page)
with summary, st.container(horizontal=True):
    if scored is not None:
        top3 = scored.head(3)
        st.metric("Most exposed to imports", top3.iloc[0]["group"], f"then {', '.join(top3['group'].iloc[1:])}",
                  delta_color="off", delta_arrow="off", border=True,
                  help="Priority screen below. It ranks exposure, not whether a staple can be grown or made in Lebanon.")
        st.metric(f"Their {bill_y1} import bill", f"US$ {top3[headlines.bill_column(bill_y1)].sum() / 1e6:,.0f}M",
                  "top 3 combined", delta_color="off", delta_arrow="off", border=True)
    conc = screen.dropna(subset=["top_supplier_share"]).sort_values("top_supplier_share", ascending=False).iloc[0]
    st.metric("Most concentrated supplier", f"{conc.top_supplier_share:.0%}", f"{conc.group} from {conc.top_supplier}",
              delta_color="off", delta_arrow="off", border=True,
              help=f"Share of import value, {headlines.years_label(partners['refYear']) if partners is not None else ''}")
