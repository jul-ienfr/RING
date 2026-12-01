# Changelog

## [Unreleased]

### Added

**Guard package implemented (tasks T002, T006–T013)**

- `ha/packages/ring_intercom.yaml` — rewritten from scratch against
  `contracts/ha-package.contract.md`: kill switch with `initial: off`, the five policy inputs,
  per-door cooldown timer and timestamp, the private `last_unlock_record` and
  `front_auto_pending` helpers, and the two read-only template sensors.
- `ha/scripts/unlock_guarded.yaml` — `script.unlock_front` (the only door-open path),
  `script.unlock_evaluate` (the guard policy, `disabled` first), `script.unlock_auto`
  (mandatory re-evaluation after the delay) and `script.ring_intercom_record` (the
  `ring_intercom_unlock` event plus a durable record).
- `ha/README.md` — how the files load, the install substitutions, the five assumptions the
  code cannot check, and the known limitations.
- `.specify/` — SpecKit 1.4.0 tooling (scripts, templates, workflows) and `.claude/skills/`
  for the nine `speckit-*` commands, copied from the local SpecKit install.
- `ha/tests/test_guard.py` — offline harness that renders the shipped guard template
  against 20 policy scenarios (U3-4, U4-1…U4-8, midnight crossing, restart).

### Verified

- The package and the scripts validate against Home Assistant's own voluptuous schemas
  (helper platforms, template sections, `cv.SCRIPT_SCHEMA`): 12/12.
- All 72 Jinja templates compile with `homeassistant.helpers.template.Template`, and the
  guard template renders correctly under a real `HomeAssistant` instance.
- 20/20 policy scenarios pass. Q-08: the door button literal appears once. Q-09: the only
  `delay:` is in `unlock_auto`. No forbidden entity id appears in `ha/`.

### Not verified

- `hass --script check_config` has not been run: it refuses native Windows and WSL is not
  installed here. The schema validation above is the closest equivalent; Q-02 must still be
  run on the target instance.
- The Ring button id is unresolved (Q-03): `button.front_door_open` in the script is an
  example. Until it is replaced, `check_config` fails on that entity, by design.


**Specification (SpecKit structure)**

- `.specify/memory/constitution.md` — seven governing principles, v1.0.0
- `specs/001-ring-intercom-ha/spec.md` — 6 prioritised user stories, 38 testable functional
  requirements, 11 measurable success criteria, 14 edge cases, 9 assumptions, 5 out-of-scope
  items
- `specs/001-ring-intercom-ha/plan.md` — technical context with every dependency pinned,
  Constitution Check with four recorded conditions, Complexity Tracking
- `specs/001-ring-intercom-ha/research.md` — 13 research items, 9 decisions, 4 unresolved
  items each with a resolution check
- `specs/001-ring-intercom-ha/data-model.md` — entities, invariants, state transitions
- `specs/001-ring-intercom-ha/contracts/ha-package.contract.md` — package surface
- `specs/001-ring-intercom-ha/contracts/entity-naming.contract.md` — owned and borrowed
  entity ids, forbidden references with evidence
- `specs/001-ring-intercom-ha/tasks.md` — 75 tasks in dependency order, grouped by user story
- `specs/001-ring-intercom-ha/quickstart.md` — 13 preconditions and 30 acceptance checks
- `specs/001-ring-intercom-ha/analyze.md` — review findings, FR coverage table, verdict
- `specs/001-ring-intercom-ha/checklists/` — requirements and plan quality gates

### Changed

- `README.md` now points at `specs/` as the source of truth
- `Ring_Intercom_Home_Assistant_Documentation.md` is **frozen** as a historical record; it is
  no longer the authoritative baseline
- `docs/` is reduced to pointers into `specs/` (was: hand-maintained parallel summaries)

### Removed

- `docs/overview.md` — orphan, unlinked from every index, duplicated `docs/01-overview.md`
  with divergent content, and contained a relative link that resolved to a nonexistent file

### Fixed (planned — see `tasks.md`)

- `ha/packages/ring_intercom.yaml` does not parse: Markdown fences at line 127 cause a YAML
  `ScannerError`. Rewritten from scratch under `contracts/ha-package.contract.md` (T006–T016).
- Cascade automations reference `timer.auto_unlock_cooldown_gate` and
  `timer.auto_unlock_cooldown_building`, defined nowhere (T054).
- Kill switch lacks `initial: off`, so Home Assistant restores its previous state across a
  restart, defeating the documented fail-closed default (T006).

### Notes

- The legacy corpus is retained unedited because `analyze.md` cites it line by line.
- Review produced 90+ findings across six lenses, adversarially verified. The critical and
  high findings are recorded in `analyze.md` §4.
- Hour estimates are deliberately not carried forward: the legacy per-phase totals do not
  reconcile with the legacy step tables (`research.md` R10).
