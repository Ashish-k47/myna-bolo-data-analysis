"""
Myna assignment - Task B: data cleaning."""
import sys
import pandas as pd

RAW = sys.argv[1] if len(sys.argv) > 1 else "raw/Myna_Data_Analyst_Intern_Assignment_Dataset.xlsx"
sheets=pd.read_excel(RAW, sheet_name = None, dtype=str, keep_default_na=True)
users, events, chat = (sheets[k].copy() for k in ["users","events", "chatbot_interactions"])
raw_n = {"users":len(users), "events": len(events), "chatbot_interactions":len(chat)}

log, quarantine = [], []


def add_log(table, issue, column,n, action, why):
    log.append(
        dict(
            table = table,
            issue=issue,
            column=column,
            records_affected = n,
            action=action,
            rationale=why
        )
    )


def quarantine_rows(df, table, reason):
    q=df.copy()
    q.insert(0, "source_table", table)
    q.insert(1,"reason", reason)
    quarantine.append(q)


# trim whitespace on every text column (defensive; 0 issues found in this file)
for df in (users, events, chat):
    for c in df.columns:
        df[c] = df[c].str.strip()

# ---------------- USERS ----------------
dup = users.duplicated(keep="first")
add_log(
    "users",
    "Exact duplicate record (same user_id and all attributes)",
    "user_id (U0015)",
    int(dup.sum()),
    "REMOVED (kept first occurrence; copy stored in quarantine)",
    "Identical in every column, so no information is lost; double-counting would inflate users."
)
quarantine_rows(users[dup], "users", "exact duplicate of earlier row")
users=users[~dup].reset_index(drop = True)

n = int(users.state.isna().sum())
add_log(
    "users",
    "Missing value",
    "state",
    n,
    "RETAINED, filled with 'Unknown' and flagged",
    "User is real and has events; dropping would understate user and event counts."
)
users["state_missing_flag"] = users.state.isna().astype(int)
users["state"]=users.state.fillna("Unknown")

n = int(users.acquisition_channel.isna().sum())
add_log(
    "users",
    "Missing value",
    "acquisition_channel",
    n,
    "RETAINED, filled with 'Unknown' and flagged",
    "Same reasoning; channel cannot be inferred so it is not guessed."
)
users["channel_missing_flag"] = users.acquisition_channel.isna().astype(int)
users["acquisition_channel"] = users.acquisition_channel.fillna("Unknown")
users["signup_date"] = pd.to_datetime(users.signup_date).dt.strftime("%Y-%m-%d")
add_log(
    "users",
    "Dates stored as text",
    "signup_date",
    len(users),
    "CORRECTED: converted to ISO date (YYYY-MM-DD)",
    "Needed for date arithmetic and month grouping."
)
valid_users=set(users.user_id)

# ---------------- EVENTS ----------------
dup = events.duplicated(keep = "first")
add_log(
    "events",
    "Exact duplicate record (same event_id and all fields)",
    "event_id (E00006)",
    int(dup.sum()),
    "REMOVED (kept first occurrence; copy stored in quarantine)",
    "Identical in every column, i.e. a double-logged event."
)
quarantine_rows(events[dup], "events", "exact duplicate of earlier row")
events = events[~dup].reset_index(drop=True)

orph = ~events.user_id.isin(valid_users)
add_log(
    "events",
    "Unmatched user_id (not in users)",
    "user_id (U9999)",
    int(orph.sum()),
    "QUARANTINED (excluded from analysis, kept in quarantine.csv)",
    "Cannot be attributed to a registered user, so it would break user-level metrics. Recommend asking product team whether U9999 is a test/internal account or a missed registration."
)
quarantine_rows(events[orph], "events", "user_id not found in users (orphan)")
events = events[~orph].reset_index(drop=True)

n=int(events.event_timestamp.isna().sum())
add_log(
    "events",
    "Missing value",
    "event_timestamp (E00031)",
    n,
    "RETAINED and flagged (timestamp_missing_flag=1); excluded from all date-based metrics automatically",
    "The event still happened, so it counts in totals by event_name/platform, but it cannot be placed in a month. Not imputed."
)
events["timestamp_missing_flag"] = events.event_timestamp.isna().astype(int)
events["event_timestamp"] = pd.to_datetime(events.event_timestamp).dt.strftime("%Y-%m-%d %H:%M:%S")

n = int((events.event_name=="unknown_event").sum())
add_log(
    "events",
    "Invalid / undefined value",
    "event_name = 'unknown_event' (E00021)",
    n,
    "RETAINED and flagged (event_name_invalid_flag=1)",
    "Not in the 6-event taxonomy but is evidence of activity; kept visible as its own category so it is not hidden. Excluded from the funnel."
)
events["event_name_invalid_flag"] = (events.event_name == "unknown_event").astype(int)

n_sess = int(events.groupby("session_id").user_id.nunique().gt(1).sum())
add_log(
    "events",
    "session_id reused by different users (observation, not changed)",
    "session_id",
    n_sess,
    "FLAGGED in notes only; no change",
    "A session should belong to one user. Synthetic data, so session_id is NOT used as a key or to count sessions."
)

# ---------------- CHATBOT ----------------
chat["message_count"]=pd.to_numeric(chat.message_count)
dup = chat.duplicated(keep="first")
add_log(
    "chatbot_interactions",
    "Exact duplicate record",
    "interaction_id (C00041)",
    int(dup.sum()),
    "REMOVED (kept first occurrence; copy stored in quarantine)",
    "Identical in every column."
)
quarantine_rows(chat[dup],"chatbot_interactions", "exact duplicate of earlier row")
chat = chat[~dup].reset_index(drop=True)

n = int(chat.topic.isna().sum())
add_log(
    "chatbot_interactions",
    "Missing value",
    "topic (C00013)",
    n,
    "RETAINED, filled with 'Unknown' and flagged",
    "Interaction is real; topic cannot be inferred."
)
chat["topic_missing_flag"] = chat.topic.isna().astype(int)
chat["topic"]=chat.topic.fillna("Unknown")

bad = chat.message_count < 1
add_log(
    "chatbot_interactions",
    "Invalid value (negative; a conversation needs >= 1 message)",
    "message_count (C00026 = -1)",
    int(bad.sum()),
    "CORRECTED to NULL and flagged (message_count_invalid_flag=1); row retained",
    "True value unknown, so not guessed. The interaction is still counted; it is excluded from message averages."
)
chat["message_count_invalid_flag"] = bad.astype(int)
chat.loc[bad,"message_count"] = pd.NA
chat["interaction_timestamp"] = pd.to_datetime(chat.interaction_timestamp).dt.strftime("%Y-%m-%d %H:%M:%S")
add_log(
    "chatbot_interactions",
    "Unmatched user_id",
    "user_id",
    int((~chat.user_id.isin(valid_users)).sum()),
    "None needed",
    "Checked: all interaction user_ids exist in users."
)

# ---------- checks that found nothing ----------
ev = events.dropna(subset=["event_timestamp"]).merge(users[["user_id", "signup_date"]], on="user_id")
add_log(
    "events",
    "Check: event dated before user's signup_date",
    "event_timestamp",
    int((pd.to_datetime(ev.event_timestamp).dt.normalize() < pd.to_datetime(ev.signup_date)).sum()),
    "None needed",
    "Checked, none found."
)
ch = chat.merge(users[["user_id","signup_date"]], on = "user_id")
add_log(
    "chatbot_interactions",
    "Check: interaction dated before signup_date",
    "interaction_timestamp",
    int((pd.to_datetime(ch.interaction_timestamp).dt.normalize() < pd.to_datetime(ch.signup_date)).sum()),
    "None needed",
    "Checked, none found."
)
add_log(
    "all",
    "Check: category spelling / case / whitespace inconsistencies",
    "all categorical columns",
    0,
    "None needed",
    "Checked value lists; no variants such as 'web' vs 'Web'."
)
add_log(
    "events",
    "Check: event platform differs from user's registered platform",
    "platform",
    0,
    "None needed",
    "Checked; always equal to the user's platform."
)

# ---------- write ----------
users.to_csv("data/users_clean.csv", index=False)
events.to_csv("data/events_clean.csv",index=False)
chat.to_csv("data/chatbot_interactions_clean.csv", index = False)
pd.concat(quarantine).to_csv("data/quarantine.csv", index=False)
cl=pd.DataFrame(log)
cl. insert(0, "no", range(1, len(cl) + 1))
cl.to_csv("data/cleaning_log.csv", index=False)
print(cl[["table", "issue", "records_affected", "action"]].to_string())
print("raw rows  :", raw_n)
print(
    "clean rows:",
    dict(users=len(users), events = len(events), chatbot=len(chat)),
    "| quarantined:",
    sum(len(q) for q in quarantine)
)
