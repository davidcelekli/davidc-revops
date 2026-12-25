---
type: Case Study
title: "Public case: Duolingo measures a one-time campaign to bring lapsed learners back (2026)"
description: "Duolingo defined returning users by a fixed absence window, then ran a dated revival event and reported how many lapsed users came back in a filed shareholder letter."
status: draft
tags: [case, public, win-back]
x-revops-case-profile: { industry: "consumer learning app", ownership: public, era: 2026 }
generated: { by: "agent/claude-opus-5-5", at: "2026-12-23T00:00:00Z" }
sources:
  - { id: duoletter, resource: /sources/duolingo-q2-2026-shareholder-letter.md }
  - { id: duoblog, resource: /sources/duolingo-resurrected-users-2017.md }
x-revops-relations:
  - { rel: illustrates, to: /failure-modes/lost-deals-never-reopened.md }
  - { rel: illustrates, to: /metrics/lost-deal-return-rate.md }
---

# Public case: Duolingo measures a one-time campaign to bring lapsed learners back (2026)

This is a public case from a consumer app, not a B2B sales team. It is here because it shows the measurement habits a lost-deal programme needs: a written definition of a return, a dated campaign, and a filed count of who came back.

## Situation

Duolingo's users build "streaks" of consecutive days of practice. Many lapse. In 2017 Duolingo defined a resurrected user as one inactive for 30 days or more who then returns, and found that on a given day roughly 5% of daily active users were returning after 30 or more days away.[^duoblog]

## What was wrong

Returning users didn't behave like new ones: a week or two after coming back, they were roughly 20% less likely than new users to still be active.[^duoblog] Counting returns alone would overstate what bringing users back delivers.

## What changed

In June 2026 Duolingo ran Streak Revival, a one-time event: eligible learners could restore their longest-ever streak by opting in and completing three lessons.[^duoletter]

## Results

- 15.4 million learners revived their streaks, including nearly 8 million who had no active streak when the event began.[^duoletter]
- Management named the event as one of three drivers of the quarter's user growth and said it showed how large the opportunity is to bring former learners back.[^duoletter]
- The letter reports no retention of the revived learners after the event.[^duoletter]

## Lessons

- Define a return by a fixed absence window before measuring it.[^duoblog]
- Run the win-back as a dated campaign and count who came back from it.[^duoletter]
- Measure what happens after the return; returning users may not stay like new ones.[^duoblog]

## How it transfers

- **What carries over:** Write down what counts as a return, with a fixed absence window, run the win-back as a dated campaign, and track whether those who come back stay.[^duoblog][^duoletter]
- **What was specific to this case:** Duolingo is a consumer app reporting to shareholders: 15.4 million learners revived streaks in one June event, and the filed letter gives no retention figure for them.[^duoletter]
- **For a smaller or differently priced company:** Define a return, for a B2B company with a few hundred closed-lost deals a year, as a lost deal reopened after at least 90 days; tag each reopen with the campaign behind it and compare the win rate of reopened deals with new ones after two quarters.

[^duoletter]: Duolingo, Q2 2026 shareholder letter, SEC filing, 2026-08-05.
[^duoblog]: Walsh, "Back from the brink: what Duolingo learned about its resurrected users", Duolingo, 2017-08-30.
