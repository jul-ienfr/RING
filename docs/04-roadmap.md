# 04. Implementation Roadmap

> **SUPERSEDED — historical record.**
>
> This summary is kept for reference only. The authoritative material is in `specs/`.
> It contains defects documented in [analyze.md](../specs/001-ring-intercom-ha/analyze.md)
> and is not updated to match reality. Do not implement from it.


## How to Read This Roadmap

- **Timeline format**: each step includes an **estimated duration** (active work) and a **target window** (calendar placement). Windows assume a single-person implementation; adjust if you have help or an existing HA stack.
- **Dependencies**: do not start a step until its dependencies are validated.
- **Definition of done**: a step is complete only when its validation checks pass.
- **Rollback**: every risky step includes a rollback so you can safely revert.
- **Cumulative timeline**: the "Fast Track" path can reach a usable MVP in ~1–2 days; a hardened, polished deployment typically takes ~2–4 weeks including observation.

## Planning Assumptions

| Assumption | Why it matters | If not true |
|---|---|---|
| You have admin access to Home Assistant | Required for integrations, HACS, add-ons, dashboards | Get HA admin access first |
| You have a Ring account with the Intercom paired | Official Ring integration depends on it | Pair Intercom in Ring app before Phase 1 |
| You know your model: `intercom_handset_audio` or `intercom_handset_video` | Determines the recommended audio/video stack | Confirm in Ring app / HA device info during Phase 1 |
| HA is reachable over HTTPS for browser microphone use | Browsers block mic on plain HTTP for WebRTC talk | Configure HTTPS / reverse proxy in Phase 0 |
| You can tolerate cloud dependency | Current community solutions route media through Ring cloud | Do not expect local-only audio/video; document this limitation |
| You will test in a non-production / low-risk window first | Community integrations are experimental/beta | Use a staging HA or schedule maintenance windows |

## Decision Point

Make this before Phase 2:

| Your goal | Recommended path | Why | Estimated implementation |
|---|---|---|---|
| Audio-only intercom, simple talk + open door | **Path A: SysriX direct WebRTC** | Fewest components, browser↔Ring direct media | 4–8 h |
| Video intercom, live view + snapshot + talk | **Path B: cmos486 direct WebRTC** | Purpose-built video backend/card, session sensor | 6–10 h |
| Already using go2rtc + ring-mqtt and want dashboard reuse | **Path C: go2rtc relay** | Reuses existing media stack; more moving parts | 6–12 h |
| Auto-unlock on schedule, independent of HA UI | **Add-on Path D: mzat auto-unlock** | Node.js/Docker service, schedule/cooldown/delay | 2–6 h |

> **Recommendation:** prefer **direct WebRTC** (Path A or B) unless you already operate a stable go2rtc + ring-mqtt stack. Direct WebRTC avoids go2rtc token/preload pitfalls and has fewer failure points.

## Roadmap at a Glance

| Phase | Objective | Active effort | Target window | Exit criteria |
|---|---|---|---|---|
| **0** | Prerequisites, audit, backups | 1–2 h | Day 0 | HA healthy, HTTPS ready, backup taken, model identified |
| **1** | Official Ring baseline | 2–4 h | Day 0–1 | Ring Intercom entities visible; unlock/ding work from HA |
| **2** | Two-way audio/video | 4–12 h | Day 1–3 | Pick up/hang up/talk works reliably from target clients |
| **3** | Door unlock UX & safety controls | 2–4 h | Day 2–4 | Unlock button works with confirmation; optional PIN flow validated |
| **4** | Auto-unlock & scheduling (optional) | 2–6 h | Day 3–5 | Scheduled auto-unlock works with cooldown/delay/logging |
| **5** | Notifications, dashboards, tablet UX | 3–6 h | Day 4–7 | Ring event triggers usable notification/dashboard flow |
| **6** | Security, reliability, battery hardening | 2–4 h | Week 2 | Secrets handled, no preload drain, failure modes tested |
| **7** | Observation, documentation, maintenance | 1–2 h + ongoing | Week 2–4 | 2+ weeks stable operation; runbook and maintenance plan in place |

**Cumulative estimate:** MVP (Phases 0–3) = **~9–22 h** over **1–4 days**. Full deployment (Phases 0–7) = **~15–38 h** over **2–4 weeks** including observation.

## Suggested Timelines by Profile

| Profile | Recommended scope | Timeline | Notes |
|---|---|---|---|
| **Fast MVP** | Phases 0–2 (Path A/B) + basic manual unlock | 1–2 days | Best for validating talk/unlock quickly |
| **Family-ready** | Phases 0–3, 5, 6 | 1–2 weeks | Adds safe UX, notifications, hardening |
| **Automated entry** | Phases 0–6 including Phase 4 | 2–3 weeks | Auto-unlock only after observation and kill switch |
| **Conservative/production-minded** | Phases 0–7, no auto-unlock initially | 3–4 weeks | Enable auto-unlock later after 2-week stability window |

## Backlog / Open Questions

These items are **not required** for a working deployment but should be tracked as future improvements:

| Item | Why it matters | Trigger to revisit | Rough effort |
|---|---|---|---|
| **Video + audio unification** | Current stacks split audio/video strengths across projects | When a mature integration supports both reliably | 1–3 days evaluation |
| **Native PIN/code support** | No first-class secure PIN flow in reviewed projects | If household needs code-based unlock | 0.5–2 days for helper-based flow; more for secure lock integration |
| **Multi-device concurrent access UX** | Single Ring talk channel causes contention | If multiple tablets/phones answer rings | 0.5–1 day UX/automation work |
| **Battery-aware WebRTC tuning** | Prevents stuck sessions/drain | If battery drops abnormally or LED stays on | 1–3 h |
| **MQTT-driven audio orchestration** | Cleaner event-driven go2rtc control | If using ring-mqtt + go2rtc path | 2–4 h |
| **Local-only media path** | Reduce cloud dependency/privacy exposure | If Ring/community stack exposes local path | Unknown; research spike first |
| **SIP/VoIP alternative** | Full PBX-style intercom UX | Only if replacing Ring hardware with ESP32/SIP stack | Multi-day / hardware project |

## Source

[Ring Intercom Integration Guide, Detailed Implementation Roadmap](../Ring_Intercom_Home_Assistant_Documentation.md#detailed-implementation-roadmap)