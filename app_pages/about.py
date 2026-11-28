import pandas as pd
import streamlit as st

from lib import data, headlines

st.title("About the data", anchor=False)

# Coverage is read from the cleaned files, so this table stays right after a data refresh.
gov, cpi, wvs = data.governorate(), data.cpi(), data.world_vs_shelf()
trade, ss, aff = (data.load(n, dates=()) for n in ("trade_yearly", "self_sufficiency_yearly", "affordability_yearly"))
fx_src = data.fx()
rtp = fx_src[fx_src["source"].str.contains("World Bank", na=False)]["month"]
span = lambda s: f"{s.min():%b %Y} – {s.max():%b %Y}"
years = lambda s: f"{int(s.min())} – {int(s.max())}"

st.subheader("Sources", anchor=False)
st.table({
    "Source": ["WFP food prices (HDX)", "CAS consumer price index", "World Bank Pink Sheet", "UN Comtrade",
               "FAOSTAT", "FAO cost & affordability of a healthy diet", "World Bank real-time prices"],
    "What it gives": [f"Monthly retail prices, {gov['admin1'].nunique()} governorates, {span(gov['month'])}",
                      f"Official CPI by spending category, {span(cpi['month'])}",
                      f"Monthly world commodity prices, {span(wvs.dropna(subset=['world_usd_per_kg'])['month'])}",
                      f"Lebanon's food imports and exports by product and partner, {years(trade['year'])}",
                      f"Domestic production volumes, {years(ss['year'])}",
                      f"Share of people unable to afford a healthy diet, {years(aff['year'])}",
                      f"Parallel-market exchange rate, {span(rtp)}" if len(rtp) else "Parallel-market exchange rate"],
})

st.subheader("How the data was cleaned", anchor=False)
st.markdown(
    "- **US-dollar prices recomputed.** WFP's own dollar column uses the official rate (about 1,505 LBP until 2022) "
    "while the market rate reached 29,000+. Every price here is converted at the monthly parallel-market rate.\n"
    "- **Regions harmonised.** WFP switched from 27 district markets to 8 governorates in 2025. All years are "
    "shown as governorate medians so the series line up.\n"
    "- **Pack sizes normalised** to per kg, per litre, per egg or per head.\n"
    "- **Imported vs local** is assigned per food type from production and trade data, not per product on the shelf.\n"
    "- **Bread is excluded from price flags** because its price is set by the government."
)

st.subheader("Limits", anchor=False)
food_cpi = cpi[cpi["division"] == "Food and non-alcoholic beverages"].set_index("month")["index_dec2013_100"]
cpi_gaps = headlines.missing_months(food_cpi.dropna(), pd.Timestamp("2019-12-01"), food_cpi.index.max())
st.markdown(
    "- Flags show where prices diverge from costs; they cannot prove why. Taxes, transport, packaging and "
    "harvests all matter.\n"
    "- World benchmarks are close but not identical products (e.g. Thai rice vs Egyptian rice on the shelf).\n"
    "- No public data on local production costs after 2019, so the Local supply page screens priorities "
    "rather than comparing costs.\n"
    "- Prices are monthly governorate averages; individual shops are not covered."
    + (f"\n- Food CPI months not published as data since Dec 2019: {headlines.month_ranges(cpi_gaps)}."
       if cpi_gaps else "")
)

st.subheader("Download the cleaned data", anchor=False)
with st.container(horizontal=True):
    for name, label in [("prices_governorate_monthly", "Prices by governorate"),
                        ("prices_national_monthly", "National prices"),
                        ("world_vs_shelf_monthly", "World vs shelf"),
                        ("cpi_monthly", "CPI"), ("unido_screen", "Import dependence")]:
        st.download_button(label, (data.DATA / f"{name}.csv").read_bytes(), file_name=f"{name}.csv",
                           mime="text/csv", icon=":material/download:")
