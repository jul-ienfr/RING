# Overview (deprecated)

> **REMOVED — do not read.** This file is an orphan: it is linked from no index, it duplicated
> `01-overview.md` with divergent content, and its only outbound link resolved to a file that
> does not exist. It is scheduled for deletion in `tasks.md` **T067**.
>
> The authoritative overview is [spec.md](../specs/001-ring-intercom-ha/spec.md).

The content below is retained only until T067 runs.

---

This project integrates a Ring Intercom with Home Assistant, providing:
- Two-way audio / talk via WebRTC (direct or via go2rtc)
- Live video streaming and snapshots
- Door unlock (manual, PIN‑code, or auto‑unlock)
- Auto‑unlock with guardrails (schedule, cooldown, kill switch, audit logging)
- Custom UI cards and dashboards

The roadmap is split into 8 phases (0–7), with optional sub‑steps (e.g., Phase 0.6 for model detection).

## Model & Path Routing

| Detected model | Recommended path | Rationale |
|---|---|---|
| `intercom_handset_audio` | **Path A**: SysriX direct WebRTC | Fewest components; audio‑only optimized; browser↔Ring direct media |
| `intercom_handset_video` | **Path B**: cmos486 direct WebRTC | Native video live view + snapshot; purpose‑built for video model |
| Already have go2rtc + ring‑mqtt | **Path C**: go2rtc relay | Reuse existing media stack; more moving parts but unified dashboard |

## Guarded Auto‑Unlock Flow

The auto‑unlock flow follows a **conservative guardrail pattern**:
1. **Confirmation on every manual unlock** — even after auto‑unlock is enabled, a single tap on the unlock button still requires HA confirmation dialog.
2. **Rate‑limit / cooldown guard** — any unlock (manual or auto) starts a configurable cooldown timer. During cooldown, duplicate rings produce a notification only; no second unlock.
3. **Kill switch** — an `input_boolean.auto_unlock_enabled` toggle, visible only in the admin UI, can instantly disable auto‑unlock.
4. **Schedule window** — auto‑unlock only active during configured time windows (e.g. Mon–Fri 08:00–20:00).
5. **Configurable pre‑open delay** — 0 s for near‑instant, or 2‑5 s for a more human feel.
6. **Audit logging** — every unlock attempt (successful or blocked) generates a notification.

**Fail‑closed**: By default auto‑unlock is **off**. It must be explicitly enabled via the kill switch helper and only operates within the configured schedule.

## Profiles

| Profile | Recommended scope | Timeline | Notes |
|---|---|---|---|
| **Fast MVP** | Phases 0–2 (Path A/B) + basic manual unlock | 1–2 days | Best for validating talk/unlock quickly |
| **Family‑ready** | Phases 0–3, 5, 6 | 1–2 weeks | Adds safe UX, notifications, hardening |
| **Automated entry** | Phases 0–6 including Phase 4 | 2–3 weeks | Auto‑unlock only after observation and kill switch |
| **Conservative / production‑minded** | Phases 0–7, no auto‑unlock initially | 3–4 weeks | Enable auto‑unlock later after 2‑week stability window |
