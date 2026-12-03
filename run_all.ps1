# Reproduce the whole analysis (Windows PowerShell). Run from the folder that contains this file.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\01_clean_data.py raw\Myna_Data_Analyst_Intern_Assignment_Dataset.xlsx # Task B -> data\*.csv
python scripts\02_run_sql.py # Task C -> results\*.csv, results\myna.db
python scripts\03_build_workbook.py # cleaned workbook (open in Excel once so formulas calculate)
python scripts\05_dashboard_pdf.py # Task D -> dashboard\Myna_Dashboard.pdf
streamlit run app.py # Task D -> interactive dashboard in the browser
