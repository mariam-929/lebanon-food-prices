import streamlit as st

st.set_page_config(page_title="Lebanon food prices", page_icon=":material/shopping_basket:", layout="wide")

# ?chart=<name>: one chart on its own for the blog post's embeds (app_pages/embed.py), with no navigation or footer.
if st.query_params.get("chart"):
    st.navigation([st.Page("app_pages/embed.py", title="Lebanon food prices", default=True)], position="hidden").run()
    st.stop()

# Overview -> one drill-down per audience -> item profile (detail for any single staple).
page = st.navigation(
    [
        st.Page("app_pages/overview.py", title="Overview", icon=":material/insights:", default=True),
        st.Page("app_pages/fair_pricing.py", title="Fair pricing", icon=":material/policy:"),
        st.Page("app_pages/local_supply.py", title="Local supply", icon=":material/agriculture:"),
        st.Page("app_pages/item_profile.py", title="Item profile", icon=":material/search:"),
        st.Page("app_pages/about.py", title="About the data", icon=":material/info:"),
    ],
    position="top",
)
page.run()

st.caption("MSBA 325, American University of Beirut · Sources: WFP, CAS, FAO, World Bank, UN Comtrade")
