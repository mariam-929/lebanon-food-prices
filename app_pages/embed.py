"""One dashboard chart on its own, for embedding in the blog post.

Opened as /?chart=<name>&embed=true (streamlit_app.py hides the navigation when `chart` is set). Each chart uses the
same data, chart functions and default settings as its dashboard page; only the click-through links are left out,
because inside an embedded frame they would open the full app in a tiny window.
"""
import altair as alt
import pandas as pd
import streamlit as st

from lib import charts, data, headlines, metrics

APP_URL = "https://lebanon-staple-prices-aub.streamlit.app/"
fmt = lambda m: f"{pd.Timestamp(m):%b %Y}"
LABELS = alt.Axis(labelOverlap=False, labelLimit=180)  # show every staple name (default hides "overlapping" ones)


def title(text: str):
    """Smaller than st.subheader: big headings wrap to four or five lines on a phone."""
    st.markdown(f"#### {text}")


def affordability():
    aff = data.affordability()
    title(headlines.affordability_headline(aff.set_index("year")))
    st.caption(f"Share of people unable to afford a healthy diet, {aff['year'].min()}–{aff['year'].max()} (FAO).")
    st.altair_chart(charts.vbars(aff, "year", "pct_unable_to_afford", "% of population", y_format=".0f"))


def world_vs_shelf():
    title("Does the shelf price follow the world price?")
    wvs = data.world_vs_shelf()
    common = wvs.dropna(subset=["world_usd_per_kg", "shelf_usd_per_kg"])
    months = sorted(common["month"].unique())
    c1, c2 = st.columns(2)
    start = c1.selectbox("From", months, index=months.index(metrics.WORLD_START), format_func=fmt)
    end = c2.selectbox("To", months, index=len(months) - 1, format_func=fmt)
    flags = metrics.world_flags(wvs, pd.Timestamp(start), pd.Timestamp(end), metrics.WORLD_THRESHOLD_PP)
    if flags.empty:
        st.info("No item has both a world and a shelf price in both months. Try a different range.")
        return
    items = flags["item"].tolist()
    want = st.query_params.get("item", "Rice (imported, Egyptian)")
    item = st.selectbox("Item", items, index=items.index(want) if want in items else 0, format_func=data.short_name)
    row = flags.set_index("item").loc[item]
    st.markdown(f"**{data.short_name(item)}, {fmt(start)} – {fmt(end)}: world price {row.world_change:+.0f}%, "
                f"Lebanese shelf price {row.shelf_change:+.0f}%.**")
    g = wvs[(wvs["commodity"] == item) & (wvs["month"] >= start) & (wvs["month"] <= end)].copy()
    g0 = g[g["month"] == start].iloc[0]
    g["Lebanese shelf"] = g["shelf_usd_per_kg"] / g0["shelf_usd_per_kg"] * 100
    g["World price"] = g["world_usd_per_kg"] / g0["world_usd_per_kg"] * 100
    long = g.melt(id_vars="month", value_vars=["Lebanese shelf", "World price"], var_name="series",
                  value_name="index").dropna()
    st.altair_chart(charts.lines(long, "month", "index", "series",
                                 {"Lebanese shelf": charts.SLOTS[0], "World price": charts.SLOTS[1]},
                                 f"Index ({fmt(start)} = 100)"))
    st.caption(f"Both series in US dollars per kg. {row.note}")


def spike():
    item, group = "Oil (sunflower)", "Sunflower oil"
    wvs, screen, partners = data.world_vs_shelf(), data.unido_screen(), data.partners()
    sp = wvs[(wvs["commodity"] == item) & wvs["month"].between("2021-01-01", "2023-12-01")].set_index("month")
    j22 = sp.loc["2022-01-01"]
    peak = sp.loc["2022-01-01":"2022-12-01", "world_usd_per_kg"].idxmax()
    w_up = sp.loc[peak, "world_usd_per_kg"] / j22.world_usd_per_kg - 1
    s_up = sp.loc[peak, "shelf_usd_per_kg"] / j22.shelf_usd_per_kg - 1
    end = sp.index.max()
    w_dn = sp.loc[end, "world_usd_per_kg"] / sp.loc[peak, "world_usd_per_kg"] - 1
    s_dn = sp.loc[end, "shelf_usd_per_kg"] / sp.loc[peak, "shelf_usd_per_kg"] - 1
    title(f"When the world price of sunflower oil rose {w_up:.0%} in early 2022, the Lebanese shelf price "
                 f"rose {s_up:.0%} over the same months")
    row = screen.set_index("group").loc[group]
    st.caption(f"US-dollar price per kg, January 2022 = 100. World price: {sp['benchmark'].iloc[0]}. "
               f"Between {peak:%b %Y} and {end:%b %Y} the world price moved {w_dn:+.0%} and the shelf {s_dn:+.0%}. "
               f"Lebanon grows {row.self_sufficiency:.0%} of the sunflower oil it uses, and {row.top_supplier} "
               f"supplied {row.top_supplier_share:.0%} of its imports "
               f"({headlines.years_label(partners['refYear'])}).")
    idx = sp[["world_usd_per_kg", "shelf_usd_per_kg"]].div(j22[["world_usd_per_kg", "shelf_usd_per_kg"]]) * 100
    long = (idx.rename(columns={"world_usd_per_kg": "World price", "shelf_usd_per_kg": "Lebanese shelf"})
            .reset_index().melt(id_vars="month", var_name="series", value_name="index").dropna())
    st.altair_chart(charts.lines(long, "month", "index", "series",
                                 {"Lebanese shelf": charts.SLOTS[0], "World price": charts.SLOTS[1]},
                                 "Index (Jan 2022 = 100)"))


def self_sufficiency():
    screen = data.unido_screen()
    title("How much of each staple Lebanon grows itself")
    st.caption(f"Production ÷ (production + imports − exports); basis: {screen['self_sufficiency_basis'].mode().iloc[0]}. "
               "Grey bars are assumed ~0% because FAOSTAT records no domestic production.")
    ss = screen.dropna(subset=["self_sufficiency"]).copy()
    ss["basis"] = ss["self_sufficiency_basis"].str.startswith("Assumed").map({True: "Assumed", False: "Measured"})
    order = ss.sort_values("self_sufficiency")["group"].tolist()
    bars = alt.Chart(ss).mark_bar(cornerRadiusEnd=4, height={"band": 0.7}).encode(
        x=alt.X("self_sufficiency:Q", title="Share produced in Lebanon", axis=alt.Axis(format=".0%", grid=False),
                scale=alt.Scale(domain=[0, 1])),
        y=alt.Y("group:N", sort=order, title=None, axis=LABELS),
        color=alt.Color("basis:N", scale=alt.Scale(domain=["Measured", "Assumed"], range=[charts.SLOTS[0], charts.MUTED]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("group:N", title="Staple"),
                 alt.Tooltip("self_sufficiency:Q", title="Share grown in Lebanon", format=".0%"),
                 alt.Tooltip("self_sufficiency_basis:N", title="Basis")],
    )
    ss["label"] = ss.apply(lambda r: f"{r.self_sufficiency:.0%}" + (" (assumed)" if r.basis == "Assumed" else ""), axis=1)
    text = alt.Chart(ss).mark_text(align="left", dx=4, color=charts.INK).encode(
        x="self_sufficiency:Q", y=alt.Y("group:N", sort=order), text="label:N")
    st.altair_chart(charts._base(alt.layer(bars, text), 30 * len(ss)))


def import_bills():
    screen = data.unido_screen()
    y0, y1 = (str(y) for y in headlines.bill_years(screen.columns))
    c0, c1 = headlines.bill_column(int(y0)), headlines.bill_column(int(y1))
    title("What Lebanon spends importing them")
    st.caption("Import value in US$ million, UN Comtrade (Lebanon's own customs reports).")
    bills = screen.melt(id_vars="group", value_vars=[c0, c1], var_name="year", value_name="usd")
    bills["year"] = bills["year"].map({c0: y0, c1: y1})
    bills["usd_m"] = bills["usd"] / 1e6
    order = screen.sort_values(c1, ascending=False)["group"].tolist()
    dots = alt.Chart(bills).encode(y=alt.Y("group:N", sort=order, title=None, scale=alt.Scale(type="point", padding=0.6), axis=LABELS))
    rule = dots.mark_rule(color=charts.MUTED, strokeWidth=2).encode(x="min(usd_m):Q", x2="max(usd_m):Q")
    pts = dots.mark_circle(size=110, opacity=1).encode(
        x=alt.X("usd_m:Q", title="US$ million"),
        color=alt.Color("year:N", scale=alt.Scale(domain=[y0, y1], range=[charts.SLOTS[1], charts.SLOTS[0]]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("group:N", title="Staple"), alt.Tooltip("year:N", title="Year"),
                 alt.Tooltip("usd_m:Q", format=",.1f", title="US$ million")],
    )
    st.altair_chart(charts._base(alt.layer(rule, pts), 30 * len(order)))


def suppliers():
    screen, partners = data.unido_screen(), data.partners()
    title("Where imports come from")
    groups = screen.dropna(subset=["top_supplier"])["group"].tolist()
    want = st.query_params.get("staple", "Wheat products")
    g = st.selectbox("Staple", groups, index=groups.index(want) if want in groups else 0)
    df = metrics.supplier_shares(partners, screen.set_index("group").loc[g, "hs6_codes"].split("; "))
    st.caption(f"Share of import value, {headlines.years_label(partners['refYear'])} combined (UN Comtrade).")
    st.altair_chart(charts.hbars(df, "share", "country", "Share of imports", value_format=".0%",
                                 sort=df["country"].tolist()))


def priority():
    screen = data.unido_screen()
    _, bill_y1 = headlines.bill_years(screen.columns)
    title("Priority screen: which staples are most exposed to imports")
    st.caption("Move a slider to change how much each factor matters. Each factor is scaled 0–1 across staples; the "
               "score is the weighted average. It measures exposure, not whether local production is possible.")
    dw = metrics.DEFAULT_WEIGHTS
    with st.container(horizontal=True):
        w = {
            "import_dependence": st.slider("Import dependence", 0, 5, dw["import_dependence"], help="1 − share produced locally"),
            "import_bill": st.slider("Import bill", 0, 5, dw["import_bill"], help=f"{bill_y1} import value (log scale)"),
            "volatility": st.slider("Price volatility", 0, 5, dw["volatility"],
                                    help="Month-to-month swings in the US$ shelf price since Jan 2023"),
            "concentration": st.slider("Supplier concentration", 0, 5, dw["concentration"],
                                       help="High = imports come from few countries"),
        }
    if sum(w.values()) == 0:
        st.info("Set at least one weight above zero.")
        return
    scored = metrics.priority_scores(screen, w)
    pct = lambda s: s.map(lambda v: "–" if pd.isna(v) else f"{v * 100:.0f}%")
    table = pd.DataFrame({
        "group": scored["group"], "score": scored["score"], "grown": pct(scored["self_sufficiency"]),
        "imports_m": scored[headlines.bill_column(bill_y1)] / 1e6, "top_supplier": scored["top_supplier"].fillna("–"),
        "top_share": pct(scored["top_supplier_share"]),
    })
    st.dataframe(table, hide_index=True, column_config={
        "group": "Staple",
        "score": st.column_config.ProgressColumn("Priority score", format="%.0f", min_value=0, max_value=100),
        "grown": st.column_config.TextColumn("Grown locally", alignment="right"),
        "imports_m": st.column_config.NumberColumn(f"Imports {bill_y1}", format="$%.0fM"),
        "top_supplier": "Main supplier",
        "top_share": st.column_config.TextColumn("Main supplier share", alignment="right"),
    })
    st.markdown(f"With these weights, the most exposed staples are **{headlines.join_words(scored.head(3)['group'].tolist())}**.")


def shortlist():
    nat, gov, wvs, nb = data.national(), data.governorate(), data.world_vs_shelf(), data.neighbours()
    res = metrics.default_checks(nat, gov, wvs, nb)
    short = metrics.shortlist(res["flags"])
    multi = short[short["n_checks"] > 1]
    title(f"Inspection shortlist: {len(short)} staples worth a closer look")
    countries = sorted(nb["country"].unique())
    st.markdown(
        "Each check compares the Lebanese shelf price with something it should follow. A staple is listed when at "
        "least one check finds a gap bigger than its limit:\n"
        f"1. **Shelf vs world price** (imported staples): since {metrics.WORLD_START:%b %Y}, the shelf price rose at "
        f"least {metrics.WORLD_THRESHOLD_PP} points more than the world price.\n"
        f"2. **Gap between governorates:** the dearest governorate charges at least ×{metrics.REGION_RATIO_FLAG:.1f} "
        f"the cheapest (last {metrics.REGION_MONTHS} months).\n"
        f"3. **Rising in US$:** with the lira stable, the average US-dollar price of the last 12 months is more than "
        f"{metrics.TREND_THRESHOLD_PCT}% above the 12 months before.\n"
        f"4. **vs neighbouring countries:** Lebanon pays at least {(metrics.NEIGHBOUR_RATIO_FLAG - 1) * 100:.0f}% "
        f"more than the median of {headlines.join_words(countries)}.")
    keys = {k: metrics.CHECKS[k] for k in ("world", "region", "rising", "neighbours")}
    ev = headlines.shortlist_evidence(short, keys, res["world"], res["gaps"], res["rising"], res["neighbours"])
    st.dataframe(charts.shortlist_styled(ev, short, keys, headlines.SHORTLIST_COLUMNS, data.short_name),
                 hide_index=True, height=35 * (len(ev) + 1) + 3,
                 column_config={"item": st.column_config.TextColumn("Staple", pinned=True),
                                "n_checks": st.column_config.NumberColumn("Checks", help="How many of the 4 checks flag it")})
    st.caption(f"Every check's result for every listed staple: {charts.SHORTLIST_LEGEND}"
               + (f". {headlines.join_words([data.short_name(i) for i in multi['item']])} are flagged by more than one "
                  "check" if len(multi) else "") + ". A flag is a reason to look closer, not proof of overcharging.")


def regional_gaps():
    gov = data.governorate()
    months = sorted(gov["month"].unique())[-metrics.REGION_MONTHS:]
    gaps = metrics.regional_gaps(gov, months)
    title("Where in Lebanon is the same item dearest?")
    items = gaps["item"].tolist()
    want = st.query_params.get("item", "Carrots")
    item = st.selectbox("Item", items, index=items.index(want) if want in items else 0, format_func=data.short_name)
    row = gaps.set_index("item").loc[item]
    st.markdown(f"**{data.short_name(item)}: the dearest governorate ({row.most_expensive}) charges ×{row.ratio:.1f} "
                f"the cheapest ({row.cheapest}).**")
    g = gov[gov["month"].isin(months) & (gov["commodity"] == item)]
    by_gov = g.groupby("admin1")["price_usd_std"].mean().reset_index()
    st.altair_chart(charts.hbars(by_gov, "price_usd_std", "admin1", f"US$ {data.unit_label(g['std_unit'].iloc[0])}",
                                 value_format=".2f"))
    st.caption(f"Average US-dollar price per governorate, {fmt(months[0])} – {fmt(months[-1])}. One market per "
               "governorate, so short-period gaps can be noisy.")


def neighbours():
    nat, gov, wvs, nb = data.national(), data.governorate(), data.world_vs_shelf(), data.neighbours()
    cmp = metrics.default_checks(nat, gov, wvs, nb)["neighbours"]
    countries = sorted(nb["country"].unique())
    title(headlines.neighbour_headline(cmp))
    plot_cmp = cmp[cmp["caveat"] == ""]  # tea (pack-size caveat) would squeeze every other staple
    st.altair_chart(charts.neighbour_bars(plot_cmp.assign(label=plot_cmp["item"].map(data.short_name)),
                                          [c for c in countries if c in plot_cmp.columns], label="label",
                                          units=plot_cmp["std_unit"].map(data.unit_label)))
    st.caption(f"Each bar is one staple: how much more (or less) it cost in Lebanon than the median price of "
               f"{headlines.join_words(countries)} (WFP, US dollars at market exchange rates). Shaded band = ±5%, "
               "about the same. Hover a bar for every country's price. Taxes, pack sizes and varieties differ, so a "
               "gap is a reason to look closer, not proof of overcharging.")


FORM_URL = ("https://docs.google.com/forms/d/e/1FAIpQLSdfjyVdqqmqOVgq_5LytKlQR0u1yK2FNbwRrhFReW3vkf5ivg/"
            "viewform?embedded=true")


def feedback():
    """Feedback page for price-monitoring staff: the four views live, then the Google Form underneath."""
    import streamlit.components.v1 as components
    st.markdown("### Would this dashboard help price monitoring in Lebanon?")
    st.markdown("We are students in the **Master of Business Analytics (MSBA)** program at the **American University "
                "of Beirut (AUB)**. For our data visualization course, we built a free dashboard that uses public price "
                "data to spot staple foods whose shelf prices in Lebanon look out of line: for example, a price that "
                "kept rising while the world price fell, or one that is much higher in one governorate than in "
                "another. The goal is to help the consumer protection agency decide where to look first.")
    st.markdown("**We would like to know if a tool like this would help you in your job.**")
    st.markdown("**How this page works:**\n"
                "1. Below are **four views** from the dashboard, numbered **View 1 to View 4**. They are live: you "
                "can hover over them, scroll and change the item.\n"
                "2. Look through all four views first.\n"
                "3. Then scroll down to the **form at the bottom of this page**. It has **one rating question for each "
                "view** (“How useful would View 1 be in your work?”, and so on for Views 2, 3 and 4), "
                "followed by a few general questions.\n\n"
                "It takes about 5 minutes. Your answers are anonymous.")
    for n, view in enumerate([shortlist, world_vs_shelf, regional_gaps, neighbours], start=1):
        with st.container(border=True):
            st.markdown(f"**View {n} of 4**")
            st.caption(f"You will rate this view in the form below: “How useful would View {n} be in your work?”")
            view()
    st.markdown("### Your feedback")
    if hasattr(st, "iframe"):  # st.iframe replaces components.v1.iframe in newer Streamlit
        st.iframe(FORM_URL, height=3600)
    else:
        components.iframe(FORM_URL, height=3600, scrolling=True)


CHARTS = {"affordability": affordability, "world_vs_shelf": world_vs_shelf, "spike": spike,
          "self_sufficiency": self_sufficiency, "import_bills": import_bills, "suppliers": suppliers,
          "priority": priority, "shortlist": shortlist, "regional_gaps": regional_gaps, "neighbours": neighbours,
          "feedback": feedback}

name = st.query_params.get("chart", "")
if name in CHARTS:
    CHARTS[name]()
    st.caption(f"Hover for values. Explore every staple in the [full dashboard]({APP_URL}).")
else:
    st.info(f"Unknown chart. Open the [full dashboard]({APP_URL}).")
