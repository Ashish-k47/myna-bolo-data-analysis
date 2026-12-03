"""Loads cleaned CSVs into SQLite, runs every block of sql/myna_analysis.sql, saves results/<block>.csv"""
import re,sqlite3, pandas as pd, pathlib

root = pathlib.Path(__file__).resolve().parents[1]
sql=(root / "sql/myna_analysis.sql").read_text()
blocks = re.split(r"^-- ==== (\w+) ====\s*$", sql, flags = re.M) # [preamble, name1, body1, name2, body2, ...]
named = dict(zip(blocks[1::2], blocks[2::2]))
db = root / "results/myna.db"
db.unlink(missing_ok=True)
con=sqlite3.connect(db)
print("SQLite", sqlite3.sqlite_version)
con.executescript(named["SCHEMA"])

for t, f in [
    ("users","users_clean"),
    ("events", "events_clean"),
    ("chatbot_interactions", "chatbot_interactions_clean")
]:
    df = pd.read_csv(root / f"data/{f}.csv", dtype=str)
    cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})")]
    df=df[cols].astype(object).where(df[cols].notna(), None)
    con.executemany(
        f"INSERT INTO {t} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
        df.values.tolist()
    )

con.commit()
con.executescript(named["LOAD"]) # runs the NULL-normalising UPDATEs (comments ignored)

for name, body in named.items():
    if name in ("SCHEMA","LOAD"):
        continue
    res = pd.read_sql_query(body, con)
    res. to_csv(root / f"results/{name}.csv", index=False)
    print(f"\n=== {name} ({len(res)} rows) ===")
    print(res.head(12).to_string(index = False))
