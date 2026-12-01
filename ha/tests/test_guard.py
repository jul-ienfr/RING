"""Offline harness for the guard-policy template in ha/scripts/unlock_guarded.yaml.

It renders the *shipped* template — read straight out of the YAML — with a small
stand-in for the Home Assistant template functions the policy uses, so the
scenarios below exercise what will actually run rather than a copy of it.

Covers quickstart U3-4 and U4-1 … U4-8, plus midnight crossing and the
restart case from research R5/R7.

Run:  python -I ha/tests/test_guard.py
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys

import yaml
from jinja2 import BaseLoader, Environment

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "ha" / "scripts" / "unlock_guarded.yaml"

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def as_timestamp(value, default=None):
    """Mirror of HA's as_timestamp: parse datetimes/ISO strings or return default."""
    if isinstance(value, dt.datetime):
        return value.timestamp()
    if isinstance(value, str) and value not in ("", "unknown", "unavailable", "none"):
        try:
            return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
        except ValueError:
            pass
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


class States:
    def __init__(self, values: dict[str, str], attrs: dict | None = None):
        self.values = values
        self.attrs = attrs or {}

    def get(self, entity: str) -> str:
        return self.values.get(entity, "unknown")

    __call__ = get


def make_env(state: States, now: dt.datetime) -> Environment:
    env = Environment(loader=BaseLoader(), autoescape=False)
    env.filters["lower"] = lambda v: str(v).lower()
    env.filters["replace"] = lambda v, a, b: str(v).replace(a, b)
    env.filters["list"] = lambda seq: list(seq)
    env.filters["max"] = lambda seq: max(seq)
    env.filters["min"] = lambda seq: min(seq)
    env.filters["float"] = lambda v, d=0.0: (
        float(v) if v not in (None, "", "unknown", "unavailable") else d
    )
    env.filters["int"] = lambda v, d=0: (
        int(float(v)) if v not in (None, "", "unknown", "unavailable") else d
    )
    env.globals.update(
        states=state,
        is_state=lambda e, s: state(e) == s,
        state_attr=lambda e, a: state.attrs.get(e, {}).get(a),
        now=lambda: now,
        timedelta=dt.timedelta,
        as_timestamp=as_timestamp,
    )
    return env


def evaluate(env: Environment, door: str = "front", mode: str = "auto") -> str:
    """Render the policy template exactly as HA would and return its reason."""
    doc = yaml.safe_load(SCRIPT.read_text(encoding="utf-8"))
    seq = doc["script"]["unlock_evaluate"]["sequence"]
    template = next(s for s in seq if "variables" in s)["variables"]["guard"]["reason"]
    return env.from_string(str(template)).render(door=door, mode=mode).strip()


def scenario_now(day_name: str, hhmmss: str) -> dt.datetime:
    """A fixed local datetime for a given weekday name/time (week of 2026-11-30)."""
    base = dt.datetime(2026, 11, 30)  # Monday
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return base + dt.timedelta(days=DAYS.index(day_name), hours=h, minutes=m, seconds=s)


def run() -> int:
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

    def ctx(*, enabled="off", start="08:00:00", end="20:00:00",
            weekdays="mon,tue,wed,thu,fri", cooldown=30,
            last=None, timer="idle", finishes=None, now=None):
        values = {
            "input_boolean.auto_unlock_enabled": enabled,
            "input_datetime.auto_unlock_window_start": start,
            "input_datetime.auto_unlock_window_end": end,
            "input_text.auto_unlock_weekdays": weekdays,
            "input_number.unlock_cooldown_seconds": str(cooldown),
            "timer.front_unlock_cooldown": timer,
            "input_datetime.front_last_unlock_at": (
                last.strftime("%Y-%m-%d %H:%M:%S") if last else "unknown"
            ),
        }
        attrs = {}
        if finishes:
            attrs["timer.front_unlock_cooldown"] = {
                "finishes_at": finishes.isoformat(timespec="seconds")
            }
        return make_env(States(values, attrs), now)

    # --- U4-1 / FR-018 / FR-026 : disabled wins over everything ------------
    expect("U4-1 disabled first",
           evaluate(ctx(enabled="off", now=scenario_now("mon", "10:00:00"))), "disabled")

    expect("U4-1 disabled beats empty weekdays",
           evaluate(ctx(enabled="off", start="00:00:00", end="00:00:00", weekdays="",
                        now=scenario_now("mon", "10:00:00"))), "disabled")

    # --- U4-2 : enabled, inside window -------------------------------------
    expect("U4-2 inside window",
           evaluate(ctx(enabled="on", now=scenario_now("mon", "10:00:00"))), "ok")

    # --- U4-3 : outside window ---------------------------------------------
    expect("U4-3 after end",
           evaluate(ctx(enabled="on", now=scenario_now("mon", "21:00:00"))),
           "outside_schedule")

    expect("U4-3 weekday not selected",
           evaluate(ctx(enabled="on", now=scenario_now("sat", "10:00:00"))),
           "outside_schedule")

    # --- U4-7 : midnight-crossing window 22:00-06:00 ------------------------
    all_days = "mon,tue,wed,thu,fri,sat,sun"
    expect("U4-7 23:00 in",
           evaluate(ctx(enabled="on", start="22:00:00", end="06:00:00",
                        weekdays=all_days, now=scenario_now("mon", "23:00:00"))), "ok")

    expect("U4-7 05:00 in (start day mon)",
           evaluate(ctx(enabled="on", start="22:00:00", end="06:00:00",
                        weekdays=all_days, now=scenario_now("tue", "05:00:00"))), "ok")

    expect("U4-7 07:00 out",
           evaluate(ctx(enabled="on", start="22:00:00", end="06:00:00",
                        weekdays=all_days, now=scenario_now("tue", "07:00:00"))),
           "outside_schedule")

    # Crossing midnight, but Monday not selected: Tue 05:00 must be OUT.
    expect("cross-midnight start day respected",
           evaluate(ctx(enabled="on", start="22:00:00", end="06:00:00",
                        weekdays="tue,wed,thu,fri,sat",
                        now=scenario_now("tue", "05:00:00"))), "outside_schedule")

    # --- U4-8 : empty / garbage weekday field fails closed -----------------
    expect("U4-8 empty weekdays",
           evaluate(ctx(enabled="on", weekdays="", now=scenario_now("mon", "10:00:00"))),
           "outside_schedule")

    expect("U4-8 unparseable weekdays",
           evaluate(ctx(enabled="on", weekdays="monday,funday",
                        now=scenario_now("mon", "10:00:00"))), "outside_schedule")

    # --- 24-hour window: start == end --------------------------------------
    expect("start==end is 24h",
           evaluate(ctx(enabled="on", start="00:00:00", end="00:00:00",
                        weekdays="sat,sun", now=scenario_now("sun", "03:00:00"))), "ok")

    # --- manual mode ignores the kill switch and the schedule --------------
    expect("manual works with auto-unlock off",
           evaluate(ctx(enabled="off", now=scenario_now("mon", "03:00:00")),
                    mode="manual"), "ok")

    # --- U3-4 / FR-014 / FR-015 : cooldown in both modes -------------------
    last = scenario_now("mon", "10:00:00") - dt.timedelta(seconds=10)
    env = ctx(enabled="on", last=last, now=scenario_now("mon", "10:00:00"))
    expect("U3-4 cooldown (auto)", evaluate(env), "cooldown_active")
    expect("U3-4 cooldown (manual)", evaluate(env, mode="manual"), "cooldown_active")

    last = scenario_now("mon", "10:00:00") - dt.timedelta(seconds=31)
    expect("cooldown expired after 31s",
           evaluate(ctx(enabled="on", last=last, now=scenario_now("mon", "10:00:00")),
                    mode="manual"), "ok")

    # Running timer blocks even when the timestamp says otherwise.
    expect("active timer blocks",
           evaluate(ctx(enabled="on", timer="active", now=scenario_now("mon", "10:00:00")),
                    mode="manual"), "cooldown_active")

    # Restart case (R5/R7): the timestamp already aged out, but the restored
    # timer's finish time is still inside the cooldown window -> block.
    now = scenario_now("mon", "10:00:00")
    expect("restored timer blocks",
           evaluate(ctx(enabled="on", timer="idle",
                        last=now - dt.timedelta(seconds=40),
                        finishes=now - dt.timedelta(seconds=20), now=now),
                    mode="manual"), "cooldown_active")

    # cooldown 0 disables the timestamp rule, but not a running timer.
    last = scenario_now("mon", "10:00:00") - dt.timedelta(seconds=1)
    expect("cooldown 0 permits",
           evaluate(ctx(enabled="on", cooldown=0, last=last,
                        now=scenario_now("mon", "10:00:00")), mode="manual"), "ok")

    # --- unvalidated window fails closed -----------------------------------
    expect("missing window bounds fail closed",
           evaluate(ctx(enabled="on", start="unknown", end="unknown",
                        now=scenario_now("mon", "10:00:00"))), "outside_schedule")

    print(f"\n{checks - failures}/{checks} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run())
