"""Static PDF/PNG snapshot of the dashboard (all dates) for the submission. Reads results/*.csv produced by the SQL."""
import textwrap,pandas as pd, numpy as np, matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

P, T, O, R, G="#5b3e96", "#1f9d8f","#e0883a", "#c8456b", "#6b6280"
plt.rcParams. update({
    "font.family":"DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right":False,
    "font.size": 9
})
r = lambda n : pd.read_csv(f"results/{n}.csv")
wk, mau, d3, fun, coh, st = (
    r("D1_weekly_signups"),
    r("Q4_monthly_active_users"),
    r("D3_chatbot_topic_status"),
    r("D4_funnel"),
    r("D5_cohort_retention"),
    r("D2_state_channel_engagement")
)
wk["week_start"] = pd.to_datetime(wk.week_start)
full=pd.date_range(wk.week_start.min(),wk.week_start.max(), freq="7D")
wk = (
    wk.set_index("week_start")
    .reindex(full)
    .rename_axis("week_start")
    .reset_index()
)
wk["new_users"]=wk.new_users.fillna(0).astype(int)
wk["cumulative_users"] = wk.new_users.cumsum()
q2=r("Q2b_events_pivot")
q3 = r("Q3_chatbot_starters")
d3 = d3[d3.topic!="Unknown"]


def page(title,sub):
    f = plt.figure(figsize=(11.69,8.27))
    f.text(.04, .955, title, fontsize=17, weight = "bold", color=P)
    f.text(.04,.925, sub, fontsize = 9, color=G)
    return f


with PdfPages("dashboard/Myna_Dashboard.pdf") as pdf:
    # ---------- page 1
    f = page(
        "Myna Bolo – product analytics dashboard (1/3)",
        "Synthetic practice data · cleaned dataset · all dates (1 Aug 2026 – 20 Jan 2027) · interactive version with date filter: app.py (Streamlit)"
    )
    k = [
        ("Registered users","120"),
        ("Active users (≥1 event)", "120"),
        ("Events", "1,379"),
        ("Chatbot interactions","450"),
        ("% interactions answered", "74.4%"),
        ("Started chatbot (event)", "75.0%")
    ]
    for i,(a, b) in enumerate(k):
        ax=f.add_axes([.04 + i*.157, .80,.145, .095])
        ax.axis("off")
        ax.add_patch(
            plt.Rectangle((0,0), 1, 1, fc="#f1edf8", ec = "#e4dff0", transform=ax.transAxes)
        )
        ax.text(.5, .56, b, ha = "center", fontsize=17, weight="bold", color=P)
        ax.text(.5,.15, a, ha="center", fontsize = 8, color=G)

    ax = f.add_axes([.06, .43, .40, .30])
    ax.bar(pd.to_datetime(wk.week_start).dt.strftime("%d %b"), wk.new_users, color = P)
    ax. set_title("1. New registered users per week", loc="left", weight="bold")
    ax.tick_params(axis="x", rotation=60, labelsize = 7)
    ax.set_ylabel("New users")
    a2=ax.twinx()
    a2.plot(range(len(wk)), wk.cumulative_users, color=T, lw=2)
    a2.set_ylabel("Cumulative users", color = T)
    a2.spines["right"].set_visible(True)

    ax = f.add_axes([.56,.43, .40, .30])
    b = ax.bar(pd.to_datetime(mau.month).dt.strftime("%b %Y"), mau.monthly_active_users, color=P)
    for rect, v, p in zip(b, mau.monthly_active_users, mau.pct_of_registered_active):
        ax.text(
            rect.get_x()+rect.get_width() / 2,
            v + 2,
            f"{v}\n{p:.0f}%",
            ha="center",
            fontsize = 8
        )
    ax.set_title("2. Monthly active users (label: MAU, % of registered)", loc = "left", weight="bold")
    ax.set_ylim(0,125)
    ax.text(.99, .97,"Jan 2027 partial (to 17 Jan)", transform=ax.transAxes, ha="right", fontsize=7, color=G)

    ax=f.add_axes([.14, .06, .30, .26])
    s = st.sort_values("users")
    ax.barh(s.state, s.users, color=P)
    for y, (u_,e_) in enumerate(zip(s.users, s.events_per_user)):
        ax.text(u_+1, y, f"{u_} users · {e_} events/user", va="center", fontsize=8)
    ax.set_title("3. Registered users by state", loc="left", weight="bold")
    ax.set_xlim(0, 95)

    ax = f.add_axes([.62, .06,.34, .26])
    e=q2.sort_values("total_events")
    ax.barh(e.event_name.str.replace("_", " "), e.total_events, color=T)
    for y, v in enumerate(e.total_events):
        ax.text(v + 3, y, f"{v} ({v / e.total_events.sum()*100:.0f}%)", va = "center", fontsize=8)
    ax.set_title("4. Event mix (all events)", loc="left", weight = "bold")
    ax.set_xlim(0,400)

    pdf.savefig(f)
    f.savefig("dashboard/Myna_Dashboard_page1.png", dpi=110)
    plt.close(f)

    # ---------- page 2
    f = page(
        "Myna Bolo – product analytics dashboard (2/3)",
        "Chatbot quality, journey funnel and repeat activity"
    )
    ax = f.add_axes([.14, .52, .32, .34])
    d=d3.sort_values("interactions")
    left = np.zeros(len(d))
    for col, c_, lab in [("answered", T, "Answered"), ("escalated",O, "Escalated"), ("unanswered", R, "Unanswered")]:
        ax.barh(d.topic, d[col], left = left, color=c_, label=lab)
        left+=d[col].values
    for y,(t_, a_) in enumerate(zip(d.interactions, d.answered_pct)):
        ax.text(t_ + 1, y, f"{t_} · {a_:.0f}% answered", va="center", fontsize = 8)
    ax.legend(loc="upper center", bbox_to_anchor=(.5,-.08), ncol = 3, fontsize=8, frameon=False)
    ax.set_title("5. Chatbot interactions by topic and response status", loc="left", weight="bold")
    ax.set_xlim(0, 125)

    ax = f.add_axes([.70, .52, .26, .34])
    lab=pd.Series([
        "Registered",
        "Active (≥1 event)",
        "Started chatbot",
        "Sent a message",
        "Got Answered reply",
        "Returned later month"
    ])
    ax.barh(lab[:: -1], fun.users[::-1], color = T)
    for y, v in enumerate(fun.users[::-1]):
        ax.text(v+1, y, f"{v} ({v / 120 * 100:.0f}%)", va="center", fontsize=8)
    ax.set_title("6. Chatbot journey funnel (n of 120)", loc = "left", weight="bold", x=-.45)
    ax.set_xlim(0,150)

    piv = coh.pivot(index="cohort", columns="month_offset", values = "pct_of_cohort")
    n=coh.groupby("cohort").cohort_size.first()
    ax = f.add_axes([.17, .08, .45, .26])
    im = ax.imshow(piv.values, cmap="Purples", vmin = 0, vmax=110, aspect="auto")
    ax.set_xticks(range(4))
    ax.set_xticklabels([f"Month +{i}" for i in range(4)])
    ax.set_yticks(range(len(piv)))
    ax.set_yticklabels([f"{pd.to_datetime(c).strftime('%b %Y')} (n={n[c]})" for c in piv.index])
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            ax.text(
                j,
                i,
                f"{piv.values[i,j]:.0f}%" + ("*" if (i == 2 and j==3) else ""),
                ha="center",
                va = "center",
                fontsize=10,
                color="white" if piv.values[i, j] > 60 else "black"
            )
    ax.set_title("7. Repeat activity: % of signup cohort active in month +k", loc="left", weight="bold")
    f. text(
        .64,
        .30,
        "Reading the table\n• Month +0 is a part-month (users join through the month).\n• * Oct cohort month +3 = Jan 2027, observed only to 17 Jan.\n• Every user's last recorded activity is ≤ 85 days after\n  signup, so the month +3 fall may reflect a tracking window,\n  not true churn (see insight note).",
        fontsize=8.5,
        color = G,
        va="top"
    )
    pdf.savefig(f)
    f.savefig("dashboard/Myna_Dashboard_page2.png", dpi = 110)
    plt.close(f)

    # ---------- page 3 : KPI definitions
    f=page(
        "Myna Bolo – KPI definitions (3/3)",
        "Numerator ÷ denominator · period · source (cleaned tables; SQL in sql/myna_analysis.sql)"
    )
    rows = [
        ("Registered users", "Unique user_id in users", "n/a (count)", "Signup date in selected range (default: all)", "Q1, D1"),
        ("Active users / MAU","Distinct users with ≥1 event in period", "Registered users by period end (for %)", "Calendar month (MAU); selected range (card)", "Q4"),
        ("Events per active user", "Events in range", "Active users in range", "Selected range", "D2"),
        ("Event mix", "Events of one event_name", "All events in range", "Selected range","Q2"),
        ("% interactions answered", "Interactions with status = Answered", "All chatbot interactions in range", "Selected range", "D3"),
        ("Chatbot start rate (primary)", "Users with ≥1 chatbot_start event", "120 registered users", "All time (to 20 Jan 2027)", "Q3 (A)"),
        ("Chatbot funnel stage k", "Users who reached stage k AND all earlier stages (any time; order not enforced)", "120 registered users", "All time", "D4"),
        ("Cohort repeat activity (+k)", "Cohort users with ≥1 event in signup month + k", "All users in signup-month cohort", "Month +0..+3; Jan 2027 partial", "D5"),
        ("Retention (Q7)", "Active in signup month AND next month", "Active in signup month", "Calendar months after signup", "Q7, Q7b")
    ]
    y = .86
    for i, h in enumerate(["KPI", "Numerator", "Denominator", "Period", "SQL"]):
        f.text([.04, .20,.44, .65, .90][i], y, h, weight="bold", color = P, fontsize=9)
    y-=.045
    for row in rows:
        for i, v in enumerate(row):
            f.text(
                [.04, .20, .44, .65, .90][i],
                y,
                "\n".join(textwrap.wrap(v, [24,34, 28, 30, 10][i])),
                fontsize=8.2,
                va="top"
            )
        y -= .085
    pdf.savefig(f)
    plt.close(f)

print("pdf ok")
