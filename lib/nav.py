"""Links into the Item profile and back out of it.

Every link into the profile carries `from=<page>` so the profile can offer a Back link to where the reader
came from. Use these helpers instead of calling st.page_link / st.switch_page on the profile directly.
"""
from functools import partial

import pandas as pd
import streamlit as st

from lib import data

PROFILE = "app_pages/item_profile.py"
ORIGINS = {
    "overview": ("app_pages/overview.py", "Overview"),
    "fair_pricing": ("app_pages/fair_pricing.py", "Fair pricing"),
    "local_supply": ("app_pages/local_supply.py", "Local supply"),
}


def item_link(item: str, origin: str, label: str | None = None) -> None:
    """A link to `item`'s profile that remembers the page it came from."""
    st.page_link(PROFILE, label=label or data.short_name(item), icon=":material/arrow_forward:",
                 query_params={"item": item, "from": origin})


def group_item(group: str) -> str | None:
    """The item whose profile represents a Local-supply staple group: its first item still priced in the last
    12 months (e.g. 'Wheat products' -> 'Bulgur (brown)', since wheat flour stopped in 2024), else its first item.
    Every profile in a group shows the same group-level supply figures."""
    items = data.group_items(group)
    if not items:
        return None
    nat = data.national()
    recent = set(nat.loc[nat["month"] > nat["month"].max() - pd.DateOffset(months=12), "commodity"])
    return next((i for i in items if i in recent), items[0])


def open_profile_on_click(chart_key: str, param: str, field: str, origin: str, groups: bool = False) -> None:
    """on_select callback for a chart: open the profile of the item that was clicked (`groups=True` when the chart's
    rows are staple groups). Runs only when the reader clicks, so coming Back to the page doesn't bounce them
    into the profile again."""
    picked = st.session_state[chart_key].selection.get(param) or []
    value = picked[0].get(field) if picked else None
    item = group_item(value) if (groups and value) else value
    if item:
        st.switch_page(PROFILE, query_params={"item": item, "from": origin})


def clickable_chart(chart, key: str, param: str, field: str, origin: str, groups: bool = False) -> None:
    """Render a chart built with `clickable=param` so a click opens the clicked item's profile."""
    st.altair_chart(chart, key=key, selection_mode=param,
                    on_select=partial(open_profile_on_click, key, param, field, origin, groups))


def back_link() -> None:
    """'Back to <page>' for the page the reader came from; Overview when they arrived some other way."""
    path, label = ORIGINS.get(st.query_params.get("from", ""), ORIGINS["overview"])
    st.page_link(path, label=f"Back to {label}", icon=":material/arrow_back:")
