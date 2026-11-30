"""Shared colours and Altair chart builders.

Colours follow the validated reference palette (dataviz skill, references/palette.md):
categorical slots in fixed order; colour follows the entity, never its rank.
"""
import altair as alt
import pandas as pd

SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
MUTED = "#898781"
# Text drawn inside charts (labels, values). One grey for both themes: 4.2:1 contrast on white, 4.5:1 on Streamlit's
# dark background. Vega text marks default to black, which disappears in dark mode, so always set this.
INK = "#777b84"

ORIGIN_ORDER = ["Mostly imported", "Locally processed / mixed", "Mostly local"]
ORIGIN_SCALE = alt.Scale(domain=ORIGIN_ORDER, range=SLOTS[:3])

STATUS_CRITICAL = "#d03b3b"

# Readable tooltip names for the label fields charts are drawn from (never show raw column names on hover).
FIELD_TITLES = {"admin1": "Governorate", "commodity": "Item", "item": "Item", "label": "Item", "country": "Country",
                "group": "Staple", "year": "Year", "division": "Category"}


def field_title(field: str) -> str:
    return FIELD_TITLES.get(field, field.replace("_", " ").capitalize())


def _base(chart: alt.Chart, height: int = 320) -> alt.Chart:
    # tickCount on numeric axes: Vega-Lite's default scales ticks with width, which put 35-60 labels on wide screens.
    return (chart.properties(height=height)
            .configure_axis(grid=True, gridOpacity=0.35, domain=False, tickSize=0, labelPadding=6)
            .configure_axisQuantitative(tickCount=5)
            .configure_view(stroke=None))


def _time_axis(dates: pd.Series) -> alt.Axis:
    """Every tick label carries its year: year ticks for long spans, 'Mon YYYY' for short ones."""
    dates = pd.to_datetime(dates)
    if (dates.max() - dates.min()).days > 4 * 365:
        return alt.Axis(format="%Y", tickCount={"interval": "year", "step": 1}, labelAngle=0)
    return alt.Axis(format="%b %Y", tickCount={"interval": "month", "step": 6}, labelAngle=0)


def lines(df: pd.DataFrame, x: str, y: str, series: str, colors: dict[str, str], y_title: str,
          log: bool = False, y_format: str = ",.0f", height: int = 320, x_title: str | None = None) -> alt.Chart:
    """Multi-series line chart with crosshair tooltip. `colors` pins each series to its slot."""
    domain = list(colors)
    scale = alt.Scale(domain=domain, range=[colors[d] for d in domain])
    nearest = alt.selection_point(nearest=True, on="pointerover", fields=[x], empty=False)
    base = alt.Chart(df).encode(
        x=alt.X(f"{x}:T", title=x_title, axis=_time_axis(df[x])),
        y=alt.Y(f"{y}:Q", title=y_title, scale=alt.Scale(type="log") if log else alt.Scale(zero=False),
                axis=alt.Axis(format=y_format)),
        color=alt.Color(f"{series}:N", scale=scale,
                        legend=None if len(domain) == 1 else alt.Legend(orient="top", title=None,
                                                                         columns=2 if len(domain) > 2 else 0)),
    )
    line = base.mark_line(strokeWidth=2)
    points = base.mark_point(size=60, filled=True).encode(opacity=alt.condition(nearest, alt.value(1), alt.value(0)))
    present = [d for d in domain if d in set(df[series])]
    rule = alt.Chart(df).transform_pivot(series, value=y, groupby=[x]).mark_rule(color=MUTED, strokeWidth=1).encode(
        x=f"{x}:T", opacity=alt.condition(nearest, alt.value(0.6), alt.value(0)),
        tooltip=[alt.Tooltip(f"{x}:T", title="Month", format="%b %Y")]
                + [alt.Tooltip(field=d, type="quantitative", format=y_format) for d in present],
    ).add_params(nearest)
    return _base(alt.layer(line, points, rule), height)


LINK_HINT = "Click to open its profile"


def link_axis(**kw) -> alt.Axis:
    """Y axis for a clickable chart: it keeps its labels' width (so the layout doesn't shift) but hides them;
    `link_labels` draws clickable copies in the same place."""
    return alt.Axis(labelLimit=180, labelOverlap=False, labelOpacity=0, **kw)


def link_labels(df: pd.DataFrame, label: str, order: list, param: str, field: str | None = None):
    """Clickable row labels for a horizontal chart (Vega-Lite axis labels can't be clicked).

    Returns (text layer, [click selection, hover selection]). The click selection is named `param` and holds the
    row's `field` (default: the label itself, use another field when the label is a shortened name). Add the
    selections to the layered chart and pass `selection_mode=param` to st.altair_chart."""
    field = field or label
    rows = df.drop_duplicates(label).assign(_hint=LINK_HINT)
    pick = alt.selection_point(name=param, fields=[field], on="click", clear=False)
    hover = alt.selection_point(name=f"{param}_hover", fields=[field], on="pointerover", clear="pointerout",
                                empty=False)
    text = alt.Chart(rows).mark_text(align="right", baseline="middle", dx=-8, cursor="pointer", fontSize=12).encode(
        y=alt.Y(f"{label}:N", sort=order),
        x=alt.value(0),
        text=f"{label}:N",
        color=alt.condition(hover, alt.value(SLOTS[0]), alt.value(INK)),
        tooltip=[alt.Tooltip(f"{label}:N", title=field_title(field)), alt.Tooltip("_hint:N", title=" ")],
    )
    return text, [pick, hover]


def hbars(df: pd.DataFrame, value: str, label: str, value_title: str, color: str | None = None,
          color_field: str | None = None, color_scale: alt.Scale | None = None, value_format: str = ",.0f",
          sort: str | list = "-x", tooltip: list | None = None, height: int | None = None,
          clickable: str | None = None, link_field: str | None = None, ref: float | None = None) -> alt.Chart:
    """Horizontal bar chart (labels read well on phones). One colour unless `color_field` is set.
    `ref` draws a dashed reference line at that value (e.g. 1 for "no change" on a chart of multiples).

    `clickable="<param name>"` makes each row a link: a click on a label or a bar sets a point selection named
    `clickable` on `link_field` (default: the label). Pair it with st.altair_chart(on_select=...,
    selection_mode=<param name>), e.g. via lib.nav."""
    tip = tooltip or [alt.Tooltip(f"{label}:N", title=field_title(label)),
                      alt.Tooltip(f"{value}:Q", title=value_title, format=value_format)]
    if clickable:
        tip = tip + [alt.Tooltip("_hint:N", title=" ")]
        df = df.assign(_hint=LINK_HINT)
        # one explicit row order shared by the bar and label layers ("-x" means nothing to the label layer)
        if isinstance(sort, str) and sort in ("-x", "x"):
            sort = df.sort_values(value, ascending=(sort == "x"))[label].tolist()
    axis = link_axis() if clickable else alt.Axis(labelLimit=180, labelOverlap=False)
    enc = dict(
        x=alt.X(f"{value}:Q", title=value_title, axis=alt.Axis(format=value_format)),
        y=alt.Y(f"{label}:N", sort=sort, title=None, axis=axis),
        tooltip=tip,
    )
    if color_field:
        enc["color"] = alt.Color(f"{color_field}:N", scale=color_scale, legend=alt.Legend(orient="top", title=None, columns=2))
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=4, height={"band": 0.7}, color=color or SLOTS[0],
                                  cursor="pointer" if clickable else "default").encode(**enc)
    # Streamlit sizes charts to fit, so the legend and axis come out of this height; short charts with a colour
    # legend (e.g. 5 countries) otherwise collapse into a thin strip.
    h = height or max(140, 30 * df[label].nunique()) + (80 if color_field else 0)
    layers = [bars]
    if ref is not None:
        layers.append(alt.Chart(pd.DataFrame({"x": [ref]})).mark_rule(color=MUTED, strokeDash=[4, 3]).encode(x="x:Q"))
    if not clickable:
        return _base(alt.layer(*layers) if len(layers) > 1 else bars, h)
    text, params = link_labels(df, label, sort, clickable, link_field)
    return _base(alt.layer(*layers, text).add_params(*params), h)


# Tiers for the neighbour chart: they match the two claims in its title (headlines.neighbour_headline), so a reader
# can count "9 of 12 over 5%" and "most expensive for 5" straight off the bars. Ordinal blues (palette sequential ramp, steps 550 and
# 300) + the neutral grey; validated light and dark, light blue < 3:1 on white, so every bar carries a value label.
NB_TIERS = ["Most expensive of all countries compared", "Over 5% above the neighbour median", "Within 5% or cheaper"]
NB_TIER_SCALE = alt.Scale(domain=NB_TIERS, range=["#1b64be", "#6aabf1", MUTED])


def _ordinal(n: int) -> str:
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def neighbour_bars(cmp: pd.DataFrame, countries: list[str], label: str = "item", clickable: str | None = None,
                   link_field: str | None = None, units: pd.Series | None = None) -> alt.Chart:
    """One labelled bar per item: how much more (+) or less (-) Lebanon pays than the neighbour median, in %.
    Colour = the title's tiers (most expensive of all / over 5% above / within 5% or cheaper); a shaded band marks ±5%.
    Every country's price is in the tooltip, so no dot needs decoding. Replaces the Nov 2026 dot plot
    (one dot per country, unlabelled), which a reviewer found hard to read. `clickable` / `link_field` as in `hbars`."""
    df = cmp.copy()
    df["pct"] = (df["ratio"] - 1) * 100
    df["tier"] = [NB_TIERS[2] if r <= 1.05 else NB_TIERS[0] if k == 1 else NB_TIERS[1]
                  for r, k in zip(df["ratio"], df["rank"])]
    n_all = df["n_countries"] + 1
    df["rank_text"] = [f"the most expensive of {n} countries" if k == 1 else f"the cheapest of {n} countries" if k == n
                       else f"the {_ordinal(k)} most expensive of {n} countries"
                       for k, n in zip(df["rank"].astype(int), n_all.astype(int))]
    df["value_text"] = df["pct"].map(lambda v: f"+{v:.0f}%" if round(v) > 0 else f"−{abs(v):.0f}%" if round(v) < 0 else "0%")
    unit = units.reindex(df.index).fillna("").map(lambda u: f" {u}") if units is not None else ""
    df["prices"] = [", ".join(f"{c} {r[c]:.2f}" for c in countries if pd.notna(r.get(c))) for _, r in df.iterrows()]
    df["leb_text"] = df["Lebanon"].map("{:.2f}".format) + unit
    df["med_text"] = df["neighbour_median"].map("{:.2f}".format) + unit
    order = df.sort_values("pct", ascending=False)[label].tolist()
    tip = [alt.Tooltip(f"{label}:N", title="Item"), alt.Tooltip("value_text:N", title="Lebanon vs neighbour median"),
           alt.Tooltip("rank_text:N", title="Lebanon is"), alt.Tooltip("leb_text:N", title="Lebanon, US$"),
           alt.Tooltip("med_text:N", title="Neighbour median, US$"), alt.Tooltip("prices:N", title="Neighbours, US$")]
    if clickable:
        df["_hint"] = LINK_HINT
        tip = tip + [alt.Tooltip("_hint:N", title=" ")]
    lo, hi = min(-10.0, df["pct"].min()), max(10.0, df["pct"].max())
    pad = (hi - lo) * 0.18  # room for the value labels at the bar ends
    x_scale = alt.Scale(domain=[lo - (pad if df["pct"].min() < -5 else 0), hi + pad], nice=False)
    axis = link_axis() if clickable else alt.Axis(labelOverlap=False, labelLimit=180)
    y = alt.Y(f"{label}:N", sort=order, title=None, axis=axis)
    x = alt.X("pct:Q", scale=x_scale, title="Lebanon's price vs the neighbour median",
              axis=alt.Axis(labelExpr="datum.value > 0 ? '+' + datum.value + '%' : datum.value < 0 ? '−' + abs(datum.value) + '%' : '0%'"))
    band = alt.Chart(pd.DataFrame({"a": [-5.0], "b": [5.0]})).mark_rect(color=MUTED, opacity=0.15).encode(
        x=alt.X("a:Q", scale=x_scale), x2="b:Q")
    zero = alt.Chart(pd.DataFrame({"x": [0.0]})).mark_rule(color=MUTED).encode(x=alt.X("x:Q", scale=x_scale))
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=4, height={"band": 0.7},
                                  cursor="pointer" if clickable else "default").encode(
        x=x, y=y, tooltip=tip,
        color=alt.Color("tier:N", scale=NB_TIER_SCALE,
                        legend=alt.Legend(orient="top", title=None, columns=1, labelLimit=320)))
    labels = []
    for keep, align, dx in [("datum.pct >= 0", "left", 4), ("datum.pct < 0", "right", -4)]:
        labels.append(alt.Chart(df).transform_filter(keep).mark_text(align=align, baseline="middle", dx=dx,
                                                                     fontSize=12, color=INK)
                      .encode(x="pct:Q", y=alt.Y(f"{label}:N", sort=order), text="value_text:N", tooltip=tip))
    h = max(160, 30 * len(order)) + 80  # + the 3-line legend, or Streamlit squeezes the rows
    layers = [band, zero, bars, *labels]
    if not clickable:
        return _base(alt.layer(*layers), h)
    text, params = link_labels(df, label, order, clickable, link_field)
    return _base(alt.layer(*layers, text).add_params(*params), h)


def vbars(df: pd.DataFrame, x: str, y: str, y_title: str, y_format: str = ",.0f", height: int = 260,
          x_type: str = "O") -> alt.Chart:
    chart = alt.Chart(df).mark_bar(cornerRadiusEnd=4, color=SLOTS[0]).encode(
        x=alt.X(f"{x}:{x_type}", title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y(f"{y}:Q", title=y_title, axis=alt.Axis(format=y_format)),
        tooltip=[alt.Tooltip(f"{x}:{x_type}", title=field_title(x)), alt.Tooltip(f"{y}:Q", title=y_title, format=y_format)],
    )
    return _base(chart, height)


def shortlist_key() -> str:
    """A small colour key shown above the shortlist table, in the table's own colours (HTML: Streamlit's :red[] is a
    different red). Render with st.markdown(..., unsafe_allow_html=True)."""
    return (f"<small><b>Key:</b> <span style='color:{STATUS_CRITICAL}; font-weight:600'>⚑ red</span> = the check finds "
            f"a gap bigger than its limit &nbsp;·&nbsp; <span style='color:{INK}'>grey</span> = within the limit, or "
            "the check can't be run for that staple</small>")


def shortlist_styled(ev: pd.DataFrame, short: pd.DataFrame, labels: dict[str, str], columns: dict[str, str],
                     short_name=None):
    """The inspection-shortlist table (from headlines.shortlist_evidence) styled for st.dataframe: a check's cell is
    red, bold and starts with ⚑ when that check flags the staple, grey otherwise. The ⚑ repeats the colour so the
    table also reads without colour vision or in print. `labels` maps check keys to `short`'s flag columns,
    `columns` maps them to `ev`'s columns (headlines.SHORTLIST_COLUMNS); `short_name` shortens the item names."""
    ev = ev.copy()
    hit = pd.DataFrame({columns[k]: short[col].to_numpy() for k, col in labels.items()}, index=ev.index)
    for col in hit:
        ev[col] = [f"⚑ {t}" if h else t for t, h in zip(ev[col], hit[col])]
    if short_name:
        ev["item"] = ev["item"].map(short_name)
    css = hit.replace({True: f"color: {STATUS_CRITICAL}; font-weight: 600", False: f"color: {INK}"})
    return ev.style.apply(lambda _: css, axis=None, subset=list(hit))
