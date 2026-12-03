/* =====================================================================
  TASK C (+ D support)

   Conventions
   - Timestamps are ISO text 'YYYY-MM-DD HH:MM:SS' -> strftime('%Y-%m', ts) gives calendar month.
   - "Registered user" = one row in users (user_id is the primary key, so COUNT(*) = COUNT(DISTINCT)).
   - Events with a NULL timestamp (1 row, E00031) count in event totals but are ignored in any
     month/date logic (NULL never matches a month).
   - Each query block starts with a marker line  -- ==== NAME ====  (used by the runner).
   ===================================================================== */

-- ==== SCHEMA ====
-- Primary keys stop duplicate rows; foreign keys stop orphan user_ids (needs PRAGMA foreign_keys = ON).
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS chatbot_interactions;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    user_id TEXT PRIMARY KEY,
    signup_date TEXT NOT NULL CHECK (signup_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    state TEXT,
    age_group TEXT,
    acquisition_channel TEXT,
    platform TEXT NOT NULL CHECK (platform IN ('Web','Android', 'WhatsApp')),
    state_missing_flag INTEGER DEFAULT 0,
    channel_missing_flag INTEGER DEFAULT 0
);
CREATE TABLE events (
    event_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id),
    event_name TEXT NOT NULL,
    event_timestamp TEXT, -- NULL allowed: 1 known missing value, flagged
    platform TEXT NOT NULL,
    session_id TEXT,
    timestamp_missing_flag INTEGER DEFAULT 0,
    event_name_invalid_flag INTEGER DEFAULT 0
);
CREATE TABLE chatbot_interactions (
    interaction_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(user_id),
    interaction_timestamp TEXT NOT NULL,
    topic TEXT,
    response_status TEXT NOT NULL CHECK (response_status IN ('Answered', 'Escalated','Unanswered')),
    message_count INTEGER CHECK (message_count IS NULL OR message_count >= 1),
    topic_missing_flag INTEGER DEFAULT 0,
    message_count_invalid_flag INTEGER DEFAULT 0
);
CREATE INDEX idx_events_user ON events(user_id);
CREATE INDEX idx_chat_user ON chatbot_interactions(user_id);

-- ==== LOAD ====

UPDATE events
SET event_timestamp=NULL
WHERE event_timestamp = '';
UPDATE chatbot_interactions
SET message_count = NULL
WHERE message_count='';

-- ==== PRE_JOIN_CHECKS ====
-- Task A: checks run BEFORE joining. Both must return 0 for a safe join.
-- Check 1 - orphan keys: child rows whose user_id has no parent in users (would silently vanish in an INNER JOIN).
SELECT
    'events with no matching user' AS check_name,
    COUNT(*) AS problem_rows
FROM events e
LEFT JOIN users u ON u.user_id=e.user_id
WHERE u.user_id IS NULL
UNION ALL
SELECT
    'chatbot rows with no matching user',
    COUNT(*)
FROM chatbot_interactions c
LEFT JOIN users u ON u.user_id = c.user_id
WHERE u.user_id IS NULL
UNION ALL
-- Check 2 - key uniqueness on the "one" side (a duplicate parent key would multiply child rows = fan-out).
SELECT
    'duplicate user_id in users',
    COUNT(*) - COUNT(DISTINCT user_id)
FROM users
UNION ALL
SELECT
    'duplicate event_id in events',
    COUNT(*)-COUNT(DISTINCT event_id)
FROM events
UNION ALL
SELECT
    'duplicate interaction_id in chatbot_interactions',
    COUNT(*) - COUNT(DISTINCT interaction_id)
FROM chatbot_interactions;

-- ==== Q1_registered_users ====
-- Q1. Unique registered users, overall and by state (overall row first, then states by size).
SELECT
    'ALL STATES' AS state,
    COUNT(DISTINCT user_id) AS registered_users,
    100.0 AS pct_of_total
FROM users
UNION ALL
SELECT
    state,
    COUNT(DISTINCT user_id),
    ROUND(100.0*COUNT(DISTINCT user_id) / (SELECT COUNT(DISTINCT user_id) FROM users),1)
FROM users
GROUP BY state
ORDER BY registered_users DESC, state; -- 'ALL STATES' sorts to the top because it has the largest count

-- ==== Q2_events_by_name_platform ====
-- Q2a. Total events by event_name and platform (long format).
SELECT
    event_name,
    platform,
    COUNT(*) AS total_events
FROM events
GROUP BY event_name,platform
ORDER BY event_name, platform;

-- ==== Q2b_events_pivot ====
-- Q2b. Same data pivoted: one row per event_name, one column per platform, plus total.
SELECT
    event_name,
    SUM(platform='Web') AS web,
    SUM(platform = 'Android') AS android,
    SUM(platform = 'WhatsApp') AS whatsapp,
    COUNT(*) AS total_events
FROM events
GROUP BY event_name
ORDER BY total_events DESC;

-- ==== Q3_chatbot_starters ====
-- Q3. Users who started a chatbot interaction, as % of registered users.
-- "Started" can be read three ways, so all three are shown. PRIMARY KPI = definition A (explicit start event).
-- The gap between A and B is itself a finding: chatbot usage is recorded in the interactions table
-- for users who have no chatbot_start event -> event tracking is incomplete.
WITH reg AS (
    SELECT COUNT(*) AS n
    FROM users
),
a AS (
    SELECT COUNT(DISTINCT user_id) AS n
    FROM events
    WHERE event_name = 'chatbot_start'
),
b AS (
    SELECT COUNT(DISTINCT user_id) AS n
    FROM chatbot_interactions
),
c AS (
    SELECT COUNT(DISTINCT user_id) AS n
    FROM (
        SELECT user_id
        FROM events
        WHERE event_name IN ('chatbot_start','chatbot_message_sent')
        UNION -- UNION (not ALL) removes users present in both sources
        SELECT user_id
        FROM chatbot_interactions
    )
)
SELECT
    'A. has a chatbot_start event (PRIMARY)' AS definition,
    a.n AS users,
    reg.n AS registered_users,
    ROUND(100.0 * a.n/reg.n, 1) AS pct_of_registered
FROM a, reg
UNION ALL
SELECT
    'B. has a row in chatbot_interactions',
    b.n,
    reg.n,
    ROUND(100.0 * b.n / reg.n,1)
FROM b, reg
UNION ALL
SELECT
    'C. any chatbot signal (start/message event OR interaction row)',
    c.n,
    reg.n,
    ROUND(100.0*c.n / reg.n, 1)
FROM c, reg;

-- ==== Q4_monthly_active_users ====
-- Q4. Monthly active users = distinct users with >= 1 event in the calendar month.
-- NULL-timestamp event is excluded (cannot be assigned to a month). Jan-2027 is a PARTIAL month (data ends 17 Jan).
WITH monthly AS (
    SELECT
        strftime('%Y-%m', event_timestamp) AS month,
        COUNT(DISTINCT user_id) AS monthly_active_users,
        COUNT(*) AS events
    FROM events
    WHERE event_timestamp IS NOT NULL
    GROUP BY 1
)
SELECT
    m.month,
    m.monthly_active_users,
    m.events,
    -- context: how many users had signed up by the end of that month (denominator for "% of base active")
    (SELECT COUNT(*) FROM users u WHERE strftime('%Y-%m', u.signup_date)<=m.month) AS registered_to_date,
    ROUND(
        100.0 * m.monthly_active_users /
        (SELECT COUNT(*) FROM users u WHERE strftime('%Y-%m', u. signup_date) <= m.month),
        1
    ) AS pct_of_registered_active
FROM monthly m
ORDER BY m.month;

-- ==== Q5_user_summary ====
-- Q5. User-level summary. Events and chatbot rows are aggregated in SEPARATE CTEs first and only then joined to users.
-- (Joining users -> events -> chatbot_interactions directly would multiply rows, e.g. 10 events x 4 chats = 40 rows/user,
--  and inflate both counts.)  LEFT JOINs keep users that have no chatbot rows.
WITH ev AS (
    SELECT
        user_id,
        COUNT(*) AS total_events,
        MAX(event_timestamp) AS last_event_ts
    FROM events
    GROUP BY user_id
),
ch AS (
    SELECT
        user_id,
        COUNT(*) AS total_chatbot_interactions,
        MAX(interaction_timestamp) AS last_chat_ts
    FROM chatbot_interactions
    GROUP BY user_id
)
SELECT
    u.user_id,
    u.signup_date,
    u.state,
    COALESCE(ev.total_events,0) AS total_events,
    COALESCE(ch.total_chatbot_interactions, 0) AS total_chatbot_interactions,
    DATE(ev.last_event_ts) AS last_event_date,
    DATE(ch.last_chat_ts) AS last_chatbot_date,
    -- most recent activity = latest of the two sources (scalar MAX returns NULL if any arg is NULL, hence COALESCE)
    CASE
        WHEN ev.last_event_ts IS NULL AND ch.last_chat_ts IS NULL THEN NULL
        ELSE DATE(MAX(COALESCE(ev.last_event_ts, '0000'), COALESCE(ch.last_chat_ts,'0000')))
    END AS most_recent_activity_date
FROM users u
LEFT JOIN ev ON ev.user_id=u.user_id
LEFT JOIN ch ON ch.user_id = u.user_id
ORDER BY u.user_id;

-- ==== Q6_state_rank ====
-- Q6. Rank states by registered users with window functions.
-- RANK leaves gaps after ties (1,2,2,4); DENSE_RANK does not (1,2,2,3). No ties exist today, but both are shown.
WITH s AS (
    SELECT state, COUNT(*) AS registered_users
    FROM users
    GROUP BY state
)
SELECT
    RANK() OVER (ORDER BY registered_users DESC) AS state_rank,
    DENSE_RANK() OVER (ORDER BY registered_users DESC) AS dense_rank,
    state,
    registered_users,
    ROUND(100.0 * registered_users / SUM(registered_users) OVER (), 1) AS pct_of_users,
    ROUND(
        100.0 * SUM(registered_users) OVER (ORDER BY registered_users DESC ROWS UNBOUNDED PRECEDING) /
        SUM(registered_users) OVER (),
        1
    ) AS cumulative_pct
FROM s
ORDER BY state_rank, state;

-- ==== Q7_retention_not_retained_users ====
-- Q7. Users ACTIVE in their signup month but with NO event in the following calendar month.
-- DEFINITION: active in month M  = >= 1 event with a timestamp in calendar month M.
--             retained           = active in signup month AND active in signup month + 1.
--             churned (listed)   = active in signup month AND NOT active in signup month + 1.
-- Users with no event in their signup month are not in the base at all (they never became "active").
WITH signup AS (
    SELECT
        user_id,
        strftime('%Y-%m', signup_date) AS signup_month,
        strftime('%Y-%m', signup_date, 'start of month', '+1 month') AS next_month
    FROM users
),
activity AS ( -- one row per user per active month (DISTINCT avoids counting 10 events as 10 months)
    SELECT DISTINCT
        user_id,
        strftime('%Y-%m', event_timestamp) AS active_month
    FROM events
    WHERE event_timestamp IS NOT NULL
),
flags AS (
    SELECT
        s.user_id,
        s.signup_month,
        s.next_month,
        (a0.user_id IS NOT NULL) AS active_in_signup_month,
        (a1.user_id IS NOT NULL) AS active_next_month
    FROM signup s
    LEFT JOIN activity a0 ON a0.user_id=s.user_id AND a0.active_month = s.signup_month
    LEFT JOIN activity a1 ON a1.user_id = s.user_id AND a1.active_month=s.next_month
)
SELECT
    user_id,
    signup_month,
    next_month
FROM flags
WHERE active_in_signup_month = 1 AND active_next_month=0
ORDER BY signup_month, user_id;

-- ==== Q7b_retention_summary ====
-- Q7b. Same definition summarised by signup-month cohort.
WITH signup AS (
    SELECT
        user_id,
        strftime('%Y-%m', signup_date) AS signup_month,
        strftime('%Y-%m', signup_date, 'start of month','+1 month') AS next_month
    FROM users
),
activity AS (
    SELECT DISTINCT
        user_id,
        strftime('%Y-%m', event_timestamp) AS active_month
    FROM events
    WHERE event_timestamp IS NOT NULL
),
flags AS (
    SELECT
        s.user_id,
        s.signup_month,
        (a0.user_id IS NOT NULL) AS m0,
        (a1.user_id IS NOT NULL) AS m1
    FROM signup s
    LEFT JOIN activity a0 ON a0.user_id = s.user_id AND a0.active_month = s.signup_month
    LEFT JOIN activity a1 ON a1.user_id = s.user_id AND a1.active_month = s.next_month
)
SELECT
    signup_month,
    COUNT(*) AS users_in_cohort,
    SUM(m0) AS active_in_signup_month,
    SUM(m0 AND m1) AS retained_next_month,
    SUM(m0 AND NOT m1) AS not_retained,
    ROUND(100.0 * SUM(m0 AND m1) / NULLIF(SUM(m0), 0), 1) AS retention_pct_of_active
FROM flags
GROUP BY signup_month
UNION ALL
SELECT
    'ALL',
    COUNT(*),
    SUM(m0),
    SUM(m0 AND m1),
    SUM(m0 AND NOT m1),
    ROUND(100.0*SUM(m0 AND m1) / NULLIF(SUM(m0),0), 1)
FROM flags
ORDER BY signup_month;

/* Limitations of this retention definition
   1. Calendar-month cohorts give unequal exposure: a user who signs up on the 28th has ~3 days in "month 0"
      but one who signs up on the 1st has 30. Rolling 30-day windows would be fairer.
   2. "Any event" counts a passive event (e.g. app_open) as activity; it does not prove value was received.
   3. Only ONE following month is checked - a user who skips a month and returns later is labelled "not retained".
   4. 1 event has no timestamp and is ignored here. */

-- =====================================================================
--  TASK D SUPPORT QUERIES (feed the dashboard)
-- =====================================================================

-- ==== D1_weekly_signups ====
-- Registered users over time: signups per ISO-style week (Monday start) + running total (window function).
SELECT
    DATE(signup_date, 'weekday 0', '-6 days') AS week_start,
    COUNT(*) AS new_users,
    SUM(COUNT(*)) OVER (ORDER BY DATE(signup_date,'weekday 0', '-6 days')) AS cumulative_users
FROM users
GROUP BY 1
ORDER BY 1;

-- ==== D2_state_channel_engagement ====
-- Users, events and events-per-user by state (pre-aggregate, then join, to avoid fan-out).
WITH ev AS (
    SELECT user_id, COUNT(*) AS n
    FROM events
    GROUP BY user_id
)
SELECT
    u.state,
    COUNT(*) AS users,
    SUM(COALESCE(ev.n, 0)) AS events,
    ROUND(1.0 * SUM(COALESCE(ev.n, 0)) / COUNT(*), 1) AS events_per_user
FROM users u
LEFT JOIN ev ON ev.user_id = u.user_id
GROUP BY u.state
ORDER BY users DESC;

-- ==== D2b_channel_engagement ====
WITH ev AS (
    SELECT user_id, COUNT(*) AS n
    FROM events
    GROUP BY user_id
)
SELECT
    u.acquisition_channel,
    COUNT(*) AS users,
    SUM(COALESCE(ev.n,0)) AS events,
    ROUND(1.0*SUM(COALESCE(ev.n, 0)) / COUNT(*), 1) AS events_per_user
FROM users u
LEFT JOIN ev ON ev.user_id=u.user_id
GROUP BY u.acquisition_channel
ORDER BY users DESC;

-- ==== D2c_platform_engagement ====
WITH ev AS (
    SELECT user_id, COUNT(*) AS n
    FROM events
    GROUP BY user_id
)
SELECT
    u.platform,
    COUNT(*) AS users,
    SUM(COALESCE(ev.n, 0)) AS events,
    ROUND(1.0 * SUM(COALESCE(ev.n, 0))/COUNT(*), 1) AS events_per_user
FROM users u
LEFT JOIN ev ON ev.user_id = u.user_id
GROUP BY u.platform
ORDER BY users DESC;

-- ==== D3_chatbot_topic_status ====
-- Chatbot interactions by topic and response status, with share not fully answered.
SELECT
    topic,
    COUNT(*) AS interactions,
    SUM(response_status='Answered') AS answered,
    SUM(response_status = 'Escalated') AS escalated,
    SUM(response_status = 'Unanswered') AS unanswered,
    ROUND(100.0 * SUM(response_status = 'Answered') / COUNT(*), 1) AS answered_pct,
    ROUND(100.0 * SUM(response_status='Unanswered') / COUNT(*),1) AS unanswered_pct,
    ROUND(AVG(message_count), 1) AS avg_messages -- AVG ignores the NULL (invalid) value
FROM chatbot_interactions
GROUP BY topic
ORDER BY interactions DESC;

-- ==== D4_funnel ====
-- Chatbot journey funnel. Denominator = ALL registered users (120). Stages are NESTED: a user counts at stage N only
-- if they also reached every earlier stage (at any time, order of events not enforced - see README limitations).
WITH stage AS (
    SELECT
        u.user_id,
        1 AS s1,
        EXISTS (
            SELECT 1 FROM events e
            WHERE e.user_id = u.user_id AND e.event_name <> 'unknown_event'
        ) AS s2_active,
        EXISTS (
            SELECT 1 FROM events e
            WHERE e.user_id=u.user_id AND e.event_name = 'chatbot_start'
        ) AS s3_started,
        EXISTS (
            SELECT 1 FROM events e
            WHERE e.user_id = u.user_id AND e.event_name='chatbot_message_sent'
        ) AS s4_message,
        EXISTS (
            SELECT 1 FROM chatbot_interactions c
            WHERE c.user_id = u.user_id AND c.response_status = 'Answered'
        ) AS s5_answered,
        EXISTS (
            SELECT 1 FROM events e
            WHERE e.user_id = u.user_id
                AND e.event_timestamp IS NOT NULL
                AND strftime('%Y-%m', e.event_timestamp) > strftime('%Y-%m', u.signup_date)
        ) AS s6_returned_later_month
    FROM users u
)
SELECT '1. Registered' AS stage, COUNT(*) AS users
FROM stage
UNION ALL
SELECT '2. Active (>=1 valid event)', SUM(s2_active)
FROM stage
UNION ALL
SELECT '3. Started chatbot (chatbot_start)', SUM(s2_active AND s3_started)
FROM stage
UNION ALL
SELECT '4. Sent a chatbot message', SUM(s2_active AND s3_started AND s4_message)
FROM stage
UNION ALL
SELECT '5. Received an Answered response', SUM(s2_active AND s3_started AND s4_message AND s5_answered)
FROM stage
UNION ALL
SELECT '6. Returned in a later calendar month', SUM(s2_active AND s3_started AND s4_message AND s5_answered AND s6_returned_later_month)
FROM stage;

-- ==== D5_cohort_retention ====
-- Cohort activity table: for each signup-month cohort, % of cohort users with >= 1 event in month +0, +1, +2, +3.
WITH base AS (
    SELECT
        user_id,
        strftime('%Y-%m', signup_date) AS cohort,
        CAST(strftime('%Y', signup_date) AS INTEGER)*12 + CAST(strftime('%m', signup_date) AS INTEGER) AS m_idx
    FROM users
),
act AS (
    SELECT DISTINCT
        user_id,
        CAST(strftime('%Y', event_timestamp) AS INTEGER) * 12 + CAST(strftime('%m', event_timestamp) AS INTEGER) AS a_idx
    FROM events
    WHERE event_timestamp IS NOT NULL
),
joined AS (
    SELECT
        b.cohort,
        b.user_id,
        a.a_idx - b.m_idx AS month_offset
    FROM base b
    JOIN act a ON a.user_id = b.user_id
    WHERE a.a_idx >= b.m_idx
)
SELECT
    cohort,
    (SELECT COUNT(*) FROM base b2 WHERE b2.cohort=j.cohort) AS cohort_size,
    month_offset,
    COUNT(DISTINCT user_id) AS active_users,
    ROUND(100.0 * COUNT(DISTINCT user_id) / (SELECT COUNT(*) FROM base b2 WHERE b2.cohort = j.cohort), 1) AS pct_of_cohort
FROM joined j
WHERE month_offset BETWEEN 0 AND 3
GROUP BY cohort, month_offset
ORDER BY cohort, month_offset;
