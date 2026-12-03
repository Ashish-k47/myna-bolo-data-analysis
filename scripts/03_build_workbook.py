"""Builds data/Myna_Cleaned_Workbook.xlsx from the cleaned CSVs (Task B deliverable) + a formula-based KPI cross-check sheet."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

F = "Arial"
HDR=PatternFill("solid", start_color = "3B2A5C")
FLAG = PatternFill("solid", start_color="FFF2CC")
thin = Side(style="thin",color="D9D9D9")
users = pd.read_csv("data/users_clean.csv")
events=pd.read_csv("data/events_clean.csv")
chat = pd.read_csv("data/chatbot_interactions_clean.csv")
quar = pd.read_csv("data/quarantine.csv")
log = pd.read_csv("data/cleaning_log.csv")
wb=Workbook()


def sheet(name, df, date_cols=(), dt_cols = (), widths=None, flag_cols=()):
    ws = wb.create_sheet(name)
    ws.append(list(df.columns))
    for c in ws[1]:
        c.font = Font(name=F, bold=True, color="FFFFFF", size = 10)
        c.fill=HDR
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in df.itertuples(index=False):
        vals = []
        for col, v in zip(df.columns, row):
            if pd.isna(v):
                v = None
            elif col in date_cols:
                v=pd.to_datetime(v).to_pydatetime()
            elif col in dt_cols:
                v = pd.to_datetime(v).to_pydatetime()
            elif isinstance(v, float) and v.is_integer():
                v = int(v)
            vals.append(v)
        ws.append(vals)
    for r in ws.iter_rows(min_row=2):
        for c in r:
            c.font = Font(name=F, size=10)
            h=ws.cell(1, c.column).value
            if h in date_cols:
                c.number_format = "yyyy-mm-dd"
            if h in dt_cols:
                c.number_format="yyyy-mm-dd hh:mm:ss"
    for i, col in enumerate(df.columns, 1): # highlight flagged cells
        if col in flag_cols:
            for r in range(2, len(df)+2):
                if ws.cell(r, i).value == 1:
                    for c in ws[r]:
                        c.fill = FLAG
    for i, col in enumerate(df.columns,1):
        w = (widths or {}).get(col, max(12, min(34, len(str(col)) + 4)))
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    ws.row_dimensions[1].height = 30
    return ws


# ---- README sheet
ws = wb.active
ws.title = "README"
lines = [
    ("Myna Bolo - cleaned workbook (Task B)", True),
    ("Source: Myna_Data_Analyst_Intern_Assignment_Dataset.xlsx (synthetic). Cleaning script: scripts/01_clean_data.py", False),
    ("", False),
    ("Sheets", True),
    ("users_clean / events_clean / chatbot_clean : cleaned data. Rows highlighted in yellow carry a data-quality flag (see *_flag columns).", False),
    ("quarantine : rows removed from the analysis (exact duplicates + the orphan event). Nothing was deleted silently.", False),
    ("cleaning_log : every issue, records affected, action taken and why.", False),
    ("KPI_check : formulas computed directly on the cleaned sheets, reconciled to the SQL results (blue = value from SQL, black = Excel formula).", False),
    ("", False),
    ("Row counts   raw -> clean :  users 121 -> 120 | events 1,381 -> 1,379 | chatbot_interactions 451 -> 450 | quarantined 4", False)
]
for i, (t, b) in enumerate(lines, 1):
    c=ws.cell(i, 1, t)
    c.font = Font(name=F, bold=b, size=14 if i == 1 else 10)
ws.column_dimensions["A"].width = 130

sheet(
    "users_clean",
    users,
    date_cols=("signup_date",),
    flag_cols=("state_missing_flag", "channel_missing_flag"),
    widths = {"acquisition_channel": 22, "signup_date":14}
)
sheet(
    "events_clean",
    events,
    dt_cols=("event_timestamp",),
    flag_cols=("timestamp_missing_flag","event_name_invalid_flag"),
    widths={"event_timestamp": 20, "event_name": 22}
)
sheet(
    "chatbot_clean",
    chat,
    dt_cols = ("interaction_timestamp",),
    flag_cols=("topic_missing_flag", "message_count_invalid_flag"),
    widths={"interaction_timestamp":20, "topic": 22}
)
sheet(
    "quarantine",
    quar,
    widths={"reason": 36, "source_table": 22,"event_timestamp": 20, "interaction_timestamp": 20}
)
wl = sheet(
    "cleaning_log",
    log,
    widths={
        "table": 22,
        "issue": 52,
        "column": 34,
        "records_affected": 12,
        "action": 60,
        "rationale": 80,
        "no": 6
    }
)
for r in wl.iter_rows(min_row=2):
    for c in r:
        c.alignment = Alignment(wrap_text=True, vertical = "top")

# ---- KPI_check with live formulas
k = wb.create_sheet("KPI_check")
nU, nE, nC=len(users) + 1, len(events) + 1, len(chat) + 1


def put(r, c, v, bold = False, blue=False, fmt=None, fill=None):
    cell = k.cell(r, c, v)
    cell.font = Font(name=F, size=10, bold=bold, color="0000FF" if blue else "000000")
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill=fill
    return cell


put(1, 1, "KPI cross-check: Excel formulas on cleaned sheets vs SQL (SQLite) results", True).font = Font(
    name=F,
    bold=True,
    size=13
)
for j, h in enumerate(["Metric", "Excel formula", "SQL result", "Match?"], 1):
    c = put(3, j, h, True)
    c.fill = HDR
    c.font = Font(name = F, bold=True, color="FFFFFF", size=10)
rows = [
    ("Registered users", f"=COUNTA(users_clean!A2:A{nU})", 120),
    ("Total events (cleaned)", f"=COUNTA(events_clean!A2:A{nE})", 1379),
    ("Chatbot interactions (cleaned)", f"=COUNTA(chatbot_clean!A2:A{nC})", 450),
    ("Users: Maharashtra", f'=COUNTIF(users_clean!C2:C{nU},"Maharashtra")', 56),
    ("Users: Andhra Pradesh", f'=COUNTIF(users_clean!C2:C{nU},"Andhra Pradesh")', 30),
    ("Users: Karnataka", f'=COUNTIF(users_clean!C2:C{nU},"Karnataka")', 22),
    ("Users: Haryana", f'=COUNTIF(users_clean!C2:C{nU},"Haryana")', 11),
    ("Users: Unknown state", f'=COUNTIF(users_clean!C2:C{nU},"Unknown")', 1),
    ("Chatbot interactions: Answered", f'=COUNTIF(chatbot_clean!E2:E{nC},"Answered")', 335),
    ("Chatbot interactions: Escalated", f'=COUNTIF(chatbot_clean!E2:E{nC},"Escalated")', 60),
    ("Chatbot interactions: Unanswered", f'=COUNTIF(chatbot_clean!E2:E{nC},"Unanswered")', 55)
]
r = 4
for name, f, sql in rows:
    put(r, 1, name)
    put(r, 2, f, fmt="#,##0")
    put(r, 3, sql, blue=True, fmt = "#,##0")
    put(r, 4, f'=IF(B{r}=C{r},"OK","CHECK")')
    r+=1
put(r, 1, "Answered % of interactions")
put(r, 2, f"=B12/B6", fmt="0.0%")
put(r, 3, 0.7444, blue=True, fmt="0.0%")
put(r, 4, f'=IF(ROUND(B{r},3)=ROUND(C{r},3),"OK","CHECK")')
r += 2
put(r, 1, "Events by event_name x platform (reproduces SQL Q2)", True)
r += 1
hdr_r = r
for j, h in enumerate(["event_name", "Web", "Android", "WhatsApp", "Total", "SQL total", "Match?"], 1):
    c = put(r, j, h, True)
    c.fill = HDR
    c.font = Font(name=F, bold=True, color = "FFFFFF", size=10)
q2 = {
    "app_open": 311,
    "content_view": 299,
    "chatbot_message_sent": 281,
    "chatbot_start": 198,
    "service_info_view": 163,
    "return_visit": 126,
    "unknown_event": 1
}
for name, tot in q2.items():
    r += 1
    put(r, 1, name)
    for j, p in enumerate(["Web", "Android", "WhatsApp"], 2):
        put(
            r,
            j,
            f'=COUNTIFS(events_clean!$C$2:$C${nE},$A{r},events_clean!$E$2:$E${nE},{get_column_letter(j)}${hdr_r})',
            fmt="#,##0"
        )
    put(r, 5, f"=SUM(B{r}:D{r})", fmt="#,##0")
    put(r, 6, tot, blue=True, fmt="#,##0")
    put(r, 7, f'=IF(E{r}=F{r},"OK","CHECK")')
r += 2
put(
    r,
    1,
    "Blue = value copied from SQL output (results/*.csv); black = live Excel formula."
).font = Font(name=F, italic=True, size=9)
for col, w in zip("ABCDEFG", [38, 20, 14, 12, 12, 12, 10]):
    k.column_dimensions[col].width = w
wb. save("data/Myna_Cleaned_Workbook.xlsx")
print("saved")
