# 02. Model Detection & Path Routing

> **SUPERSEDED — historical record.**
>
> This summary is kept for reference only. The authoritative material is in `specs/`.
> It contains defects documented in [analyze.md](../specs/001-ring-intercom-ha/analyze.md)
> and is not updated to match reality. Do not implement from it.


**Phase 0.6 — Model Detection and Path Routing**

## Goal

Identify the exact Ring Intercom model installed and record the chosen WebRTC path before any integration is added. This replaces the previous single Decision Point with an explicit, verified step.

**Active effort**: 15–30 min
**Target window**: Day 0 (after Phase 0.2, before Phase 1)
**Dependencies**: Phase 0.2 (model confirmed in Ring app)

## Steps

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 0.6.1 | **Query HA for model entity** | After Phase 1.1, check the Ring integration entities for a `model` attribute or `device_info.model` field. If not present, proceed to step 0.6.2. | HA reports a `model` field matching Ring's internal naming. | 5–10 min |
| 0.6.2 | **Fallback: check Ring app** | Open Ring app → Devices → select Intercom → view device details. Note `intercom_handset_audio` vs `intercom_handset_video`. | Model confirmed visually in Ring app and recorded in notes. | 5–10 min |
| 0.6.3 | **Record model in runbook** | Write the detected model (`audio` or `video`) to the Phase 0 runbook. This drives the Path choice in Phase 2. | Runbook contains explicit model label; Phase 2 step references it. | 5 min |

## Routing Logic

Applied in Phase 2:

| Detected model | Recommended path | Rationale |
|---|---|---|
| `intercom_handset_audio` | **Path A**: SysriX direct WebRTC | Fewest components; audio-only optimized; browser↔Ring direct media |
| `intercom_handset_video` | **Path B**: cmos486 direct WebRTC | Native video live view + snapshot; purpose-built for video model |
| Already have go2rtc + ring-mqtt | **Path C**: go2rtc relay | Reuse existing media stack; more moving parts but unified dashboard |

## Why This Matters

Choosing the wrong path (e.g., installing cmos486 on an audio-only model) wastes time and may leave you with entities that don't function as expected. The explicit detection step prevents this class of error.

## Source

[Ring Intercom Integration Guide, Dynamic Model Detection & Path Routing](../Ring_Intercom_Home_Assistant_Documentation.md#dynamic-model-detection--path-routing)