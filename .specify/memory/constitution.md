# Ring Intercom — Home Assistant Constitution

**Version**: 1.0.0 | **Ratified**: 2026-12-01 | **Last Amended**: 2026-12-01

This constitution governs every specification, plan and task in `specs/`. It supersedes
the legacy guide (`Ring_Intercom_Home_Assistant_Documentation.md`) wherever the two
disagree. A plan that violates a principle below is rejected at the Constitution Check
gate unless the violation is recorded and justified in that plan's Complexity Tracking.

---

## Core Principles

### I. Fail-Closed Physical Safety (NON-NEGOTIABLE)

The system operates a door lock. Every path that can open the door must default to
*closed* and must fail to *closed*.

- Auto-unlock is disabled by default, in every install, with no exception.
- Any error, timeout, ambiguity or missing precondition resolves to "do not unlock".
- No unlock may occur from an unknown, unlogged or unattributed trigger.
- A guardrail is only real if a named test proves it blocks. A guardrail described in
  prose but absent from configuration does not exist and must not be claimed.

**Rationale**: the failure mode that matters is a door opening for someone who should
not have entered. A missed unlock is an inconvenience; a spurious unlock is a breach.

### II. Single Source of Truth

One specification, one plan, one task list, one set of entity identifiers.

- `specs/` is authoritative. Documentation elsewhere is *generated from* it or *links to*
  it; it is never a hand-maintained parallel copy.
- Two documents that describe the same decision must not be able to drift. If a fact is
  needed in two places, one place owns it and the other references it by anchor.
- Any file claiming to be "the implementation reference" must load without error. A
  configuration file that fails to parse is a spec defect, not a formatting nit.

**Rationale**: the legacy guide and `docs/` duplicated every decision and drifted apart on
defaults, phase numbering and entity names. Duplication is the root cause of that class.

### III. Testable Requirements

Every functional requirement states an observable, falsifiable outcome.

- No requirement may use "reliably", "usable", "normal", "reasonable" or "works" as its
  acceptance condition.
- Every guardrail gets an explicit test case with an expected allow/deny outcome.
- Every acceptance scenario is written Given / When / Then and can be executed by a person
  who did not write it.
- Success criteria are measurable without reference to a specific implementation.

**Rationale**: "no unintended unlock" cannot be verified. "Zero unlocks outside the
configured schedule across N rings" can.

### IV. Least Capability and Secret Hygiene

- The Ring refresh token is the account. It is stored in one place, never in a dashboard,
  never in a log, never in a screenshot, never in version control.
- The token's rotation semantics are treated as unknown until verified; the design must
  survive a rotation without manual intervention, or must alert loudly when it cannot.
- Unlock capability is restricted to named, authenticated operators. Guest and kiosk
  views must not carry an unlock control.
- Secrets that must appear in a URL are treated as compromised-by-default and rotated.

**Rationale**: a leaked refresh token is full control of the physical doorbell and the
Ring account behind it.

### V. Observable and Auditable

Every unlock attempt — permitted or denied — produces a durable record naming the
timestamp, the source (manual / auto / schedule / PIN / cascade), the door, and the
identity of the actor when known.

- Records survive a Home Assistant restart.
- Denials are recorded with the reason (cooldown, outside schedule, kill switch off,
  PIN invalid, precondition lost after delay).
- Health is observable: the operator can tell, without reading logs, whether the system
  is armed, whether the token is valid, and whether the last unlock succeeded.

**Rationale**: an unlock you cannot explain after the fact is an unlock you cannot defend.

### VI. Verified External Dependencies

Third-party components are dependencies with versions, not facts.

- Every community integration, card, add-on and service is version-pinned in the plan.
- Every behavioural claim about a third-party component is marked either *verified at
  install time* or *assumed*; assumptions are listed in the spec's Assumptions section.
- A component that is experimental upstream is labelled experimental in the spec, and its
  removal must be a one-step rollback.

**Rationale**: the legacy guide stated star counts, release versions and entity ids as
timeless fact. They were wrong, or became wrong, and readers copied them verbatim.

### VII. Fewest Moving Parts

Prefer the architecture with the smallest number of components that satisfies the
requirement.

- A relay is added only when a requirement demands stream reuse that direct signalling
  cannot provide, and that demand is recorded in the spec.
- No component is added to work around a limitation of another component.
- Every added component must name the requirement it serves.

**Rationale**: each extra component is a new failure mode, a new credential and a new
upgrade obligation on a system that opens a door.

---

## Additional Constraints

### Platform

- Home Assistant is the runtime. There is no bespoke application server unless a
  requirement cannot be met inside HA (recorded as a Complexity Tracking entry).
- Configuration is expressed as HA packages under `ha/packages/`, loadable by the
  `packages:` include, and validated before deployment.
- A configuration change is not "done" until it has been loaded by a real HA instance and
  the resulting entity states inspected.

### Media

- Two-way audio requires HTTPS on the client. Plain HTTP is listen-only and must be
  reported as such in the UI rather than silently degraded.
- The intercom exposes a single capture/talk path. Concurrency is a designed-for
  condition, not an error: the second claimant must be told it is busy.
- No stream is preloaded or held open when no human is using it.

### Change Discipline

- The legacy documents are frozen as history. They are not edited to match reality;
  `specs/` describes reality and supersedes them.
- Every task in `tasks.md` names the file it touches and the check that proves it done.

---

## Development Workflow

1. **Specify** — `spec.md` states what and why, with prioritised user stories and
   testable FRs. No implementation choices.
2. **Plan** — `plan.md` states how, passes the Constitution Check, and produces
   `research.md`, `data-model.md`, `contracts/` and `quickstart.md`.
3. **Task** — `tasks.md` is a dependency-ordered checklist grouped by user story, so each
   story is independently deliverable and independently testable.
4. **Analyze** — cross-check spec ↔ plan ↔ tasks for coverage, duplication and
   contradiction before implementation.
5. **Implement** — in task order, stopping at each user-story checkpoint to validate.

Quality gates:

- No plan advances past Phase 0 with an unresolved `[NEEDS CLARIFICATION]`.
- No implementation begins with a Constitution Check violation that is not recorded in
  Complexity Tracking.
- No user story is declared complete without its Independent Test passing.

---

## Governance

This constitution supersedes all other practices in this repository.

- Amendments require a version bump (semver), a recorded rationale, and a migration note
  for any artifact affected.
- Every plan's Constitution Check is evaluated twice: before Phase 0 research and again
  after Phase 1 design.
- Complexity must be justified against Principle VII. "It is how the upstream project
  does it" is not a justification.
- Where this document and the legacy guide conflict, this document wins and the legacy
  guide is left unedited as a historical record.

**Version**: 1.0.0 | **Ratified**: 2026-12-01 | **Last Amended**: 2026-12-01
