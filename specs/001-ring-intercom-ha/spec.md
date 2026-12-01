# Feature Specification: Ring Intercom — Home Assistant Doorbell, Talk and Guarded Unlock

**Feature Branch**: `001-ring-intercom-ha`
**Created**: 2026-12-01
**Status**: Draft (supersedes `Ring_Intercom_Home_Assistant_Documentation.md`)
**Input**: "Revue intégrale du plan Ring Intercom / Home Assistant avec SpecKit"

---

## Context

A household owns a Ring Intercom doorbell (either the audio handset or the 2024/2025 video
handset) paired to a Ring account and to a Home Assistant instance. Today the household can
open the door only from the Ring app. The goal is to answer the door, speak to the visitor,
see the visitor (video model), and open the door — from Home Assistant — without weakening
the physical security of the door.

The legacy guide in this repository is a runbook: it prescribes tools, versions and YAML
before stating what the household must be able to do or how success is measured. This
specification inverts that. It states the capabilities, the safety invariants and the
observable outcomes first. Which integration, which card and which transport satisfy them is
a plan decision, not a spec decision.

---

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Answer the door and speak to the visitor (Priority: P1)

A resident is at home when someone rings. From their phone or a wall tablet they open the
intercom view, hear the visitor, and speak to them, then end the conversation.

**Why this priority**: this is the whole point of the product. Without two-way talk the
system is a notification service plus a remote door button. Everything else is an
enhancement on top of this journey, so this story alone is a demonstrable MVP.

**Independent Test**: On a client served over HTTPS, ring the physical intercom, open the
intercom view, confirm audio is heard in both directions, hang up, and confirm the
intercom's session indicator returns to idle. No other story needs to be implemented.

**Acceptance Scenarios**:

1. **Given** the intercom is idle and the client is on HTTPS, **When** the resident opens
   the intercom view and answers, **Then** the resident hears the visitor and the visitor
   hears the resident within 3 seconds of answering.
2. **Given** an active talk session, **When** the resident hangs up, **Then** the session
   ends, the intercom's session indicator reads idle within 5 seconds, and no microphone
   capture continues on the client.
3. **Given** the client is served over plain HTTP, **When** the resident opens the intercom
   view, **Then** the resident can hear the visitor, the interface states that speaking is
   unavailable, and no microphone permission is requested.
4. **Given** a resident is talking, **When** a second resident opens the intercom view on
   another device, **Then** the second device is told the intercom is busy and no second
   audio session is established.
5. **Given** the resident closes the browser tab without hanging up, **When** 60 seconds
   pass, **Then** the session has been released and the intercom is idle.

---

### User Story 2 - See the visitor (Priority: P2)

A resident with the video handset opens the intercom view and sees live video of the
visitor before deciding whether to answer or open.

**Why this priority**: video materially changes the decision to open a door, but a
household with the audio-only handset cannot have it at all, and the audio journey works
without it. It is therefore valuable but not MVP-blocking, and it is model-dependent.

**Independent Test**: With the video model installed, open the intercom view, confirm live
video renders within 5 seconds, confirm only one client can hold the view at a time, and
confirm closing the view releases the capture path.

**Acceptance Scenarios**:

1. **Given** the video intercom is idle, **When** the resident opens the intercom view,
   **Then** live video renders within 5 seconds.
2. **Given** the audio-only handset is installed, **When** the resident opens the intercom
   view, **Then** the interface presents the talk-only experience and never offers a video
   control that cannot work.
3. **Given** a video view is open on one device, **When** a second device requests the view,
   **Then** the second request is refused with a visible "busy" state.
4. **Given** the resident wants a still image on a stack that supports it, **When** they
   request a snapshot, **Then** a JPEG is produced and the capture path is released
   immediately afterwards. Where the installed stack cannot produce a snapshot, the control
   is absent and the interface states why rather than offering a control that fails.

---

### User Story 3 - Open the door deliberately, with an audit trail (Priority: P1)

A resident decides to let the visitor in. They press one clearly-identified unlock control,
confirm the action, and the door opens. The unlock is recorded with who did it and when.

**Why this priority**: opening the door is the highest-consequence action in the system and
the reason the intercom exists. It is P1 alongside talk because a deployment that can talk
but cannot open is not usable, and a deployment that can open without an audit trail is not
defensible.

**Independent Test**: From an authenticated resident session, press unlock, confirm, and
observe the door open exactly once with a corresponding audit record naming the actor and
timestamp. From a guest session, confirm no unlock control exists.

**Acceptance Scenarios**:

1. **Given** an authenticated resident, **When** they press unlock and confirm, **Then** the
   door opens once and an audit record names the actor, the door and the timestamp.
2. **Given** a resident presses unlock, **When** they dismiss the confirmation, **Then** no
   unlock occurs and the dismissal is recorded as a denied attempt.
3. **Given** a guest or kiosk session, **When** the intercom view is displayed, **Then** no
   unlock control is rendered or reachable.
4. **Given** the last unlock was 10 seconds ago on the same door, **When** a resident presses
   unlock again, **Then** the second request is refused with the remaining cooldown shown,
   and the refusal is recorded.
5. **Given** an unlock has been requested, **When** the door does not report open within the
   expected window, **Then** the interface reports failure, does not retry automatically, and
   the failure is recorded.

---

### User Story 4 - Let the visitor in automatically inside a defined window (Priority: P3)

During configured hours, when the intercom rings, the door opens after a short configurable
delay without a resident touching anything — for example a shop, or a household expecting a
delivery. Outside those hours, a ring only notifies.

**Why this priority**: it is a genuine convenience but it converts "a human decided to open
the door" into "anyone who rings during the window gets in". It must therefore be last, must
be off by default, and must be gated behind everything in Story 3.

**Independent Test**: With auto-unlock enabled and a test window active, ring and observe a
single unlock after the configured delay. Ring outside the window and observe a notification
with no unlock. Ring twice within the cooldown and observe one unlock and one recorded block.

**Acceptance Scenarios**:

1. **Given** auto-unlock is disabled, **When** the intercom rings, **Then** no unlock occurs
   and the ring is recorded as "auto-unlock disabled".
2. **Given** auto-unlock is enabled and the current time is inside the window, **When** the
   intercom rings, **Then** the door opens once after the configured pre-open delay.
3. **Given** auto-unlock is enabled and the current time is outside the window, **When** the
   intercom rings, **Then** a notification is produced and no unlock occurs.
4. **Given** an auto-unlock just completed, **When** a second ring arrives within the
   cooldown, **Then** no second unlock occurs and the block is recorded with the reason.
5. **Given** auto-unlock is armed and a pre-open delay is running, **When** an operator
   disables the kill switch, **Then** the pending unlock is abandoned and the abandonment is
   recorded.
6. **Given** Home Assistant restarts, **When** it comes back up, **Then** auto-unlock is
   disabled regardless of its state before the restart, and this is visible in the interface.

---

### User Story 5 - Two doors in cascade (Priority: P3)

A visitor rings at the street gate; the resident opens it; the visitor walks to the building
door and rings again; that door opens too, without the first door's cooldown blocking it.

**Why this priority**: a real topology for buildings with a gate and an entrance door, but
a minority case. It is an extension of Stories 3 and 4 and is meaningless without them.

**Independent Test**: With two doors configured with independent cooldowns, ring door 1 and
observe it open; ring door 2 before door 1's cooldown expires and observe it opens on its own
cooldown; ring door 1 again inside its cooldown and observe it is blocked.

**Acceptance Scenarios**:

1. **Given** two doors each with their own cooldown, **When** door 1 is opened, **Then**
   door 2's cooldown is unaffected and door 2 can still be opened.
2. **Given** door 1 was opened 5 seconds ago, **When** door 1 rings again, **Then** it is
   blocked by its own cooldown while door 2 remains available.
3. **Given** the kill switch is off, **When** either door rings, **Then** neither door opens.

---

### User Story 6 - Know the system is working (Priority: P2)

An operator can tell at a glance whether the system is armed, whether the Ring credentials
are still valid, whether the last unlock succeeded, and what happened at the door in the
last 24 hours — without reading logs.

**Why this priority**: an unattended door system that has silently stopped working is worse
than none, because the household believes the door is monitored. It is P2 because it depends
on Stories 1–4 existing to observe.

**Independent Test**: With the system healthy, a status view reports armed state, credential
validity and last-unlock outcome. Revoke the credential and confirm the view reports the
failure within one polling interval. Inspect the history view and confirm the last 24 hours
of unlock attempts, allowed and denied, with reasons.

**Acceptance Scenarios**:

1. **Given** a healthy system, **When** the operator opens the status view, **Then** armed
   state, credential validity and last unlock outcome are each shown unambiguously.
2. **Given** the Ring refresh token has been revoked upstream, **When** the next check runs,
   **Then** the status view reports a credential failure and an alert is produced.
3. **Given** unlock attempts occurred in the last 24 hours, **When** the operator opens the
   history view, **Then** each attempt appears with timestamp, door, source and outcome.
4. **Given** Home Assistant is restarted, **When** the history view is opened, **Then** the
   pre-restart attempts are still present.

---

### Edge Cases

- **Duplicate ring events for a single press** — some models emit several alerts per press.
  One press must produce at most one unlock and at most one notification.
- **Ring arrives while a talk session is open** — the session must not be torn down, and the
  ring must still be recorded.
- **Ring arrives during the pre-open delay** — the second ring must not queue a second unlock.
- **Home Assistant restarts during a pre-open delay** — the pending unlock must not fire
  after startup.
- **Home Assistant restarts while a cooldown is active** — the cooldown must not silently
  reset to zero and permit an immediate second unlock.
- **Schedule window crossing midnight** — a window of 22:00–06:00 must be honoured as
  written, not treated as empty.
- **Daylight-saving transition** — a window must not open twice or skip during a DST change.
- **Ring cloud outage** — the interface must report the outage and must not present unlock as
  available when the cloud cannot deliver it.
- **Ring credentials rotated or revoked** — the system must alert and must fail closed.
- **Intercom battery depleted** — the system must report it before the door becomes
  unanswerable, not after.
- **Network loss mid-talk** — the session must terminate cleanly rather than hold the capture
  path.
- **Two residents answer simultaneously** — exactly one wins; the other is told it is busy.
- **Unlock requested while the door is already open** — must not produce a spurious audit
  entry claiming a new open.
- **Visitor rings at a door with auto-unlock enabled but the visitor is not expected** —
  outside the scope of the automation; this is an accepted risk that must be stated in the
  interface, not silently assumed away.

---

## Requirements *(mandatory)*

### Functional Requirements

#### Talk and media

- **FR-001**: The system MUST allow an authenticated resident to establish a two-way audio
  session with the intercom from a browser client.
- **FR-002**: The system MUST allow an authenticated resident to end an established audio
  session, releasing the intercom's capture path.
- **FR-003**: The system MUST release the intercom's capture path automatically when a
  client disconnects without ending the session explicitly, within 60 seconds.
- **FR-004**: The system MUST allow an authenticated resident to view live video from a video
  intercom model, and MUST NOT offer video controls when an audio-only model is installed.
- **FR-005**: The system MUST allow an authenticated resident to capture a still image from a
  video intercom on demand, releasing the capture path immediately after capture. Where the
  installed stack cannot produce a snapshot, the system MUST omit the control and state the
  reason rather than present a control that fails.
- **FR-006**: The system MUST permit at most one active media session per intercom at any
  time, and MUST report "busy" to any additional claimant rather than failing silently.
- **FR-007**: The system MUST state, in the interface, when two-way audio is unavailable
  because the client is not served over HTTPS, rather than presenting a talk control that
  cannot capture audio.
- **FR-008**: The system MUST NOT hold a media session open when no resident is using it.

#### Door unlock

- **FR-009**: The system MUST provide exactly one primary unlock control per door in the
  resident interface.
- **FR-010**: The system MUST require an explicit confirmation before performing a manual
  unlock.
- **FR-011**: The system MUST refuse to unlock for any session not authenticated as an
  authorised resident, and MUST NOT render an unlock control to a guest or kiosk session.
- **FR-012**: The system MUST record every unlock attempt — performed, refused or failed —
  with timestamp, door, source (manual / auto / schedule / cascade), actor identity when
  known, and outcome with reason.
- **FR-013**: The system MUST retain unlock records across a Home Assistant restart for at
  least 30 days.
- **FR-014**: The system MUST enforce a configurable per-door cooldown, default 30 seconds,
  during which further unlock attempts on that door are refused and recorded.
- **FR-015**: The system MUST apply the cooldown to manual and automatic unlocks alike.
- **FR-016**: The system MUST NOT retry a failed unlock automatically.
- **FR-017**: The system MUST report unlock failure to the requesting resident within 5
  seconds of the attempt failing.

#### Automatic unlock

- **FR-018**: The system MUST default auto-unlock to disabled on every installation and MUST
  return it to disabled on every Home Assistant restart.
- **FR-019**: The system MUST expose a single per-installation kill switch that disables
  auto-unlock for all doors immediately, including abandoning any pending pre-open delay.
- **FR-020**: The system MUST restrict auto-unlock to configured time windows expressed as
  weekday sets and local start/end times, honouring windows that cross midnight.
- **FR-021**: The system MUST support a configurable pre-open delay per installation, default
  0 seconds, maximum 30 seconds.
- **FR-022**: The system MUST re-evaluate every precondition immediately before opening the
  door, and MUST abandon the unlock if any precondition no longer holds.
- **FR-023**: The system MUST collapse duplicate ring events for a single press into at most
  one unlock attempt.
- **FR-024**: The system MUST record a refused automatic unlock with the specific reason
  (disabled, outside window, cooldown active, precondition lost after delay).
- **FR-025**: The system MUST maintain independent cooldown state per door so that one door's
  cooldown does not block another.
- **FR-026**: The system MUST NOT open any door on a ring received while the kill switch is
  disabled, regardless of window, cooldown or delay configuration.

#### Observability

- **FR-027**: The system MUST expose, without log inspection, the current armed state, the
  validity of the Ring credentials, and the outcome of the most recent unlock attempt.
- **FR-028**: The system MUST alert the operator when Ring credentials become invalid, when
  the intercom reports low battery, and when the media stack is unreachable.
- **FR-029**: The system MUST distinguish, in its records, a ring that was answered from a
  ring that was not.

#### Configuration integrity

- **FR-030**: The system's Home Assistant configuration MUST load without error on a
  supported Home Assistant release, and this MUST be verified before any deployment.
- **FR-031**: The system MUST reference only entities that exist, and MUST fail loudly at
  configuration-check time when a referenced entity is missing.
- **FR-032**: The system MUST treat the Ring refresh token as a secret: never stored in a
  dashboard, never written to a log, never committed to version control.

#### Model and path

- **FR-033**: The system MUST determine whether the installed intercom is the audio-only or
  video model before media components are configured, and MUST record that determination.
- **FR-034**: The system MUST refuse to configure a video path for an audio-only model.

#### Privacy and presentation

- **FR-035**: The system MUST NOT retain visitor audio or video beyond the on-demand snapshot
  the resident explicitly requests; no recording, no background capture, no cloud-side archive
  created by this feature.
- **FR-036**: The system MUST state, in the resident view, what data a ring and a session
  expose and where it travels (Ring cloud, Home Assistant history), so the household can
  decide whether to enable auto-unlock.
- **FR-037**: The system MUST present a single interface language, chosen at install, and MUST
  NOT mix vendor-supplied labels from another language into the resident view.
- **FR-038**: The resident view MUST be operable at 44×44 px minimum touch targets, reachable
  by keyboard, and legible at WCAG 2.1 AA contrast, verified on the wall-tablet form factor.

---

### Key Entities

- **Intercom**: the Ring device. Attributes: model (audio / video), doors it can open, battery
  state, credential reference. Relationship: exposes media sessions; is bound to exactly one
  credential.
- **Door**: a physical opening controlled by the system. Attributes: identifier, the entity
  that opens it, its own cooldown state. Relationship: belongs to one intercom or is opened by
  one intercom; may be one of several in a cascade.
- **Unlock Attempt**: a record. Attributes: timestamp, door, source, actor, outcome, reason.
  Relationship: refers to one door; produced by one trigger.
- **Media Session**: an active or ended audio/video exchange. Attributes: start, end, kind
  (audio / video / snapshot), client. Relationship: belongs to one intercom; at most one
  active per intercom.
- **Guard Policy**: the set of preconditions for automatic opening. Attributes: enabled flag,
  windows, delay, cooldown, kill switch. Relationship: applies to all doors; evaluated per
  unlock attempt.
- **Operator**: an authenticated person. Attributes: identity, role (resident / guest / admin).
  Relationship: performs unlock attempts.

---

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A resident can answer a ring and be speaking with the visitor within 10 seconds
  of the ring, measured from notification to two-way audio, in 9 out of 10 consecutive trials.
- **SC-002**: A resident can open the door from the notification in no more than 2 interactions
  after opening the app, in 9 out of 10 trials.
- **SC-003**: Zero unlocks occur outside configured windows, with the kill switch disabled, or
  to a non-resident session, across a 30-day observation period including at least 100 test
  rings.
- **SC-004**: 100% of unlock attempts, performed or refused, appear in the history view with a
  reason, including after a Home Assistant restart.
- **SC-005**: No media session remains active more than 60 seconds after the last client
  disconnects, measured across 20 consecutive disconnect events.
- **SC-006**: A duplicate ring burst produces exactly one unlock and exactly one notification,
  across 20 consecutive duplicate-burst trials.
- **SC-007**: An operator can determine armed state, credential validity and last-unlock
  outcome in under 10 seconds without opening logs.
- **SC-008**: A visitor's ring is answered or explicitly recorded as unanswered in 100% of
  rings across the observation period — no ring is silently lost.
- **SC-009**: The configuration loads with zero errors on a clean Home Assistant instance
  following the documented setup, verified on the Home Assistant version recorded in
  `quickstart.md` ("Environment") before deployment.
- **SC-010**: No visitor media is retained by this feature beyond an explicit snapshot, verified
  by inspecting the recorder database for audio/video blobs after 20 sessions — zero found.
- **SC-011**: The resident view contains no label in a language other than the chosen interface
  language, verified by reading every rendered string.

---

## Assumptions

- The household owns the Ring account and can complete Ring 2FA. Without it no story is
  deliverable.
- Home Assistant is the only runtime; the household accepts that media traverses Ring's cloud
  and that a fully local media path is out of scope for this specification.
- The intercom exposes a single capture/talk path, so concurrency is resolved by refusal, not
  by multiplexing.
- Clients used for talk are served over HTTPS. Plain-HTTP clients are supported listen-only
  and are told so.
- One intercom controls one or two doors. Topologies larger than two doors in cascade are out
  of scope.
- Residents are trusted with unlock capability; guests are not. A PIN-based flow is **not**
  specified here: the legacy guide's helper-based PIN is a convenience control with no
  security property, and a real code-based unlock requires hardware that supports it. If the
  household needs code-based entry it becomes its own feature with its own threat model.
- Auto-unlock accepts the risk that anyone who rings inside the window is admitted. This is
  stated in the interface, not mitigated by the system.
- Time windows are evaluated in Home Assistant's configured local timezone.
- The Ring credential may rotate at any time; the system must alert rather than assume
  permanence.
- **Interface language is chosen once at install.** The legacy corpus mixed German vendor
  entity names, French card labels and English prose; this specification does not inherit that
  and does not pick a language on the household's behalf. Vendor-supplied labels that cannot be
  changed are recorded as an accepted limitation rather than translated at runtime.
- **Unlock records are retained 30 days** (FR-013). They contain no audio, video or visitor
  identity beyond what the household supplies. Longer retention is a separate decision by the
  household, not a default of this feature.
- **Auto-unlock exposes ring-level information to the Ring cloud** regardless of this feature;
  the feature neither adds to nor reduces that.

---

## Out of Scope

- Replacing the Ring hardware with a SIP/PBX intercom.
- A local-only media path.
- Native PIN/code entry on the intercom itself.
- Multi-tenant or multi-household management.
- Recording, retaining or reviewing visitor video beyond an on-demand snapshot.
