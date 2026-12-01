# Tasks — Ring Intercom — Home Assistant Doorbell, Talk and Guarded Unlock

**Feature**: `001-ring-intercom-ha` | **Input**: [spec.md](./spec.md), [plan.md](./plan.md),
[data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Organization**: grouped by user story. Each story is independently implementable, testable
and demonstrable. Priorities come from `spec.md`.

**No hour estimates.** The legacy plan's totals did not reconcile with its own step tables
(research R10). Tasks are counted, not timed.

**Format**: `[ID] [P?] [Story] Description` — `[P]` means no dependency on another task in the
same phase and no shared file.

---

## Phase 1 — Setup

- [ ] **T001** Create `specs/001-ring-intercom-ha/` and commit the six documents
- [X] **T002** [P] Create `ha/packages/`, `ha/dashboards/`, `ha/scripts/` directories
- [ ] **T003** [P] Record the target HA version and the pinned version of every dependency from
      `plan.md` in `quickstart.md` under "Environment"
- [ ] **T004** Resolve and record the borrowed entity ids for the first door — run quickstart
      **Q-03** and paste the resolved table into `quickstart.md`
- [ ] **T005** [P] Freeze `Ring_Intercom_Home_Assistant_Documentation.md`: add a header noting
      it is a historical record superseded by `specs/`, and make no further edits to it.
      Verify no Ring refresh token, HA token or credential appears in any tracked file
      (FR-032)

---

## Phase 2 — Foundational (blocks every user story)

**⚠️ CRITICAL**: no story can be validated until the guard policy exists, because US3, US4 and
US5 all route through it and US1/US2's UI sits beside its controls.

- [X] **T006** Write `ha/packages/ring_intercom.yaml` with the helpers from
      `contracts/ha-package.contract.md` — kill switch with `initial: off` (FR-018)
- [X] **T007** Add the policy inputs: cooldown, delay, window start/end, weekdays (FR-014,
      FR-020, FR-021)
- [X] **T008** Add per-door state for the first door: `timer.front_unlock_cooldown`,
      `input_datetime.front_last_unlock_at` (FR-025)
- [X] **T009** Write `ha/scripts/unlock_guarded.yaml` implementing `script.unlock_front`
      exactly as the contract's six numbered steps (FR-009, FR-012, FR-016)
- [X] **T010** Implement the guard-policy evaluation as a template macro or a
      `script.unlock_evaluate` that returns `Ok` or a reason string, in the order fixed by
      `data-model.md` (`disabled` first) (FR-026)
- [X] **T011** Implement `script.unlock_auto` with the mandatory re-evaluation after the delay
      (FR-022)
- [X] **T012** Implement the `ring_intercom_unlock` event emission on every branch, with the
      `reason` vocabulary from `data-model.md` (FR-012, FR-024)
- [X] **T013** Implement the cooldown derivation
      `now - max(timer_restore_point, <key>_last_unlock_at) < cooldown_seconds` (research R7)
- [ ] **T014** Verify the package parses and `check_config` passes — quickstart **Q-02**
      (FR-030)
- [ ] **T015** Verify every referenced entity exists, with no id from the forbidden list —
      quickstart **Q-03** (FR-031)
- [ ] **T016** Verify the kill switch resets to off — quickstart **Q-04**

**Checkpoint**: the guard policy loads, fails closed, and records every branch. No door is
wired to it yet.

---

## Phase 3 — User Story 3: Deliberate, audited manual unlock (P1)

**Goal**: one unlock control, confirmation, audit trail, cooldown.

**Independent Test**: quickstart **U3** — U3-1 through U3-5.

- [X] **T017** [US3] Write `ha/dashboards/intercom.yaml` with exactly one unlock control per
      door, calling `script.unlock_front` with `source: manual` (FR-009)
- [X] **T018** [US3] Add the confirmation step to the control; dismissal must call the script
      with `confirmed: false` so the refusal is recorded (FR-010)
- [X] **T019** [US3] Build the resident view and the admin view as separate dashboard files;
      the resident view contains the unlock control, the guest/kiosk view does not (FR-011)
- [X] **T020** [US3] Add the audit view: last 24 h of `ring_intercom_unlock` events with
      timestamp, door, source, outcome, reason (FR-012); include the data-exposure statement
      required by FR-036 so the household can decide whether to enable auto-unlock
- [ ] **T021** [US3] Verify recorder retention ≥ 30 days and that the audit entities are not
      excluded (FR-013) — quickstart **Q-07**
- [ ] **T022** [US3] Verify guest/kiosk DOM contains no unlock control — quickstart **U3-3**,
      using the element inspector
- [ ] **T023** [US3] Verify the cooldown refuses a second unlock and shows remaining time
      (FR-014) — quickstart **U3-4**; verify the same guard applies to an unlock that did not
      come from the dashboard (FR-015)
- [ ] **T024** [US3] Verify a forced failure reports within 5 s with no retry (FR-016, FR-017)
      — quickstart **U3-5**

**Checkpoint**: a resident can open the door deliberately, and every attempt is recorded.

---

## Phase 4 — User Story 1: Answer and speak (P1)

**Goal**: two-way audio over HTTPS, single session, clean release.

**Independent Test**: quickstart **U1** — U1-1 through U1-5.

- [ ] **T025** [US1] Record the model determination — quickstart **Q-01** (FR-033)
- [ ] **T026** [US1] Install the audio-path media component at the pinned version from
      `plan.md`; record the exact commit/tag installed (FR-001)
- [ ] **T027** [US1] Install the companion card at its pinned commit (FR-001)
- [ ] **T028** [US1] Add the talk card to the resident view; bind it to the resolved session
      binary sensor (FR-006)
- [ ] **T029** [US1] Add the HTTPS-unavailable state to the card wrapper: on a plain-HTTP
      client, listen-only with an explicit message and no mic prompt (FR-007)
- [ ] **T030** [US1] Verify two-way audio within 3 s — quickstart **U1-1** (FR-001)
- [ ] **T031** [US1] Verify hang-up releases the session within 5 s — quickstart **U1-2**
      (FR-002)
- [ ] **T032** [US1] Verify the busy state for a second claimant — quickstart **U1-4**
      (FR-006)
- [ ] **T033** [US1] Verify a closed tab releases the session within 60 s — quickstart
      **U1-5** (FR-003)
- [ ] **T034** [US1] Verify no session is held when idle — quickstart **Q-06** plus a
      before/after state read (FR-008)

**Checkpoint**: a resident can answer the door and speak. This plus Phase 3 is the MVP.

---

## Phase 5 — User Story 2: See the visitor (P2, video model only)

**Goal**: live video and on-demand snapshot, single consumer.

**Independent Test**: quickstart **U2** — U2-1 through U2-4.

- [ ] **T035** [US2] Gate on the model determination: if audio-only, record the decision and
      close this story as not applicable (FR-034)
- [ ] **T036** [US2] Install the video-path component at its pinned tag (FR-004)
- [ ] **T037** [US2] Install the video card at its pinned commit (FR-004)
- [ ] **T038** [US2] Add the video card to the resident view alongside the talk controls
      (FR-004)
- [ ] **T039** [US2] Implement on-demand snapshot and verify the capture path is released
      immediately after (FR-005)
- [ ] **T040** [US2] Verify the busy state for a second viewer — quickstart **U2-3** (FR-006)
- [ ] **T041** [US2] Verify no video control is rendered on an audio-only install —
      quickstart **U2-4** (FR-004, FR-034)

**Checkpoint**: video-model households see the visitor; audio-model households see nothing
broken.

---

## Phase 6 — User Story 4: Automatic unlock inside a window (P3)

**Goal**: off-by-default scheduled auto-unlock with delay, cooldown, kill switch and audit.

**Independent Test**: quickstart **U4** — U4-1 through U4-8.

**Gate**: this story does not begin until Phase 3 and Phase 4 are validated and the 30-day
observation for SC-003 has started.

- [X] **T042** [US4] Add the ring automation `ring_intercom_ring_front` triggered on the
      event entity's `event_type`, not a state transition (research R3, R4)
- [X] **T043** [US4] Ensure the automation records the ring even when auto-unlock is disabled
      (FR-029)
- [X] **T044** [US4] Implement `in_window` with midnight-crossing and weekday handling
      (FR-020); an unparseable weekday string means no days (fail closed)
- [X] **T045** [US4] Implement duplicate-ring collapse inside the script, recorded as
      `duplicate_collapsed` (FR-023, research R6)
- [ ] **T046** [US4] Verify disabled-by-default — quickstart **U4-1** (FR-018, FR-026)
- [ ] **T047** [US4] Verify in-window unlock with delay 0 — quickstart **U4-2**
- [ ] **T048** [US4] Verify outside-window refusal with a notification — quickstart **U4-3**
      (FR-020, FR-024)
- [ ] **T049** [US4] Verify a duplicate burst produces one unlock and one record — quickstart
      **U4-4** (FR-023)
- [ ] **T050** [US4] Verify kill-switch-off during the delay abandons the unlock — quickstart
      **U4-5** (FR-019, FR-022)
- [ ] **T051** [US4] Verify a restart leaves auto-unlock off and records `disabled` —
      quickstart **U4-6** (FR-018)
- [ ] **T052** [US4] Verify a midnight-crossing window — quickstart **U4-7** (FR-020)
- [ ] **T053** [US4] Verify an emptied weekday field refuses every ring — quickstart **U4-8**

**Checkpoint**: auto-unlock works inside its window and cannot open outside it.

---

## Phase 7 — User Story 5: Cascade across two doors (P3)

**Goal**: independent per-door cooldown; shared policy.

**Independent Test**: quickstart **U5** — U5-1 through U5-3.

- [ ] **T054** [US5] Add the second door's state: `timer.<key2>_unlock_cooldown`,
      `input_datetime.<key2>_last_unlock_at` (FR-025)
- [ ] **T055** [US5] Add the second door's ring automation and script binding
- [ ] **T056** [US5] Verify door 2 opens while door 1's cooldown is active — quickstart
      **U5-1**, **Q-11** (FR-025)
- [ ] **T057** [US5] Verify door 1 re-ring inside its own cooldown is refused with its own
      remaining time — quickstart **U5-2**
- [ ] **T058** [US5] Verify the kill switch disables both doors — quickstart **U5-3**
      (FR-019, FR-026)

**Checkpoint**: the cascade works without one door blocking the other.

---

## Phase 8 — User Story 6: Know the system is working (P2)

**Goal**: armed state, credential health, last-unlock outcome, 24 h history, durable records.

**Independent Test**: quickstart **U6** — U6-1 through U6-4.

- [X] **T059** [US6] Add `binary_sensor.auto_unlock_armed` and `sensor.last_unlock_summary`
      template sensors (FR-027)
- [X] **T060** [US6] Build the status view: armed state, credential validity, last unlock
      outcome (FR-027)
- [X] **T061** [US6] Implement the 15-minute health automation: credential failure, low
      battery, media stack unreachable (FR-028)
- [ ] **T062** [US6] Verify credential revocation is reported within one health interval —
      quickstart **U6-2**
- [ ] **T063** [US6] Verify the 24 h history view and its survival across a restart —
      quickstart **U6-3**, **U6-4** (FR-013)

**Checkpoint**: an operator can tell, without logs, whether the door is monitored.

---

## Phase 9 — Polish and cross-cutting

- [X] **T064** [P] Verify **Q-08**: exactly one caller of the door button, in the script only
- [X] **T065** [P] Verify **Q-09**: no `delay:` outside the auto script
- [X] **T066** [P] Verify **Q-10**: every refusal branch emits its reason
- [ ] **T067** Rewrite `docs/` as pointers into `specs/`; delete `docs/overview.md` (orphan,
      duplicate, broken link) — Constitution II
- [ ] **T068** Fix the U+2011 non-breaking hyphens in any surviving heading or body string
      (research R12) — they break anchors and copy-paste into YAML
- [ ] **T069** [P] Update `README.md` to point at `specs/` and drop the phase-runbook framing
- [ ] **T070** [P] Update `CHANGELOG.md` with the supersession
- [ ] **T071** Rewrite `docs/05-projects.md` with the verified dependency table from
      `plan.md` and the commit pins actually installed
- [ ] **T072** Record the pinned versions actually installed into `quickstart.md`
- [ ] **T073** Verify no visitor media is retained: run 20 sessions, inspect the recorder
      database for audio/video blobs created by this feature — quickstart **U6-5**
      (FR-035, SC-010)
- [ ] **T074** Verify the resident view against Q-12 (single interface language) and Q-13
      (accessibility: keyboard, 44×44 px, WCAG 2.1 AA) — FR-037, FR-038
- [ ] **T075** Run the full quickstart Q and U checklists end to end and record the result

---

## Dependencies

```
T001–T005  Setup
   └─> T006–T016  Foundational (blocks everything)
          ├─> Phase 3  US3 manual unlock   ─┐
          ├─> Phase 4  US1 talk            ─┴─> MVP
          ├─> Phase 5  US2 video
          ├─> Phase 8  US6 observability
          └─> Phase 6  US4 auto-unlock  (gated on US3 + US1 validated)
                 └─> Phase 7  US5 cascade
                        └─> Phase 9  Polish
```

**Story independence**: US3, US1, US2 and US6 each deliver value alone. US4 depends on US3
(it routes through the same script) and on US1 (a ring that cannot be answered is not a ring
that should open a door). US5 depends on US4.

**Sequencing note**: US6 is priority P2 but is placed after the P3 stories in phase order.
Its tasks do not depend on US4/US5 — it is placed late only because it observes them, and it
can be moved earlier in parallel (see parallel opportunities) without affecting anything.

## Parallel opportunities

- T002, T003, T005 — independent
- T025 (model determination) can run in parallel with all of Phase 3
- T059–T061 (observability) can run in parallel with Phase 5
- T064–T066, T069, T070 — independent of each other

## Explicitly not carried forward from the legacy plan

| Legacy item | Why dropped |
|---|---|
| `lock.unlock` on an intercom | No such entity exists (research R2) |
| PIN flow via `input_text` compared to a literal | Not an access-control mechanism; code becomes plain state (research R12, `entity-naming.contract.md`) |
| Phase numbering 0–7 with 0.6 slotted before the phase it depends on | Replaced by dependency-ordered story phases |
| Hour estimates per step and per phase | Did not reconcile (research R10) |
| The standalone `mzat-dev` service as a gated component | No mechanism connects the HA kill switch to a separate container (roadmap finding); a second unlock path that the kill switch cannot stop violates FR-019/FR-026 |
| `go2rtc` relay path (Path C) | Only justified when a requirement demands stream reuse; none does. Retained in `plan.md` as an optional alternative with the token caveat. |
