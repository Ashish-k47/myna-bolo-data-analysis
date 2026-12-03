# Myna Mahila Foundation – Data Analyst Intern Assignment

Everything here is based on the synthetic workbook supplied (`raw/…Dataset.xlsx`). Start with `docs/Insight_Note.pdf`.

## Submission checklist → file

| Required | File |
|---|---|
| SQL file with comments (Task C, plus Task A join checks and Task D queries) | `sql/myna_analysis.sql` (query outputs in `results/`) |
| Cleaned workbook + cleaning log (Task B) | `data/Myna_Cleaned_Workbook.xlsx` (sheet `cleaning_log`; removed rows in `quarantine`) – same data as CSV in `data/` |
| Dashboard (Task D) | `dashboard/Myna_Dashboard.pdf` (screenshots + KPI definitions) and `app.py` + `analytics.py` (interactive Streamlit dashboard with a date filter) |
| Insight note, max 1 page (Task E) | `docs/Insight_Note.pdf` (editable `.docx` alongside) |
| Tasks A, B, D summary and F | `docs/Task_A_B_D_F_Report.pdf` (editable `.docx` alongside) |
| README | this file |

## Tools used

- **SQL dialect:** SQLite 3.45 (window functions, CTEs, `strftime` date modifiers).
- **Python 3** (pandas, matplotlib, openpyxl) for cleaning, loading the database and building files.
- **Excel**: cleaned workbook with a `KPI_check` sheet whose formulas reconcile to the SQL results.
- **Dashboard**: Streamlit app (`app.py` draws the page, `analytics.py` holds every calculation) plus a PDF snapshot made with matplotlib.
- **AI Tools:** I used AI tools only for assistance with README writing, text editing and UI-related work.

## Steps to reproduce (Windows PowerShell)

```powershell
cd <this folder>
.\run_all.ps1
```

Or step by step: `python scripts\01_clean_data.py raw\Myna_Data_Analyst_Intern_Assignment_Dataset.xlsx`, then `python scripts\02_run_sql.py`, then scripts 03 and 05. Start the dashboard with `streamlit run app.py`. To run the SQL by hand: `sqlite3 myna.db`, `.read sql/myna_analysis.sql`, and the `.import` lines described in the LOAD block.

## Assumptions

1. **One row = one record, and exact duplicates are errors.** Rows identical in every column (3 found) were removed after keeping the first copy; copies are in `quarantine`.
2. **An event whose `user_id` is not in `users` is excluded** (1 row, `U9999`) but kept in quarantine, not deleted.
3. **Missing categorical values become “Unknown”, not guesses.** Missing timestamp and an invalid `message_count` stay blank. Flags mark every touched row.
4. **“Active” means at least one event** (any event name) with a timestamp in the period. The one event with no timestamp is ignored in any date-based figure.
5. **“Started a chatbot interaction”** (Q3) is reported three ways. The headline is users with a `chatbot_start` event: **90 of 120 = 75.0%**. Users with a row in `chatbot_interactions` are 119 of 120 = 99.2%. The 29-user gap is a tracking issue, flagged in the insight note.
6. **Retention (Q7)** = active in signup month AND active in the next calendar month. The limits of this definition are written under the query.
7. **Funnel stages are nested and ever-reached**, with denominator = all 120 registered users. The order of events is not enforced.
8. **`session_id` is not used.** It is shared across users, so it is unreliable as a session key.
9. **Dates are treated as valid as given.** Events run to 17 Jan 2027 and chatbot interactions to 20 Jan 2027, so Jan 2027 is shown as a partial month. In a production feed, future-dated events would be rejected.
10. **Day 85 observation limit.** No activity occurs more than 85 days after signup, so drop-off after month +2 may reflect the tracking window rather than real churn.

## Running and hosting the dashboard

- **Locally:** `pip install -r requirements.txt`, then `streamlit run app.py` (opens in the browser).
- **Free hosting (Streamlit Community Cloud):** push this folder to a GitHub repo, sign in at share.streamlit.io with GitHub, choose the repo, set the main file to `app.py`, and deploy. The app reads `data/*.csv` and `results/*.csv`, so keep those folders in the repo.
- **To refresh after changing the data:** rerun scripts 01 and 02 so the CSVs in `data/` and `results/` update, then reload the app.
