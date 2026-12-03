"""All dashboard calculations (pandas only, no Streamlit) so they can be tested and reused.
Reads the cleaned CSVs in data/ and the SQL outputs in results/."""
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parent


def load_data():
    users = pd.read_csv(ROOT / "data/users_clean.csv", parse_dates=["signup_date"])
    events=pd.read_csv(ROOT / "data/events_clean.csv", parse_dates = ["event_timestamp"])
    chats = pd.read_csv(ROOT / "data/chatbot_interactions_clean.csv",parse_dates=["interaction_timestamp"])
    events["date"] = events.event_timestamp.dt.date # NaT stays NaT -> ignored by date filters
    chats["date"]=chats.interaction_timestamp.dt.date
    users["date"] = users.signup_date.dt.date
    return users,events, chats


def load_sql_results():
    """Funnel and cohort come straight from the SQL (results/D4, D5) so SQL stays the single source of truth."""
    funnel = pd.read_csv(ROOT / "results/D4_funnel.csv")
    cohort=pd.read_csv(ROOT / "results/D5_cohort_retention.csv")
    return funnel, cohort


def date_bounds(users, events, chats):
    all_dates = pd.concat([users.date,events.date.dropna(), chats.date])
    return all_dates.min(), all_dates.max()


def _between(df,start, end):
    return df[(df.date>=start) & (df.date <= end)]


def kpis(users, events, chats, start, end):
    u, e, c = (
        _between(users, start, end),
        _between(events,start, end),
        _between(chats, start, end)
    )
    active=e.user_id.nunique()
    return {
        "registered":len(u),
        "active": active,
        "events":len(e),
        "chats": len(c),
        "answered_pct": round(100*(c.response_status == "Answered").mean(), 1) if len(c) else 0.0,
        "events_per_active": round(len(e) / active,1) if active else 0.0
    }


def weekly_signups(users, start, end):
    u = _between(users, start, end)
    week=u.signup_date.dt.to_period("W-SUN").dt.start_time # Monday of the signup week
    s = u.groupby(week).size()
    if s.empty:
        return pd.DataFrame(columns=["new_users","cumulative_users"])
    s = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq = "7D"), fill_value=0) # show empty weeks as 0
    return pd.DataFrame({"new_users":s, "cumulative_users": s.cumsum()})


def monthly_active_users(users, events, start, end):
    e=_between(events, start, end)
    month = e.event_timestamp.dt.to_period("M")
    mau = e.groupby(month).user_id.nunique().rename("monthly_active_users")
    reg = [(users.signup_date.dt.to_period("M")<=m).sum() for m in mau.index] # users registered by that month
    out = mau.to_frame()
    out["registered_to_date"]=reg
    out["pct_of_registered"] = (100 * out.monthly_active_users / out.registered_to_date).round(1)
    out.index = out.index.astype(str)
    return out


def by_state(users, events, start, end):
    u, e = _between(users, start, end), _between(events, start, end)
    ev = e.groupby("user_id").size().rename("events")
    t=u.join(ev, on="user_id").fillna({"events":0})
    out = t.groupby("state").agg(users = ("user_id", "count"), events=("events","sum"))
    out["events_per_user"] = (out.events / out.users).round(1)
    return out. sort_values("users", ascending=False)


def event_mix(events, start, end):
    return (
        _between(events, start, end)
        .groupby("event_name")
        .size()
        .sort_values(ascending = False)
        .rename("events")
    )


def chatbot_topic_status(chats, start, end):
    c = _between(chats, start, end)
    t = pd.crosstab(c.topic, c.response_status).reindex(
        columns=["Answered","Escalated", "Unanswered"],
        fill_value = 0
    )
    t["total"]=t.sum(axis=1)
    t["answered_pct"] = (100 * t.Answered / t.total).round(1)
    return t.sort_values("total", ascending=False)


def cohort_table(cohort):
    return cohort.pivot(index="cohort", columns = "month_offset", values="pct_of_cohort").rename(
        columns=lambda k : f"Month +{k}"
    )
