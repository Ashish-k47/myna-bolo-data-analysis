---
title: "Myna – Data Analyst Intern Assignment: Tasks A, B, D and F"
---

Database: SQLite 3 · Tools: Python (pandas, matplotlib, Streamlit), Excel · All SQL is in `sql/myna_analysis.sql` (Task C).

# Task A – Data understanding and database concepts

## A1. What each sheet represents

| Sheet | One row is… | Key columns |
|---|---|---|
| `users` | one registered Myna Bolo user | `signup_date`, `state`, `age_group`, `acquisition_channel`, `platform` (where they registered: Web, Android or WhatsApp) |
| `events` | one tracked product action (an app/chatbot click-stream event) | `event_name` (app_open, content_view, chatbot_start, chatbot_message_sent, service_info_view, return_visit), `event_timestamp`, `platform`, `session_id` |
| `chatbot_interactions` | one chatbot conversation | `interaction_timestamp`, `topic`, `response_status` (Answered, Escalated, Unanswered), `message_count` |
| `data_dictionary` | metadata only | Documents just 5 columns and the descriptions are cut off (e.g. “Unique user identifier;”). It should be completed. |

## A2. Primary keys and relationships

- **Primary keys:** `users.user_id`, `events.event_id`, `chatbot_interactions.interaction_id`.
- **Foreign keys:** `events.user_id → users.user_id` and `chatbot_interactions.user_id → users.user_id`.
- **Cardinality:** one user has many events and many chatbot interactions (one-to-many each). `events` and `chatbot_interactions` are **not** linked to each other: there is no `interaction_id` on events, so a `chatbot_start` event cannot be matched to a specific conversation. Both are linked only through the user.

```
users (user_id PK) ──< events (event_id PK, user_id FK)
        └───────────< chatbot_interactions (interaction_id PK, user_id FK)
```

## A3. Preventing duplicate users, events and interactions in production

1. **Constraints:** `PRIMARY KEY` on each ID and `FOREIGN KEY` on `user_id` (shown in the SQL schema block).
2. **Idempotent loading:** insert with `INSERT … ON CONFLICT DO NOTHING` (or `MERGE`) so a retried or replayed batch cannot create a second copy. Load first into a staging table, validate, then merge.
3. **IDs generated once at the source:** the app or chatbot creates a UUID (or `event_id`) at the moment of the action and sends it with the record. A deterministic key such as a hash of `user_id + event_name + timestamp + session_id` can back this up.
4. **Duplicate-person control at registration:** match on a pseudonymised identifier (for example a salted hash of the phone number, so no raw personal data sits in the analytics table) and keep one `user_id` per person.
5. **Monitoring:** a daily job that reports duplicate keys, orphan rows and row-count jumps, so problems are caught the day they appear.

## A4. Checks before joining the tables

1. **Referential integrity (orphans):** every `user_id` in `events` and `chatbot_interactions` must exist in `users`, otherwise an INNER JOIN silently drops rows. *Found here: 1 orphan event (`U9999`).*
2. **Key uniqueness and fan-out:** the “one” side of a join must be unique, and two many-sided tables must never be joined directly to each other. Joining users → events → chatbot rows would multiply rows (10 events × 4 chats = 40 rows per user) and inflate both counts, so each table is aggregated in its own CTE first (SQL Q5). *Found here: 1 duplicate in each table.*
3. **Consistent types and formats:** trim and standardise IDs, parse text dates into real dates, and check that categorical spellings match. *Found here: dates and timestamps are stored as text; no spelling variants.*
4. **Date logic:** events should not precede `signup_date`. *Checked: none do.*

# Task B – Data cleaning and quality checks

## B1. Cleaning log

Raw → clean row counts: users 121 → 120, events 1,381 → 1,379, chatbot interactions 451 → 450. The 4 removed rows are kept in the `quarantine` sheet of the cleaned workbook.

| # | Table | Issue – column | Rows | Action | Why |
|----|--------|---------------|-------|-------------|---------------|
| 1 | users | Exact duplicate record (same user_id and all attributes) – `user_id (U0015)` | 1 | REMOVED (kept first occurrence; copy stored in quarantine) | Identical in every column, so no information is lost; double-counting would inflate users. |
| 2 | users | Missing value – `state` | 1 | RETAINED, filled with 'Unknown' and flagged | User is real and has events; dropping would understate user and event counts. |
| 3 | users | Missing value – `acquisition_channel` | 1 | RETAINED, filled with 'Unknown' and flagged | Same reasoning; channel cannot be inferred so it is not guessed. |
| 4 | users | Dates stored as text – `signup_date` | 120 | CORRECTED: converted to ISO date (YYYY-MM-DD) | Needed for date arithmetic and month grouping. |
| 5 | events | Exact duplicate record (same event_id and all fields) – `event_id (E00006)` | 1 | REMOVED (kept first occurrence; copy stored in quarantine) | Identical in every column, i.e. a double-logged event. |
| 6 | events | Unmatched user_id (not in users) – `user_id (U9999)` | 1 | QUARANTINED (excluded from analysis, kept in quarantine.csv) | Cannot be attributed to a registered user, so it would break user-level metrics. Recommend asking product team whether U9999 is a test/internal account or a missed registration. |
| 7 | events | Missing value – `event_timestamp (E00031)` | 1 | RETAINED and flagged (timestamp_missing_flag=1); excluded from all date-based metrics automatically | The event still happened, so it counts in totals by event_name/platform, but it cannot be placed in a month. Not imputed. |
| 8 | events | Invalid / undefined value – `event_name = 'unknown_event' (E00021)` | 1 | RETAINED and flagged (event_name_invalid_flag=1) | Not in the 6-event taxonomy but is evidence of activity; kept visible as its own category so it is not hidden. Excluded from the funnel. |
| 9 | events | session_id reused by different users (observation, not changed) – `session_id` | 365 | FLAGGED in notes only; no change | A session should belong to one user. Synthetic data, so session_id is NOT used as a key or to count sessions. |
| 10 | chatbot | Exact duplicate record – `interaction_id (C00041)` | 1 | REMOVED (kept first occurrence; copy stored in quarantine) | Identical in every column. |
| 11 | chatbot | Missing value – `topic (C00013)` | 1 | RETAINED, filled with 'Unknown' and flagged | Interaction is real; topic cannot be inferred. |
| 12 | chatbot | Invalid value (negative; a conversation needs >= 1 message) – `message_count (C00026 = -1)` | 1 | CORRECTED to NULL and flagged (message_count_invalid_flag=1); row retained | True value unknown, so not guessed. The interaction is still counted; it is excluded from message averages. |
| 13 | chatbot | Unmatched user_id – `user_id` | 0 | None needed | Checked: all interaction user_ids exist in users. |
| 14 | events | Check: event dated before user's signup_date – `event_timestamp` | 0 | None needed | Checked, none found. |
| 15 | chatbot | Check: interaction dated before signup_date – `interaction_timestamp` | 0 | None needed | Checked, none found. |
| 16 | all | Check: category spelling / case / whitespace inconsistencies – `all categorical columns` | 0 | None needed | Checked value lists; no variants such as 'web' vs 'Web'. |
| 17 | events | Check: event platform differs from user's registered platform – `platform` | 0 | None needed | Checked; always equal to the user's platform. |

## B2. What was removed, corrected, retained or flagged – and why

- **Removed (3 rows):** one exact duplicate in each table (`U0015`, `E00006`, `C00041`). Every column was identical, so nothing is lost, and keeping them would double-count.
- **Quarantined (1 row):** event `E00011` from `U9999`, which is not a registered user. It cannot be attributed to anyone, so it is excluded from analysis but kept in the quarantine sheet for the product team to explain (test account or missing registration?).
- **Corrected (2 kinds):** date and timestamp text converted to real dates; `message_count = -1` (`C00026`) set to blank because a conversation needs at least one message and the true value is unknowable. I did not guess it.
- **Retained and flagged:** missing `state` (`U0008`), missing `acquisition_channel` (`U0020`) and missing `topic` (`C00013`) were filled with “Unknown”; event `E00031` has no timestamp, so it counts in event totals but in no date-based metric; `E00021` has the undefined name `unknown_event` and is shown as its own category. Each of these records belongs to a real user, so deleting them would understate usage.
- **Observed, not changed:** `session_id` is shared by different users in 365 sessions, so it is not a reliable session key and I do not use it to count sessions.

## B3. Data-quality rules for future collection

1. **Mandatory fields and controlled lists.** `user_id`, `signup_date`, `event_name` and `event_timestamp` are NOT NULL. `state`, `channel`, `platform`, `topic` and `response_status` come from fixed picklists with an explicit “Prefer not to say” value instead of blanks. Reject any `event_name` that is not in the tracking plan (this would have blocked `unknown_event`).
2. **Referential integrity and uniqueness.** An event or interaction is accepted only if its `user_id` exists in `users`, and primary keys are unique (this would have blocked the orphan and the three duplicates).
3. **Range and logic checks at entry.** `message_count ≥ 1`, timestamps not in the future, `event_timestamp ≥ signup_date`, and one `session_id` belongs to one user.
4. **Cross-table consistency.** Every chatbot interaction must have a matching `chatbot_start` event (29 users currently do not), and the data dictionary must describe every column.

# Task D – Dashboard (summary)

Deliverables: `app.py` with `analytics.py` (interactive Streamlit dashboard, with a date-range filter in the sidebar) and `dashboard/Myna_Dashboard.pdf` (3-page snapshot with KPI definitions). Seven visuals: registered users over time; monthly active users; users and events by state; event mix; chatbot interactions by topic and response status; chatbot journey funnel (denominator: all 120 registered users); and repeat activity by signup cohort. The KPI note (numerator, denominator and period for each metric) is on page 3 of the PDF and in the app (“KPI definitions”).

# Task F – Learning agility

*(Draft – edit this section so it describes what you personally explored.)*

**What I explored:** SQL window functions and SQLite date modifiers, which I had used little before: `RANK()` and `DENSE_RANK()` for the state ranking, a running total with `SUM() OVER (… ROWS UNBOUNDED PRECEDING)` for cumulative signups, and `strftime(…, 'start of month', '+1 month')` to find “the following calendar month” for the retention query. I also built the dashboard in Streamlit, keeping all calculations in a separate `analytics.py` so they can be tested against the SQL results.

**What I learned:** the difference between RANK and DENSE_RANK when states tie; that a window function runs after GROUP BY, so it can rank aggregated rows; and why events and chatbot rows must be aggregated separately before joining (a direct join multiplies rows). I confirmed every dashboard number against the SQL output and against Excel formulas in the `KPI_check` sheet.

**Resources:** the SQLite documentation pages on window functions and date/time functions, plus the assignment’s own data dictionary.

**What I would try next:** connect the same SQL to Metabase or Power BI so the dashboard refreshes from a database, and add automated data-quality tests (for example dbt tests) that enforce the rules in B3.
