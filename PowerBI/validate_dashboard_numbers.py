"""
Phase 5: expected value of every dashboard visual, computed in pandas from PowerBI/Data.

Run: python PowerBI/validate_dashboard_numbers.py
Output: PowerBI/Dashboard_Validation.xlsx
After building the dashboard, compare each card / visual with this workbook
(first with no slicers, then with the filtered scenarios on the last sheet).
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
while not (ROOT / "Dataset").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
D = ROOT / "PowerBI" / "Data"
rd = lambda n: pd.read_csv(D / f"{n}.csv", encoding="utf-8-sig")
f, loc, par, svc, sb = rd("fact_responses"), rd("dim_locality"), rd("dim_partner"), rd("dim_service_type"), rd("fact_sector_budget")
f["start_date"] = pd.to_datetime(f["start_date"])
f["year"] = f["start_date"].dt.year.astype("Int64")
f = f.merge(loc[["locality_id", "locality"]]).merge(par).merge(svc[["service_type_id", "service_type", "service_group"]])
CONS = "consistent (adults + under-18 = total)"

def kpis(x):
    cost = x.dropna(subset=["total_cost_usd"])
    both = x.dropna(subset=["total_cost_usd", "beneficiaries"]).query("beneficiary_outlier == False")
    c = x[x["gender_split_status"] == CONS]
    return {
        "Total Activities": len(x),
        "Completed Activities": int((x["status"] == "Done").sum()),
        "Open Activities": int((x["status"] != "Done").sum()),
        "Activity Completion Rate": (x["status"] == "Done").mean(),
        "Active Partners": x["partner_id"].nunique(),
        "Localities Reached": x["locality_id"].nunique(),
        "Full Report Rate": (x["report_status"] == "Full").mean(),
        "Activities 2023": int((x["year"] == 2023).sum()),
        "Activities 2024": int((x["year"] == 2024).sum()),
        "Total Funding": round(x["total_cost_usd"].sum(), 2),
        "Activities with Cost": len(cost),
        "Avg Funding per Activity": round(cost["total_cost_usd"].mean(), 2) if len(cost) else None,
        "Median Grant": cost["total_cost_usd"].median() if len(cost) else None,
        "Funding 2023": round(x.loc[x["year"] == 2023, "total_cost_usd"].sum(), 2),
        "Funding 2024": round(x.loc[x["year"] == 2024, "total_cost_usd"].sum(), 2),
        "Open Funding": round(x.loc[x["status"] != "Done", "total_cost_usd"].sum(), 2),
        "Total Beneficiaries": x["beneficiaries"].sum(),
        "Beneficiaries excl. Extreme Counts": x.loc[x["beneficiary_outlier"] == False, "beneficiaries"].sum(),
        "Activities Reporting Beneficiaries": int(x["beneficiaries"].notna().sum()),
        "Beneficiary Reporting Rate": x["beneficiaries"].notna().mean(),
        "Cost per Beneficiary": round(both["total_cost_usd"].sum() / both["beneficiaries"].sum(), 2) if len(both) else None,
        "Male Beneficiaries (Adults)": x["beneficiaries_male"].sum(),
        "Female Beneficiaries (Adults)": x["beneficiaries_female"].sum(),
        "Under-18 Beneficiaries": x["beneficiaries_under18"].sum(),
        "Activities with Gender Split": int(x["beneficiaries_male"].notna().sum()),
        "Adult Men (Consistent Split)": c["beneficiaries_male"].sum(),
        "Adult Women (Consistent Split)": c["beneficiaries_female"].sum(),
        "Children (Consistent Split)": c["beneficiaries_under18"].sum(),
    }

k = kpis(f)
k["Sector Budget"] = round(sb["amount_usd"].sum(), 2)
k["Activities Growth 2023 to 2024"] = k["Activities 2024"] / k["Activities 2023"]
k["Funding Growth 2023 to 2024"] = k["Funding 2024"] / k["Funding 2023"]
tot = k["Adult Men (Consistent Split)"] + k["Adult Women (Consistent Split)"] + k["Children (Consistent Split)"]
k.update({"Consistent Split Total": tot, "% Adult Men": k["Adult Men (Consistent Split)"] / tot,
          "% Adult Women": k["Adult Women (Consistent Split)"] / tot, "% Children": k["Children (Consistent Split)"] / tot,
          "Female to Male Ratio (Adults)": k["Adult Women (Consistent Split)"] / k["Adult Men (Consistent Split)"]})
def show(m, v):
    if m.startswith("%") or "Rate" in m: return f"{v:.1%}"
    if "Growth" in m: return f"{v:.1f}x"
    if "Ratio" in m: return f"{v:.2f}"
    if any(w in m for w in ["Funding", "Grant", "Budget", "Cost per"]) and "Activities" not in m: return f"${v:,.2f}"
    return f"{v:,.0f}"
measures = pd.DataFrame({"Measure": list(k), "Expected value (no slicers)": list(k.values()),
                         "As shown in Power BI": [show(m, v) for m, v in k.items()]})

def by(col, extra=None):
    g = f.groupby(col, dropna=False)
    t = pd.DataFrame({"Activities": g.size(), "Funding (USD)": g["total_cost_usd"].sum().round(2),
                      "Beneficiaries (reported)": g["beneficiaries"].sum(),
                      "Completion Rate": g["status"].apply(lambda s: (s == "Done").mean()).round(3),
                      "Avg Funding per Activity": g["total_cost_usd"].mean().round(2)})
    t["% of Funding"] = (t["Funding (USD)"] / t["Funding (USD)"].sum()).round(3)
    return t.sort_values("Funding (USD)", ascending=False).reset_index()

year = f.assign(year=f["year"].astype(str).replace("<NA>", "(Blank: no start date)")).pipe(lambda x: x.groupby("year").agg(
    Activities=("response_key", "size"), Funding=("total_cost_usd", "sum"))).reset_index()
status = f.groupby("status").size().rename("Activities").reset_index()
status["Share"] = (status["Activities"] / len(f)).round(3)
status["Funding (USD)"] = f.groupby("status")["total_cost_usd"].sum().values.round(2)
monthly = f.dropna(subset=["start_date"]).assign(month=lambda x: x["start_date"].dt.strftime("%Y-%m")).groupby("month").agg(
    Activities=("response_key", "size"), Funding=("total_cost_usd", "sum")).reset_index()
monthly["Running Total"] = monthly["Funding"].cumsum()
svc_by_loc = pd.crosstab(f["locality"], f["service_type"])
partner = by("partner")
partner["Cumulative Share"] = (partner["Funding (USD)"].cumsum() / partner["Funding (USD)"].sum()).round(3)
cons = f[f["gender_split_status"] == CONS]
gender_loc = cons.groupby("locality")[["beneficiaries_male", "beneficiaries_female", "beneficiaries_under18"]].sum().reset_index()
gender_svc = cons.groupby("service_type")[["beneficiaries_male", "beneficiaries_female", "beneficiaries_under18"]].sum().reset_index()
ben_loc = f.groupby("locality").agg(Beneficiaries=("beneficiaries", "sum"),
    Beneficiaries_excl_extremes=("beneficiaries", lambda s: s[f.loc[s.index, "beneficiary_outlier"] == False].sum()),
    Activities_reporting=("beneficiaries", "count"), Activities=("response_key", "size")).reset_index()
ben_loc["Reporting Rate"] = (ben_loc["Activities_reporting"] / ben_loc["Activities"]).round(3)
ben_svc = f.groupby("service_type").agg(Beneficiaries=("beneficiaries", "sum"),
    Beneficiaries_excl_extremes=("beneficiaries", lambda s: s[f.loc[s.index, "beneficiary_outlier"] == False].sum()),
    Activities_reporting=("beneficiaries", "count")).reset_index().sort_values("Beneficiaries", ascending=False)

scen = {"No slicers": f, "Year = 2024": f[f["year"] == 2024], "Year = 2023": f[f["year"] == 2023],
        "Locality = Khartoum": f[f["locality"] == "Khartoum"], "Locality = Karari": f[f["locality"] == "Karari"],
        "Partner = IRC": f[f["partner"] == "IRC"], "Service = Health": f[f["service_type"] == "Health"],
        "Year = 2024 and Locality = Ombada": f[(f["year"] == 2024) & (f["locality"] == "Ombada")]}
KEEP = ["Total Activities", "Total Funding", "Total Beneficiaries", "Activity Completion Rate",
        "Avg Funding per Activity", "Active Partners", "Beneficiary Reporting Rate", "Cost per Beneficiary"]
scenarios = pd.DataFrame({n: {m: kpis(x)[m] for m in KEEP} for n, x in scen.items()}).reset_index(names="Measure")

# Cross-checks against Phase 2-4 headline figures
assert k["Total Activities"] == 368 and k["Total Funding"] == 3299265.29
assert k["Total Beneficiaries"] == 1159576 and k["Beneficiaries excl. Extreme Counts"] == 650856
assert k["Activities 2023"] == 64 and k["Activities 2024"] == 293 and k["Activities Reporting Beneficiaries"] == 177
assert round(k["Activity Completion Rate"], 3) == 0.924 and k["Sector Budget"] == 1675699.66
assert partner["Funding (USD)"].sum().round(2) == k["Total Funding"]
assert by("locality")["Activities"].sum() == 368 and by("service_type")["Funding (USD)"].sum().round(2) == k["Total Funding"]
assert round(k["% Adult Men"], 3) == 0.291 and round(k["% Children"], 3) == 0.362

out = ROOT / "PowerBI" / "Dashboard_Validation.xlsx"
sheets = {"Measures": measures, "Scenarios (slicers)": scenarios,
          "P1 Activities by Year": year, "P1 Activity Status": status, "P1 Monthly Funding": monthly,
          "P1-2 By Locality": by("locality"), "P1-3 By Service": by("service_type"),
          "P2 Services by Locality": svc_by_loc.reset_index(), "P3 By Partner": partner,
          "P4 Beneficiaries by Locality": ben_loc, "P4 Beneficiaries by Service": ben_svc,
          "P4 Gender by Locality": gender_loc, "P4 Gender by Service": gender_svc}
with pd.ExcelWriter(out, engine="openpyxl") as w:
    for n, t in sheets.items():
        t.to_excel(w, sheet_name=n[:31], index=False)
        ws = w.sheets[n[:31]]
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = max(12, min(45, max(len(str(c.value or "")) for c in col) + 2))
        ws.freeze_panes = "B2"
print(measures.to_string(index=False))
print("\nAll cross-checks passed. Written", out.name, "with", len(sheets), "sheets.")
