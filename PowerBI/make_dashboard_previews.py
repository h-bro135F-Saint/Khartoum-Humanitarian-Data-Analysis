"""
Phase 5: design previews of the 4 dashboard pages, drawn with matplotlib from PowerBI/Data.
They show the planned layout with the real numbers. They are NOT Power BI screenshots:
replace them with real screenshots after building the .pbix.

Run: python PowerBI/make_dashboard_previews.py
Output: Images/Dashboard_Screenshots/Preview_Page*.png
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent
while not (ROOT / "Dataset").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
D, OUT = ROOT / "PowerBI" / "Data", ROOT / "Images" / "Dashboard_Screenshots"
OUT.mkdir(parents=True, exist_ok=True)
rd = lambda n: pd.read_csv(D / f"{n}.csv", encoding="utf-8-sig")
f = (rd("fact_responses").merge(rd("dim_locality")).merge(rd("dim_partner")).merge(rd("dim_service_type")))
f["year"] = pd.to_datetime(f["start_date"]).dt.year
CONS = "consistent (adults + under-18 = total)"

BLUE, LIGHTBLUE, INK, INK2, GRID, PAGE = "#257de0", "#9dc8f7", "#191919", "#666666", "#e7e7e7", "#f9f9f9"
STATUS = {"Done": "#0aac23", "Ongoing": "#fbb315", "Waiting": "#f18a59", "Stuck": "#dc3c3d"}
GENDER = {"Adult men": "#257de0", "Adult women": "#f47230", "Children (under 18)": "#00b894"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#c2c2c2",
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
money = lambda v: f"${v/1e6:,.2f}M" if v >= 1e6 else f"${v/1e3:,.0f}K"
num = lambda v: f"{v/1e6:,.2f}M" if v >= 1e6 else f"{v:,.0f}"

def page(title, subtitle):
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor=PAGE)
    fig.text(0.02, 0.955, title, fontsize=18, weight="bold", color=INK)
    fig.text(0.02, 0.925, subtitle, fontsize=10, color=INK2)
    for i, s in enumerate(["Year", "Quarter", "Locality", "Partner", "Service type"]):
        x = 0.50 + i * 0.096
        fig.patches.append(FancyBboxPatch((x, 0.925), 0.088, 0.045, boxstyle="round,pad=0.003",
                           transform=fig.transFigure, fc="white", ec="#c2c2c2"))
        fig.text(x + 0.006, 0.955, s, fontsize=7.5, color=INK2)
        fig.text(x + 0.006, 0.934, "All  ▾", fontsize=9, color=INK)
    fig.text(0.98, 0.012, "Design preview drawn with Python from PowerBI/Data, not a Power BI screenshot",
             ha="right", fontsize=8, color=INK2, style="italic")
    return fig

def cards(fig, items, y=0.77, h=0.12):
    w = 0.96 / len(items)
    for i, (label, value, note) in enumerate(items):
        x = 0.02 + i * w
        fig.patches.append(FancyBboxPatch((x + 0.004, y), w - 0.012, h, boxstyle="round,pad=0.004",
                           transform=fig.transFigure, fc="white", ec=GRID))
        fig.text(x + 0.014, y + h - 0.03, label, fontsize=10, color=INK2)
        fig.text(x + 0.014, y + 0.035, value, fontsize=22, weight="bold", color=INK)
        fig.text(x + 0.014, y + 0.012, note, fontsize=8, color=INK2)

def panel(fig, box, title, lp=0.11):
    """box = (x, y, w, h) of the white visual tile; lp = room for category labels."""
    bg = fig.add_axes(box); bg.set_xticks([]); bg.set_yticks([])
    bg.set_facecolor("white")
    for sp in bg.spines.values(): sp.set_color(GRID)
    bg.text(0.02, 0.93, title, transform=bg.transAxes, fontsize=11, weight="bold", color=INK, va="top")
    x, y, w, h = box
    ax = fig.add_axes([x + lp, y + 0.025, w - lp - 0.03, h - 0.085])
    ax.set_facecolor("none")
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    return ax

def hbar(ax, s, fmt, color=BLUE, colors=None):
    s = s.sort_values()
    bars = ax.barh(s.index, s.values, color=colors or color, height=0.62)
    ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    ax.set_xticklabels([])
    ax.tick_params(axis="x", length=0)
    for b, v in zip(bars, s.values):
        ax.text(b.get_width() + s.max() * 0.01, b.get_y() + b.get_height() / 2, fmt(v), va="center", fontsize=8.5, color=INK)
    ax.set_xlim(0, s.max() * 1.18)

def vbar(ax, s, fmt, colors):
    bars = ax.bar(s.index.astype(str), s.values, color=colors, width=0.55)
    ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.set_yticklabels([]); ax.tick_params(axis="y", length=0)
    for b, v in zip(bars, s.values):
        ax.text(b.get_x() + b.get_width() / 2, v + s.max() * 0.02, fmt(v), ha="center", fontsize=9, color=INK)
    ax.set_ylim(0, s.max() * 1.18)

L, R, W = 0.03, 0.52, 0.45
# ---------------- Page 1: Executive overview ----------------
fig = page("Executive Overview", "Khartoum State humanitarian response, Jul 2023 to Nov 2024 (amounts in USD)")
done = (f.status == "Done").mean()
cards(fig, [("Total Activities", f"{len(f):,}", "64 in 2023, 293 in 2024, 11 undated"),
            ("Total Beneficiaries", num(f.beneficiaries.sum()), "As reported by 48% of activities; 0.65M excl. 11 extreme counts"),
            ("Total Funding", money(f.total_cost_usd.sum()), "5.3x more in 2024 than 2023"),
            ("Activity Completion Rate", f"{done:.1%}", f"{(f.status!='Done').sum()} activities not done")])
ax = panel(fig, (0.02, 0.39, 0.47, 0.33), "Activities by year", lp=0.04)
yr = f.year.fillna(0).astype(int).value_counts().rename({0: "No start date"}).reindex([2023, 2024, "No start date"])
vbar(ax, yr, lambda v: f"{v:,.0f}", [LIGHTBLUE, BLUE, "#c2c2c2"])
ax = panel(fig, (0.51, 0.39, 0.47, 0.33), "Activities by locality")
hbar(ax, f.groupby("display_name").size(), lambda v: f"{v:,.0f}")
ax = panel(fig, (0.02, 0.04, 0.47, 0.33), "Service distribution (activities)")
hbar(ax, f.groupby("service_type").size(), lambda v: f"{v:,.0f} ({v/len(f):.0%})")
ax = panel(fig, (0.51, 0.04, 0.47, 0.33), "Activity status", lp=0.06)
st = f.status.value_counts().reindex(["Done", "Ongoing", "Waiting", "Stuck"])
hbar(ax, st, lambda v: f"{v:,.0f} ({v/len(f):.1%})", colors=[STATUS[k] for k in st.sort_values().index])
fig.savefig(OUT / "Preview_Page1_Executive_Overview.png", facecolor=PAGE); plt.close(fig)

# ---------------- Page 2: Geographical analysis ----------------
fig = page("Geographical Analysis", "Where activities, funding and beneficiaries went, by locality")
g = f.groupby("display_name")
loc7 = f[f.locality_type == "Locality"].groupby("locality").total_cost_usd.sum()
cards(fig, [("Localities reached", "7 + statewide", "Workgroups = statewide activities"),
            ("Top locality by funding", loc7.idxmax(), money(loc7.max()) + f", {(f.locality == loc7.idxmax()).sum()} activities"),
            ("Lowest locality by funding", loc7.idxmin(), money(loc7.min()) + ", also fewest activities"),
            ("Average funding per locality", money(f[f.locality_type == 'Locality'].groupby('locality').total_cost_usd.sum().mean()), "7 localities, excluding Workgroups")])
ax = panel(fig, (0.02, 0.39, 0.47, 0.33), "Activities by locality")
hbar(ax, g.size(), lambda v: f"{v:,.0f}")
ax = panel(fig, (0.51, 0.39, 0.47, 0.33), "Funding by locality (USD)")
hbar(ax, g.total_cost_usd.sum(), money)
ax = panel(fig, (0.02, 0.04, 0.47, 0.33), "Beneficiaries by locality (excl. 11 extreme counts)")
hbar(ax, f[f.beneficiary_outlier == False].groupby("display_name").beneficiaries.sum(), lambda v: f"{v:,.0f}")
ax = panel(fig, (0.51, 0.04, 0.47, 0.33), "Services by locality (number of activities)", lp=0.07)
pos = ax.get_position(); ax.set_position([pos.x0, pos.y0 + 0.03, pos.width, pos.height - 0.03])
m = pd.crosstab(f.locality, f.service_type)
ax.imshow(m.values, cmap="Blues", aspect="auto", vmin=0, vmax=m.values.max() * 1.1)
ax.set_xticks(range(m.shape[1]), [c.replace(" ", "\n") for c in m.columns], fontsize=7)
ax.set_yticks(range(m.shape[0]), m.index, fontsize=8)
for (i, j), v in pd.DataFrame(m.values).stack().items():
    ax.text(j, i, "" if v == 0 else v, ha="center", va="center", fontsize=7.5, color="white" if v > m.values.max() * 0.55 else INK)
for s in ax.spines.values(): s.set_visible(False)
ax.tick_params(length=0)
fig.savefig(OUT / "Preview_Page2_Geographical_Analysis.png", facecolor=PAGE); plt.close(fig)

# ---------------- Page 3: Financial & partner analysis ----------------
fig = page("Financial & Partner Analysis", "Who funded and implemented what, and at what grant size")
p = f.groupby("partner")
top3 = p.total_cost_usd.sum().nlargest(3)
cards(fig, [("Total Funding", money(f.total_cost_usd.sum()), "346 activities with a recorded cost"),
            ("Average funding per activity", f"${f.total_cost_usd.mean():,.0f}", f"Median grant ${f.total_cost_usd.median():,.0f}"),
            ("Top 3 partners' share", f"{top3.sum()/f.total_cost_usd.sum():.1%}", ", ".join(top3.index)),
            ("Funding not yet completed", money(f.loc[f.status != 'Done', 'total_cost_usd'].sum()), "Ongoing, waiting or stuck activities")])
ax = panel(fig, (0.02, 0.04, 0.47, 0.68), "Funding by partner (USD)", lp=0.07)
hbar(ax, p.total_cost_usd.sum(), money)
ax = panel(fig, (0.51, 0.39, 0.47, 0.33), "Funding by service category (USD)")
hbar(ax, f.groupby("service_type").total_cost_usd.sum(), lambda v: f"{money(v)} ({v/f.total_cost_usd.sum():.0%})")
ax1 = panel(fig, (0.51, 0.04, 0.23, 0.33), "Activities by partner (top 10)", lp=0.06)
hbar(ax1, p.size().nlargest(10), lambda v: f"{v:,.0f}")
ax2 = panel(fig, (0.75, 0.04, 0.23, 0.33), "Avg funding per activity", lp=0.08)
hbar(ax2, f.groupby("service_type").total_cost_usd.mean(), lambda v: f"${v/1e3:,.1f}K")
fig.savefig(OUT / "Preview_Page3_Financial_Partner_Analysis.png", facecolor=PAGE); plt.close(fig)

# ---------------- Page 4: Beneficiary analysis ----------------
fig = page("Beneficiary Analysis", "Male and female counts are adults; children are counted under 18. Gender split exists for few activities.")
c = f[f.gender_split_status == CONS]
cards(fig, [("Male beneficiaries (adults)", f"{c.beneficiaries_male.sum():,.0f}", f"Consistent split only; all reported: {f.beneficiaries_male.sum():,.0f} ({f.beneficiaries_male.notna().sum()} activities)"),
            ("Female beneficiaries (adults)", f"{c.beneficiaries_female.sum():,.0f}", f"Consistent split only; all reported: {f.beneficiaries_female.sum():,.0f} ({f.beneficiaries_female.notna().sum()} activities)"),
            ("Under-18 beneficiaries", f"{c.beneficiaries_under18.sum():,.0f}", f"Consistent split only; all reported: {f.beneficiaries_under18.sum():,.0f} ({f.beneficiaries_under18.notna().sum()} activities)"),
            ("Total beneficiaries", num(f.beneficiaries.sum()), f"Reported by {f.beneficiaries.notna().sum()} of 368 activities (48%)")])
ax = panel(fig, (0.02, 0.39, 0.47, 0.33), f"Gender and age split ({len(c)} activities with a consistent split)", lp=0.12)
split = pd.Series({"Children (under 18)": c.beneficiaries_under18.sum(), "Adult women": c.beneficiaries_female.sum(),
                   "Adult men": c.beneficiaries_male.sum()})
hbar(ax, split, lambda v: f"{v:,.0f} ({v/split.sum():.1%})", colors=[GENDER[k] for k in split.sort_values().index])
ax = panel(fig, (0.51, 0.39, 0.47, 0.33), "Beneficiaries by locality (excl. extreme counts)")
fb = f[f.beneficiary_outlier == False]
hbar(ax, fb.groupby("display_name").beneficiaries.sum(), lambda v: f"{v:,.0f}")
ax = panel(fig, (0.02, 0.04, 0.47, 0.33), "Beneficiaries by service (excl. extreme counts)")
hbar(ax, fb.groupby("service_type").beneficiaries.sum().loc[lambda s: s > 0], lambda v: f"{v:,.0f}")
ax = panel(fig, (0.51, 0.04, 0.47, 0.33), "Share of activities reporting beneficiaries, by locality")
hbar(ax, f.groupby("display_name").beneficiaries.apply(lambda s: s.notna().mean()), lambda v: f"{v:.0%}")
fig.savefig(OUT / "Preview_Page4_Beneficiary_Analysis.png", facecolor=PAGE); plt.close(fig)
print("Saved 4 previews to", OUT)
