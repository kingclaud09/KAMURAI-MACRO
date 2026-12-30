"""Every event on the tracker. To add or change one, edit this file only.

kind      where the number comes from: fred, gdp, vintage, eia, auction, manual
series    FRED / EIA series id
calc      level | yoy (% vs a year ago) | mom (% vs prior month) | diff (change vs prior month)
          | wdiff (change vs prior week)
rule      how the arrow is decided:
          avg3  latest vs average of the 3 before it (monthly)
          wk4   last 4 weeks vs the 4 before (weekly)
          prev  latest vs the one before (quarterly, auctions, forecasts)
          last  direction of the last change (policy rate)
          tone  words: Hawkish/Dovish, Raised/Lowered
flat      differences this small or smaller show as Flat
ff        Forex Factory titles used to attach forecasts
"""

SECTIONS = [
    ("inflation", "Inflation"),
    ("employment", "Employment / Labour"),
    ("fed", "Fed / Rates / Money"),
    ("growth", "Growth"),
    ("consumer", "Consumer"),
    ("manufacturing", "Manufacturing / Business"),
    ("housing", "Housing"),
    ("trade", "Trade / External"),
    ("energy", "Energy / Commodities"),
    ("earnings", "Earnings"),
]

EVENTS = []


def add(section, eid, name, kind, unit="", rule="avg3", series=None, calc="level",
        scale=1.0, dp=1, flat=0.0, red=False, freq="m", ff=()):
    EVENTS.append(dict(section=section, id=eid, name=name, kind=kind, unit=unit,
                       rule=rule, series=series, calc=calc, scale=scale, dp=dp,
                       flat=flat, red=red, freq=freq, ff=list(ff)))


# ---------------- INFLATION ----------------
S = "inflation"
add(S, "cpi", "CPI", "fred", "% y/y", series="CPIAUCNS", calc="yoy", flat=0.05, red=True, ff=["CPI y/y", "CPI m/m"])
add(S, "core_cpi", "Core CPI", "fred", "% y/y", series="CPILFENS", calc="yoy", flat=0.05, red=True, ff=["Core CPI m/m"])
add(S, "ppi", "PPI", "fred", "% m/m", series="PPIFIS", calc="mom", flat=0.05, red=True, ff=["PPI m/m"])
add(S, "core_ppi", "Core PPI", "fred", "% m/m", series="PPIFES", calc="mom", flat=0.05, red=True, ff=["Core PPI m/m"])
add(S, "pce_price", "PCE Price Index", "fred", "% y/y", series="PCEPI", calc="yoy", flat=0.05, red=True, ff=["PCE Price Index m/m", "PCE Price Index y/y"])
add(S, "core_pce", "Core PCE", "fred", "% y/y", series="PCEPILFE", calc="yoy", flat=0.05, red=True, ff=["Core PCE Price Index m/m"])
add(S, "import_prices", "Import Prices", "fred", "% m/m", series="IR", calc="mom", flat=0.05, ff=["Import Prices m/m"])
add(S, "export_prices", "Export Prices", "fred", "% m/m", series="IQ", calc="mom", flat=0.05, ff=["Export Prices m/m"])
add(S, "mich_infl", "Michigan Inflation Expectations", "fred", "%", series="MICH", flat=0.05, ff=["Prelim UoM Inflation Expectations", "Revised UoM Inflation Expectations"])

# ---------------- EMPLOYMENT ----------------
S = "employment"
add(S, "nfp", "Non-Farm Payrolls", "fred", "K", series="PAYEMS", calc="diff", dp=0, flat=10, red=True, ff=["Non-Farm Employment Change"])
add(S, "unemployment", "Unemployment Rate", "fred", "%", series="UNRATE", flat=0.05, ff=["Unemployment Rate"])
add(S, "wages", "Average Hourly Earnings", "fred", "% m/m", series="CES0500000003", calc="mom", flat=0.05, red=True, ff=["Average Hourly Earnings m/m"])
add(S, "jobless_claims", "Initial Jobless Claims", "fred", "K", series="ICSA", scale=0.001, dp=0, flat=3, rule="wk4", freq="w", red=True, ff=["Unemployment Claims"])
add(S, "cont_claims", "Continuing Jobless Claims", "fred", "M", series="CCSA", scale=0.000001, dp=2, flat=0.01, rule="wk4", freq="w")
add(S, "adp", "ADP Employment", "fred", "K", series="ADPMNUSNERSA", calc="diff", scale=0.001, dp=0, flat=10, ff=["ADP Non-Farm Employment Change"])
add(S, "jolts", "JOLTS Job Openings", "fred", "M", series="JTSJOL", scale=0.001, dp=2, flat=0.05, ff=["JOLTS Job Openings"])
add(S, "participation", "Participation Rate", "fred", "%", series="CIVPART", flat=0.05)
add(S, "challenger", "Challenger Job Cuts", "manual", "K", dp=1, flat=1, ff=["Challenger Job Cuts y/y"])

# ---------------- FED ----------------
S = "fed"
add(S, "fomc_rate", "FOMC Rate Decision (upper)", "fred", "%", series="DFEDTARU", dp=2, rule="last", freq="d", red=True, ff=["Federal Funds Rate"])
add(S, "fomc_statement", "FOMC Statement", "manual", "tone", rule="tone", freq="d", red=True, ff=["FOMC Statement"])
add(S, "fed_presser", "Fed Chair Press Conference", "manual", "tone", rule="tone", freq="d", red=True, ff=["FOMC Press Conference"])
add(S, "fomc_minutes", "FOMC Minutes", "manual", "tone", rule="tone", freq="d", ff=["FOMC Meeting Minutes"])
add(S, "dot_plot", "Dot Plot (next year-end rate)", "vintage", "%", series="FEDTARMD", dp=2, rule="prev", freq="d", ff=["FOMC Economic Projections"])
add(S, "fed_speakers", "Fed Speakers", "manual", "tone", rule="tone", freq="d")
add(S, "auction_2y", "2Y Treasury Auction", "auction", "%", series="2-Year", dp=2, flat=0.02, freq="d")
add(S, "auction_10y", "10Y Treasury Auction", "auction", "%", series="10-Year", dp=2, flat=0.02, freq="d", ff=["10-y Bond Auction"])
add(S, "auction_30y", "30Y Treasury Auction", "auction", "%", series="30-Year", dp=2, flat=0.02, freq="d", ff=["30-y Bond Auction"])
add(S, "fed_balance", "Fed Balance Sheet", "fred", "T $", series="WALCL", scale=0.000001, dp=3, flat=0.005, rule="wk4", freq="w")

# ---------------- GROWTH ----------------
S = "growth"
add(S, "gdp_advance", "GDP Advance", "gdp", "% q/q ann.", series="A191RL1Q225SBEA", calc="0", rule="prev", flat=0.1, freq="q", red=True, ff=["Advance GDP q/q"])
add(S, "gdp_second", "GDP Second Estimate", "gdp", "% q/q ann.", series="A191RL1Q225SBEA", calc="1", rule="prev", flat=0.1, freq="q", red=True, ff=["Prelim GDP q/q"])
add(S, "gdp_final", "GDP Final", "gdp", "% q/q ann.", series="A191RL1Q225SBEA", calc="2", rule="prev", flat=0.1, freq="q", red=True, ff=["Final GDP q/q"])
add(S, "gdp_price", "GDP Price Index", "fred", "% q/q ann.", series="A191RI1Q225SBEA", rule="prev", flat=0.1, freq="q", ff=["Advance GDP Price Index q/q", "Prelim GDP Price Index q/q", "Final GDP Price Index q/q"])
add(S, "gdpnow", "Atlanta Fed GDPNow", "vintage", "%", series="GDPNOW", rule="prev", flat=0.1, freq="d")

# ---------------- CONSUMER ----------------
S = "consumer"
add(S, "retail", "Retail Sales", "fred", "% m/m", series="RSAFS", calc="mom", flat=0.05, red=True, ff=["Retail Sales m/m"])
add(S, "core_retail", "Core Retail Sales (ex autos)", "fred", "% m/m", series="RSFSXMV", calc="mom", flat=0.05, red=True, ff=["Core Retail Sales m/m"])
add(S, "personal_income", "Personal Income", "fred", "% m/m", series="PI", calc="mom", flat=0.05, ff=["Personal Income m/m"])
add(S, "personal_spending", "Personal Spending (PCE)", "fred", "% m/m", series="PCE", calc="mom", flat=0.05, ff=["Personal Spending m/m"])
add(S, "cb_confidence", "Consumer Confidence (CB)", "manual", "", flat=0.5, ff=["CB Consumer Confidence"])
add(S, "mich_sentiment", "Michigan Consumer Sentiment", "fred", "", series="UMCSENT", flat=0.5, ff=["Prelim UoM Consumer Sentiment", "Revised UoM Consumer Sentiment"])
add(S, "consumer_credit", "Consumer Credit (monthly change)", "fred", "B $", series="TOTALSL", calc="diff", flat=1, ff=["Consumer Credit m/m"])

# ---------------- MANUFACTURING ----------------
S = "manufacturing"
add(S, "ism_mfg", "ISM Manufacturing PMI", "manual", "", flat=0.2, red=True, ff=["ISM Manufacturing PMI"])
add(S, "ism_services", "ISM Services PMI", "manual", "", flat=0.2, red=True, ff=["ISM Services PMI"])
add(S, "sp_mfg", "S&P Global Manufacturing PMI", "manual", "", flat=0.2, ff=["Flash Manufacturing PMI", "Final Manufacturing PMI"])
add(S, "sp_services", "S&P Global Services PMI", "manual", "", flat=0.2, ff=["Flash Services PMI", "Final Services PMI"])
add(S, "industrial_prod", "Industrial Production", "fred", "% m/m", series="INDPRO", calc="mom", flat=0.05, ff=["Industrial Production m/m"])
add(S, "capacity", "Capacity Utilization", "fred", "%", series="TCU", flat=0.1, ff=["Capacity Utilization Rate"])
add(S, "durables", "Durable Goods Orders", "fred", "% m/m", series="DGORDER", calc="mom", flat=0.1, ff=["Durable Goods Orders m/m"])
add(S, "core_durables", "Core Durable Goods (ex transport)", "fred", "% m/m", series="ADXTNO", calc="mom", flat=0.1, ff=["Core Durable Goods Orders m/m"])
add(S, "factory_orders", "Factory Orders", "fred", "% m/m", series="AMTMNO", calc="mom", flat=0.1, ff=["Factory Orders m/m"])
add(S, "empire", "Empire State Manufacturing", "fred", "", series="GACDISA066MSFRBNY", flat=0.5, ff=["Empire State Manufacturing Index"])
add(S, "philly", "Philly Fed Manufacturing", "fred", "", series="GACDFSA066MSFRBPHI", flat=0.5, ff=["Philly Fed Manufacturing Index"])
add(S, "chicago_pmi", "Chicago PMI", "manual", "", flat=0.2, ff=["Chicago PMI"])

# ---------------- HOUSING ----------------
S = "housing"
add(S, "permits", "Building Permits", "fred", "M", series="PERMIT", scale=0.001, dp=3, flat=0.01, ff=["Building Permits"])
add(S, "starts", "Housing Starts", "fred", "M", series="HOUST", scale=0.001, dp=3, flat=0.01, ff=["Housing Starts"])
add(S, "existing_sales", "Existing Home Sales", "fred", "M", series="EXHOSLUSM495S", scale=0.000001, dp=2, flat=0.02, ff=["Existing Home Sales"])
add(S, "new_sales", "New Home Sales", "fred", "K", series="HSN1F", dp=0, flat=5, ff=["New Home Sales"])
add(S, "pending_sales", "Pending Home Sales", "manual", "% m/m", flat=0.1, ff=["Pending Home Sales m/m"])
add(S, "case_shiller", "Case-Shiller Home Price (20-city)", "fred", "% y/y", series="SPCS20RNSA", calc="yoy", flat=0.1, ff=["S&P/CS Composite-20 HPI y/y"])
add(S, "nahb", "NAHB Housing Market Index", "manual", "", dp=0, flat=0, ff=["NAHB Housing Market Index"])
add(S, "mortgage_apps", "Mortgage Applications", "manual", "% w/w", rule="wk4", freq="w", flat=0.2)

# ---------------- TRADE ----------------
S = "trade"
add(S, "trade_balance", "Trade Balance", "fred", "B $", series="BOPGSTB", scale=0.001, flat=0.5, ff=["Trade Balance"])
add(S, "exports", "Exports", "fred", "B $", series="BOPTEXP", scale=0.001, flat=0.5)
add(S, "imports", "Imports", "fred", "B $", series="BOPTIMP", scale=0.001, flat=0.5)
add(S, "current_account", "Current Account", "fred", "B $", series="IEABC", scale=0.001, rule="prev", freq="q", flat=1, ff=["Current Account"])
add(S, "tic", "TIC Flows", "manual", "B $", flat=1, ff=["TIC Long-Term Purchases"])

# ---------------- ENERGY ----------------
S = "energy"
add(S, "eia_crude", "Crude Oil Inventories (weekly change)", "eia", "M bbl", series="PET.WCESTUS1.W", calc="wdiff", scale=0.001, rule="wk4", freq="w", flat=0.25, ff=["Crude Oil Inventories"])
add(S, "eia_gas", "Natural Gas Storage (weekly change)", "eia", "Bcf", series="NG.NW2_EPG0_SWO_R48_BCF.W", calc="wdiff", dp=0, rule="wk4", freq="w", flat=3, ff=["Natural Gas Storage"])
add(S, "api_crude", "API Oil Inventories (weekly change)", "manual", "M bbl", rule="wk4", freq="w", flat=0.25)

# ---------------- EARNINGS ----------------
S = "earnings"
add(S, "earnings_season", "Earnings Season", "manual", "label", rule="tone", freq="q")
add(S, "eps", "S&P 500 EPS", "manual", "$", dp=2, rule="prev", freq="q")
add(S, "revenue", "S&P 500 Revenue Growth", "manual", "% y/y", rule="prev", freq="q", flat=0.1)
add(S, "guidance", "Guidance", "manual", "tone", rule="tone", freq="q")

INDICES = [("SPX500", "SP500"), ("NAS100", "NASDAQ100"), ("US30", "DJIA")]
