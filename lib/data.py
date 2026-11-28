"""Cached loaders for the cleaned tables in ../data (built by pipeline/build_data.py)."""
from pathlib import Path

import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parents[1] / "data"

# The 12 main CAS spending divisions (cpi_monthly also holds sub-indices such as rent types).
CPI_DIVISIONS = ["Food and non-alcoholic beverages", "Alcoholic beverages, tobacco", "Clothing and footwear",
                 "Housing water,electricity,gas and other fuels",
                 "Furnishings, household equipment and routine household maintenance", "Health", "Transportation",
                 "Communication", "Recreation,amusement, and culture", "Education", "Restaurant & hotels",
                 "Miscellaneous goods & services"]
CPI_LABELS = dict(zip(CPI_DIVISIONS, [
    "food", "alcohol and tobacco", "clothing and footwear", "housing and utilities", "furnishings and household goods",
    "health", "transport", "communication", "recreation and culture", "education", "restaurants and hotels",
    "other goods and services"]))


@st.cache_data(ttl="1d", max_entries=32)
def load(name: str, dates: tuple[str, ...] = ("month",)) -> pd.DataFrame:
    df = pd.read_csv(DATA / f"{name}.csv")
    for c in dates:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c])
    return df


def national() -> pd.DataFrame:
    return load("prices_national_monthly")


def governorate() -> pd.DataFrame:
    return load("prices_governorate_monthly")


def world_vs_shelf() -> pd.DataFrame:
    return load("world_vs_shelf_monthly")


def cpi() -> pd.DataFrame:
    return load("cpi_monthly")


def fx() -> pd.DataFrame:
    return load("fx_monthly")


def items() -> pd.DataFrame:
    return load("items", dates=("first_month", "last_month"))


def affordability() -> pd.DataFrame:
    return load("affordability_yearly", dates=())


def unido_screen() -> pd.DataFrame:
    return load("unido_screen", dates=())


def neighbours() -> pd.DataFrame:
    return load("neighbours_monthly")


def partners() -> pd.DataFrame | None:
    return load("imports_by_partner", dates=()) if (DATA / "imports_by_partner.csv").exists() else None


_SHORT = {"Oil (sunflower)": "Sunflower oil", "Tomatoes (paste)": "Tomato paste", "Beans (white)": "White beans",
          "Milk (powder)": "Milk powder", "Fish (sardine, canned)": "Canned sardines"}


def short_name(item: str) -> str:
    """Compact item name for metric captions: 'Rice (imported, Egyptian)' -> 'Rice', 'Oil (sunflower)' -> 'Sunflower oil'."""
    return _SHORT.get(item, item.split(" (")[0])


def short_list(items: list[str]) -> str:
    return ", ".join(short_name(i) for i in items) if items else "none"


def unit_label(std_unit: str) -> str:
    return {"kg": "per kg", "litre": "per litre", "egg": "per egg", "head": "per head"}.get(std_unit, std_unit)


def item_group(item: str) -> str | None:
    """Local-supply staple group a WFP item belongs to (e.g. 'Bulgur (brown)' -> 'Wheat products'), or None."""
    for r in unido_screen().itertuples():
        if item in [x.strip() for x in str(r.wfp_items).split(";")]:
            return r.group
    return None


def group_items(group: str) -> list[str]:
    """WFP items in a staple group that have shelf prices, e.g. 'Wheat products' -> wheat flour, bulgur, pasta."""
    row = unido_screen().set_index("group").loc[group]
    priced = set(national()["commodity"])
    return [x.strip() for x in str(row.wfp_items).split(";") if x.strip() in priced]
