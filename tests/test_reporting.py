"""Tests for result formatting helpers."""

from __future__ import annotations

import pytest

from circuit_sim.reporting import format_si


@pytest.mark.parametrize(
    ("value", "unit", "expected"),
    [
        (12.0, "V", "12 V"),
        (8.0, "V", "8 V"),
        (0.0, "V", "0 V"),
        (4700.0, "V", "4.7 kV"),
        (0.004, "A", "4 mA"),
        (-0.004, "A", "-4 mA"),
        (1e-6, "A", "1 uA"),
        (1.0 / 3.0, "V", "333.3 mV"),
        (0.108, "W", "108 mW"),
        (-0.048, "W", "-48 mW"),
        (2e6, "ohm", "2 Mohm"),
        (1e-20, "V", "1e-20 V"),  # below smallest prefix -> base unit
    ],
)
def test_format_si(value, unit, expected):
    assert format_si(value, unit) == expected


def test_format_si_uses_requested_precision():
    assert format_si(1.2345, "V", precision=2) == "1.2 V"