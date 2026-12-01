# Ring Intercom — Home Assistant Integration

**Project**: Home Assistant integration for a Ring Intercom (video doorbell) — two-way talk,
live video, deliberate door unlock, and off-by-default guarded auto-unlock.

## The specification is authoritative

| Document | Purpose |
|---|---|
| [specs/001-ring-intercom-ha/spec.md](specs/001-ring-intercom-ha/spec.md) | **What and why** — user stories, requirements, success criteria |
| [specs/001-ring-intercom-ha/plan.md](specs/001-ring-intercom-ha/plan.md) | **How** — technical context, constitution gate, structure |
| [specs/001-ring-intercom-ha/tasks.md](specs/001-ring-intercom-ha/tasks.md) | **Work** — dependency-ordered checklist by user story |
| [specs/001-ring-intercom-ha/research.md](specs/001-ring-intercom-ha/research.md) | Every unknown resolved or marked |
| [specs/001-ring-intercom-ha/data-model.md](specs/001-ring-intercom-ha/data-model.md) | State, invariants, transitions |
| [specs/001-ring-intercom-ha/contracts/](specs/001-ring-intercom-ha/contracts/) | Package surface, entity naming |
| [specs/001-ring-intercom-ha/quickstart.md](specs/001-ring-intercom-ha/quickstart.md) | Runnable validation checks |
| [specs/001-ring-intercom-ha/analyze.md](specs/001-ring-intercom-ha/analyze.md) | Review findings and traceability |
| [.specify/memory/constitution.md](.specify/memory/constitution.md) | Governing principles |

## History

[Ring_Intercom_Home_Assistant_Documentation.md](Ring_Intercom_Home_Assistant_Documentation.md)
is the **frozen historical record** of the pre-SpecKit plan. It is superseded by `specs/`. It
is retained because `specs/001-ring-intercom-ha/analyze.md` cites it line by line.

Do not implement from it. Its door-unlock calls target a `lock` entity the Ring integration
does not create, its automation triggers never fire, and its configuration file does not parse.
See `analyze.md` §4 for the specific defects.

## Key decisions

| Decision | Rationale |
|---|---|
| Unlock is `button.press` on the Ring door button | Ring exposes intercom door-open as a button, not a lock |
| Ring detection is on the `event` entity | The binary sensor is deprecated; an event entity has no `on` state |
| One script is the only path that opens a door | Guardrails are unimplementable otherwise |
| Kill switch carries `initial: off` explicitly | A bare `input_boolean` restores its previous state across a restart |
| Per-door cooldown derived from a stored timestamp | A timer that expires offline cannot hide a pre-restart unlock |
| Auto-unlock is P3 and off by default | Anyone who rings inside the window is admitted — an accepted risk, stated |
| PIN flow is out of scope | The legacy `input_text` comparison is not an access-control mechanism |
| Every community component pinned to a tag | The legacy guide names no version for any of them |
| No hour estimates | The legacy totals did not reconcile with its own step tables |

## Project structure

```
Ring/
├── .specify/memory/constitution.md        # governing principles
├── specs/001-ring-intercom-ha/            # specification, plan, tasks, contracts
├── ha/packages/ring_intercom.yaml         # guard policy (to be written — T006)
├── ha/scripts/unlock_guarded.yaml         # the only unlock path (to be written — T009)
├── ha/dashboards/intercom.yaml            # resident and admin views (to be written — T017)
├── docs/                                  # pointers into specs/
├── Ring_Intercom_Home_Assistant_Documentation.md   # FROZEN historical record
├── README.md
└── CHANGELOG.md
```

## Fast path

1. Read [spec.md](specs/001-ring-intercom-ha/spec.md) — the six user stories.
2. Read [plan.md](specs/001-ring-intercom-ha/plan.md) — the constitution gate and conditions.
3. Execute [tasks.md](specs/001-ring-intercom-ha/tasks.md) in order, stopping at each story
   checkpoint.
4. Validate with [quickstart.md](specs/001-ring-intercom-ha/quickstart.md) — Q before deploy,
   U after.

---

*The specification is the source of truth. Documentation outside `specs/` links to it and does
not restate it.*
