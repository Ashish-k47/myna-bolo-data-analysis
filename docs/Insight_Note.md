---
title: "Myna – Insight Note"
---

*Data: cleaned practice dataset (120 registered users, 1,379 events, 450 chatbot interactions; Aug 2026 – Jan 2027). Dashboard and SQL attached.*

## Three findings

**1. Engagement fades after about two months.** Monthly active users peak in October at 102 (85% of the 120 registered) and fall to 52 in December (43%). Each signup cohort is 89–98% active in months +1 and +2, then only 36–51% in month +3. No user has any recorded activity later than 85 days after signup.

**2. The chatbot is the core feature, but one conversation in four is not resolved.** Of 450 interactions, 74.4% were answered, 13.3% escalated and 12.2% unanswered. Menstrual health is the most common topic (85 interactions, 19%) yet has the lowest answered rate (68.2%) and the highest escalation rate (17.6%). WhatsApp users see fewer answers (69.9%) than Android users (77.1%). These gaps are directional: topic differences are not statistically significant with this sample.

**3. Chatbot reach is under-tracked.** 75% of registered users (90) have a `chatbot_start` event, but 99% (119) have a logged chatbot interaction, so 29 users used the chatbot without a start event. Among those who did start, 87% (78 of 90) sent a message.

## Two recommended actions

**A. Test a re-engagement nudge before the drop-off.** For new signups, send a WhatsApp or in-app reminder around days 45–60 that points to a topic the user already asked about. Compare month +3 activity against a hold-out group before rolling it out.

**B. Review the 115 escalated and unanswered conversations.** Start with menstrual health and WhatsApp. Add or improve answers for the most frequent unanswered questions and track the answered rate weekly.

## Limitation and data to request

Every event falls within 85 days of signup, so I cannot tell real churn from a 90-day tracking or extraction window. With only 120 users, 47% of them in Maharashtra, the findings are also not safe to generalise. Before deciding, I would request: the extraction window and a full event history; opt-out or uninstall flags and a last-seen date; whether each chatbot conversation resolved the user's need (a satisfaction or follow-up signal); and a logging fix so every chatbot interaction has a start event.
