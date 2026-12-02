"""Execute the shipped guard scripts against a simulated Home Assistant.

`ha/tests/test_guard.py` renders the policy template on its own. This harness
goes further: it interprets the real `unlock_front`, `unlock_auto`,
`unlock_request`, `unlock_confirm`, `unlock_cancel` and `ring_intercom_record`
sequences, action by action, with a fake state machine, a fake service layer and
a fake clock. It therefore tests the control flow — the order of checks, what is
recorded before each `stop`, the duplicate-collapse branch and the post-delay
re-evaluation — not just the policy expression.

Run:  python -I ha/tests/test_scripts.py
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import yaml
from jinja2 import BaseLoader, Environment

ROOT = pathlib.Path(__file__).resolve().parents[2]
# The scripts contain install-time tokens («DOOR_BUTTON» etc.) until the site is
# resolved. Tests run against the rendered copy when one is supplied, so the
# harness never has to guess what a token means.
SCRIPTS = pathlib.Path(
    __import__("os").environ.get("RING_SCRIPTS", ROOT / "ha" / "scripts" / "unlock_guarded.yaml")
)
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# Fallback ids used when the file still contains tokens.
TOKEN_IDS = {
    "«DOOR_BUTTON»": "button.front_door_open",
    "«RING_EVENT»": "event.front_door_ding",
    "«BATTERY»": "sensor.front_door_battery",
    "«SESSION»": "binary_sensor.front_door_live_session",
}


def load_scripts() -> dict:
    text = SCRIPTS.read_text(encoding="utf-8")
    for token, value in TOKEN_IDS.items():
        text = text.replace(token, value)
    # Le fichier est un mapping {nom_script: définition} SANS clé racine
    # `script:` — c'est ce que Home Assistant attend avec
    # `script: !include_dir_merge_named scripts`.
    return yaml.safe_load(text)


class Stop(Exception):
    def __init__(self, message, response=None):
        super().__init__(message)
        self.response = response


class Context:
    def __init__(self, user_id=""):
        self.user_id = user_id


class FakeHA:
    """Minimal Home Assistant: states, services, events, timers."""

    def __init__(self):
        self.states: dict[str, str] = {
            "input_boolean.auto_unlock_enabled": "off",
            "input_boolean.front_unlock_confirm": "off",
            "input_boolean.front_auto_pending": "off",
            "input_number.unlock_cooldown_seconds": "30",
            "input_number.auto_unlock_delay_seconds": "0",
            "input_datetime.auto_unlock_window_start": "08:00:00",
            "input_datetime.auto_unlock_window_end": "20:00:00",
            "input_text.auto_unlock_weekdays": "mon,tue,wed,thu,fri",
            "input_text.last_unlock_record": "",
            "input_datetime.front_last_unlock_at": "unknown",
            "timer.front_unlock_cooldown": "idle",
            "timer.front_unlock_confirm_window": "idle",
            "button.front_door_open": "unknown",
        }
        self.attrs: dict[str, dict] = {}
        self.events: list[tuple[str, dict]] = []
        self.pressed = 0
        self.press_fails = False
        self.delays: list[float] = []
        self.now = dt.datetime(2026, 11, 30, 10, 0, 0)  # Monday 10:00
        self.scripts = load_scripts()

    # -- state helpers -----------------------------------------------------
    def get(self, entity: str) -> str:
        return self.states.get(entity, "unknown")

    def set(self, entity: str, value: str) -> None:
        self.states[entity] = value

    def state_attr(self, entity: str, attr: str):
        return self.attrs.get(entity, {}).get(attr)

    # -- template environment ---------------------------------------------
    def env(self) -> Environment:
        env = Environment(loader=BaseLoader(), autoescape=False)

        def as_timestamp(value, default=None):
            if isinstance(value, dt.datetime):
                return value.timestamp()
            if isinstance(value, str) and value not in (
                "", "unknown", "unavailable", "none", "idle"
            ):
                try:
                    return dt.datetime.fromisoformat(
                        value.replace("Z", "+00:00")
                    ).timestamp()
                except ValueError:
                    pass
            try:
                return float(value)
            except (TypeError, ValueError):
                return default

        env.filters.update(
            lower=lambda v: str(v).lower(),
            replace=lambda v, a, b: str(v).replace(a, b),
            list=lambda s: list(s),
            max=lambda s: max(s),
            min=lambda s: min(s),
            float=lambda v, d=0.0: (
                float(v) if v not in (None, "", "unknown", "unavailable") else d
            ),
            int=lambda v, d=0: (
                int(float(v)) if v not in (None, "", "unknown", "unavailable") else d
            ),
            round=lambda v, p=0: round(float(v), p),
            to_json=lambda v: json.dumps(v, ensure_ascii=False, default=str),
            default=lambda v, d="", boolean=False: (
                d if (v is None or (boolean and v in ("", None))) else v
            ),
            string=lambda v: str(v),
            length=lambda v: len(v),
        )
        env.globals.update(
            states=self.get,
            is_state=lambda e, s: self.get(e) == s,
            state_attr=self.state_attr,
            now=lambda: self.now,
            timedelta=dt.timedelta,
            as_timestamp=as_timestamp,
        )
        return env

    def render(self, value, variables: dict, context: Context):
        if not isinstance(value, str) or ("{{" not in value and "{%" not in value):
            return value
        env = self.env()
        env.globals["context"] = context
        out = env.from_string(value).render(**variables).strip()
        return out

    def render_value(self, value, variables, context):
        """Render a structure recursively, keeping non-strings as-is."""
        if isinstance(value, dict):
            return {k: self.render_value(v, variables, context) for k, v in value.items()}
        if isinstance(value, list):
            return [self.render_value(v, variables, context) for v in value]
        rendered = self.render(value, variables, context)
        # Preserve booleans/numbers that came from a template.
        if isinstance(rendered, str):
            low = rendered.lower()
            if low in ("true", "false"):
                return low == "true"
            if rendered.replace(".", "", 1).lstrip("-").isdigit():
                return float(rendered) if "." in rendered else int(rendered)
        return rendered

    # -- service layer -----------------------------------------------------
    def call_service(self, service: str, data: dict, variables, context):
        domain = service.split(".")[0]

        if service == "script.unlock_front":
            return self.run("unlock_front", data, context)
        if service == "script.unlock_auto":
            return self.run("unlock_auto", data, context)
        if service == "script.unlock_evaluate":
            result = self.run("unlock_evaluate", data, context)
            # The script stops with `response_variable: guard`, whose value is
            # the rendered reason string. HA exposes it as {"reason": ...}
            # because the caller reads `guard.reason`.
            if isinstance(result, dict):
                return result
            return {"reason": result}
        if service == "script.unlock_request":
            return self.run("unlock_request", data, context)
        if service == "script.unlock_confirm":
            return self.run("unlock_confirm", data, context)
        if service == "script.unlock_cancel":
            return self.run("unlock_cancel", data, context)
        if service == "script.ring_intercom_record":
            return self.run("ring_intercom_record", data, context)
        if service == "script.ring_intercom_record_ring":
            return self.run("ring_intercom_record_ring", data, context)

        target = data.get("target", {}).get("entity_id")
        payload = data.get("data", {})
        # HA merges the step's `target:` and `data:` into one call payload, so
        # accept the data fields at the top level too.
        payload = {**{k: v for k, v in data.items() if k != "target"}, **payload}

        if service == "input_boolean.turn_on":
            self.set(target, "on")
        elif service == "input_boolean.turn_off":
            self.set(target, "off")
        elif service == "input_text.set_value":
            self.set(target, str(payload.get("value", "")))
        elif service == "input_datetime.set_datetime":
            self.set(target, payload.get("datetime", self.now.isoformat()))
        elif service == "timer.start":
            self.set(target, "active")
            duration = payload.get("duration")
            if isinstance(duration, (int, float)):
                finish = self.now + dt.timedelta(seconds=float(duration))
                self.attrs.setdefault(target, {})["finishes_at"] = finish.isoformat()
        elif service == "timer.cancel":
            self.set(target, "idle")
            self.attrs.pop(target, None)
        elif service == "button.press":
            if self.press_fails:
                raise RuntimeError("button press failed")
            self.pressed += 1
        elif service == "notify.persistent_notification":
            self.events.append(("notify", payload))
        elif service.startswith("rest_command."):
            # Spec 007 : webhook sortant vers LCD, hors périmètre de ce harnais.
            self.events.append((service, payload))
        else:
            raise AssertionError(f"unexpected service {service}")
        return None

    # -- interpreter -------------------------------------------------------
    def run(self, name: str, call_data: dict, context: Context, capture=False):
        body = self.scripts[name]
        # Each script gets its own variable scope, as HA does: a callee cannot
        # overwrite the caller's variables.
        variables = {}
        for field, spec in (body.get("fields") or {}).items():
            variables[field] = call_data.get(field, spec.get("default"))
        for k, v in (body.get("variables") or {}).items():
            variables[k] = self.render_value(v, variables, context)
        try:
            return self.run_sequence(body["sequence"], variables, context, capture)
        except Stop as stop:
            # A script's return value is what its `stop` hands back. Any other
            # `stop` (a refusal) returns None, which is what HA does too.
            return stop.response

    def run_sequence(self, sequence, variables, context, capture=False):
        result = None
        for step in sequence:
            out = self.run_step(step, variables, context)
            # A `response_variable` on a service step is a call result, not the
            # script's return value; only `stop:` returns from a script.
            if out is not None and "response_variable" not in step:
                result = out
        return result

    def run_step(self, step, variables, context):
        if not isinstance(step, dict):
            raise AssertionError(f"bad step {step!r}")

        if "variables" in step:
            for k, v in step["variables"].items():
                variables[k] = self.render_value(v, variables, context)
            return None

        if "service" in step:
            data = self.render_value(step.get("data", {}), variables, context)
            target = step.get("target")
            if target:
                data["target"] = self.render_value(target, variables, context)
            result = self.call_service(step["service"], data, variables, context)
            # `response_variable` stores the called script's return value in a
            # variable of the calling sequence, exactly as HA does.
            rv = step.get("response_variable")
            if rv:
                variables[rv] = result
            return result

        if "event" in step:
            payload = self.render_value(step.get("event_data", {}), variables, context)
            self.events.append((step["event"], payload))
            return None

        if "delay" in step:
            spec = self.render_value(step["delay"], variables, context)
            # HA accepts either a scalar or a mapping ({seconds: n}).
            if isinstance(spec, dict):
                spec = spec.get("seconds", 0)
            self.delays.append(float(spec))
            return None

        if "if" in step:
            ok = all(
                self.check_condition(c, variables, context) for c in step["if"]
            )
            branch = step.get("then") if ok else step.get("else")
            if branch:
                return self.run_sequence(branch, variables, context)

        if "stop" in step:
            # `stop: <message>` with `response_variable: name` returns the
            # variable's value to the caller, exactly as HA does.
            response = None
            rv = step.get("response_variable")
            if rv:
                response = variables.get(rv)
            raise Stop(self.render(step["stop"], variables, context), response=response)

        return None

    def check_condition(self, cond, variables, context):
        if "condition" in cond:  # {"condition": "template", "value_template": ...}
            return bool(self.render_value(cond["value_template"], variables, context))
        if cond.get("condition") == "state":
            return self.get(cond["entity_id"]) == cond["state"]
        raise AssertionError(f"unsupported condition {cond}")


def main() -> int:
    failures = 0
    checks = 0

    def expect(name, got, want):
        nonlocal failures, checks
        checks += 1
        if got != want:
            failures += 1
            print(f"FAIL {name}: got {got!r}, want {want!r}")
        else:
            print(f"ok   {name}: {got}")

    # Une clé racine `script:` fait créer par Home Assistant un script nommé
    # « script » et désactive les neuf vrais scripts. C'est arrivé une fois :
    # ce contrôle empêche la régression.
    racine = yaml.safe_load(SCRIPTS.read_text(encoding="utf-8"))
    expect("fichier de scripts sans clé racine « script »",
           "script" in racine, False)

    def last_record(ha):
        raw = ha.get("input_text.last_unlock_record")
        return json.loads(raw) if raw.startswith("{") else {}

    def unlock_events(ha):
        return [p for n, p in ha.events if n == "ring_intercom_unlock"]

    # ---------------------------------------------------------------- U3-1
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.run("unlock_request", {"door": "front"}, Context("user-1"))
    expect("U3-1a request arms, no press", (ha.get("input_boolean.front_unlock_confirm"), ha.pressed),
           ("on", 0))
    ha.run("unlock_confirm", {"door": "front"}, Context("user-1"))
    rec = last_record(ha)
    expect("U3-1b confirm performs once", (ha.pressed, rec.get("outcome")), (1, "performed"))
    expect("U3-1c actor recorded", rec.get("actor"), "user-1")
    expect("U3-1d cooldown armed", ha.get("timer.front_unlock_cooldown"), "active")
    expect("U3-1e timestamp written",
           ha.get("input_datetime.front_last_unlock_at") != "unknown", True)

    # ---------------------------------------------------------------- U3-2
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.run("unlock_request", {"door": "front"}, Context("user-1"))
    ha.run("unlock_cancel", {"door": "front"}, Context("user-1"))
    expect("U3-2 dismiss records refusal",
           (ha.pressed, last_record(ha).get("reason")), (0, "confirmation_declined"))

    # confirm without an armed request
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.run("unlock_confirm", {"door": "front"}, Context("user-1"))
    expect("U3-2b unarmed confirm refuses",
           (ha.pressed, last_record(ha).get("reason")), (0, "confirmation_declined"))

    # ---------------------------------------------------------------- U3-4
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.set("input_datetime.front_last_unlock_at", "2026-11-30 09:59:50")
    ha.run("unlock_front", {"source": "manual", "confirmed": True}, Context("user-1"))
    expect("U3-4 cooldown refuses second",
           (ha.pressed, last_record(ha).get("reason")), (0, "cooldown_active"))

    # cooldown applies to an unlock that did not come from the dashboard (FR-015)
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.set("input_datetime.front_last_unlock_at", "2026-11-30 09:59:50")
    ha.run("unlock_front", {"source": "auto"}, Context(""))
    expect("FR-015 auto path shares the cooldown",
           (ha.pressed, last_record(ha).get("reason")), (0, "cooldown_active"))

    # ---------------------------------------------------------------- U3-5
    # Home Assistant has no try/catch for service calls: `continue_on_error`
    # continues without exposing the error. The only observable failure is the
    # entity becoming unavailable, which is what the script checks.
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.set("button.front_door_open", "unavailable")
    ha.run("unlock_front", {"source": "manual", "confirmed": True}, Context("user-1"))
    expect("U3-5 unavailable button refused before the press",
           (ha.pressed, last_record(ha).get("reason")), (0, "precondition_lost"))

    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.set("button.front_door_open", "unknown")  # never pressed yet
    ha.run("unlock_front", {"source": "manual", "confirmed": True}, Context("user-1"))
    expect("U3-5b a never-pressed button (unknown) still opens",
           (ha.pressed, last_record(ha).get("outcome")), (1, "performed"))

    # The press taking the entity down afterwards is recorded as failed.
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")

    original = ha.call_service

    def press_then_drop(service, data, variables, context):
        out = original(service, data, variables, context)
        if service.startswith("rest_command."):
            return None  # spec 007 : webhook sortant, hors périmètre du harnais
        if service == "button.press":
            ha.set("button.front_door_open", "unavailable")
        return out

    ha.call_service = press_then_drop
    ha.run("unlock_front", {"source": "manual", "confirmed": True}, Context("user-1"))
    expect("U3-5c press that drops the entity records failed",
           last_record(ha).get("reason"), "button_failed")

    # ---------------------------------------------------------------- U4-1
    ha = FakeHA()  # kill switch off by default
    ha.run("unlock_auto", {"door": "front"}, Context(""))
    expect("U4-1 disabled refuses",
           (ha.pressed, last_record(ha).get("reason")), (0, "disabled"))

    # ---------------------------------------------------------------- U4-2
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.run("unlock_auto", {"door": "front"}, Context(""))
    expect("U4-2 in-window opens once", (ha.pressed, last_record(ha).get("outcome")),
           (1, "performed"))

    # ---------------------------------------------------------------- U4-3
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.now = dt.datetime(2026, 11, 30, 21, 0, 0)
    ha.run("unlock_auto", {"door": "front"}, Context(""))
    expect("U4-3 outside window refuses",
           (ha.pressed, last_record(ha).get("reason")), (0, "outside_schedule"))

    # ---------------------------------------------------------------- U4-4
    # duplicate inside the delay: the pending flag is set by the first run
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.set("input_boolean.front_auto_pending", "on")
    ha.run("unlock_auto", {"door": "front"}, Context(""))
    expect("U4-4 duplicate collapsed",
           (ha.pressed, last_record(ha).get("reason")), (0, "duplicate_collapsed"))

    # ---------------------------------------------------------------- U4-5
    # kill switch turned off during the delay -> abandoned/precondition_lost
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.set("input_number.auto_unlock_delay_seconds", "10")
    original_delay = ha.run_step

    def delay_then_disable(step, variables, context):
        out = original_delay(step, variables, context)
        if "delay" in step:
            ha.set("input_boolean.auto_unlock_enabled", "off")  # operator kills it
        return out

    ha.run_step = delay_then_disable
    ha.run("unlock_auto", {"door": "front"}, Context(""))
    expect("U4-5 abandoned after delay",
           (ha.pressed, last_record(ha).get("outcome"), last_record(ha).get("reason")),
           (0, "abandoned", "precondition_lost"))

    # ---------------------------------------------------------------- events
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    ha.run("unlock_front", {"source": "manual", "confirmed": True}, Context("user-1"))
    ev = unlock_events(ha)[-1]
    # Spec 007 : l'événement porte aussi le code logement, pour que LCD sache
    # quel foyer a ouvert quelle porte.
    # ------------------------------------------------- spec 007 : entrée LCD
    # `lcd_ouvrir_porte` est le seul service appelé par l'application LCD. Il
    # traduit (logement_id, porte) et délègue à unlock_front : une seule
    # pression, et le logement remonte dans l'audit.
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    sortie = ha.run(
        "lcd_ouvrir_porte",
        {"logement_id": "log1", "porte": "front", "actor": "lcd-app", "source": "manuel"},
        Context(""),
    )
    rec = last_record(ha)
    expect("Spec 007 lcd_ouvrir_porte ouvre une seule fois",
           (ha.pressed, rec.get("outcome")), (1, "performed"))
    expect("Spec 007 le logement remonte dans l'audit",
           [rec.get("door"), rec.get("logement")], ["front", "log1"])
    expect("Spec 007 la réponse porte l'objet logique",
           (sortie or {}).get("objet"), "log1_ouvrir_front")
    # Contrat exact de `lcd.ouvrir_porte` : un verdict {ok, reason}. Un script
    # muet est compté comme ÉCHEC par l'intégration, donc une ouverture
    # réussie passerait pour un refus à v2.
    expect("Spec 007 verdict de succès lisible par l'intégration",
           (sortie or {}).get("ok"), True)

    # La confirmation doit être exigée quel que soit le nom de source employé :
    # « manuel » (LCD) et « manual » (interne). Cet écart rendait le refus
    # inopérant et la porte s'ouvrait sans confirmation.
    for nom_source in ("manuel", "manual"):
        ha = FakeHA()
        ha.set("input_boolean.auto_unlock_enabled", "on")
        verdict = ha.run("unlock_front", {
            "porte": "front", "logement": "log1",
            "source": nom_source, "confirme": False,
        }, Context(""))
        expect(f"Spec 007 source « {nom_source} » sans confirmation : refus",
               ((verdict or {}).get("ok"), ha.pressed), (False, 0))

    # Un refus doit aussi porter son verdict, avec un motif du vocabulaire v2.
    ha = FakeHA()
    ha.set("input_boolean.front_unlock_confirm", "on")
    ha.set("input_datetime.front_last_unlock_at", "2026-11-30 09:59:55")
    sortie = ha.run("lcd_ouvrir_porte",
                    {"logement_id": "log1", "porte": "front"}, Context(""))
    expect("Spec 007 verdict de refus avec motif",
           ((sortie or {}).get("ok"), (sortie or {}).get("reason")),
           (False, "cooldown_active"))

    # Un logement vide ne doit pas produire d'objet logique bancal.
    ha = FakeHA()
    ha.set("input_boolean.auto_unlock_enabled", "on")
    sortie = ha.run(
        "lcd_ouvrir_porte", {"porte": "front", "source": "manuel"}, Context("")
    )
    expect("Spec 007 sans logement : objet vide, ouverture quand même",
           ((sortie or {}).get("objet"), ha.pressed), ("", 1))

    expect("FR-012 event carries every field",
           sorted(ev.keys()),
           ["actor", "at", "door", "logement", "outcome", "reason", "source"])

    print(f"\n{checks - failures}/{checks} script scenarios passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
