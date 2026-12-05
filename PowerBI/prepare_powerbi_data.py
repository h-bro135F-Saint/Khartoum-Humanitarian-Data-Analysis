"""
Phase 5: prepare the Power BI data model (star schema) from the cleaned dataset.

Run from anywhere inside the project:  python PowerBI/prepare_powerbi_data.py
Input : Dataset/Cleaned_Dataset.csv            (output of Phase 2)
Output: PowerBI/Data/*.csv                     (7 tables loaded by Power BI)

The tables mirror the PostgreSQL star schema of Phase 4 (same ids, same totals),
so the dashboard can read either these CSV files or the PostgreSQL database.
Missing values stay blank (never zero), so Power BI averages and counts stay honest.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
while not (ROOT / "Dataset").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
OUT = ROOT / "PowerBI" / "Data"
OUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(ROOT / "Dataset" / "Cleaned_Dataset.csv", parse_dates=["start_date", "end_date"])

# ---------- Dimensions (ids are alphabetical, as in PostgreSQL) ----------
# Approximate locality centres, only for an optional map visual.
COORDS = {"Bahri": (15.64, 32.55), "East Nile": (15.58, 32.72), "Jabel Awlia": (15.24, 32.50),
          "Karari": (15.76, 32.45), "Khartoum": (15.55, 32.53), "Ombada": (15.62, 32.37),
          "Omdurman": (15.65, 32.48)}
loc = (df[["locality", "locality_type"]].drop_duplicates().sort_values("locality").reset_index(drop=True))
loc.insert(0, "locality_id", loc.index + 1)
loc["latitude"] = loc["locality"].map(lambda l: COORDS.get(l, (None, None))[0])
loc["longitude"] = loc["locality"].map(lambda l: COORDS.get(l, (None, None))[1])
loc["display_name"] = loc.apply(lambda r: r.locality + (" (statewide)" if r.locality_type == "Statewide" else ""), axis=1)

par = pd.DataFrame({"partner": sorted(df["partner"].unique())})
par.insert(0, "partner_id", par.index + 1)

GROUP = {"Food Security": "Food & livelihoods", "Flexible Grant": "Multi-sector (flexible)",
         "Health": "Health", "Services": "WASH & basic services", "WASH": "WASH & basic services",
         "Protection": "Protection", "Women": "Protection"}
svc = pd.DataFrame({"service_type": sorted(df["service_type"].unique())})
svc.insert(0, "service_type_id", svc.index + 1)
svc["service_group"] = svc["service_type"].map(GROUP).fillna("Capacity & volunteers")

status = pd.DataFrame({"status": ["Done", "Ongoing", "Waiting", "Stuck"],
                       "status_order": [1, 2, 3, 4],
                       "status_group": ["Completed", "In progress", "Not started", "Blocked"]})

# Calendar table: every day from 1 Jul 2023 to 31 Dec 2024 (covers all start and end dates)
d = pd.DataFrame({"date": pd.date_range("2023-07-01", "2024-12-31", freq="D")})
d["year"] = d["date"].dt.year
d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
d["year_quarter"] = d["year"].astype(str) + " " + d["quarter"]
d["month_num"] = d["date"].dt.month
d["month_name"] = d["date"].dt.strftime("%b")
d["year_month"] = d["date"].dt.strftime("%Y-%m")
d["year_month_label"] = d["date"].dt.strftime("%b %Y")
d["year_month_sort"] = d["year"] * 100 + d["month_num"]

# ---------- Fact tables ----------
f = (df.merge(loc[["locality_id", "locality"]], on="locality")
       .merge(par, on="partner").merge(svc[["service_type_id", "service_type"]], on="service_type"))
fact_cols = ["response_key", "response_id", "locality_id", "partner_id", "service_type_id", "status",
             "report_status", "start_date", "end_date", "end_date_flag", "duration_days",
             "total_cost_usd", "beneficiaries", "beneficiaries_male", "beneficiaries_female",
             "beneficiaries_under18", "gender_split_status", "beneficiary_outlier", "cost_per_beneficiary",
             "has_cost", "has_beneficiaries", "is_completed", "report_complete", "shared_grant",
             "sector_mismatch", "id_reused", "purpose", "achievements"]
fact = f[fact_cols].sort_values("response_key")
# Whole-number columns written without ".0" so Power BI reads them as integers (blanks stay blank)
for c in ["beneficiaries", "beneficiaries_male", "beneficiaries_female", "beneficiaries_under18"]:
    fact[c] = fact[c].round().astype("Int64")

SECTORS = {"cost_food": "Food", "cost_health": "Health", "cost_protection": "Protection",
           "cost_capacity_building": "Capacity Building", "cost_wash_services": "WASH & Services",
           "cost_women_err": "Women ERR"}
sb = (df.melt(id_vars="response_key", value_vars=list(SECTORS), var_name="sector", value_name="amount_usd")
        .query("amount_usd > 0").assign(sector=lambda x: x["sector"].map(SECTORS))
        .sort_values(["response_key", "sector"]))

# ---------- Save ----------
tables = {"dim_locality": loc, "dim_partner": par, "dim_service_type": svc, "dim_status": status,
          "dim_date": d, "fact_responses": fact, "fact_sector_budget": sb}
for name, t in tables.items():
    t.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")

# ---------- Validation: nothing lost or double counted ----------
assert len(fact) == len(df) == 368, "fact table must keep all 368 responses"
assert fact["response_key"].is_unique
assert round(fact["total_cost_usd"].sum(), 2) == round(df["total_cost_usd"].sum(), 2) == 3299265.29
assert fact["beneficiaries"].sum() == df["beneficiaries"].sum()
assert fact[["locality_id", "partner_id", "service_type_id"]].notna().all().all(), "every row joins a dimension"
assert fact["start_date"].dropna().between(d["date"].min(), d["date"].max()).all()
assert fact["end_date"].dropna().between(d["date"].min(), d["date"].max()).all()
assert set(fact["status"]) <= set(status["status"])
for name, t in tables.items():
    print(f"{name:20s} {len(t):5d} rows x {t.shape[1]} columns")
print(f"Total funding USD {fact['total_cost_usd'].sum():,.2f} | beneficiaries {fact['beneficiaries'].sum():,.0f}")
print("All validation checks passed.")
