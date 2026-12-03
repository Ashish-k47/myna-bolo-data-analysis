"""Myna product-analytics dashboard."""
import streamlit as st
import analytics as an

st.set_page_config(page_title="Myna Bolo dashboard", layout = "wide")
users, events, chats=an.load_data()
funnel, cohort = an.load_sql_results()

st.title("Myna Bolo – product analytics")
st.caption(
    "Synthetic practice data (cleaned). The date filter applies to sections 1–5; the funnel and cohort table are all-time."
)

# ---- sidebar date filter
lo, hi = an.date_bounds(users,events, chats)
picked=st.sidebar.date_input("Date range", value = (lo, hi), min_value=lo, max_value=hi)
if len(picked)!=2: # user has clicked only the first date so far
    st.info("Pick an end date.")
    st.stop()
start, end = picked

# ---- KPI cards
k = an.kpis(users, events, chats,start, end)
cols=st.columns(6)
cols[0].metric("Registered users", k["registered"])
cols[1].metric("Active users",k["active"])
cols[2].metric("Events", k["events"])
cols[3].metric("Chatbot interactions", k["chats"])
cols[4].metric("% answered", f'{k["answered_pct"]}%')
cols[5].metric("Events per active user", k["events_per_active"])

left, right = st.columns(2)
with left:
    st.subheader("1. Registered users over time")
    st.caption("New signups per week (Monday start) and running total.")
    w=an.weekly_signups(users, start, end)
    st.bar_chart(w["new_users"])
    st.line_chart(w["cumulative_users"])
with right:
    st.subheader("2. Monthly active users")
    st.caption("Distinct users with at least one event in the month. Jan 2027 is a partial month.")
    mau = an.monthly_active_users(users, events, start, end)
    st.bar_chart(mau["monthly_active_users"])
    st.dataframe(mau)

left, right=st.columns(2)
with left:
    st.subheader("3. Users and events by state")
    st.bar_chart(an.by_state(users, events, start, end)["users"])
    st.dataframe(an.by_state(users, events, start, end))
with right:
    st.subheader("4. Event mix")
    st.bar_chart(an.event_mix(events, start, end))

st.subheader("5. Chatbot interactions by topic and response status")
topics = an.chatbot_topic_status(chats,start, end)
st.bar_chart(
    topics[["Answered", "Escalated","Unanswered"]],
    color = ["#1f9d8f", "#e0883a", "#c8456b"]
)
st.dataframe(topics)

left, right = st.columns(2)
with left:
    st.subheader("6. Chatbot journey funnel (all-time)")
    st.caption("Denominator: all 120 registered users. Stages are nested; event order is not enforced.")
    f = funnel.set_index("stage")
    st.bar_chart(f["users"])
    st.dataframe(f)
with right:
    st.subheader("7. Repeat activity by signup cohort (all-time)")
    st.caption(
        "% of the cohort with at least one event in month +0..+3 after signup. Month +0 is a part-month; Oct cohort month +3 (Jan 2027) is partial."
    )
    st.dataframe(an.cohort_table(cohort))

with st.expander("KPI definitions (numerator / denominator / period)"):
    st. markdown("""
- **Registered users**: unique `user_id` in `users` with signup date in the selected range.
- **Active users**: distinct users with at least one event dated in the selected range (the 1 event with no timestamp is ignored).
- **MAU**: distinct users with at least one event in the calendar month; % = MAU / users registered by that month's end.
- **Events per active user**: events in range / active users in range.
- **% answered**: chatbot interactions with status *Answered* / all interactions in range.
- **Funnel**: users reaching stage k and every earlier stage (any time) / 120 registered users.
- **Cohort repeat activity**: cohort users with at least one event in signup month + k / all users in that cohort.
""")
