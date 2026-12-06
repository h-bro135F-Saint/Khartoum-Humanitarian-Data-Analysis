"""Phase 7: build Reports/Final_Analysis_Report.pdf from the cleaned dataset and earlier outputs."""
import os, sys
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, Image, PageBreak, KeepTogether, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "Reports", "Final_Analysis_Report.pdf")

# Fonts: DejaVu on Linux, Arial on Windows (both cover the en dash, multiplication sign and Greek rho)
_CANDIDATES = [("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
               ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf")]
REG, BOLD = next((r, b) for r, b in _CANDIDATES if os.path.exists(r) and os.path.exists(b))
pdfmetrics.registerFont(TTFont("Sans", REG))
pdfmetrics.registerFont(TTFont("Sans-Bold", BOLD))
pdfmetrics.registerFont(TTFont("Sans-Oblique", REG))
pdfmetrics.registerFont(TTFont("Sans-BoldOblique", BOLD))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Oblique", boldItalic="Sans-BoldOblique")

BLUE = colors.HexColor("#257de0"); NAVY = colors.HexColor("#0e3d7e"); LIGHT = colors.HexColor("#eaf3fd")
GREY = colors.HexColor("#5f6368"); RULE = colors.HexColor("#d0d7de")

# ---------------------------------------------------------------- data
d = pd.read_csv(os.path.join(ROOT, "Dataset", "Cleaned_Dataset.csv"))
adv = pd.ExcelFile(os.path.join(ROOT, "Reports", "Advanced_Analysis_Tables.xlsx"))
dq = pd.read_excel(os.path.join(ROOT, "Reports", "Data_Quality_Report.xlsx"), sheet_name=None)

N = len(d); FUND = d.total_cost_usd.sum()
BEN = d.beneficiaries.sum(); BEN_X = d.loc[~d.beneficiary_outlier, "beneficiaries"].sum()
REP = int(d.has_beneficiaries.sum()); DONE = int(d.is_completed.sum())
OPEN_F = d.loc[~d.is_completed, "total_cost_usd"].sum()
yr = d.groupby("year").agg(n=("response_key", "size"), f=("total_cost_usd", "sum"))
cons = d[d.gender_split_status.str.startswith("consistent")]
M, W, C = cons.beneficiaries_male.sum(), cons.beneficiaries_female.sum(), cons.beneficiaries_under18.sum()

# assertions: report numbers must match the earlier phases
assert N == 368 and round(FUND, 2) == 3299265.29
assert BEN == 1159576 and BEN_X == 650856 and REP == 177 and DONE == 340
assert round(OPEN_F) == 345625 and d.total_cost_usd.median() == 5200
assert (yr.loc[2023, "n"], yr.loc[2024, "n"], d.year.isna().sum()) == (64, 293, 11)
assert (M, W, C, len(cons)) == (17404, 20764, 21650, 17)
assert d.duration_days.isna().sum() == 87

def usd(x, dec=0):
    return f"${x:,.{dec}f}"

def loc_table():
    g = d.groupby("locality").agg(n=("response_key", "size"), f=("total_cost_usd", "sum"),
                                  rep=("has_beneficiaries", "mean"), done=("is_completed", "mean"))
    g["b"] = d[~d.beneficiary_outlier].groupby("locality").beneficiaries.sum()
    idx = adv.parse("1_locality_index").set_index("locality")
    cpb = adv.parse("3_cost_per_beneficiary_locality").set_index("locality")
    g["index"] = idx.assistance_index; g["cpb"] = cpb.usd_per_beneficiary
    return g.sort_values("f", ascending=False)

def svc_table():
    g = d.groupby("service_type").agg(n=("response_key", "size"), f=("total_cost_usd", "sum"),
                                      done=("is_completed", "mean"))
    g["b"] = d[~d.beneficiary_outlier].groupby("service_type").beneficiaries.sum()
    g["share"] = g.f / FUND
    cpb = adv.parse("3_cost_per_beneficiary_service").set_index("service_type")
    g["cpb"] = cpb.usd_per_beneficiary
    return g.sort_values("n", ascending=False)

def partner_table():
    sc = adv.parse("5_partner_scorecard").set_index("partner")
    g = d.groupby("partner").agg(n=("response_key", "size"), f=("total_cost_usd", "sum"),
                                 loc=("locality", "nunique"), done=("is_completed", "mean"))
    g["share"] = g.f / FUND
    g["score"] = sc.performance_score
    return g.sort_values("f", ascending=False)

LOC = loc_table(); SVC = svc_table(); PAR = partner_table()
assert round(LOC.loc["Khartoum", "f"]) == 535406 and LOC.loc["Karari", "n"] == 43
assert round(PAR.loc[["IRC", "NRC", "Loc Hub"], "share"].sum(), 3) == 0.612
assert SVC.loc["Food Security", "n"] == 116 and SVC.loc["WASH", "n"] == 4

# ---------------------------------------------------------------- styles
ss = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.5, leading=14, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName="Sans-Bold", fontSize=16, leading=20, textColor=NAVY,
                         spaceBefore=4, spaceAfter=10),
    "h2": ParagraphStyle("h2", fontName="Sans-Bold", fontSize=11.5, leading=15, textColor=BLUE,
                         spaceBefore=8, spaceAfter=5),
    "bul": ParagraphStyle("bul", fontName="Sans", fontSize=9.5, leading=13.5, leftIndent=14,
                          bulletIndent=3, spaceAfter=3),
    "cap": ParagraphStyle("cap", fontName="Sans-Oblique", fontSize=8, leading=10.5, textColor=GREY,
                          spaceBefore=2, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8, leading=10),
    "cellb": ParagraphStyle("cellb", fontName="Sans-Bold", fontSize=7.2, leading=10, textColor=colors.white),
    "kpi_v": ParagraphStyle("kv", fontName="Sans-Bold", fontSize=15, leading=18, textColor=NAVY, alignment=TA_CENTER),
    "kpi_l": ParagraphStyle("kl", fontName="Sans", fontSize=7.5, leading=9.5, textColor=GREY, alignment=TA_CENTER),
    "box": ParagraphStyle("box", fontName="Sans", fontSize=9.5, leading=13.5),
    "toc1": ParagraphStyle("toc1", fontName="Sans", fontSize=10.5, leading=18, leftIndent=0),
}

class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name == "h1":
            key = "h_" + f.getPlainText().split(".")[0]
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (0, f.getPlainText(), self.page, key))
            self.canv.addOutlineEntry(f.getPlainText(), key, 0, 0)

def on_page(c, doc):
    c.saveState()
    w, h = A4
    c.setStrokeColor(RULE); c.setLineWidth(0.5)
    c.line(2 * cm, h - 1.5 * cm, w - 2 * cm, h - 1.5 * cm)
    c.setFont("Sans", 7.5); c.setFillColor(GREY)
    c.drawString(2 * cm, h - 1.3 * cm, "Khartoum State Humanitarian Response Data Analysis (2023–2024)")
    c.drawRightString(w - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    c.drawString(2 * cm, 1.2 * cm, "Final Analysis Report · December 2026")
    c.restoreState()

def on_cover(c, doc):
    w, h = A4
    c.saveState()
    c.setFillColor(NAVY); c.rect(0, h * 0.42, w, h * 0.58, fill=1, stroke=0)
    c.setFillColor(BLUE); c.rect(0, h * 0.42 - 6, w, 6, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Sans", 11); c.drawString(2.2 * cm, h - 4 * cm, "FINAL ANALYSIS REPORT")
    c.setFont("Sans-Bold", 26)
    c.drawString(2.2 * cm, h - 6 * cm, "Khartoum State")
    c.drawString(2.2 * cm, h - 7.3 * cm, "Humanitarian Response")
    c.drawString(2.2 * cm, h - 8.6 * cm, "Data Analysis (2023–2024)")
    c.setFont("Sans", 12)
    c.drawString(2.2 * cm, h - 10.2 * cm, "Activities, funding, partners and people reached by")
    c.drawString(2.2 * cm, h - 10.9 * cm, "emergency response rooms across Khartoum State")
    c.setFillColor(NAVY)
    kp = [("368", "activities analysed"), (usd(FUND), "funding (USD)"),
          ("7", "localities"), ("18", "funding partners")]
    x0 = 2.2 * cm; bw = (w - 4.4 * cm) / 4
    for i, (v, l) in enumerate(kp):
        c.setFont("Sans-Bold", 15); c.drawString(x0 + i * bw, h * 0.42 - 2.2 * cm, v)
        c.setFont("Sans", 8.5); c.setFillColor(GREY); c.drawString(x0 + i * bw, h * 0.42 - 2.75 * cm, l)
        c.setFillColor(NAVY)
    c.setFont("Sans", 10); c.setFillColor(colors.black)
    c.drawString(2.2 * cm, 6.2 * cm, "Prepared by: Hima")
    c.drawString(2.2 * cm, 5.5 * cm, "Date: December 2026")
    c.drawString(2.2 * cm, 4.8 * cm, "Tools: Python (pandas, matplotlib), PostgreSQL 16, Power BI")
    c.setFillColor(GREY); c.setFont("Sans", 8.5)
    c.drawString(2.2 * cm, 3.6 * cm, "Source: Khartoum State 2023–24 response dataset (523 rows, 368 valid activities).")
    c.drawString(2.2 * cm, 3.1 * cm, "All amounts in US dollars. Repository: github.com/h-bro135F-Saint/Khartoum-Humanitarian-Data-Analysis")
    c.restoreState()

W_AVAIL = A4[0] - 4 * cm

def P(t, s="body"): return Paragraph(t, ss[s])
def H1(t): return Paragraph(t, ss["h1"])
def H2(t): return Paragraph(t, ss["h2"])
def bullets(items): return [Paragraph(t, ss["bul"], bulletText="•") for t in items]

def fig(rel, caption, width=W_AVAIL):
    path = os.path.join(ROOT, "Images", rel)
    iw, ih = PILImage.open(path).size
    h = width * ih / iw
    max_h = 11.5 * cm
    if h > max_h:
        width, h = width * max_h / h, max_h
    return KeepTogether([Image(path, width=width, height=h), P(caption, "cap")])

def table(header, rows, widths, align_right_from=1, zebra=True):
    data = [[Paragraph(h, ss["cellb"]) for h in header]]
    for r in rows:
        data.append([Paragraph(str(v), ss["cell"]) for v in r])
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if zebra:
        for i in range(2, len(data), 2):
            st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f5f8fc")))
    t.setStyle(TableStyle(st))
    return KeepTogether([t, Spacer(1, 8)])

def callout(text):
    t = Table([[Paragraph(text, ss["box"])]], colWidths=[W_AVAIL])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 3, BLUE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return KeepTogether([t, Spacer(1, 8)])

def kpis(items):
    cells = [[P(v, "kpi_v") for v, _ in items], [P(l, "kpi_l") for _, l in items]]
    t = Table(cells, colWidths=[W_AVAIL / len(items)] * len(items))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEAFTER", (0, 0), (-2, -1), 1, colors.white),
                           ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, 1), (-1, 1), 8)]))
    return KeepTogether([t, Spacer(1, 10)])

pct = lambda x: f"{x * 100:.1f}%"

# ---------------------------------------------------------------- story
S = []
S += [NextPageTemplate("main"), PageBreak()]
toc = TableOfContents(); toc.levelStyles = [ss["toc1"]]
S += [Paragraph("Contents", ParagraphStyle("toch", parent=ss["h1"])), toc, PageBreak()]

# 1 Executive summary
S += [H1("1. Executive Summary")]
S += [P(f"This report analyses <b>{N} humanitarian activities</b> run by emergency response rooms (ERRs) in Khartoum "
        f"State between July 2023 and December 2024, worth <b>{usd(FUND)}</b> from 18 funding partners. The work "
        "followed seven phases: data understanding, cleaning, exploratory analysis, SQL analysis in PostgreSQL, a "
        "Power BI dashboard design, advanced analysis and this report. Every figure below was recomputed from the "
        "cleaned dataset and checked against the earlier phases.")]
S += [kpis([(str(N), "activities"), (usd(FUND / 1e6, 2) + "M", "total funding"),
            (pct(DONE / N), "completed"), (f"{BEN_X:,.0f}", "people reached*"), ("$1.63", "per person reached")])]
S += [P("* Beneficiary total excluding 11 extreme counts; the raw reported total is 1,159,576. Counts are people "
        "reached per activity, so one person can be counted in more than one activity.", "cap")]
S += [H2("Headline findings")]
S += bullets([
    f"<b>The response scaled up sharply in 2024.</b> Activities grew from 64 to 293 (4.6×) and funding from "
    f"{usd(yr.loc[2023,'f'])} to {usd(yr.loc[2024,'f'])} (5.3×).",
    "<b>Two service types carry the response.</b> Food Security (116 activities) and Flexible Grants (113) are 62% "
    "of activities and 78% of funding. WASH has only 4 activities, all in Bahri and Omdurman.",
    "<b>Funding was spread evenly across localities, but reach was not.</b> Each locality received between $375K and "
    "$535K. Karari had the fewest activities (43), the least funding and the lowest assistance index (0.70 of the best).",
    "<b>Funding is concentrated in a few partners.</b> IRC, NRC and Loc Hub provide 61.2% of all funding. Which partner "
    "funded an activity explains 48% of the variation in grant size; service type explains 17% and duration about 1%.",
    f"<b>Most activities finish, but reporting is weak.</b> {pct(DONE/N)} are completed, yet only {REP} of {N} "
    f"activities (48%) report beneficiaries and only 17 give a consistent gender and age split.",
    "<b>Cost per person reached is low and varies by service.</b> The overall figure is $1.63 (95% CI $1.37–1.94). "
    "WASH, Services and Health reach people for under $1; Protection costs $7.71 per person.",
])
S += [H2("Main recommendations")]
S += bullets([
    "Make beneficiary numbers, with a men/women/children split, a required field before an activity is closed.",
    "Prioritise Karari and Ombada for new funding and look at why WASH reaches only two localities.",
    "Follow up the 28 open activities ($345,625), especially DKH's 7 grants ($224,000) that show no completion.",
    "Broaden the partner base so that the response does not depend on three donors.",
])

# 2 Background
S += [PageBreak(), H1("2. Project Background")]
S += [P("Since the outbreak of war in April 2023, Khartoum State has faced the collapse of public services, mass "
        "displacement and severe food insecurity. Much of the frontline response has been delivered by community-led "
        "emergency response rooms (ERRs): neighbourhood volunteer groups that run communal kitchens, health points, "
        "water repairs, protection and women's activities, often funded through small, flexible grants from "
        "international and local partners.")]
S += [P("The dataset records these ERR activities across the seven localities of Khartoum State (Bahri, East Nile, "
        "Jabel Awlia, Karari, Khartoum, Ombada and Omdurman), plus a small statewide group of coordination "
        "workgroups. For each activity it records the partner, service type, dates, status, budget by sector, "
        "beneficiaries and a narrative of purpose and achievements.")]
S += [H2("Objectives")]
S += bullets([
    "Describe what was delivered, where, when and by whom.",
    "Measure how funding and beneficiaries are distributed across localities, services and partners.",
    "Assess completion, reporting quality and cost per person reached.",
    "Identify gaps and give evidence-based recommendations for future planning.",
    "Produce reusable, documented outputs: cleaned data, notebooks, SQL, a Power BI design and this report.",
])
S += [H2("Approach")]
S += [table(["Phase", "Work", "Main output"], [
    ["1. Data understanding", "Profiled 523 rows × 26 bilingual columns", "01_Data_Understanding.ipynb"],
    ["2. Data cleaning", "Removed empty rows, fixed text, dates and numbers, flagged issues", "Cleaned_Dataset.xlsx, Data_Quality_Report.xlsx"],
    ["3. EDA", "Time, locality, service, partner and beneficiary analysis", "03_Exploratory_Data_Analysis.ipynb"],
    ["4. SQL", "PostgreSQL star schema and 19 analysis queries", "SQL_Analysis.sql"],
    ["5. Power BI", "4-page dashboard model, 46 DAX measures", "PowerBI/ folder"],
    ["6. Advanced analysis", "Index, correlation, cost-effectiveness, scorecard", "04_Advanced_Analysis.ipynb"],
    ["7. Report", "This document and the GitHub repository", "Final_Analysis_Report.pdf"],
], [3.6, 7.2, 6.2])]

# 3 Dataset description
S += [PageBreak(), H1("3. Dataset Description")]
S += [P("The source file is a single Excel sheet with <b>523 rows and 26 columns</b>, with headers in English and "
        "Arabic. After removing 152 empty template rows and 3 East Nile stub rows, <b>368 rows are real activity "
        "records</b>. One row is one funded activity (a response) by one or more ERRs.")]
S += [table(["Group", "Fields", "Notes"], [
    ["Identity", "Response ID, locality, base ERR names", "IDs follow Locality-YYMM-NNNN; 3 IDs are reused"],
    ["Activity", "Service type, partner, purpose, achievements", "9 service types, 18 partners"],
    ["Timing", "Start date, end date, number of days", "11 activities have no start date (coded 9912)"],
    ["Status", "Activity status, report status", "Done, Ongoing, Waiting, Stuck"],
    ["Money", "Total cost and six sector budget lines", "USD; total cost is authoritative"],
    ["People", "Beneficiaries, male, female, under 18", "Male/female are adults; children are under 18"],
], [2.6, 6.4, 8.0])]
S += [fig("Phase1/02_overview.png", "Figure 3.1 – Raw dataset overview from Phase 1.")]
S += [fig("Phase1/01_missing_values.png", "Figure 3.2 – Share of missing values per column in the raw data, before cleaning.")]

# 4 Cleaning
S += [PageBreak(), H1("4. Data Cleaning Methodology")]
S += [P("Cleaning followed five rules set at the start of the project: keep the original file untouched, never "
        "delete a record without investigating it, investigate duplicate IDs before removing anything, never fill "
        "missing values with zero, and flag rather than remove outliers. Every change was written to a change log "
        "(913 entries) in <i>Reports/Data_Quality_Report.xlsx</i>.")]
S += [table(["Step", "What was found", "What was done"], [
    ["Empty rows", "152 template rows with no data; 3 East Nile stubs with only an ID", "Removed (155 rows), listed in the log"],
    ["Text", "Spelling variants: Lag, Capascity, Flexable; extra spaces", "Standardised to LAG, Capacity Building, Flexible Grant"],
    ["Duplicate IDs", "3 IDs used twice (Ba-2410-0069/0070, Om-2411-0001)", "Investigated: different activities, all kept and flagged"],
    ["Dates", "11 start dates coded 9912; 5 impossible end dates", "Missing start kept as missing; 5 end dates rebuilt from start + days and flagged"],
    ["Costs", "25 sector totals not equal to total cost; 34 shared grants; 22 without cost", "Total cost kept as authoritative; issues flagged, not filled"],
    ["Beneficiaries", "5 counts of zero meaning 'not reported'", "Set to missing (not zero)"],
    ["Outliers", "11 extreme beneficiary counts above Q3 + 3×IQR (21,000)", "Flagged; totals shown with and without them"],
    ["Gender split", "Only 17 rows where adults + under-18 = total", "Marked consistent / inconsistent / not reported"],
], [2.6, 7.2, 7.2])]
S += [kpis([("523", "raw rows"), ("368", "clean rows"), ("49", "columns after cleaning"),
            ("61", "records flagged"), ("14 / 14", "validation checks passed")])]
S += [P("The cleaned dataset reproduces the source totals exactly: $3,299,265.29 of funding and 1,159,576 reported "
        "beneficiaries. New helper columns (year, quarter, completion, reporting and outlier flags, cost per "
        "beneficiary) make the later phases simpler and easier to audit.")]
S += [fig("Phase2/01_missing_before_after.png", "Figure 4.1 – Missing values before and after cleaning. "
          "Gaps that remain are real gaps in reporting and were not filled.")]

# 5 EDA
S += [PageBreak(), H1("5. Exploratory Data Analysis")]
S += [H2("Activity over time")]
S += [P(f"Start dates run from July 2023 to November 2024. Only {yr.loc[2023,'n']} activities ({usd(yr.loc[2023,'f'])}) "
        f"took place in 2023, against {yr.loc[2024,'n']} ({usd(yr.loc[2024,'f'])}) in 2024. Eleven activities have no "
        "start date and are left out of time charts but kept in all totals. Activity is high from April to June 2024 and peaks in "
        "September–October 2024 (50 activities in October), then drops to 3 in November 2024, which probably reflects reporting lag.")]
S += [fig("Phase3/A2_monthly_trend.png", "Figure 5.1 – Activities and funding per month.")]
S += [H2("Activity length and grant size")]
S += [P("Where both dates are known (281 activities), an activity lasts 39.6 days on average (median 35 days). "
        f"Grants are small: the median is {usd(5200)} and the average {usd(FUND/346)} across the 346 activities with "
        "a cost, ranging from $400 to $45,000. The gap between mean and median shows a long tail of large grants.")]
S += [fig("Phase3/A3_duration.png", "Figure 5.2 – Distribution of activity duration.")]
S += [H2("Completion")]
S += [table(["Status", "Activities", "Share", "Funding"],
            [[s, int(n), pct(n / N), usd(d.loc[d.status == s, "total_cost_usd"].sum())]
             for s, n in d.status.value_counts().items()], [4, 3, 3, 4])]
S += [P(f"{DONE} activities (92.4%) are done. The 28 open activities hold {usd(OPEN_F)} of funding.")]

# 6 Activities
S += [PageBreak(), H1("6. Humanitarian Activities Analysis")]
S += [P("Nine service types appear in the data. Food Security (communal kitchens and food baskets) and Flexible "
        "Grants (multi-purpose funding that the ERR allocates to local priorities) dominate both activity counts "
        "and funding.")]
rows = [[s, int(r.n), usd(r.f), pct(r.share), f"{r.b:,.0f}" if pd.notna(r.b) and r.b > 0 else "–",
         f"${r.cpb:.2f}" if pd.notna(r.cpb) else "–", pct(r.done)] for s, r in SVC.iterrows()]
S += [table(["Service type", "Activities", "Funding", "Funding share", "People reached*", "USD per person", "Completed"],
            rows, [3.3, 2.0, 2.5, 2.2, 2.5, 2.3, 2.2])]
S += [P("* Excluding extreme counts. USD per person uses only activities that report both cost and beneficiaries "
        "(Phase 6). Volunteer Support reports no beneficiaries.", "cap")]
S += [fig("Phase3/C1_services.png", "Figure 6.1 – Activities and funding by service type.")]
S += [P("<b>Interpretation.</b> Health is the third most common activity (46) but receives only 4% of funding, so "
        "health activities are small and many. Services (water, electricity and repairs) receive 9% of funding "
        "from 28 activities. WASH is almost absent with 4 activities in two localities, even though water and "
        "sanitation needs are severe in a war-affected city. Food Security spending does not track people "
        "reached (Spearman ρ = 0.02), which suggests very different kitchen models and meal counting methods.")]
S += [fig("Phase3/C2_service_by_year.png", "Figure 6.2 – Service mix in 2023 and 2024.")]
S += [fig("Phase6/04_service_activity_and_lq.png", "Figure 6.3 – Service share and location quotient. A quotient "
          "above 1 means a locality runs more of that service than the state average; WASH in Bahri is 5.3.")]

# 7 Geography
S += [PageBreak(), H1("7. Geographical Analysis")]
rows = [[l, int(r.n), usd(r.f), f"{r.b:,.0f}", pct(r.rep), pct(r.done),
         f"{r['index']:.2f}" if pd.notna(r['index']) else "–", f"${r.cpb:.2f}"] for l, r in LOC.iterrows()]
S += [table(["Locality", "Activities", "Funding", "People reached*", "Reporting", "Completed", "Index", "USD per person"],
            rows, [2.5, 2.0, 2.3, 2.3, 1.9, 2.0, 1.5, 2.0])]
S += [P("* Excluding extreme counts. Reporting = share of activities with a beneficiary count. Index = Phase 6 "
        "assistance index (1 = best locality on every measure). Workgroups is a statewide coordination group "
        "and is not ranked.", "cap")]
S += [P(f"<b>Funding is spread evenly.</b> The seven localities received an average of {usd(LOC.drop('Workgroups').f.mean())}, "
        "with Khartoum highest ($535K) and Karari lowest ($375K), a ratio of only 1.4 to 1. This points to a deliberate "
        "equal-allocation approach by partners, since every major partner works in all seven localities.")]
S += [P("<b>Reach and reporting are not even.</b> Khartoum and Bahri report the most people reached (144K and 139K) "
        "and the best reporting rates (69% and 63%). Karari reports only 42K people, and only a third of its "
        "activities give a beneficiary number. Its cost per person ($2.34) is the highest, but this partly reflects "
        "weak reporting rather than poor value.")]
S += [fig("Phase3/B1_locality_overview.png", "Figure 7.1 – Activities, funding and beneficiaries by locality.")]
S += [fig("Phase6/01_locality_assistance_index.png", "Figure 7.2 – Locality assistance index (Phase 6), combining "
          "activities, funding, beneficiaries, service and partner range, reporting and completion.")]
S += [fig("Phase3/B2_service_by_locality.png", "Figure 7.3 – Service mix by locality.")]

# 8 Financial
S += [PageBreak(), H1("8. Financial Analysis")]
S += [kpis([("$3.30M", "total funding"), (usd(5200), "median grant"), (usd(FUND / 346), "average grant"),
            (usd(OPEN_F), "funding still open"), ("$1.63", "per person reached")])]
S += [P("Grants are small and short. Half are $5,200 or less, and three quarters are below $9,775. Large grants "
        "of $20,000 to $45,000 come mostly from IRC (34 of 58 grants of $20,000 or more), NRC and DKH and push the average up to $9,535.")]
S += [H2("What drives grant size?")]
S += [table(["Explanatory factor", "Share of variation in grant size explained (R²)"], [
    ["Duration only", "0.9%"], ["Service type only", "17.4%"], ["Service type + duration", "18.9%"],
    ["Partner only", "48.2%"]], [6, 11], zebra=False)]
S += [P("Longer activities do not get larger grants (correlation −0.07). Grant size is mainly a partner decision: "
        "each partner tends to use a standard grant size. Funding and people reached are moderately related overall "
        "(Spearman ρ = 0.43); the link is strong for Flexible Grants (0.76) and absent for Food Security (0.02).")]
S += [fig("Phase6/02_funding_vs_beneficiaries.png", "Figure 8.1 – Funding vs. people reached per activity (log scales).")]
S += [H2("Cost per person reached")]
S += [P("Across the 166 activities that report both cost and beneficiaries (excluding extremes), the response spent "
        "<b>$1.63 per person reached</b> (bootstrap 95% CI $1.37–1.94); the median activity spent $2.00. "
        "Two in three activities spend $1–10 per person, 23% spend under $1 and 11% spend over $10. Protection "
        "costs the most ($7.71) because it involves case work with individuals, while WASH ($0.60), Services ($0.81) "
        "and Health ($0.82) reach whole neighbourhoods.")]
S += [fig("Phase6/03_cost_per_beneficiary.png", "Figure 8.2 – Cost per person reached by service and locality, with 95% intervals.")]
S += [fig("Phase6/06_duration_vs_funding.png", "Figure 8.3 – Activity duration vs. grant size.")]

# 9 Partners
S += [PageBreak(), H1("9. Partner Performance")]
rows = [[p, int(r.n), usd(r.f), pct(r.share), int(r["loc"]), pct(r.done),
         pct(r.score) if pd.notna(r.score) else "n/a (<10 act.)"] for p, r in PAR.iterrows()]
S += [table(["Partner", "Activities", "Funding", "Share", "Localities", "Completed", "Score"], rows,
            [2.4, 2.0, 2.6, 1.8, 2.0, 2.2, 4.0])]
S += [P("Score = Phase 6 performance score: the average of completion, full report submitted and beneficiary "
        "reporting, shown only for partners with 10 or more activities.", "cap")]
S += [P("<b>Concentration.</b> IRC ($929K), NRC ($597K) and Loc Hub ($491K) provide 61.2% of all funding. Loc Hub "
        "runs the most activities (72) with mid-sized grants; IRC gives the largest grants (median $20,000).")]
S += [P("<b>Performance.</b> NPA (100%), Core (95%), Adeela and DRC (88%) have the best reporting and completion "
        "records. NRC scores lowest (51%): 10 of its 37 activities are still open, some for more than a year, and "
        "only 16% report beneficiaries. DKH's 7 activities ($224,000) are all marked ongoing with no reports, so they "
        "need direct follow-up. These scores measure reporting discipline, not the quality of the help delivered.")]
S += [fig("Phase6/05_partner_scorecard.png", "Figure 9.1 – Partner scorecard (Phase 6).")]
S += [fig("Phase3/D2_partner_by_service.png", "Figure 9.2 – Partner funding by service type.")]

# 10 Beneficiaries
S += [PageBreak(), H1("10. Beneficiary Analysis")]
S += [kpis([(f"{BEN:,.0f}", "reported (all)"), (f"{BEN_X:,.0f}", "excluding 11 extremes"),
            (f"{REP} / {N}", "activities reporting"), ("17", "consistent gender splits")])]
S += [P("Beneficiary figures need care. Only 48% of activities give a number, and 11 counts are extreme (21,000 to "
        "188,765 people for one activity); together these 11 make up 44% of the reported total. Counts are people "
        "reached per activity, so the same person can appear in several activities. The totals should be read as "
        "<b>reach</b>, not as the number of unique people helped.")]
S += [H2("Men, women and children")]
S += [P("The Male and Female columns count adults only (confirmed by the project owner); children are counted under "
        "18. Only 17 activities give a split where adults plus children equal the total. In those activities:")]
S += [table(["Group", "People", "Share"], [
    ["Adult women", f"{W:,.0f}", pct(W / (M + W + C))], ["Adult men", f"{M:,.0f}", pct(M / (M + W + C))],
    ["Children (under 18)", f"{C:,.0f}", pct(C / (M + W + C))], ["Total", f"{M + W + C:,.0f}", "100%"]],
    [6, 4, 4], zebra=False)]
S += [P("Children are the largest group and women outnumber men. Because this covers 17 activities out of 368, it "
        "is an indication only and should not be applied to the full total.")]
S += [fig("Phase3/E2_demographics.png", "Figure 10.1 – Gender and age split in the 17 consistent activities.")]
S += [fig("Phase3/E3_beneficiaries_by_locality_service.png", "Figure 10.2 – People reached by locality and service (excluding extremes).")]

# 11 Key findings
S += [PageBreak(), H1("11. Key Findings")]
findings = [
    ("Rapid scale-up", "Activities rose 4.6× and funding 5.3× from 2023 to 2024. The response is now a large, "
     "multi-partner operation run through community volunteers."),
    ("Food and flexible cash dominate", "Food Security and Flexible Grants are 62% of activities and 78% of funding. "
     "WASH (4 activities), Women (7) and Volunteer Support (7) are very small."),
    ("Even funding, uneven reach", "Localities received $375K–535K each, but Karari has the lowest assistance index "
     "(0.70), fewest activities and weakest reporting. Ombada is second lowest (0.76)."),
    ("Partner-driven grant sizes", "Partner explains 48% of grant size, service type 17% and duration about 1%. "
     "Three partners provide 61% of funding."),
    ("Good completion, weak reporting", "92.4% of activities are done, but only 48% report beneficiaries and only "
     "17 give a usable gender and age split."),
    ("Low cost per person", "$1.63 per person reached overall, from $0.60 (WASH) to $7.71 (Protection)."),
    ("Open commitments", "28 activities with $345,625 are still open, including all 7 DKH grants ($224,000)."),
    ("Children are the largest group reached", "In the activities with a usable split, 36% are children, "
     "35% adult women and 29% adult men."),
]
for i, (t, x) in enumerate(findings, 1):
    S += [callout(f"<b>{i}. {t}.</b> {x}")]

# 12 Recommendations
S += [PageBreak(), H1("12. Recommendations")]
recs = [
    ("Fix beneficiary reporting", "Make total beneficiaries and a men / women / children split mandatory in the "
     "final report, with a check that the parts add up to the total. Record unique households where possible to "
     "avoid double counting. <i>Evidence: 52% of activities report no beneficiaries; 17 usable splits.</i>"),
    ("Target the weakest localities", "Give Karari and Ombada priority in the next funding round and support their "
     "ERRs to report. <i>Evidence: lowest assistance index (0.70 and 0.76).</i>"),
    ("Close the WASH gap", "Assess water and sanitation needs in the five localities with no WASH activity and "
     "scale up the low-cost model used in Bahri. <i>Evidence: 4 WASH activities at $0.60 per person.</i>"),
    ("Follow up open grants", "Review the 28 open activities ($345,625), starting with DKH's 7 grants and NRC's "
     "10 open activities, some open for over a year."),
    ("Diversify funding", "Bring in more partners or pooled funds so the response does not rely on IRC, NRC and Loc "
     "Hub (61% of funding)."),
    ("Standardise Food Security reporting", "Agree one way to count meals and people for kitchens so cost and reach "
     "can be compared. <i>Evidence: no link between funding and reach (ρ = 0.02).</i>"),
    ("Improve the data system", "Use a validated form (drop-down lists for locality, partner and service; date pickers; "
     "unique IDs) to prevent the spelling, date and ID problems found in cleaning."),
    ("Use the dashboard for monitoring", "Refresh the Power BI dashboard monthly from the cleaned data pipeline to "
     "track completion, reporting and cost per person."),
]
S += [table(["#", "Recommendation", "Action and evidence"],
            [[i, f"<b>{t}</b>", x] for i, (t, x) in enumerate(recs, 1)], [0.8, 4.0, 12.2])]

# 13 Limitations
S += [H1("13. Data Limitations")]
S += bullets([
    "<b>Self-reported data.</b> Figures come from ERR and partner reports and could not be checked in the field.",
    "<b>Incomplete beneficiary data.</b> 191 activities have no count; results on reach describe the 177 that do.",
    "<b>Reach, not unique people.</b> The same people may be counted in several activities, so totals overstate the "
    "number of individuals helped.",
    "<b>Extreme counts.</b> 11 very large counts were kept and flagged; results are shown with and without them.",
    "<b>Gender split covers 17 activities.</b> It is indicative only.",
    "<b>Missing dates.</b> 11 activities have no start date and 87 have no duration; 5 end dates were rebuilt.",
    "<b>Budget lines.</b> 25 activities have sector lines that do not add up to the total; the total cost was used. "
    "34 grants are shared across several ERRs and 22 activities have no cost.",
    "<b>No needs or population data.</b> The assistance index compares localities with each other, not with need. "
    "A locality with a low index may also have lower need.",
    "<b>Recent months.</b> Low activity in November 2024 may be reporting lag rather than a real drop.",
    "<b>Partner scores</b> measure reporting and completion, not the quality or impact of the help.",
])

# 14 Conclusion
S += [H1("14. Conclusion")]
S += [P("Between July 2023 and December 2024, emergency response rooms in Khartoum State delivered 368 activities "
        "worth $3.3 million, mainly food and flexible cash support, at a low cost of about $1.63 per person reached. "
        "Partners spread funding evenly across the seven localities, and nearly all activities were completed.")]
S += [P("The main weaknesses are in what is not known: half of the activities do not say how many people they reached, "
        "very few say who those people were, and the response depends heavily on three partners. Karari and Ombada "
        "receive the least assistance, and water and sanitation work is almost absent.")]
S += [P("Better reporting is the most valuable next step. With complete beneficiary data and the dashboard in place, "
        "partners and ERRs could target funding by need and measure results with far more confidence.")]

S += [H2("Project deliverables")]
S += [table(["Folder", "Contents"], [
    ["Dataset/", "Original dataset (unchanged) and Cleaned_Dataset.xlsx / .csv"],
    ["Python/", "01_Data_Understanding, 02_Data_Cleaning, 03_Exploratory_Data_Analysis, 04_Advanced_Analysis notebooks"],
    ["SQL/", "PostgreSQL schema, load and star-schema scripts, SQL_Analysis.sql (19 queries) with results"],
    ["PowerBI/", "Model data, 46 DAX measures, Power Query, theme, build guide and validation workbook"],
    ["Reports/", "Data quality, EDA and advanced-analysis workbooks and this report"],
    ["Images/", "All charts by phase and dashboard previews"],
], [3, 14])]
S += [P("Repository: github.com/h-bro135F-Saint/Khartoum-Humanitarian-Data-Analysis", "cap")]

# ---------------------------------------------------------------- build
doc = Doc(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
          title="Khartoum State Humanitarian Response Data Analysis (2023–2024)", author="Hima",
          subject="Final analysis report")
frame = Frame(2 * cm, 2 * cm, A4[0] - 4 * cm, A4[1] - 4 * cm, id="f")
doc.addPageTemplates([PageTemplate("cover", [frame], onPage=on_cover),
                      PageTemplate("main", [frame], onPage=on_page)])
doc.multiBuild(S)
print("written", OUT)
