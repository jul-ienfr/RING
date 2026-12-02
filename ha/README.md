# Ring Intercom — Home Assistant wiring

This file is the operator runbook for the configuration in this directory. It records only
what cannot live in the YAML: where each file is loaded from, which borrowed entity ids must
be resolved at install, and which assumptions the code cannot check for itself.

The specification is authoritative: `specs/001-ring-intercom-ha/spec.md`.

---

## What loads what

| File | Loads via | Owns |
|---|---|---|
| `packages/ring_intercom.yaml` | `homeassistant: packages: !include_dir_named packages` | helpers, per-door state, derived status sensors |
| `scripts/unlock_guarded.yaml` | `script: !include_dir_merge_named scripts` | `script.unlock_front` (the only door-open path), `unlock_evaluate`, `unlock_auto`, `ring_intercom_record` |

`configuration.yaml` needs exactly these two lines, once:

```yaml
homeassistant:
  packages: !include_dir_named packages

script: !include_dir_merge_named scripts
```

(`homeassistant:` and `script:` blocks merge with any existing ones — an install that
already has a `packages:` list adds the directory form, not a second key.)

`scripts/unlock_guarded.yaml` is already a `{script name: definition}` mapping,
**without** a top-level `script:` key. That is what
`!include_dir_merge_named` expects. A top-level `script:` key would make Home
Assistant create one script literally named `script` and disable every real
script with `not a valid option`. Verified on a real Home Assistant instance;
`ha/tests/test_scripts.py` fails loudly if the key comes back.

---

## Install substitutions to resolve once (quickstart Q-03)

| Placeholder | Where it is written | How to resolve |
|---|---|---|
| `<DOOR_BUTTON>` | `scripts/unlock_guarded.yaml`, `script.unlock_front`, variable `door_button` — **exactly one occurrence** (Q-08) | Developer Tools → States, filter `button.` and the intercom's device name. The Ring integration exposes door-open as a **button**, never a `lock` (research R2). |
| Door key | All per-door helper ids (`timer.front_unlock_cooldown`, `input_datetime.front_last_unlock_at`, `input_boolean.front_auto_pending`) | `front` is the worked example; the key must match across all three. |
| `<RING_EVENT>` | Not referenced by the guard package. Resolved when the ring automation is added (T042). | Developer Tools → States, filter `event.` |

Do not copy an entity id from any `.md` file in this repository into YAML. The contract's
`button.front_door_open` is an **example** (`entity-naming.contract.md`, rule 4).

---

## What the guard policy does

Evaluation order is fixed by `data-model.md` (`disabled` first, FR-026):

```
mode: auto    disabled → outside_schedule → cooldown_active → ok
mode: manual  cooldown_active → ok
```

Manual unlocks do **not** consult the kill switch or the schedule: that switch governs
opening without a human present (FR-018/FR-019), and the shipped default is off. A manual
unlock with auto-unlock off is the normal state of a fresh install; refusing it would make
the dashboard unusable. Both modes share the cooldown (FR-015).

Cooldown is derived, not read from the timer alone:

```
last = max(state(input_datetime.<key>_last_unlock_at), timer restore point)
active if timer.<key>_unlock_cooldown is active, or now() - last < cooldown_seconds
```

A timer that expired while Home Assistant was down cannot hide a pre-restart unlock (R5/R7).
`unlock_front` writes the timestamp **before** starting the timer, so a timer that fails to
start cannot leave the door unlocked and unguarded.

---

## Contrat avec `lcd.ouvrir_porte` (intégration LCD)

Le service `lcd.ouvrir_porte` exécute un script et attend de lui un verdict
`{ok, reason}`. Un script muet est compté comme **échec** : une ouverture
réussie passerait pour un refus.

- `unlock_front` reçoit `porte`, `logement` (ou `logement_id`), `confirme`
  (ou `confirmed`) et `source`.
- Chaque `stop` retourne une variable nommée `verdict`, avec `ok` et `reason`.
  `reason` vide signifie succès ; sinon le vocabulaire de v2 s'applique
  (`cooldown_active`, `confirmation_requise`, `garde_refusee`…).
- `source` accepte `manuel` **et** `manual`. La condition de confirmation
  compare à `manual` : avant normalisation, `manuel` la rendait toujours
  fausse et la porte s'ouvrait **sans confirmation**. `ha/tests/test_scripts.py`
  vérifie les deux noms.

## Règle de déploiement : la carte de talk ne doit pas contourner le garde-fou

`ring_intercom_talk_ha_card` accepte `tuer_action` = script, button, lock,
switch ou n'importe quel domaine.service. C'est une **seconde porte
d'ouverture**, à côté de `script.unlock_front` : configurée sur un `button.*`
Ring brut, elle saute le cooldown, le kill-switch et l'audit que ce dépôt met
en place.

Règle, non négociable au déploiement :

```yaml
tuer_action: script.lcd_ouvrir_porte   # ou script.unlock_front
```

Jamais `button.*`, `lock.*`, `switch.*`. La carte ne peut pas l'imposer ; une
revue d'installation le doit. Contrat côté LCD :
`specs/007-intercom-ring-lcd/contracts/ouverture.contract.md`.

## Assumptions the code cannot verify

| # | Assumption | Impact if false | Where checked |
|---|---|---|---|
| A1 | `timer.<key>_unlock_cooldown` supports `duration` passed at `timer.start` (float or `HH:MM:SS`) | Cooldown silently uses the 30 s placeholder | U3-4 with cooldown set to 5 s |
| A2 | `button.press` has **no acknowledgement**; the integration raises on failure | A press that succeeds upstream but never reaches the device is recorded as `performed` | U3-5 forces the failure path |
| A3 | `input_datetime.set_datetime` accepts `datetime:` with the `Y-m-d H:M:S` format | Cooldown timestamp not written; the timer alone enforces it | Q-05 |
| A4 | `context.user_id` is populated for a dashboard-triggered script, empty for an automation | The `actor` field is blank in the audit record | U3-1 confirms the actor appears |

**Deviation on `actor`**: the record stores the Home Assistant **user id**
(`context.user_id`), not the account display name that `data-model.md` asks for. Templates
have no access to the auth store, so resolving id → display name inside the script would
require a custom component or a `person` lookup that may not exist. The id is the stable,
unforgeable identity; the audit view (T020) can render the name by joining against the user
list. If the household prefers the name in the record itself, that is a small addition to
the audit view, not to the guard package.
| A5 | An `event` entity's `event_type` for a press is stable across models | The ring automation needs an `event_type` filter resolved at install | Q-06, T042 |

---

## Known limitations carried from the plan

- **Snapshots** (FR-005) are unavailable on Home Assistant ≥ 2026.10 (`aiortc#1447`,
  research R14). The video card must hide the control and state the reason; the guard
  package is not involved.
- **Auto-unlock** (US4) is off by default and its ring automation is not part of this
  package on purpose: `tasks.md` gates US4 behind validated US3 + US1. The helpers exist so
  the automation has something to call when it is added.
- **Two doors** (US5): adding the second door means copying the three per-door helpers and
  one script pair with the second key. Nothing is shared except the policy inputs, which is
  what makes FR-025 checkable by inspection.
