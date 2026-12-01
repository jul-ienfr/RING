# Documentation Index

**Ring Intercom — Home Assistant Integration**

The specification lives in `specs/`. This directory contains pointers, not content — a fact
that lives in two places drifts, and this project has already paid for that lesson.

## Read in this order

| # | Document | Purpose |
|---|---|---|
| 1 | [../specs/001-ring-intercom-ha/spec.md](../specs/001-ring-intercom-ha/spec.md) | What the system must do, and how success is measured |
| 2 | [../specs/001-ring-intercom-ha/plan.md](../specs/001-ring-intercom-ha/plan.md) | How it is built, and the constitution gate it passes |
| 3 | [../specs/001-ring-intercom-ha/tasks.md](../specs/001-ring-intercom-ha/tasks.md) | The dependency-ordered work list |
| 4 | [../specs/001-ring-intercom-ha/quickstart.md](../specs/001-ring-intercom-ha/quickstart.md) | The checks that prove each step |
| 5 | [../specs/001-ring-intercom-ha/analyze.md](../specs/001-ring-intercom-ha/analyze.md) | Why the previous plan was replaced |

## Reference

| Document | Purpose |
|---|---|
| [../.specify/memory/constitution.md](../.specify/memory/constitution.md) | Governing principles |
| [../specs/001-ring-intercom-ha/research.md](../specs/001-ring-intercom-ha/research.md) | Resolved unknowns and their evidence |
| [../specs/001-ring-intercom-ha/data-model.md](../specs/001-ring-intercom-ha/data-model.md) | State and invariants |
| [../specs/001-ring-intercom-ha/contracts/ha-package.contract.md](../specs/001-ring-intercom-ha/contracts/ha-package.contract.md) | Package surface and invariants |
| [../specs/001-ring-intercom-ha/contracts/entity-naming.contract.md](../specs/001-ring-intercom-ha/contracts/entity-naming.contract.md) | Entity ids, including forbidden ones |
| [../specs/001-ring-intercom-ha/checklists/requirements.md](../specs/001-ring-intercom-ha/checklists/requirements.md) | Specification quality gate |
| [../specs/001-ring-intercom-ha/checklists/plan.md](../specs/001-ring-intercom-ha/checklists/plan.md) | Plan quality gate |

## Topic map

These used to be separate files here. Each now lives in exactly one place:

| Topic | Where it actually is |
|---|---|
| Scope, profiles, decisions | `spec.md` — user story priorities and Assumptions |
| Model detection and path routing | `spec.md` FR-033/FR-034; `research.md` R8; `tasks.md` T025/T035 |
| Guarded auto-unlock and cascade | `spec.md` US4/US5; `data-model.md` Guard Policy; `contracts/ha-package.contract.md` |
| Configuration reference | `contracts/ha-package.contract.md` |
| Project comparison and dependencies | `plan.md` Primary Dependencies; `research.md` R9 |
| Roadmap | `tasks.md` |

## History

[../Ring_Intercom_Home_Assistant_Documentation.md](../Ring_Intercom_Home_Assistant_Documentation.md)
is the frozen pre-SpecKit plan. It is read only by `analyze.md`, line by line. Do not
implement from it.

The previous summaries are retained, clearly marked as superseded, so nothing is lost:

| Legacy file | Superseded by |
|---|---|
| [01-overview.md](01-overview.md) | `spec.md` (stories, assumptions), `plan.md` |
| [02-model-detection.md](02-model-detection.md) | `spec.md` FR-033/FR-034, `research.md` R8 |
| [03-guarded-auto-unlock.md](03-guarded-auto-unlock.md) | `data-model.md` Guard Policy, `contracts/ha-package.contract.md` |
| [04-roadmap.md](04-roadmap.md) | `tasks.md` |
| [05-projects.md](05-projects.md) | `plan.md` Primary Dependencies, `research.md` R9 |
| [06-configuration.md](06-configuration.md) | `contracts/ha-package.contract.md` |
| [overview.md](overview.md) | orphan duplicate of 01-overview.md — marked for removal in `tasks.md` T067 |

Each of these carries defects documented in `analyze.md`. They are not updated to match
reality: `specs/` describes reality, and the two must not compete.

---

*If you are editing this file to add a fact, add the fact to `specs/` instead and link to it.*
