# 01. Overview & Scope

> **SUPERSEDED — historical record.**
>
> This summary is kept for reference only. The authoritative material is in `specs/`.
> It contains defects documented in [analyze.md](../specs/001-ring-intercom-ha/analyze.md)
> and is not updated to match reality. Do not implement from it.


**Ring Intercom — Home Assistant Integration**

## Project Goal

Integrate a Ring Intercom with Home Assistant, providing:
- **Two-way audio/talk** via WebRTC (direct or via go2rtc)
- **Live video streaming** and snapshots
- **Door unlock** (manual, PIN-code, or auto-unlock)
- **Auto-unlock with guardrails** (schedule, cooldown, kill switch, audit logging)
- **Custom UI cards** and dashboards

## Key Constraints

| Constraint | Description |
|------------|-------------|
| Model must be identified | `intercom_handset_audio` vs `intercom_handset_video` — determines the path |
| HTTPS required | Browser microphone access requires HTTPS; plain HTTP is listen-only |
| Single talk channel | Only one active WebRTC session at a time |
| Cloud dependency | Current community solutions route audio/video through Ring infrastructure |
| Refresh token fragility | Single-use/rotating tokens; `==` must be URL-encoded as `%3D%3D` |

## Recommended Path

For two-way audio: **prefer direct WebRTC** over go2rtc unless you already have a stable go2rtc + ring-mqtt stack. Direct WebRTC has fewer moving parts and avoids token/preload pitfalls.

## Scope

- Support **both** `intercom_handset_audio` and `intercom_handset_video` models
- Auto-detect which model is present
- Route to the correct WebRTC path automatically
- Include auto-unlock from Phase 3 onward (not an add-on later)
- Support **one door or two doors in cascade** via adjustable cooldown

## Architecture

The project uses a layered approach:
1. **Official Ring Integration** — baseline for authentication, device discovery, entities
2. **Custom Integration** (SysriX or cmos486) — adds WebRTC talk/video
3. **Custom UI Cards** — Lovelace cards for talk, video, unlock controls
4. **Auto-Unlock Service** — Node.js service or HA automation for scheduled unlocks
5. **Guardrails** — confirmation, rate limit, cooldown, kill switch, audit logging

## Profiles

| Profile | Recommended scope | Timeline | Notes |
|---|---|---|---|
| **Fast MVP** | Phases 0–2 (Path A/B) + basic manual unlock | 1–2 days | Best for validating talk/unlock quickly |
| **Family-ready** | Phases 0–3, 5, 6 | 1–2 weeks | Adds safe UX, notifications, hardening |
| **Automated entry** | Phases 0–6 including Phase 4 | 2–3 weeks | Auto-unlock only after observation and kill switch |
| **Conservative / production-minded** | Phases 0–7, no auto-unlock initially | 3–4 weeks | Enable auto-unlock later after 2-week stability window |

---

*Source: Ring Intercom Integration Guide, Overview section.*