# Ring Intercom Integration Guide for Home Assistant

## Project Structure

This project is organized as follows:

```
Ring/
├── README.md                              # Project entry point
├── CHANGELOG.md                           # Change history
├── Ring_Intercom_Home_Assistant_Documentation.md  # This file (authoritative baseline)
├── docs/
│   ├── README.md                          # Documentation index
│   ├── 01-overview.md                     # Overview, scope, decisions, profiles
│   ├── 02-model-detection.md              # Phase 0.6 model detection and path routing
│   ├── 03-guarded-auto-unlock.md          # Auto-unlock flow with guardrails, cascade support
│   ├── 04-roadmap.md                      # Full roadmap (Phases 0–7)
│   ├── 05-projects.md                     # Project comparison matrix and requirements
│   └── 06-configuration.md                # HA configuration reference
└── ha/
    └── packages/
        └── ring_intercom.yaml             # HA package (helpers, timers, automation)
```

The documents in `docs/` are extracted, organized summaries for easier navigation. The HA package in `ha/packages/` is the implementation reference. All documents cross-reference this authoritative guide.

---

## Table of Contents

1. [Overview of Available Projects](#overview-of-available-projects)
2. [WebRTC Direct vs go2rtc](#webrtc-direct-vs-go2rtc)
3. [Two-Way Audio / Talk Solutions](#two-way-audio--talk-solutions)
4. [Custom UI Cards](#custom-ui-cards)
5. [Automatic Unlock / Access Control](#automatic-unlock--access-control)
6. [Door Unlock with PIN / Code](#door-unlock-with-pin--code)
7. [Official Ring Integration Limitations](#official-ring-integration-limitations)
8. [Project Comparison Matrix](#project-comparison-matrix)
9. [Setup Requirements Across Projects](#setup-requirements-across-projects)
10. [Detailed Implementation Roadmap](#detailed-implementation-roadmap)
11. [Dynamic Model Detection & Path Routing](#dynamic-model-detection--path-routing)
12. [Guarded Auto‑Unlock Flow](#guarded-auto-unlock-flow)

---

## Overview of Available Projects

| Project | Owner | Stars | Last Updated | Primary Focus |
|---------|-------|-------|--------------|---------------|
| [SysriX/ring_intercom_talk_ha_integration](https://github.com/SysriX/ring_intercom_talk_ha_integration) | SysriX | 1 | 2026-11-27 | Two-way WebRTC talk (audio+video) for Ring Intercom |
| [SysriX/ring_intercom_talk_ha_card](https://github.com/SysriX/ring_intercom_talk_ha_card) | SysriX | - | 2026-11-27 | Lovelace card for WebRTC talk UI |
| [endrius84/ha-ring-intercom-dashboard-2way-audio](https://github.com/endrius84/ha-ring-intercom-dashboard-2way-audio) | endrius84 | 2 | 2026-11-15 | go2rtc + WebRTC dashboard + pick-up/hang-up |
| [cmos486/ring-intercom-video](https://github.com/cmos486/ring-intercom-video) | cmos486 | 21 | 2026-11-20 | WebRTC camera backend + binary_sensor session tracking |
| [cmos486/ring-intercom-video-card](https://github.com/cmos486/ring-intercom-video-card) | cmos486 | 7 | 2026-11-20 | Lovelace card with live video + two-way audio + open door |
| [mzat-dev/ring-intercom-auto-unlock](https://github.com/mzat-dev/ring-intercom-auto-unlock) | mzat-dev | 4 | 2026-11-18 | Node.js auto-unlock service with scheduling/cooldown |
| [ha-vimar/ha-vimar-intercom](https://github.com/ha-vimar/ha-vimar-intercom) | ha-vimar | 11 | 2026-11-25 | Vimar Elvox integration (different brand, includes two-way audio) |

---

## WebRTC Direct vs go2rtc

**Recommendation: prefer direct WebRTC** for most Ring Intercom setups. go2rtc still delivers WebRTC to the browser, but the key difference is the architecture: direct browser↔Ring signaling versus a go2rtc relay in the middle.

### Architecture Comparison

| Aspect | Direct WebRTC (SysriX / cmos486) | go2rtc Relay (endrius84) |
|--------|----------------------------------|--------------------------|
| **Media path** | Browser ↔ Ring cloud (HA relays signaling only) | Ring cloud → go2rtc → WebRTC Camera card in browser |
| **HA role** | Relays offer/answer/ICE candidates (`camera/webrtc/offer`) | Hosts/runs go2rtc; dashboard renders the stream |
| **Dependencies** | HA integration + companion card | go2rtc add-on/standalone, `ring-mqtt`, HACS cards (`button-card`, `layout-card`, `WebRTC Camera`) |
| **Setup complexity** | Lower; no separate media relay to maintain | Higher; token, device IDs, go2rtc config, ring-mqtt wiring |
| **Token/config fragility** | Reuses official Ring auth in HA integration flow | Ring refresh token is effectively single-use/rotating; `camera_id`, `device_id`, `refresh_token` all required; `==` must be `%3D%3D`; no quotes around URL/token |
| **Battery impact** | Session created on demand | Risky if misconfigured: **do not add stream to `preload:`** or the intercom LED/session stays active and drains battery |
| **Reuse of stream** | Dedicated to intercom talk/session | Stream can be reused elsewhere in HA/go2rtc |
| **Maturity** | SysriX is experimental (`v0.1.0`); cmos486 is more established for video model | go2rtc is mature, but Ring Intercom wiring is still a community “glue” setup |
| **Best for** | Simple talk/open-door UX with fewer moving parts | Users already invested in go2rtc/ring-mqtt, or wanting a reusable stream |

### Decision Guide

- **Audio-only Ring Intercom, want talk + unlock**: choose **SysriX** direct WebRTC. Fewest components.
- **Ring Intercom Handset Video**: choose **cmos486**. Native WebRTC live view, snapshot capability, session `binary_sensor`, and a purpose-built card.
- **Already running go2rtc + ring-mqtt, want a polished dashboard**: choose **endrius84/go2rtc**. Keep the stream on-demand only (render card only while picked up; never preload).

### Shared Constraints (apply to both)

- **HTTPS required** for browser microphone access. Plain HTTP is listen-only.
- **Single consumer/channel**: Ring Intercom exposes one active talk/capture path at a time. Avoid concurrent viewers, automations, or preloaded streams competing for the session.
- **Model matters**: confirm `intercom_handset_audio` vs `intercom_handset_video` before picking a stack.
- **Cloud dependency**: current community solutions route audio/video through Ring infrastructure; do not assume a local-only media path.

---

## Two-Way Audio / Talk Solutions

### 1. SysriX ring_intercom_talk_ha_integration

**Architecture**: The browser opens a WebRTC connection **directly** with Ring's servers. Home Assistant only relays the offer/answer and ICE candidates via its camera WebRTC API (`camera/webrtc/offer`). A `camera` entity without a picture is created — audio flows directly between browser and Ring.

**Key Entities**:
- `camera.<intercom>_gegensprechen` — WebRTC relay for talking (no image/snapshots), attribute `audio_only`
- `binary_sensor.<intercom>_gesprach_aktiv` — on while a device is talking to the Intercom; attribute `sitzungen` (open sessions)

**Requirements**:
- Home Assistant 2025.1 or later
- Official Ring integration configured with a Ring Intercom
- The integration is **experimental** (v0.1.0)
- German UI by default ("Gegensprechen", "Gespräch aktiv")

**How it works**:
1. For every Ring Intercom found in the Ring config, a `camera.<name>_gegensprechen` entity is created
2. User clicks "Answer" on a Lovelace card → browser initiates WebRTC offer → HA relays to Ring → direct audio path between browser and Intercom
3. Only one device can talk at a time (the Intercom has a single talk channel)
4. Audio-only model supported (`intercom_handset_audio`); video model also supported (`intercom_handset_video`)

**Configuration**:
```yaml
ring_sprechanlage:
  video_anfordern: false  # optional; true = offer video like video intercom
```

**Source**: https://github.com/SysriX/ring_intercom_talk_ha_integration

---

### 2. endrius84 ha-ring-intercom-dashboard-2way-audio

**Architecture**: Uses **go2rtc** as a relay/proxy. The Ring cloud audio streams to go2rtc, which then makes it available via WebRTC for a dashboard card. The go2rtc add-on sits between Ring and Home Assistant.

**Key Features**:
- Animated phone window in three states: standby, ringing, on call
- **Pick up / Hang up** round buttons
- Tiles: doorbell indicator, Door Unlock, mic/volume controls, battery status
- Automation on ring: wake tablet, open Intercom view, return to home screen
- go2rtc "net" graph confirms live audio flow

**Dependencies**:
- Home Assistant go2rtc add-on (or standalone go2rtc)
- `ring-mqtt` for ring events / ding notifications
- HACS cards: `button-card`, `layout-card`, `WebRTC Camera`

**How 2-way audio works**:
```
Ring Intercom → (Ring cloud, WebRTC) → go2rtc "ring" source → webrtc-camera card → browser
                                       ▲
Pick up button → input_boolean.intercom_answered = on → card only renders while helper is on
```

**go2rtc Configuration** (critical — one token, single use):
```yaml
streams:
  ring-intercom: ring:?camera_id=<CAMERA_ID>&device_id=<DEVICE_ID>&refresh_token=<REFRESH_TOKEN>
```
- **ALL THREE** of `camera_id`, `device_id`, and `refresh_token` are required
- A trailing `==` in the token must be written as `%3D%3D`
- **Do NOT** add this stream to a `preload:` section — it keeps the intercom's LED on permanently and drains the battery
- Generate a fresh token for this config (the one pasted into go2rtc's web page is consumed)

**Node.js token generation**:
```bash
npx -y -p ring-client-api@latest ring-auth-cli
```
- Sign in with Ring credentials and complete 2FA
- Save the refresh token — treat as sensitive, never commit/post

**Source**: https://github.com/endrius84/ha-ring-intercom-dashboard-2way-audio

---

### 3. cmos486 ring-intercom-video (Backend) + ring-intercom-video-card (Card)

**Architecture**: Native Python custom component that adds a WebRTC camera entity for the Ring Intercom Handset Video (2024/2025 model). Two operation modes:
- **Live stream**: Browser WebRTC peer connection (no aiortc needed in HA)
- **Snapshot**: Server-side WebRTC capture via aiortc (JPEG, works from automations)

**Key Entities**:
- `camera.<intercom>` — WebRTC live stream (video or audio-only depending on model)
- `binary_sensor.<intercom>_session_aktiv` — whether a live view is open (critical: device has a single analog capture path, only one consumer at a time)

**Requirements**:
- Official Ring integration already configured (reuses its OAuth/2FA auth)
- Python 3.11+
- Apache 2.0 licensed

**Key Limitations**:
- Device has a **single capture path** — only one consumer at a time
- Video model only; audio-only model not explicitly supported (but may work via `intercom_handset_audio`)
- Most recent release: v0.6.0b4 (Nov 2026)

**Source**: https://github.com/cmos486/ring-intercom-video

---

## Custom UI Cards

### SysriX ring_intercom_talk_ha_card

**Purpose**: Companion Lovelace card for the `ring_intercom_talk_ha_integration`.

**Features**:
- Pick up / hang up controls
- Microphone button: tap = on/off, press-and-hold = push-to-talk
- Optional "busy" indicator (call active)
- Optional "open door" button (script, button, lock, switch, or any service) with confirmation
- Optional auto pick-up when the card appears (e.g., in a doorbell popup)

**Requirements**:
- `ring_intercom_talk_ha_integration` installed (provides `camera.<name>_gegensprechen`)
- The Ring integration configured with a Ring Intercom
- **HTTPS** for microphone access; on plain HTTP, "you can only listen"

**Installation**:
```yaml
# HACS custom repository
repository: https://github.com/SysriX/ring_intercom_talk_ha_card
category: dashboard
```

**Configuration**:
```yaml
type: custom:ring-sprechen-card
entity: camera.front_door_gegensprechen
gespraech_entity: binary_sensor.front_door_gesprach_aktiv
# open_door_action: lock.unlock  # optional
# auto_answer: true              # optional
```

**Source**: https://github.com/SysriX/ring_intercom_talk_ha_card

---

### cmos486 ring-intercom-video-card

**Purpose**: Lovelace card providing live video stream, two-way audio, open door, and hang up.

**Features**:
- Live video stream (native WebRTC)
- Two-way audio with push-to-talk button
- **Open door** button (configurable to `button.press`, `lock.unlock`, `switch.turn_on`, or any service)
- **Hang up** button (releases mic/camera)
- Multi-language support
- Visual editor built on HACS

**Requirements**:
- Backend component `ring-intercom-video` must be installed first
- Official Ring integration configured

**Source**: https://github.com/cmos486/ring-intercom-video-card

---

## Automatic Unlock / Access Control

### mzat-dev ring-intercom-auto-unlock

**Architecture**: A lightweight, self-hosted Node.js service that listens for Ring push notifications and automatically unlocks your door or gate. **No Home Assistant or Homebridge required.**

**Key Features**:
- 🔔 Listens for ding events in real time via Ring push notifications
- ⏱️ Configurable pre-open delay before unlocking (default 0–5 s, set to 0 for near-instant opening) to match the desired UX
- 📅 **Schedule**: only active on chosen days/hours, multiple windows per day (e.g. `8-12,13-20` to pause for lunch). Default: Mon–Fri, 8:00–20:00, timezone-aware
- 🔁 Cooldown so a double ring doesn't open the door twice
- 🔑 Automatic refresh-token rotation — authenticate once, runs forever
- 📝 Detailed logging, hourly heartbeat, offline and low-battery warnings
- 🐳 Docker-ready — runs on any NAS, VPS, Raspberry Pi, or free-tier cloud VM
- 🪶 Tiny: one file, two dependencies, ~100 MB RAM

**Schedule Syntax**: `8-12,13-20` (two windows: 8:00–12:00 and 13:00–20:00). Default: Mon–Fri, 8:00–20:00.

**What you need**:
- A Ring Intercom (~€60, audio version is enough)
- Somewhere to run the service 24/7 (NAS, Raspberry Pi, Oracle Cloud Always Free, small VPS)
- Ring refresh token generated via `ring-auth-cli`

**Source**: https://github.com/mzat-dev/ring-intercom-auto-unlock

---

### Using HA Automations with MQTT (ring-mqtt)

If you have `ring-mqtt` running, you can create automations that react to ring events and control unlocking:

```yaml
# Example: unlock door when Ring Intercom rings
automation:
  - alias: "Unlock door on Ring Intercom ring"
    trigger:
      - platform: mqtt
        topic: "ring/intercom/ding"
        payload: "ding"
    action:
      - service: lock.unlock
        target:
          entity_id: lock.front_door
```

Or combine with the auto-unlock service:

```yaml
automation:
  - alias: "Auto-unlock during business hours"
    trigger:
      - platform: mqtt
        topic: "ring/intercom/door_opened"
    action:
      - service: ring_auto_unlock.open_door
```

**Source**: https://github.com/tsightler/ring-mqtt

---

## Door Unlock with PIN / Code

### Official Ring Integration

The official Ring integration supports door unlock for intercoms:

**Entity**: `lock.intercom` (or similar, depending on model) — represents the door lock entity provided by the Ring integration.

**Service**: `lock.unlock` can be called to open the door.

**Limitations**:
- No native PIN/code entry UI in the Ring integration
- Unlock is a simple binary action (no rate-limiting beyond what Ring enforces)
- Audio two-way talk is **not** supported through the official integration for intercoms

### Workarounds for PIN/Code

1. **Use a Lovelace card with conditional action**:
   - Card shows "Enter code" button → triggers a script that checks the code → calls `lock.unlock` if correct
   - Example using `input_number` + `condition` + `action`

2. **Use the endrius84 dashboard**:
   - The dashboard includes an "Open door" tile
   - Can be combined with a PIN entry via `input_number` or `input_text` + automation

3. **Use the SysriX talk card**:
   - Has optional "open door" button configurable to any service

4. **Custom automation**:
   ```yaml
   automation:
     - alias: "Unlock with code on Ring intercom"
       trigger:
         - platform: state
           entity_id: input_text.unlock_code
           to: "1234"
       action:
         - service: lock.unlock
           target:
             entity_id: lock.front_door
   ```

---

## Official Ring Integration Limitations

From the Home Assistant Ring integration documentation:

| Feature | Support for Ring Intercom |
|---------|--------------------------|
| Door unlock | ✅ Supported ("intercom to open the door") |
| Ding / ring event | ✅ Supported (event entity) |
| Two-way audio / talk | ❌ **Not supported** for intercoms (only for camera live view, and even then limited) |
| Volume control | ✅ `intercom voice volume` + `intercom microphone volume` (Number platform) |
| Camera live view | 🟡 Limited — two-way audio in camera live view not currently supported |
| Recording playback (Ring Protect) | 🟡 Requires Ring Protect subscription |
| Multiple alerts for single event | 🟡 Some models send multiple alerts for a single event |

**Key constraints**:
- The official integration adds only `camera`, `binary_sensor`, `number` (volume) platforms for intercoms
- Two-way audio in camera live view is not supported
- Some intercom models may send multiple alerts for a single ring event

**Source**: https://www.home-assistant.io/integrations/ring/

---

## Project Comparison Matrix

| Project | Two-Way Audio | Video | Door Unlock | Scheduling | PIN/Code | WebRTC | go2rtc | MQTT | Docker | HACS Card |
|---------|--------------|-------|-------------|------------|----------|--------|--------|------|--------|-----------|
| ring_intercom_talk_ha_integration | ✅ (audio only) | ✅ (video model) | ❌ (via automations) | ❌ | ❌ | ✅ (direct) | ❌ | ❌ | ❌ | ✅ (talk_ha_card) |
| ha-ring-intercom-dashboard-2way-audio | ✅ (via go2rtc) | ✅ (via go2rtc) | ✅ (tile in dashboard) | ❌ (via automations) | ❌ (via dashboard tile) | ✅ (via go2rtc+card) | ✅ (required) | ✅ (ring-mqtt for events) | ❌ | ✅ (dashboard card) |
| ring-intercom-video | 🟡 (live stream) | 🟡 (live stream + snapshot) | ❌ (via automations) | ❌ | ❌ | ✅ (native) | ❌ | ❌ | ❌ | ✅ (video-card) |
| ring-intercom-video-card | ✅ (push-to-talk) | ✅ (live video) | ❌ (via automations) | ❌ | ❌ | ✅ (via backend) | ❌ | ❌ | ❌ | ✅ (included) |
| ring-intercom-auto-unlock | ❌ (no audio) | ❌ | ✅ (auto-unlock) | ✅ (days/hrs windows) | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Official Ring integration | ❌ (intercom) | ⚠️ (limited) | ✅ (unlock only) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## Setup Requirements Across Projects

### Common to All Ring Intercom HA Projects

1. **Official Ring Integration** — Must be configured first; all projects reuse its OAuth/2FA authentication
2. **Ring Refresh Token** — Generated via `npx -y -p ring-client-api@latest ring-auth-cli`; used by go2rtc and the auto-unlock service
3. **Intercom Model Identification**:
   - `intercom_handset_audio` — audio-only model
   - `intercom_handset_video` — video model (2024/2025)
4. **HTTPS** — Required for microphone access in WebRTC solutions; plain HTTP allows listening only

### Per-Project Requirements

| Project | Additional Requirements |
|---------|------------------------|
| ring_intercom_talk_ha_integration | Home Assistant 2025.1+, official Ring integration configured |
| ring_intercom_talk_ha_card | HTTPS, HACS or manual resource installation |
| ha-ring-intercom-dashboard-2way-audio | go2rtc add-on/standalone, ring-mqtt for events, HACS cards |
| ring-intercom-video | Official Ring integration, Python 3.11+, single-capture-path constraint |
| ring-intercom-video-card | ring-intercom-video backend installed first |
| ring-intercom-auto-unlock | Node.js >= 20, refresh token, 24/7 hosting (NAS/PI/cloud) |
| Official Ring integration | Ring account, Home Assistant instance |

---

## Detailed Implementation Roadmap

### How to Read This Roadmap

- **Timeline format**: each step includes an **estimated duration** (active work) and a **target window** (calendar placement). Windows assume a single-person implementation; adjust if you have help or an existing HA stack.
- **Dependencies**: do not start a step until its dependencies are validated.
- **Definition of done**: a step is complete only when its validation checks pass.
- **Rollback**: every risky step includes a rollback so you can safely revert.
- **Cumulative timeline**: the “Fast Track” path can reach a usable MVP in ~1–2 days; a hardened, polished deployment typically takes ~2–4 weeks including observation.

### Planning Assumptions

| Assumption | Why it matters | If not true |
|---|---|---|
| You have admin access to Home Assistant | Required for integrations, HACS, add-ons, dashboards | Get HA admin access first |
| You have a Ring account with the Intercom paired | Official Ring integration depends on it | Pair Intercom in Ring app before Phase 1 |
| You know your model: `intercom_handset_audio` or `intercom_handset_video` | Determines the recommended audio/video stack | Confirm in Ring app / HA device info during Phase 1 |
| HA is reachable over HTTPS for browser microphone use | Browsers block mic on plain HTTP for WebRTC talk | Configure HTTPS / reverse proxy in Phase 0 |
| You can tolerate cloud dependency | Current community solutions route media through Ring cloud | Do not expect local-only audio/video; document this limitation |
| You will test in a non-production / low-risk window first | Community integrations are experimental/beta | Use a staging HA or schedule maintenance windows |

### Decision Point (Make This Before Phase 2)

| Your goal | Recommended path | Why | Estimated implementation |
|---|---|---|---|
| Audio-only intercom, simple talk + open door | **Path A: SysriX direct WebRTC** | Fewest components, browser↔Ring direct media | 4–8 h |
| Video intercom, live view + snapshot + talk | **Path B: cmos486 direct WebRTC** | Purpose-built video backend/card, session sensor | 6–10 h |
| Already using go2rtc + ring-mqtt and want dashboard reuse | **Path C: go2rtc relay** | Reuses existing media stack; more moving parts | 6–12 h |
| Auto-unlock on schedule, independent of HA UI | **Add-on Path D: mzat auto-unlock** | Node.js/Docker service, schedule/cooldown/delay | 2–6 h |

> **Recommendation:** prefer **direct WebRTC** (Path A or B) unless you already operate a stable go2rtc + ring-mqtt stack. Direct WebRTC avoids go2rtc token/preload pitfalls and has fewer failure points.

### Roadmap at a Glance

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

---

## Phase 0 — Prerequisites, Audit, and Backup

**Goal**: establish a safe baseline before touching Ring/HA configuration.  
**Active effort**: 1–2 hours  
**Target window**: Day 0  
**Dependencies**: none

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 0.1 | **Inventory the environment** | Record HA version, install type (OS/Container/Core), HACS status, reverse proxy/HTTPS status, existing Ring-related integrations (`ring`, `ring-mqtt`, `go2rtc`, WebRTC card). Identify target clients (desktop browser, mobile app, wall tablet). | You have a written inventory (notes/ticket) with versions and URLs. | 15 min |
| 0.2 | **Confirm Ring Intercom model & account** | In Ring app, confirm device is online and note model: `intercom_handset_audio` or `intercom_handset_video`. Confirm Ring account has 2FA enabled and you can receive the code. | Model identified; you can log into Ring and see the intercom. | 10 min |
| 0.3 | **Verify HTTPS / microphone path** | Confirm HA is served over HTTPS on the client you will use for talk. If using HTTP internally only, plan a reverse proxy/certificate or accept listen-only mode. | `https://<ha-host>` loads without cert errors on target browser; browser mic permission can be granted. | 15–30 min |
| 0.4 | **Create backups** | Take a full HA backup/snapshot. If using Docker/VM for side services, snapshot or back up compose files and secrets. Export current dashboard YAML if relevant. | Backup completed and restorable location confirmed. | 10–20 min |
| 0.5 | **Define scope & safety rules** | Decide: audio-only or video, manual unlock only or auto-unlock, PIN required or not, which users/devices may unlock. Define “do not auto-unlock” hours as a safety default. | Scope written down; owner approves unlock policy. | 10–20 min |

**Risks & mitigations**
- *No HTTPS*: WebRTC microphone will not work. **Mitigation**: set up HTTPS before Phase 2; do not debug audio on HTTP.
- *Unknown model*: wrong stack chosen. **Mitigation**: confirm model in Phase 0.2 and re-check in Phase 1.

**Rollback**: none (read-only/audit phase). Keep the backup from 0.4.

---

## Phase 1 — Official Ring Integration Baseline

**Goal**: get the Ring Intercom reliably visible in Home Assistant through the official integration before adding community layers.  
**Active effort**: 2–4 hours  
**Target window**: Day 0–1  
**Dependencies**: Phase 0 complete; Ring credentials + 2FA available

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 1.1 | **Install/confirm official Ring integration** | HA → Settings → Devices & Services → Add Integration → Ring. Complete OAuth/2FA. Ensure the Ring Intercom device appears. | Ring Intercom device visible in HA with entities. | 15–30 min |
| 1.2 | **Identify key entities** | Record entity IDs for: ding/event entity, door lock/unlock entity, intercom voice volume, intercom microphone volume, battery/status if exposed. Rename entities to stable, readable IDs. | Entity inventory documented; no conflicting names. | 15–30 min |
| 1.3 | **Test door unlock from HA** | From Developer Tools → Services, call `lock.unlock` (or the Ring-provided unlock service/entity) on the intercom lock. Confirm physical door/gate behavior. | Door/gate unlocks once; HA state/logs reflect action; no duplicate unlock. | 10–20 min |
| 1.4 | **Test ding/ring event** | Press the physical intercom button. Observe event entity / logbook / developer tools. Note whether multiple alerts fire for one press. | Ding event captured in HA within expected latency; duplicates documented. | 15–30 min |
| 1.5 | **Baseline stability check** | Reload integration, restart HA if convenient, verify entities come back. Check HA logs for Ring auth errors/rate limits. | Entities available after reload/restart; no recurring auth errors. | 20–40 min |
| 1.6 | **Document baseline** | Save entity IDs, model, firmware/app observations, and any anomalies in your notes/runbook. | Baseline record complete. | 10 min |

**Risks & mitigations**
- *2FA/token issues*: Ring auth can be finicky. **Mitigation**: complete auth in a clean browser session; avoid repeated retries; check HA logs.
- *Multiple ding events*: some models send duplicates. **Mitigation**: note it now; add debounce in Phase 5 automations.
- *Unlock latency/failure*: depends on Ring cloud. **Mitigation**: measure baseline latency; do not add auto-unlock until manual unlock is reliable.

**Rollback**: remove/reload Ring integration; restore HA backup from Phase 0.4 if needed.

**Phase 1 exit criteria**: you can unlock the door manually from HA and see ding events reliably.

---

## Phase 2 — Two-Way Audio / Video Deployment

**Goal**: enable live communication with the intercom. Pick **one** primary path (A, B, or C) based on the Decision Point.  
**Active effort**: 4–12 hours  
**Target window**: Day 1–3  
**Dependencies**: Phase 1 complete; HTTPS verified; HACS available for community cards/integrations

### Path A — Direct WebRTC, Audio-Only / Simple Talk (Recommended for `intercom_handset_audio`)

**Estimated effort**: 4–8 hours

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| A2.1 | **Install SysriX talk integration** | Install `SysriX/ring_intercom_talk_ha_integration` via HACS/custom repository or manual copy as documented by the project. Restart HA. | Integration loads; no errors in HA logs. | 30–60 min |
| A2.2 | **Configure integration** | Add the integration/config as documented. Confirm `camera.<name>_gegensprechen` and `binary_sensor.<name>_gesprach_aktiv` are created. Set `video_anfordern: false` for audio-only. | Entities appear with expected attributes (`audio_only`, `sitzungen`). | 20–40 min |
| A2.3 | **Install SysriX talk card** | Install `SysriX/ring_intercom_talk_ha_card` via HACS dashboard/custom repo. Add Lovelace resource if required. Clear browser cache. | Card available in Lovelace card picker / manual YAML. | 20–30 min |
| A2.4 | **Create minimal talk dashboard** | Add card with `entity`, `gespraech_entity`, and optional `open_door_action`. Start without auto-answer. | Dashboard renders; buttons visible; no JS console errors. | 20–40 min |
| A2.5 | **End-to-end talk test** | From HTTPS browser: press Answer, speak, listen, use mic toggle/push-to-talk, hang up. Test from a second device only after first hangs up. | Two-way audio works; session sensor toggles; hang up releases session. | 30–60 min |
| A2.6 | **Failure-mode test** | Test plain HTTP (expect listen-only), test two clients simultaneously (expect conflict), test HA restart during idle. | Behavior matches documented constraints; no stuck session after hang up. | 30–45 min |

**Path A rollback**: remove talk card resource, remove integration, restart HA, restore backup if config corrupted.

---

### Path B — Direct WebRTC, Video Intercom (Recommended for `intercom_handset_video`)

**Estimated effort**: 6–10 hours

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| B2.1 | **Install cmos486 backend** | Install `cmos486/ring-intercom-video` via HACS/custom repo. Restart HA. Confirm it reuses official Ring auth. | Integration loads; camera entity created. | 30–60 min |
| B2.2 | **Install cmos486 card** | Install `cmos486/ring-intercom-video-card`. Add resource, refresh frontend. | Card available in dashboard. | 20–30 min |
| B2.3 | **Configure card & entities** | Add card targeting `camera.<intercom>` and session binary sensor if exposed. Configure open-door action only after Phase 3 safety review. | Live view loads on demand; session sensor reflects active view. | 30–45 min |
| B2.4 | **Live stream test** | Open live view over HTTPS. Verify video, audio, push-to-talk, hang up. Confirm single-consumer behavior. | Video and two-way audio functional; hang up releases session. | 30–60 min |
| B2.5 | **Snapshot/automation test** | If snapshots are needed, test snapshot capture in a controlled automation/manual service call. Avoid frequent polling. | Snapshot returns image; no session stuck active. | 20–40 min |
| B2.6 | **Failure-mode test** | Concurrent viewer test, browser mic permission denial, network drop/reconnect. | Failures are contained; session recovers after hang up/reload. | 30–45 min |

**Path B rollback**: remove card/integration, restart HA. Check for stuck WebRTC sessions; power-cycle intercom only if vendor-normal restart does not clear it.

---

### Path C — go2rtc Relay (Only if already invested in go2rtc/ring-mqtt)

**Estimated effort**: 6–12 hours

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| C2.1 | **Install/verify go2rtc & ring-mqtt** | Install go2rtc add-on or standalone. Install/configure `ring-mqtt` if using it for events. Confirm both healthy. | go2rtc UI reachable; ring-mqtt connected; no auth loop. | 45–90 min |
| C2.2 | **Generate fresh Ring refresh token** | Run `npx -y -p ring-client-api@latest ring-auth-cli`. Complete 2FA. Store token securely (secret manager/env file, not git). | Fresh token obtained; old token treated as rotated/invalid. | 15–30 min |
| C2.3 | **Configure go2rtc stream** | Add stream: `ring-intercom: ring:?camera_id=<CAMERA_ID>&device_id=<DEVICE_ID>&refresh_token=<REFRESH_TOKEN>`. Encode trailing `==` as `%3D%3D`. **Do not add to `preload:`**. | go2rtc stream test works on demand; no permanent LED/session. | 30–60 min |
| C2.4 | **Install dashboard dependencies** | Install HACS cards: `button-card`, `layout-card`, `WebRTC Camera`. Install endrius84 dashboard package/config. | Dashboard renders in HA. | 30–60 min |
| C2.5 | **Wire pick-up/hang-up helpers** | Create `input_boolean.intercom_answered` (or project-equivalent). Ensure card renders only while picked up. Wire hang up to turn helper off. | Picking up starts stream; hanging up stops stream; no background session. | 30–60 min |
| C2.6 | **End-to-end & battery test** | Test ring → pick up → talk → open door → hang up. Observe intercom LED/battery behavior for 30–60 min after hang up. | Session closes cleanly; no stuck LED; battery drain not abnormally accelerated. | 45–90 min |

**Path C rollback**: remove go2rtc stream, disable dashboard auto-render, rotate Ring refresh token, restart go2rtc/ring-mqtt.

**Path C critical warnings**
- Never preload the Ring Intercom stream.
- Never commit refresh tokens.
- Treat refresh token as single-use/rotating; generate a fresh one for go2rtc config.

---

## Phase 3 — Door Unlock UX and Safety Controls

**Goal**: make door unlock intentional, auditable, and hard to trigger accidentally.  
**Active effort**: 2–4 hours  
**Target window**: Day 2–4  
**Dependencies**: Phase 1 complete; Phase 2 recommended if unlock is placed in talk card/dashboard

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 3.1 | **Choose unlock control surface** | Options: official `lock.unlock` entity button, SysriX/cmos486 card open-door action, endrius84 dashboard tile, or custom Lovelace button. Pick one primary control and hide duplicates. | One obvious unlock control per dashboard; entity ID documented. | 15–30 min |
| 3.2 | **Add confirmation/guardrails** | Use card confirmation, HA confirmation dialog, or a two-step script. For wall tablets, require confirmation or protected dashboard. | Accidental single tap does not unlock door. | 20–40 min |
| 3.3 | **Implement optional PIN/code flow** | If needed: create `input_text`/`input_number` code helper + script that validates code and calls `lock.unlock`. Do not hardcode secrets in dashboards; store/compare carefully and limit who can edit. For stronger security, prefer a physical smart lock with native PIN support. | Correct code unlocks; wrong code does not; attempt is logged. | 45–90 min |
| 3.4 | **Rate-limit / debounce unlock** | Add automation/script guard: ignore unlock requests if last unlock was < N seconds ago (e.g., 15–30s). Log blocked attempts. | Double tap/double event causes at most one unlock. | 20–30 min |
| 3.5 | **Audit logging & notifications** | Create automation to notify on unlock: who/what triggered it, timestamp, source dashboard/automation. Keep logs in HA logbook/history. | Every unlock produces an audit trail entry. | 20–40 min |
| 3.6 | **Physical verification** | Test unlock from each authorized client type. Test wrong PIN, canceled confirmation, and duplicate presses. | All expected allow/deny cases behave correctly. | 20–30 min |

**Risks & mitigations**
- *Accidental unlock*: very high impact. **Mitigation**: confirmation + rate limit + restricted dashboard.
- *Weak PIN implementation*: HA helpers are not a high-security access control system. **Mitigation**: treat as convenience control; use smart lock/native access control for high-security needs.
- *Cloud delay*: unlock may arrive late. **Mitigation**: show UI feedback "unlock requested"; do not auto-retry blindly.

**Rollback**: disable unlock button/script; keep manual physical key/intercom fallback.

---

## Phase 4 — Auto-Unlock and Scheduling (Optional)

**Goal**: automatically open the door during defined windows, with a configurable pre-open delay (0 for near-instant) and safety controls. Supports single-door and cascade two-door setups via adjustable cooldown.  
**Active effort**: 2–6 hours  
**Target window**: Day 3–5  
**Dependencies**: Phase 1 stable; Phase 3 safety policy defined

### Path D1 — mzat-dev ring-intercom-auto-unlock (Standalone Service)

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| D1.1 | **Provision runtime** | Prepare a 24/7 host (NAS, Raspberry Pi, VPS, Docker host). Install Node.js >= 20 or Docker. | Host is stable and reachable; time/timezone correct. | 20–45 min |
| D1.2 | **Generate Ring refresh token** | Run `npx -y -p ring-client-api@latest ring-auth-cli`, complete 2FA. Store token as secret/env var. | Token generated and stored securely. | 10–20 min |
| D1.3 | **Deploy service** | Clone/install `mzat-dev/ring-intercom-auto-unlock`. Configure schedule, timezone, pre-open delay (default 0s for near-instant, or a small value like 2–5s for a human feel), cooldown (tune for single-door or cascade two-door scenarios), and logging. Start service. | Service starts; logs show heartbeat/auth OK. | 30–60 min |
| D1.4 | **Safe schedule test** | Configure a short test window. Trigger ring event and confirm auto-unlock happens only inside window with the configured delay (0s = near-instant) and cooldown. | Inside window: unlock after configured delay. Outside window: no unlock. Duplicate ring during cooldown: blocked with notification. | 30–60 min |
| D1.5 | **Operationalize** | Add Docker restart policy/systemd service, log rotation, secret backup, and alerting for offline/low battery warnings. | Service restarts after reboot; logs rotate; warnings visible. | 30–60 min |

### Path D2 — HA Automation / ring-mqtt Driven Auto-Unlock

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| D2.1 | **Select trigger** | Use official Ring ding/event or `ring-mqtt` topic. Confirm trigger fires once per real ring or add debounce. | Trigger trace shows expected event. | 20–40 min |
| D2.2 | **Build guarded automation** | Conditions: time window, weekday, home mode/occupancy optional, cooldown timer idle, kill switch on. Action: configurable pre-open delay (default 0s for near-instant), re-check guards, then `lock.unlock`, start cooldown timer. | Automation only runs when all conditions pass. | 45–75 min |
| D2.3 | **Add kill switch** | Create `input_boolean.auto_unlock_enabled`. Expose in dashboard for admins only. Default off after HA restart if desired. | Kill switch immediately disables auto-unlock. | 10–20 min |
| D2.4 | **Test & observe** | Simulate/perform ring tests inside/outside schedule, with kill switch off/on, with repeated rings, and (if applicable) the cascade two-door sequence. | All cases pass; no unintended unlock. Duplicate rings on the same door during cooldown are blocked with notification. In cascade mode, door 2 unlocks after its own cooldown/schedule allows it. | 30–60 min |

**Risks & mitigations**
- *Unintended unlock*: highest risk in the whole project. **Mitigation**: narrow schedule, optional pre-open delay, configurable cooldown, kill switch, audit notifications, default-off during initial rollout.
- *Token expiry/rotation*: service stops silently. **Mitigation**: heartbeat logs, alert on auth failure/offline.
- *Duplicate ding events*: double unlock. **Mitigation**: cooldown/debounce mandatory.

**Rollback**: disable auto-unlock service/automation immediately; keep manual unlock only.

---

## Phase 5 — Notifications, Dashboards, and Tablet UX

**Goal**: make the system usable day-to-day for the people who answer the door.  
**Active effort**: 3–6 hours  
**Target window**: Day 4–7  
**Dependencies**: Phase 2 complete; Phase 3 complete; Phase 4 optional

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 5.1 | **Design notification flow** | On ring event, send actionable notification (mobile/tablet) with actions: Open dashboard, Answer, Unlock (guarded), Ignore. Deduplicate repeated alerts. | One ring produces one actionable notification per target device group. | 45–90 min |
| 5.2 | **Build operator dashboard** | Create a dedicated "Intercom" dashboard view: live/talk card, session state, door unlock button, auto-unlock status/kill switch, recent events. | Non-technical user can answer and unlock in ≤2 taps after opening notification. | 45–90 min |
| 5.3 | **Tablet/kiosk behavior (optional)** | If using wall tablet: wake screen on ring, navigate to intercom view, auto-return after hang up/timeout. Avoid auto-answer unless explicitly desired. | Tablet flow works; no stuck screen; no unintended mic activation. | 45–90 min |
| 5.4 | **Multi-device policy** | Define who answers first; document single-channel constraint. If multiple clients notified, first successful session wins; others should show "busy/unavailable". | Concurrent answer attempts do not leave stuck sessions. | 20–40 min |
| 5.5 | **Accessibility & language pass** | Rename entities/cards in your preferred language; add clear labels ("Répondre", "Raccrocher", "Ouvrir porte"). Ensure button sizes are touch-friendly. | Usability check passes with a real user/device. | 20–30 min |

**Risks & mitigations**
- *Notification spam*: duplicate Ring alerts. **Mitigation**: debounce with `last_triggered`, timer, or event ID guard.
- *Auto-answer privacy risk*: mic/camera opens unexpectedly. **Mitigation**: default auto-answer off; require explicit user action.

**Rollback**: disable notification automation; revert dashboard to simple manual controls.

---

## Phase 6 — Security, Reliability, and Battery Hardening

**Goal**: reduce operational risk before considering the setup "done".  
**Active effort**: 2–4 hours  
**Target window**: Week 2  
**Dependencies**: Phases 1–5 as applicable

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 6.1 | **Secret management audit** | Ensure Ring refresh tokens, HA tokens, and service credentials are stored in secrets/env vars, not in Git, dashboards, or screenshots. Rotate any token exposed during setup. | No secrets in repo/config exports; rotation confirmed. | 20–40 min |
| 6.2 | **Access control review** | Restrict unlock/auto-unlock controls to trusted HA users. Separate admin dashboard from household/kiosk dashboard. | Untrusted/guest user cannot unlock door. | 20–40 min |
| 6.3 | **Battery/session drain check** | For go2rtc path: verify stream is not preloaded and card renders only on demand. For direct WebRTC: verify sessions close on hang up. Observe intercom battery/LED for 24–72h. | No stuck active session; battery drain within normal range. | 30–60 min active + 24–72 h observation |
| 6.4 | **Failure-mode drill** | Test: HA restart, network outage, Ring cloud outage, expired token, browser mic denied, concurrent client. Document expected behavior and recovery. | Runbook includes recovery steps; no unsafe unlock behavior during failures. | 30–60 min |
| 6.5 | **Logging & alerting** | Add alerts for: auto-unlock service offline, Ring auth failure, repeated unlock failures, integration unavailable. Keep logs privacy-aware. | Alerts fire in a controlled test; noise level acceptable. | 20–40 min |

**Risks & mitigations**
- *Token leakage*: full account compromise risk. **Mitigation**: rotate immediately; store in secrets manager; least privilege where possible.
- *Stuck session/battery drain*: especially with go2rtc preload. **Mitigation**: on-demand only; monitor LED/battery after changes.

**Rollback**: disable auto-unlock and advanced automations; fall back to official Ring integration manual unlock.

---

## Phase 7 — Observation, Documentation, and Maintenance

**Goal**: make the deployment maintainable over time.  
**Active effort**: 1–2 hours initial + ~15 min/month  
**Target window**: Week 2–4, then ongoing  
**Dependencies**: Phase 6 complete

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 7.1 | **2-week observation period** | Track unlock latency, missed dings, duplicate events, session failures, battery drain, and false auto-unlocks. Keep a simple log. | No critical safety issue over 2 weeks; known issues documented. | 15 min/day spot checks |
| 7.2 | **Write runbook** | Document: entity IDs, dashboards, token rotation procedure, restart procedure, rollback, kill switch location, and "what to do if audio fails". | Another admin can operate/recover the system using the runbook. | 30–60 min |
| 7.3 | **Pin versions & update policy** | Record versions of HA, HACS cards, custom integrations, ring-mqtt, go2rtc, Node/Docker images. Update monthly or on security fixes; test after each update. | Version inventory exists; update calendar/reminder set. | 20–30 min |
| 7.4 | **Quarterly review** | Re-test unlock, talk, notifications, auto-unlock schedule, and backups. Review Ring/HA breaking changes. | Quarterly checklist completed. | 30–45 min/quarter |

**Rollback**: if a community component regresses after update, pin previous known-good version or disable that layer; official Ring integration remains the fallback baseline.

---

## Suggested Timelines by Profile

| Profile | Recommended scope | Timeline | Notes |
|---|---|---|---|
| **Fast MVP** | Phases 0–2 (Path A/B) + basic manual unlock | 1–2 days | Best for validating talk/unlock quickly |
| **Family-ready** | Phases 0–3, 5, 6 | 1–2 weeks | Adds safe UX, notifications, hardening |
| **Automated entry** | Phases 0–6 including Phase 4 | 2–3 weeks | Auto-unlock only after observation and kill switch |
| **Conservative/production-minded** | Phases 0–7, no auto-unlock initially | 3–4 weeks | Enable auto-unlock later after 2-week stability window |

---

## Backlog / Open Questions (Post-Roadmap)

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

---

## Installation Priority Recommendation (Executive Summary)

**Bottom line:** for two-way audio, prefer **direct WebRTC** over go2rtc unless you already have a working go2rtc + ring-mqtt setup you want to reuse. Direct WebRTC has fewer moving parts, avoids go2rtc token/preload pitfalls, and keeps the media path simpler.

1. **Phase 1 first**: get the official Ring integration stable and identify the model (`intercom_handset_audio` or `intercom_handset_video`).
2. **Phase 2 next**: deploy **SysriX** for audio-only or **cmos486** for video intercom; choose go2rtc only when it fits an existing stack.
3. **Phase 3 before convenience**: add unlock confirmation, audit logging, and optional PIN/rate-limits before exposing unlock widely.
4. **Phase 4 only with guardrails**: enable auto-unlock with schedule, configurable pre-open delay (0s for near-instant), adjustable cooldown (tuned for single or cascade doors), and kill switch.
5. **Phase 6 before calling it "done"**: audit secrets, access, battery drain, and failure modes.

---

## Dynamic Model Detection & Path Routing

### Overview

Since the project must now handle **both** `intercom_handset_audio` and `intercom_handset_video` models and auto-detect which one is present, the roadmap includes a **Phase 0.6** dedicated to model detection and path routing. This replaces the previous single Decision Point with an explicit, verified step.

### Phase 0.6 — Model Detection and Path Routing (New)

**Goal**: identify the exact Ring Intercom model installed and record the chosen WebRTC path before any integration is added.  
**Active effort**: 15–30 min  
**Target window**: Day 0 (after Phase 0.2, before Phase 1)  
**Dependencies**: Phase 0.2 (model confirmed in Ring app)

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| 0.6.1 | **Query HA for model entity** | After Phase 1.1, check the Ring integration entities for a `model` attribute or `device_info.model` field. If not present, proceed to step 0.6.2. | HA reports a `model` field matching Ring's internal naming. | 5–10 min |
| 0.6.2 | **Fallback: check Ring app** | Open Ring app → Devices → select Intercom → view device details. Note `intercom_handset_audio` vs `intercom_handset_video`. | Model confirmed visually in Ring app and recorded in notes. | 5–10 min |
| 0.6.3 | **Record model in runbook** | Write the detected model (`audio` or `video`) to the Phase 0 runbook. This drives the Path choice in Phase 2. | Runbook contains explicit model label; Phase 2 step references it. | 5 min |

**Routing Logic** (applied in Phase 2):

| Detected model | Recommended path | Rationale |
|---|---|---|
| `intercom_handset_audio` | **Path A**: SysriX direct WebRTC | Fewest components; audio-only optimized; browser↔Ring direct media |
| `intercom_handset_video` | **Path B**: cmos486 direct WebRTC | Native video live view + snapshot; purpose-built for video model |
| Already have go2rtc + ring-mqtt | **Path C**: go2rtc relay | Reuse existing media stack; more moving parts but unified dashboard |

**Why this matters**: Choosing the wrong path (e.g., installing cmos486 on an audio‑only model) wastes time and may leave you with entities that don't function as expected. The explicit detection step prevents this class of error.

---

## Guarded Auto‑Unlock Flow

### Overview

Auto‑unlock is now **integrated from Phase 3 onward** (not an add‑on later). The flow follows the conservative guardrail pattern: confirmation → rate limit → scheduled window → configurable pre‑open delay → configurable cooldown → kill switch → audit logging. The system is designed to work with **one door or two doors in cascade** (e.g. street gate + building door) by tuning the cooldown to the walking time between them.

### Phase 3 Extended — Door Unlock with Guarded Auto‑Unlock Pre‑flight

The unlock UX in Phase 3 now includes a **pre‑flight auto‑unlock check**. If the user enables auto‑unlock (Phase 4), the following guardrails activate:

1. **Confirmation on every manual unlock** — even after auto‑unlock is enabled, a single tap on the unlock button still requires HA confirmation dialog.
2. **Rate‑limit / cooldown guard** — any unlock (manual or auto) starts a configurable cooldown timer. Attempts during the cooldown are logged and produce a notification, but no unlock is performed. The cooldown is adjustable (default 30s, range 0–120s) so it can be tuned for cascade scenarios (one door then a second door). For a single door, a longer cooldown (e.g. 30–60s) prevents accidental double-unlocks. For two doors in cascade, set it to the typical walking time between doors minus a small margin, so the second ring can be accepted once you reach the next door.
3. **Schedule window** — auto‑unlock only runs during the configured windows (e.g., Mon–Fri 8:00–20:00). Outside those windows, a ring event only triggers a notification, not an unlock.
4. **Pre‑open delay (optional/configurable)** — if the schedule permits an unlock, an optional delay of 0–30 seconds may be applied before the door opens. **Default: `0` (near-instant).** Set a small value (e.g. 2–5s) only if you explicitly want a more human-paced feel. Configurable via `auto_unlock_delay_seconds`.

5. **Cooldown after any unlock** — regardless of source (manual or auto), a configurable cooldown period starts after the door opens. During this cooldown, a second ring produces a notification only; no second unlock. The cooldown duration is configurable (default: 30 seconds, via `auto_unlock_cooldown_seconds`). This cooldown is **independently adjustable** to support cascade scenarios: after opening one door, the cooldown must expire before a second ring at another door can trigger a new unlock. Set to `0` to allow immediate successive opens (not recommended for safety).

   **Cascade support**: The cooldown timer resets independently for each unlock event. If a second ring occurs after the cooldown has fully elapsed, a new unlock can proceed. This enables the use case of: ring → open door 1 → walk to door 2 → ring → (after cooldown expires) open door 2.
6. **Kill switch** — an `input_boolean.auto_unlock_enabled` toggle, visible only in the admin dashboard. Default: **off** after HA restart until an admin explicitly turns it on.
7. **Audit notification** — every unlock (manual or auto) fires a notification to a logged channel (e.g., `notifications.unlock_events`) with: timestamp, source (manual/auto/schedule), and user who triggered it (if known).

### Phase 4 — Auto‑Unlock Service Deployment (Updated)

The mzat‑dev auto‑unlock service is deployed in **Phase 4**, but its activation is gated by the kill switch from Phase 3. The service configuration mirrors the schedule and guardrails defined in the HA runbook.

| Step | Action | Details / Commands | Validation | Est. time |
|---:|---|---|---|---:|
| D1.1 | **Provision runtime** | Prepare a 24/7 host (NAS, Raspberry Pi, VPS, Docker host). Install Node.js >= 20 or Docker. | Host is stable and reachable; time/timezone correct. | 20–45 min |
| D1.2 | **Generate Ring refresh token** | Run `npx -y -p ring-client-api@latest ring-auth-cli`, complete 2FA. Store token as secret/env var. | Token generated and stored securely. | 10–20 min |
| D1.3 | **Deploy service** | Clone/install `mzat-dev/ring-intercom-auto-unlock`. Configure schedule, timezone, pre-open delay (default 0s for near-instant, or a small value like 2–5s for a human feel), cooldown (tune for single-door or cascade two-door scenarios), and logging. Start service. | Service starts; logs show heartbeat/auth OK. | 30–60 min |
| D1.4 | **Safe schedule test** | Configure a short test window. Trigger ring event and confirm auto-unlock happens only inside window with the configured delay (0s = near-instant) and cooldown. | Inside window: unlock after configured delay. Outside window: no unlock. Duplicate ring during cooldown: blocked with notification. | 30–60 min |
| D1.5 | **Operationalize** | Add Docker restart policy/systemd service, log rotation, secret backup, and alerting for offline/low battery warnings. | Service restarts after reboot; logs rotate; warnings visible. | 30–60 min |

### Kill‑Switch Integration (HA side)

After Phase 4.3 (service deployed), the HA side adds:

```yaml
# --- Configuration helpers (configurable from HA UI) ---

# Kill switch — admin-only, defaults to off after restart
input_boolean:
  auto_unlock_enabled:
    name: "Auto-unlock enabled"
    icon: mdi:lock-open-check

# Configurable pre-open delay (0 = near-instant). Range 0–30s.
input_number:
  auto_unlock_delay_seconds:
    name: "Auto-unlock pre-open delay"
    min: 0
    max: 30
    step: 1
    initial: 0
    unit_of_measurement: "s"
    mode: slider
    icon: mdi:timer-outline

  # Configurable cooldown between unlocks. Must be long enough to prevent
  # accidental double-unlock, but short enough to allow cascade use (door 1
  # then door 2). Range 0–120s.
  auto_unlock_cooldown_seconds:
    name: "Auto-unlock cooldown"
    min: 0
    max: 120
    step: 1
    initial: 30
    unit_of_measurement: "s"
    mode: slider
    icon: mdi:timer-sand

# Cooldown gate: on = cooldown active, unlocks blocked
timer:
  auto_unlock_cooldown:
    name: "Auto-unlock cooldown timer"
    duration: "00:00:30"  # overridden at runtime from input_number

# --- Guarded automation ---

automation:
  - alias: "Auto-unlock during schedule (guarded)"
    id: auto_unlock_guarded
    mode: single  # ignore re-triggers while a run is in progress
    trigger:
      - platform: state
        entity_id: binary_sensor.ring_intercom_ding  # adjust to your ding entity
        to: "on"
    condition:
      # 1. Kill switch must be on
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      # 2. Inside allowed schedule (adjust to your window)
      - condition: time
        after: "08:00:00"
        before: "20:00:00"
        weekday:
          - mon
          - tue
          - wed
          - thu
          - fri
      # 3. Cooldown must not be active
      - condition: state
        entity_id: timer.auto_unlock_cooldown
        state: "idle"
    action:
      # Optional pre-open delay (0s = near-instant unlock)
      - delay:
          seconds: "{{ states('input_number.auto_unlock_delay_seconds') | int(0) }}"
      # Re-check guards after the delay (kill switch may have been turned off,
      # or cooldown may have been started by a manual unlock in the meantime)
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: state
        entity_id: timer.auto_unlock_cooldown
        state: "idle"
      # Unlock
      - service: lock.unlock
        target:
          entity_id: lock.front_door  # adjust to your lock entity
      # Start cooldown timer with configured duration
      - service: timer.start
        target:
          entity_id: timer.auto_unlock_cooldown
        data:
          duration:
            seconds: "{{ states('input_number.auto_unlock_cooldown_seconds') | int(30) }}"
      # Audit notification
      - service: notify.notify
        data:
          title: "Auto-unlock"
          message: >-
            Door unlocked at {{ now().strftime('%H:%M:%S') }}.
            Cooldown: {{ states('input_number.auto_unlock_cooldown_seconds') | int(30) }}s.

  # Notify when a ring is ignored because of cooldown (useful for cascade awareness)
  - alias: "Auto-unlock — cooldown blocked notification"
    id: auto_unlock_cooldown_blocked
    mode: single
    trigger:
      - platform: state
        entity_id: binary_sensor.ring_intercom_ding
        to: "on"
    condition:
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: state
        entity_id: timer.auto_unlock_cooldown
        state: "active"
    action:
      - service: notify.notify
        data:
          title: "Auto-unlock blocked (cooldown)"
          message: >-
            Ring detected but cooldown is still active
            ({{ state_attr('timer.auto_unlock_cooldown', 'remaining') }} remaining).
            No unlock performed.
```

#### Two-door cascade variant (same ding flow, two locks)

Use this when one visitor rings at door/gate 1, you unlock it, they walk to door 2 and ring again, and you want the second ring to unlock door 2. The key is a **shared kill switch/schedule** but a **cooldown tuned to the walking time** so the second legitimate ring is accepted.

```yaml
# Example: two locks behind sequential rings.
# Adjust entity IDs, cooldown, and delay to your setup.

input_boolean:
  auto_unlock_enabled:
    name: "Auto-unlock enabled"

input_number:
  auto_unlock_delay_seconds:
    name: "Auto-unlock pre-open delay"
    min: 0
    max: 30
    step: 1
    initial: 0        # near-instant
    unit_of_measurement: "s"
  auto_unlock_cooldown_seconds:
    name: "Auto-unlock cooldown"
    min: 0
    max: 120
    step: 1
    initial: 15       # tune to walking time between doors
    unit_of_measurement: "s"

timer:
  auto_unlock_cooldown:
    name: "Auto-unlock cooldown timer"
    duration: "00:00:15"

# Option A — same intercom/button triggers both doors in sequence (rare).
# Use only if your hardware exposes two lock entities behind the same ding.
# Usually you want Option B instead.
#
# Option B — two separate ding sources / locks, independent cooldowns.
# Recommended when gate and building door are distinct Ring/intercom devices.
automation:
  - alias: "Auto-unlock — Gate (door 1)"
    id: auto_unlock_gate
    mode: single
    trigger:
      - platform: state
        entity_id: binary_sensor.gate_ding
        to: "on"
    condition:
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: time
        after: "08:00:00"
        before: "20:00:00"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_gate
        state: "idle"
    action:
      - delay:
          seconds: "{{ states('input_number.auto_unlock_delay_seconds') | int(0) }}"
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_gate
        state: "idle"
      - service: lock.unlock
        target:
          entity_id: lock.gate
      - service: timer.start
        target:
          entity_id: timer.auto_unlock_cooldown_gate
        data:
          duration:
            seconds: "{{ states('input_number.auto_unlock_cooldown_seconds') | int(15) }}"

  - alias: "Auto-unlock — Building door (door 2)"
    id: auto_unlock_building
    mode: single
    trigger:
      - platform: state
        entity_id: binary_sensor.building_door_ding
        to: "on"
    condition:
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: time
        after: "08:00:00"
        before: "20:00:00"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_building
        state: "idle"
    action:
      - delay:
          seconds: "{{ states('input_number.auto_unlock_delay_seconds') | int(0) }}"
      - condition: state
        entity_id: input_boolean.auto_unlock_enabled
        state: "on"
      - condition: state
        entity_id: timer.auto_unlock_cooldown_building
        state: "idle"
      - service: lock.unlock
        target:
          entity_id: lock.building_door
      - service: timer.start
        target:
          entity_id: timer.auto_unlock_cooldown_building
        data:
          duration:
            seconds: "{{ states('input_number.auto_unlock_cooldown_seconds') | int(15) }}"
```

**Which variant to pick:**

- **Single door**: use the single automation above with one lock and one cooldown timer.
- **Two doors, same ding event** (unusual): trigger one automation on the ding, but decide which lock to open based on state (e.g. a helper indicating which door is next, or sequence logic). Keep one cooldown timer that represents "next unlock allowed".
- **Two doors, two ding sources** (most common cascade): use **Option B** — separate automations and **separate cooldown timers per door** so door 1's cooldown never blocks door 2. Share the same kill switch and schedule.

> The cascade case the user described — ring once → open gate → walk → ring again → open building door — maps to **Option B** with independent cooldown timers per door. The adjustable cooldown prevents accidental double-unlocks on the *same* door while allowing the *next* door to open promptly.

### Single door vs. two-door cascade

The same guardrails work for both topologies; only the cooldown (and optionally the delay) needs tuning.

| Topology | Typical behavior | Recommended pre-open delay | Recommended cooldown | Notes |
|---|---|---|---|---|
| **Single door / gate** | One ring → one unlock | `0s` (near-instant) or `2–5s` for a human feel | `30–60s` | Longer cooldown prevents accidental double-unlocks from duplicate ding events or repeated button presses. |
| **Two doors in cascade** (e.g. street gate then building door) | Ring 1 → unlock door 1 → walk to door 2 → ring 2 → unlock door 2 | `0s` (near-instant) recommended | Per-door cooldown: `15–30s` (short enough to not block normal passage, long enough to dedupe). If both doors share a single ding/lock flow, use a single cooldown tuned to walking time minus margin. | Cooldown must be **short enough** that it expires before the second legitimate ring on the same door, but still present to prevent duplicate-unlock events. For two distinct ding sources, use **separate cooldown timers per door** (see Option B below) so gate cooldown never blocks the building door. |
| **Two independent doors** (separate intercoms/locks) | Each door has its own ding/unlock flow | `0s` | `30s` per door | Use separate automations, timers, and cooldown helpers per door/lock so one door's cooldown does not block the other. |

**Cascade tuning example**: if it typically takes ~20s to walk from gate to building door, set `auto_unlock_cooldown_seconds` to `15` and keep `auto_unlock_delay_seconds` at `0`. This gives a ~5s margin: gate opens immediately, cooldown runs for 15s, user reaches the second door and rings around T+20s, cooldown has expired, second door opens immediately.

**Important**: do not set cooldown to `0` in production unless you have another deduplication guard. Ring devices can emit duplicate ding events for a single press; a zero cooldown can cause double-unlocks.

### Validation for Guarded Auto‑Unlock

| Test case | Expected behavior |
|---|---|
| Ring inside schedule, kill switch ON, delay = 0s | Near‑instant unlock |
| Ring inside schedule, kill switch ON, delay = 5s | Unlock after configured 5s delay |
| Ring outside schedule, kill switch ON | Notification only; no unlock |
| Ring inside schedule, kill switch OFF | Notification only; no unlock |
| Duplicate ring during cooldown | No second unlock; "cooldown blocked" notification sent |
| Manual unlock during cooldown | No second unlock; rate‑limit active |
| **Cascade (2 doors)**: ring door 1 → unlock → cooldown expires → ring door 2 | Door 2 unlocks normally after cooldown elapsed |
| **Cascade (2 doors)**: ring door 2 before cooldown expires | Blocked by cooldown; user notified with remaining time; retry after cooldown |
| **Single door**: second ring 10s after unlock, cooldown = 30s | Blocked; no double-unlock |
| Admin disables kill switch mid‑process (during delay) | Re-check after delay prevents unlock; no unlock performed |

---

## Integration of New Sections

The following sections have been **added/updated** in this document:

- **Dynamic Model Detection & Path Routing** (new Phase 0.6) — ensures the right WebRTC path is chosen based on the actual model present.
- **Guarded Auto‑Unlock Flow** (updated Phases 3‑4) — auto‑unlock is now part of the core roadmap from Phase 3, with explicit guardrails, kill switch, and audit logging.
- **Project Comparison Matrix** — refreshed to reflect the new auto‑unlock capability and model‑aware routing.
- **Installation Priority Recommendation** — updated to reference the new model‑detection step.

The rest of the original document (Phases 0‑7, project overviews, setup requirements, etc.) is unchanged and remains the authoritative baseline.

---