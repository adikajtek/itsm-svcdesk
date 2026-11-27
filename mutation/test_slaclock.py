# ai-generated: 100% - ChatGPT drafted behavioural tests from the course slaclock.py docstrings; I reviewed and ran them.
from datetime import datetime

import pytest
import slaclock


def dt(y, m, d, hh=0, mm=0, ss=0, us=0):
    return datetime(y, m, d, hh, mm, ss, us)


def test_priority_matrix_all_cells():
    expected = {
        (1, 1): "P1",
        (1, 2): "P2",
        (1, 3): "P3",
        (2, 1): "P2",
        (2, 2): "P3",
        (2, 3): "P4",
        (3, 1): "P3",
        (3, 2): "P4",
        (3, 3): "P4",
    }
    for args, result in expected.items():
        assert slaclock.priority_of(*args) == result


def test_priority_vip_floor_and_unchanged_high_priorities():
    assert slaclock.priority_of(1, 1, vip=True) == "P1"
    assert slaclock.priority_of(1, 2, vip=True) == "P2"
    assert slaclock.priority_of(1, 3, vip=True) == "P2"
    assert slaclock.priority_of(3, 3, vip=True) == "P2"


@pytest.mark.parametrize(
    "impact,urgency",
    [
        (0, 1),
        (4, 1),
        (1, 0),
        (1, 4),
        (2.0, 1),
        (1, 2.0),
        (True, 1),
        (1, False),
        ("1", 1),
        (1, "1"),
    ],
)
def test_priority_rejects_non_integer_or_out_of_range(impact, urgency):
    with pytest.raises(ValueError):
        slaclock.priority_of(impact, urgency)


def test_targets_exact_values():
    assert slaclock.targets("P1") == (15, 240)
    assert slaclock.targets("P2") == (60, 480)
    assert slaclock.targets("P3") == (240, 1440)
    assert slaclock.targets("P4") == (480, 4320)


@pytest.mark.parametrize("priority", ["p1", " P1", "P1 ", "P5", "", "PX"])
def test_targets_rejects_unknown_spelling(priority):
    with pytest.raises(ValueError):
        slaclock.targets(priority)


def test_sla_state_boundaries_for_fifteen_minute_target():
    assert slaclock.sla_state(0, 15) == "ok"
    assert slaclock.sla_state(11, 15) == "ok"
    assert slaclock.sla_state(12, 15) == "warning"
    assert slaclock.sla_state(15, 15) == "warning"
    assert slaclock.sla_state(16, 15) == "breached"


def test_sla_state_exact_75_and_100_percent_boundaries():
    assert slaclock.sla_state(74, 100) == "ok"
    assert slaclock.sla_state(75, 100) == "warning"
    assert slaclock.sla_state(100, 100) == "warning"
    assert slaclock.sla_state(101, 100) == "breached"


@pytest.mark.parametrize(
    "elapsed,target",
    [(-1, 15), (0, 0), (1, 0), (0, -1)],
)
def test_sla_state_rejects_invalid_values(elapsed, target):
    with pytest.raises(ValueError):
        slaclock.sla_state(elapsed, target)


def test_business_time_weekday_boundaries():
    # 2026-11-23 is Monday.
    assert not slaclock.is_business_time(dt(2026, 11, 23, 7, 59))
    assert slaclock.is_business_time(dt(2026, 11, 23, 8, 0))
    assert slaclock.is_business_time(dt(2026, 11, 23, 15, 59))
    assert not slaclock.is_business_time(dt(2026, 11, 23, 16, 0))


def test_business_time_weekend_and_seconds():
    assert slaclock.is_business_time(
        dt(2026, 11, 27, 8, 0, 59, 999999)
    )
    assert not slaclock.is_business_time(dt(2026, 11, 28, 12, 0))
    assert not slaclock.is_business_time(dt(2026, 11, 29, 12, 0))


def test_add_business_minutes_inside_and_exact_closing():
    monday = dt(2026, 11, 23, 9, 0)

    assert slaclock.add_business_minutes(monday, 0) == monday

    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 15, 59), 1
        )
        == dt(2026, 11, 23, 16, 0)
    )

    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 8, 0), 480
        )
        == dt(2026, 11, 23, 16, 0)
    )


def test_add_business_minutes_moves_to_opening_and_crosses_days():
    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 7, 30), 0
        )
        == dt(2026, 11, 23, 8, 0)
    )

    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 16, 0), 0
        )
        == dt(2026, 11, 24, 8, 0)
    )

    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 15, 59), 2
        )
        == dt(2026, 11, 24, 8, 1)
    )

    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 27, 15, 0), 120
        )
        == dt(2026, 11, 30, 9, 0)
    )

    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 28, 12, 0), 60
        )
        == dt(2026, 11, 30, 9, 0)
    )


def test_add_business_minutes_ignores_seconds_and_rejects_invalid_ranges():
    assert (
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 9, 0, 45, 123), 1
        )
        == dt(2026, 11, 23, 9, 1)
    )

    with pytest.raises(ValueError):
        slaclock.add_business_minutes(
            dt(2026, 11, 23, 9, 0), -1
        )

    with pytest.raises(ValueError):
        slaclock.add_business_minutes(
            dt(2026, 1, 1, 8, 0), 480 * 300
        )


def test_business_minutes_between_same_day_and_clipping():
    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 8, 0),
            dt(2026, 11, 23, 16, 0),
        )
        == 480
    )

    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 7, 0),
            dt(2026, 11, 23, 9, 0),
        )
        == 60
    )

    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 15, 0),
            dt(2026, 11, 23, 17, 0),
        )
        == 60
    )

    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 9, 0),
            dt(2026, 11, 23, 9, 0),
        )
        == 0
    )


def test_business_minutes_between_weekend_and_multiple_days():
    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 27, 15, 0),
            dt(2026, 11, 30, 9, 0),
        )
        == 120
    )

    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 28, 9, 0),
            dt(2026, 11, 29, 15, 0),
        )
        == 0
    )

    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 8, 0),
            dt(2026, 11, 24, 16, 0),
        )
        == 960
    )


def test_business_minutes_between_ignores_seconds_and_rejects_bad_ranges():
    assert (
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 8, 0, 59),
            dt(2026, 11, 23, 8, 1, 59),
        )
        == 1
    )

    with pytest.raises(ValueError):
        slaclock.business_minutes_between(
            dt(2026, 11, 23, 9, 1),
            dt(2026, 11, 23, 9, 0),
        )

    with pytest.raises(ValueError):
        slaclock.business_minutes_between(
            dt(2025, 1, 1),
            dt(2026, 1, 3),
        )


@pytest.mark.parametrize(
    "start,minutes",
    [
        (dt(2026, 11, 23, 8, 0), 0),
        (dt(2026, 11, 23, 7, 30), 15),
        (dt(2026, 11, 23, 15, 30), 60),
        (dt(2026, 11, 27, 15, 30), 120),
        (dt(2026, 11, 28, 12, 0), 480),
        (dt(2026, 11, 23, 8, 0), 960),
    ],
)
def test_business_minute_round_trip(start, minutes):
    end = slaclock.add_business_minutes(start, minutes)
    assert (
        slaclock.business_minutes_between(start, end)
        == minutes
    )


def test_escalation_tier_base_levels_and_reopen_boundary():
    assert slaclock.escalation_tier("P1", False, 0) == 1
    assert slaclock.escalation_tier("P2", False, 0) == 1
    assert slaclock.escalation_tier("P3", False, 0) == 0
    assert slaclock.escalation_tier("P4", False, 0) == 0

    assert slaclock.escalation_tier("P3", False, 1) == 0
    assert slaclock.escalation_tier("P3", False, 2) == 1


def test_escalation_tier_breach_and_cap():
    assert slaclock.escalation_tier("P1", True, 0) == 3
    assert slaclock.escalation_tier("P1", True, 2) == 3
    assert slaclock.escalation_tier("P2", True, 0) == 2
    assert slaclock.escalation_tier("P2", True, 2) == 3
    assert slaclock.escalation_tier("P3", True, 0) == 1
    assert slaclock.escalation_tier("P4", True, 2) == 2
    assert slaclock.escalation_tier("P4", False, 999) == 1


@pytest.mark.parametrize(
    "priority,reopens",
    [("P5", 0), ("p1", 0), ("P1", -1)],
)
def test_escalation_tier_rejects_invalid_inputs(priority, reopens):
    with pytest.raises(ValueError):
        slaclock.escalation_tier(
            priority, False, reopens
        )


@pytest.mark.parametrize(
    "text,minutes",
    [
        ("90m", 90),
        ("4h", 240),
        ("1h30m", 90),
        ("2d", 2880),
        ("1d4h", 1680),
        ("1d0h5m", 1445),
        ("60m", 60),
        ("0h60m", 60),
        ("0d60m", 60),
        ("59m", 59),
        ("1h59m", 119),
        ("  1h30m  ", 90),
    ],
)
def test_parse_duration_valid_forms(text, minutes):
    assert slaclock.parse_duration(text) == minutes


@pytest.mark.parametrize(
    "text",
    [
        "",
        "0m",
        "0h",
        "0d",
        "1.5h",
        "30m1h",
        "-5m",
        "1 h",
        "1H",
        "m",
        "1h60m",
        "1d60m",
        "1h30m5m",
        "2d1d",
        "abc",
    ],
)
def test_parse_duration_invalid_forms(text):
    with pytest.raises(ValueError):
        slaclock.parse_duration(text)
