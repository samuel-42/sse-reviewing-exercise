"""Formatted text reports for simulation results."""

from __future__ import annotations

import math

from .elements import (
    GROUND,
    Circuit,
    CircuitElement,
    CurrentSource,
    Resistor,
    VoltageSource,
)
from .solver import Solution

_SI_PREFIXES: list[tuple[str, float]] = [
    ("T", 1e12),
    ("G", 1e9),
    ("M", 1e6),
    ("k", 1e3),
    ("", 1.0),
    ("m", 1e-3),
    ("u", 1e-6),
    ("n", 1e-9),
    ("p", 1e-12),
    ("f", 1e-15),
]


def format_si(value: float, unit: str, precision: int = 4) -> str:
    """Format *value* with an SI prefix, e.g. ``0.004 A -> '4 mA'``.

    The scaled value is kept in [1, 1000) where possible (engineering notation).
    Values below the smallest prefix fall back to the base unit.
    Values above the highest prefix still use this prefix.
    """
    magnitude = abs(value)
    for prefix, factor in _SI_PREFIXES:
        if magnitude >= factor:
            return f"{value / factor:.{precision}g} {prefix}{unit}"
    return f"{value:.{precision}g} {unit}"


def _element_type_name(element: CircuitElement) -> str:
    if isinstance(element, Resistor):
        return "resistor"
    if isinstance(element, VoltageSource):
        return "voltage source"
    if isinstance(element, CurrentSource):
        return "current source"
    return type(element).__name__  # pragma: no cover - guarded by the model


def _table(headers: list[str], rows: list[list[str]]) -> list[str]:
    widths = [
        max(len(header), *(len(row[i]) for row in rows)) if rows else len(header)
        for i, header in enumerate(headers)
    ]
    lines = ["  ".join(header.ljust(width) for header, width in zip(headers, widths)).rstrip()]
    lines.append("  ".join("-" * width for width in widths))
    for row in rows:
        lines.append("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())
    return lines


def format_report(circuit: Circuit, solution: Solution) -> str:
    """Return a human-readable report of node voltages and element results."""
    lines: list[str] = ["Node voltages"]
    voltage_rows = [
        [name, format_si(solution.node_voltages[name], "V")]
        for name in sorted(solution.node_voltages, key=lambda n: (n != GROUND, n))
    ]
    lines.extend(_table(["Node", "Voltage"], voltage_rows))

    lines.append("")
    lines.append("Elements")
    element_rows = [
        [
            element.name,
            _element_type_name(element),
            format_si(solution.element_currents[element.name], "A"),
            format_si(solution.element_powers[element.name], "W"),
        ]
        for element in circuit.elements
    ]
    lines.extend(_table(["Element", "Type", "Current", "Power (absorbed)"], element_rows))

    balance = solution.power_balance
    scale = max(1.0, math.fsum(abs(p) for p in solution.element_powers.values()))
    status = "ok" if abs(balance) <= 1e-9 * scale else "MISMATCH"
    lines.append("")
    lines.append(
        f"Power balance: {format_si(balance, 'W')} "
        f"(sum of absorbed powers, expected ~0; {status})"
    )
    return "\n".join(lines)


__all__ = ["format_report", "format_si"]