# 05. Project Comparison & Requirements

> **SUPERSEDED — historical record.**
>
> This summary is kept for reference only. The authoritative material is in `specs/`.
> It contains defects documented in [analyze.md](../specs/001-ring-intercom-ha/analyze.md)
> and is not updated to match reality. Do not implement from it.


## Project Comparison Matrix

| Project | Two-Way Audio | Video | Door Unlock | Scheduling | PIN/Code | WebRTC | go2rtc | MQTT | Docker | HACS Card |
|---------|--------------|-------|-------------|------------|----------|--------|--------|------|--------|-----------|
| ring_intercom_talk_ha_integration | ✅ (audio only) | ✅ (video model) | ❌ (via automations) | ❌ | ❌ | ✅ (direct) | ❌ | ❌ | ❌ | ✅ (talk_ha_card) |
| ha-ring-intercom-dashboard-2way-audio | ✅ (via go2rtc) | ✅ (via go2rtc) | ✅ (tile in dashboard) | ❌ (via automations) | ❌ (via dashboard tile) | ✅ (via go2rtc+card) | ✅ (required) | ✅ (ring-mqtt for events) | ❌ | ✅ (dashboard card) |
| ring-intercom-video | 🟡 (live stream) | 🟡 (live stream + snapshot) | ❌ (via automations) | ❌ | ❌ | ✅ (native) | ❌ | ❌ | ❌ | ✅ (video-card) |
| ring-intercom-video-card | ✅ (push-to-talk) | ✅ (live video) | ❌ (via automations) | ❌ | ❌ | ✅ (via backend) | ❌ | ❌ | ❌ | ✅ (included) |
| ring-intercom-auto-unlock | ❌ (no audio) | ❌ | ✅ (auto-unlock) | ✅ (days/hrs windows) | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| Official Ring integration | ❌ (intercom) | ⚠️ (limited) | ✅ (unlock only) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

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

## Key Features by Project

### mzat-dev ring-intercom-auto-unlock

- 🔔 Listens for ding events in real time via Ring push notifications
- ⏱️ Configurable pre-open delay before unlocking (default 0–5 s, set to 0 for near-instant opening)
- 📅 **Schedule**: only active on chosen days/hours, multiple windows per day (e.g. `8-12,13-20`)
- 🔁 Cooldown so a double ring doesn't open the door twice
- 🔑 Automatic refresh-token rotation — authenticate once, runs forever
- 📝 Detailed logging, hourly heartbeat, offline and low-battery warnings
- 🐳 Docker-ready — runs on any NAS, VPS, Raspberry Pi, or free-tier cloud VM
- 🪶 Tiny: one file, two dependencies, ~100 MB RAM

### SysriX ring_intercom_talk_ha_integration

- Browser opens WebRTC connection **directly** with Ring's servers
- Home Assistant only relays offer/answer and ICE candidates
- `camera.<name>_gegensprechen` entity created (no picture, audio only)
- `binary_sensor.<name>_gesprach_aktiv` tracks active talk sessions
- Only one device can talk at a time (single talk channel)

### cmos486 ring-intercom-video

- Native WebRTC live view (video or audio-only depending on model)
- `binary_sensor.<name>_session_aktiv` tracks active view sessions
- Snapshot capability via `camera.snapshot` service
- Single-capture-path constraint: only one consumer at a time

## Source

[Ring Intercom Integration Guide, Project Comparison Matrix](../Ring_Intercom_Home_Assistant_Documentation.md#project-comparison-matrix)