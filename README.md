# Lebanon food prices dashboard

**Why are staples so expensive in Lebanon, and what can be done?**

An interactive dashboard that turns public price, trade and production data into **concrete flags and
priorities** for the people who can act on food prices in Lebanon. Built for the MSBA 325
*Data Visualization and Communication* course at the American University of Beirut (Fall 2026-27).

> **Status:** working prototype, being shown to stakeholders for feedback.
> **Live app:** <https://lebanon-staple-prices-aub.streamlit.app/>

---

## 1. Purpose

Since the 2019 financial crisis, food has been the second fastest-rising of Lebanon's 12 consumer-spending
categories, behind restaurants and hotels:

- Food prices are **about 300 times** their December 2019 level, against about 76 times for all
  consumer prices (CAS consumer price index, to Aug 2026).
- Even in US dollars, **9 of 12 staples cost over 5% more in Lebanon than in neighbouring countries**
  (median of Jordan, Egypt, Iraq and Türkiye, Sep 2025 – Aug 2026).
- **46% of people can't afford a healthy diet** (2025), up from 0.1% in 2019 (FAO).
- That diet costs about **US$4.54 per person per day** (2025, FAO's cheapest healthy diet, converted at the
  market rate), 5.2 times its 2019 cost in dollars.
- Lebanon grows only a small share of its cheapest staples: about **14% of its lentils, 22% of its
  wheat and 23% of its chickpeas** (FAOSTAT + UN Comtrade, 2022-24).

Everyone in Lebanon knows food got expensive; that alone is not news. This app goes one step further
and asks two questions that someone can **act on**:

1. **Short term — which shelf prices look out of line?** Where do Lebanese shelf prices rise faster than
   world prices, differ sharply between governorates, keep climbing even though the lira has been
   steady since mid-2023, or sit well above prices in neighbouring countries? Those are the places worth
   investigating first.
2. **Long term — which imports should Lebanon replace?** Which staples is Lebanon most exposed to
   importing, by dependence, cost, price swings and reliance on a few supplier countries? Those are the
   value chains worth a local-production feasibility study.

One story, two actions: **monitor prices now, reduce import exposure over time.**

---

## 2. Who it's for

| Audience | Page they use | Decisions it supports | What it can't tell them |
|---|---|---|---|
| **Consumer protection** — potential audience: Lebanon's consumer-protection authority (primary audience for fair pricing) | Fair pricing → Item profile | Which items and governorates to inspect first (the inspection shortlist); which items to watch month to month; what to tell consumers | Which shop is overcharging (no shop-level data), or *why* a gap exists |
| **UNIDO** — potential audience: the UN Industrial Development Organization and other agro-food development planners (primary audience for local supply) | Local supply → Item profile | Which staples to shortlist for value-chain or feasibility studies; how exposed each staple is to a single supplier country and to world price spikes | Whether producing locally would be cheaper (public production-cost data stops in 2019) |
| **The public, students and media** (secondary audience, reached through the course blog post and social media) | Overview | How Lebanon's staple prices compare with its neighbours', and how food prices changed relative to other costs and the currency | Personal shopping advice (prices are governorate averages) |

The app is laid out as an **overview → drill-down → detail** path: the Overview summarises both
levers, each audience has its own page, and the **Item profile** gathers everything about one staple.
Incomes are the other half of affordability; the app does not cover them.

UNIDO and the consumer-protection authority were chosen as **potential audiences** because members of
the team have professional contacts there, so the dashboard can be shown to real users and their
feedback recorded. Neither organisation has endorsed or contributed to this work; individual contacts
are not named.

---

## 3. What the app is for — and what it is not

**It is for:**
- Spotting **where to look**: a monitoring tool that ranks items and regions by how unusual their price
  movement is.
- Comparing **Lebanese shelf prices with world prices, regions and the exchange rate** in one place,
  which no single public source does.
- **Screening** staples for import substitution, with weights the user can adjust.

**It is not:**
- **Proof of overcharging.** A flag is a reason to look closer. Transport, taxes, packaging, a poor
  harvest or product differences can all explain a gap.
- **A feasibility study.** The import-dependence ranking says which staples deserve one, not which
  would succeed.
- **Political commentary.** It describes prices and trade; it does not assign blame to governments,
  importers or retailers.

---

## 4. Key findings so far (data to Aug 2026)

- **Lebanon pays more than its neighbours for most staples:** 9 of 12 staples compared cost over 5% more
  in Lebanon than the median of Jordan, Egypt, Iraq and Türkiye (Sep 2025 – Aug 2026, US$ at market
  rates). For 5 of them Lebanon is the most expensive of all countries compared: pasta ×1.70 and lentils ×1.29
  (of 5 countries), apples ×1.42, white beans ×1.39 and milk powder ×1.37 (of 3 — only 2 neighbours price them). Pasta holds whichever neighbour is left out (×1.40–2.18).
  Rice (×0.73) and salt (×0.71) are cheaper. Tea shows ×2.5, but Lebanon's tea is priced in 160 g
  branded packets against loose tea elsewhere, so it is shown and not flagged.
- **Food rose faster than almost everything else:** ×304 since Dec 2019 vs ×76 for all prices; only
  restaurants and hotels (×391) rose more; rent rose far less.
- **The currency doesn't explain it all:** even measured in US dollars, many foods cost several times
  more than in 2021, especially locally grown and formerly subsidised items.
- **Rice is flagged:** from Mar 2024 to Aug 2026 the world rice price fell 23% while the Lebanese shelf
  price rose 16%. Sugar is flagged in some windows (Mar 2024 → Mar 2026: world −31%, shelf −7%);
  sunflower oil is *not* flagged — its shelf price followed the world price.
- **Regional gaps:** in 2024 the same item cost up to 1.7 times as much in one governorate as in another
  (cabbage ×1.7, salt ×1.7, carrots ×1.6). Over Jun – Aug 2026 the widest gap is cabbage at ×2.0.
- **Inspection shortlist:** with the default settings, 11 items are flagged by at least one of the four
  checks; apples, cabbage and carrots by two.
- **Import exposure:** wheat products (US$184M of imports in 2024), sunflower oil (US$140M) and sugar
  (US$129M) are the largest bills. 55% of wheat imports come from Ukraine, 58% of lentils from Canada and
  65% of tea from Sri Lanka.
- **World price spikes reach the shelf:** when the world sunflower-oil price rose 67% (Jan → Mar 2022),
  the Lebanese shelf price rose 50% over the same months, and both fell back by Dec 2023 (world −60%,
  shelf −50%). Lebanon grows 2% of the sunflower oil it uses.
- **Tested and not found:** whether shelf prices rise faster after world prices rise than they fall after
  world prices fall. Since the lira steadied there are too few quarters per item, and the signs
  disagree between items, so the app makes no claim either way.

All figures are reproducible from `raw data/` with `pipeline/build_data.py`.

---

## 5. The pages, and how each check works

### Overview
- **Context figures:** food CPI multiple since Dec 2019, the share who can't afford a healthy diet,
  and the parallel exchange rate.
- **Lead finding — Lebanon vs its neighbours:** one labelled bar per staple — how much more (or less) it costs in
  Lebanon than the median of four neighbouring countries, coloured to match the title (most expensive of all countries /
  over 5% dearer / within 5% or cheaper), with a shaded ±5% band; every country's price is in the tooltip.
- **One tile per audience** with its headline numbers and a link to its page.
- **Background:** CPI categories rebased to Dec 2019 (log scale), US-dollar price change by item, FAO
  affordability 2017-2025, and the cost of a healthy diet in US dollars per person per day (FAO's cost in
  Lebanese pounds ÷ that year's average market rate).
- **Clickable charts:** a click on a staple's name, bar or dot opens its Item profile, which offers a Back link
  to the page you came from.

### Fair pricing (consumer protection)
| Check | How it is calculated | Flag rule (adjustable) |
|---|---|---|
| **1 · Shelf vs world price** | % change in the Lebanese shelf price vs the matching World Bank world price, both in US$ per kg, between two chosen months | Shelf change exceeds world change by ≥ 20 points |
| **2 · Gaps between governorates** | Average US$ price in each of the 8 governorates over the latest 1, 3 or 12 months; most expensive ÷ cheapest | Ratio ≥ ×1.5 |
| **3 · Rising with a stable lira** | Average US$ price over the last 12 months vs the 12 months before. Yearly averages remove seasonal swings (cabbage is ~45% cheaper in summer) | Rise above 15% |
| **4 · Dearer than neighbours** | Median US$ price over the last 3, 6 or 12 months in Lebanon ÷ the median of Jordan, Egypt, Iraq and Türkiye; items priced in at least 2 of them | Ratio ≥ ×1.25 (items with a pack-size caveat are never flagged) |

The **inspection shortlist** at the bottom lists every item flagged by at least one check, with links to
each item's profile. Bread is excluded from all flags because its price is set by the government.

### Local supply (industrial development)
- **Self-sufficiency:** production ÷ (production + imports − exports), 2022-24 average. Rice, sugar,
  milk powder and tea are assumed ~0% (no domestic production recorded) and shown in grey.
- **Import bills:** 2019 vs 2024, in US$ million.
- **Supplier countries:** share of import value by country, 2022-24.
- **The 2022 world price spike:** sunflower oil's shelf vs world price, Jan 2022 = 100. Wheat flour is
  left out: its 2022 shelf rise far exceeded the world move for local reasons this data cannot separate.
- **Priority screen:** four factors, each scaled 0-1 across staples, combined with user-set weights:
  import dependence · import bill · shelf-price volatility (since Jan 2023) · supplier concentration
  (Herfindahl index of import origins, 2022-24). Staples missing a factor are scored on the rest.

### Item profile
Everything about one staple: its result on each check, US$ price history (with the world price where one
exists), prices by governorate, prices in neighbouring countries, and local production, imports and
suppliers for its staple group. The selected item is kept in the link (`?item=Lentils`), so other pages
link straight to it.

### About the data
Sources, cleaning steps, limits, and downloads of the cleaned tables.

---

## 6. How each dataset is used

| Dataset (in `raw data/`) | Used for | Page |
|---|---|---|
| WFP food prices for Lebanon | Monthly shelf prices by governorate — the core of every price chart and flag | All pages |
| WFP markets | Governorate of each market | Fair pricing, Item profile |
| World Bank real-time prices (currency) | Parallel exchange rate before May 2020, to convert LBP to US$ | All price charts |
| CAS consumer price index | Food vs other cost categories since 2007 | Overview |
| FAO cost & affordability of a healthy diet | Share of people unable to afford a healthy diet | Overview |
| World Bank Pink Sheet | World prices for rice, sugar, sunflower oil, tea, wheat | Fair pricing (check 1), Local supply (2022 spike), Item profile |
| UN Comtrade (all partners) | Import and export volumes and values by food | Local supply (bills, self-sufficiency), Item profile |
| UN Comtrade (by partner) | Supplier countries and concentration | Local supply, Item profile |
| FAOSTAT production | Domestic production volumes | Local supply (self-sufficiency) |
| FAOSTAT producer prices | Kept for reference only — real values stop in 2019 | – |
| WFP global extract (Lebanon + neighbours) | Same staples in Jordan, Egypt, Iraq and Türkiye. Syria (unreliable exchange rates, currency redenomination) and Palestine (half the series is Gaza Strip prices under conflict conditions) are left out | Overview, Fair pricing (check 4), Item profile |
| World Bank real-time prices (energy) | Kept for fuel analysis | Planned |

Full file-by-file documentation, links and licences: [`raw data/README.md`](raw%20data/README.md).

---

## 7. How the raw data is cleaned

`pipeline/build_data.py` makes these changes:

1. **US-dollar prices are recomputed.** WFP's own `usdprice` column uses the official exchange rate
   (about 1,505 LBP until 2022) while the market rate passed 29,000. Every price is converted at the
   monthly parallel-market rate (WFP's observed rate from May 2020, World Bank estimates before).
2. **Regions are harmonised.** WFP moved from 27 district markets to 8 governorates in 2025. All years
   are expressed as governorate medians so the series line up.
3. **Pack sizes are normalised** to per kg, per litre, per egg or per head.
4. **Each food is classed** as mostly imported, locally processed / mixed, or mostly local, using
   production (FAOSTAT) and trade (UN Comtrade) data — per food type, not per product on the shelf.
5. **Bread is excluded from price flags** (government-set price).
6. **World benchmarks** are matched to shelf items and converted to US$ per kg (sunflower oil at 0.92 kg/L).
7. **CPI** is reshaped from CAS's wide bilingual layout into one row per category per month.
8. **Self-sufficiency** = production ÷ (production + imports − exports).
9. **Neighbour prices** are matched to the Lebanese items by name, converted to the same units, and
   aggregated the same way as Lebanon's (median per region, then median of regions). Iraq is converted at
   WFP's observed market rate (~1,500 dinars per dollar), not the official 1,310 WFP uses. Egypt is used
   only from Apr 2024, after its currency float; before that WFP converts at the old official rate.
   Packs over 10 kg (wholesale sacks) are dropped.

---

## 8. Design choices

- **Diagnostic wording:** "flag", "investigate", "worth a closer look" — never "overcharging".
- **Economic, not political framing**, in line with the course rule against sensitive topics.
- **Mobile-friendly:** single-column layout on phones, horizontal bar charts so labels stay readable,
  wrapping legends.
- **One axis per chart:** series on different scales are indexed to a common base instead of dual axes.
- **Colour follows the entity:** "mostly imported" is always blue, "mostly local" always green, across
  every chart; colours come from a colour-blind-validated palette, and the combinations used were checked with a
  colour-vision-deficiency simulation on light and dark backgrounds (worst pair ΔE 9.2; legends, labels, dot size,
  value labels and tooltips repeat what colour shows).
- **Gaps are shown, not hidden:** missing CPI months appear as breaks; assumed values are greyed and labelled.
- **Adjustable thresholds and weights,** so users can test whether a finding depends on one setting.
- **Titles are written from the data.** Every number and direction word in a title ("4 times as much",
  "9 of 12", "steady since Jun 2023") is computed when the page loads, so a data refresh cannot leave a
  stale or false headline. The smoke test checks the wording against made-up data.

---

## 9. Limits

- Prices are monthly governorate averages; individual shops are not covered.
- World benchmarks are close but not identical products (e.g. Thai rice vs Egyptian rice on the shelf).
- Public data on local production costs stops in 2019, so import dependence ranks priorities rather
  than comparing costs.
- Many recent FAOSTAT production values are FAO estimates.
- Cross-country prices differ for reasons other than margins: taxes, subsidies, pack sizes (Lebanese prices
  are mostly for 500–900 g packets) and varieties. Several items are priced in only 2 neighbouring countries.
- UN Comtrade has no 2025 data yet; CAS has not published CPI for April-June 2026.

---

## 10. Project context and next steps

This is a course project. Its main deliverable is **impact**: showing the dashboard to the people who
could use it and recording their feedback. The plan:

1. Share the live app with contacts at the consumer-protection authority and UNIDO and ask:
   *Which of these would you use? Would these flags change where you inspect? Are these the right
   factors for choosing value chains? What's missing?*
2. Publish a blog post with the embedded app on the AUB data-visualization site and share it on social media.
3. Iterate on the feedback.

Possible additions: nutrition per dollar (USDA FoodData Central), minimum-wage affordability, fuel
prices, a Tableau Public version of the fair-pricing checks, and any data stakeholders are willing to share.

---

## Repository layout

```
├── streamlit_app.py        app entry point (navigation)
├── app_pages/              one file per page
├── lib/                    shared code: data loaders, chart builders, flag/score logic, data-driven titles
├── pipeline/build_data.py  turns raw data into the cleaned tables
├── raw data/               original source files (see raw data/README.md)
├── data/                   cleaned tables the app reads (also usable in Tableau)
├── tests/smoke_test.py     checks data and runs every page
├── SOLUTION_BUILD_INSTRUCTIONS.md   build, verify and run the solution (for LLMs and coding agents)
├── SETUP.md                local setup guide (for people and AI agents)
├── requirements.txt
└── .streamlit/config.toml  theme
```

## Run it locally

Full step-by-step instructions with checks: **[`SOLUTION_BUILD_INSTRUCTIONS.md`](SOLUTION_BUILD_INSTRUCTIONS.md)**
(written for LLMs and coding agents: architecture, build, verify, run, rules for changes) or the shorter
[`SETUP.md`](SETUP.md).
Quick version:

```bash
pip install -r requirements.txt
python pipeline/build_data.py      # rebuilds data/ from raw data/ (optional - data/ is committed)
streamlit run streamlit_app.py
```

## Deploy

1. Sign in at <https://share.streamlit.io> with GitHub.
2. **Create app** → repository `mariam-929/lebanon-food-prices`, branch `main`, file `streamlit_app.py`.
3. Every push to `main` updates the live app.

## Sources and licences

All data is public. Details, links and coverage: [`raw data/README.md`](raw%20data/README.md).

- WFP food prices for Lebanon, via the Humanitarian Data Exchange (CC BY-IGO)
- Central Administration of Statistics, Lebanon: consumer price index
- FAO / FAOSTAT: production, producer prices, cost and affordability of a healthy diet (CC BY 4.0)
- World Bank: Commodity Price Data (Pink Sheet) and Real-Time Prices (CC BY 4.0)
- UN Comtrade: Lebanon's food imports and exports

If you reuse this work, please credit the original sources above.
