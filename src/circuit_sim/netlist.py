"""Parser for SPICE-style netlists.

Grammar (line-based)::

    circuit    := line*
    line       := comment | blank | '.end' | element
    comment    := rest of a line starting at '*' or ';'
    element    := NAME NODE_POS NODE_NEG VALUE (comment)?

``NAME`` starts with ``R``, ``V`` or ``I`` (case-insensitive) and selects the
element type. ``NODE_POS``/``NODE_NEG`` are node names; ``0`` denotes ground.
``VALUE`` is a number with an optional SPICE scale suffix::

    R1 in out 1k        ; 1 kOhm
    V1 in 0 12          ; 12 V
    I1 0 out 2.5m       ; 2.5 mA into 'out'
"""

from __future__ import annotations

import re
from pathlib import Path

from .elements import (
    GROUND,
    Circuit,
    CircuitElement,
    CurrentSource,
    Resistor,
    VoltageSource,
)
from .errors import NetlistError

# SPICE scale factors. Note: case matters ('M' = mega, 'm' = milli).
_SCALE_FACTORS: dict[str, float] = {
    "T": 1e12,
    "G": 1e9,
    "M": 1e6,
    "meg": 1e6,
    "k": 1e3,
    "K": 1e3,
    "m": 1e-3,
    "u": 1e-6,
    "n": 1e-9,
    "p": 1e-12,
    "f": 1e-15,
}

_VALUE_RE = re.compile(
    r"^([+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)((?:meg|[TGMkumnpfK])?)$"
)

_ELEMENT_FACTORIES = {
    "R": lambda name, pos, neg, value: Resistor(name, pos, neg, value),
    "V": lambda name, pos, neg, value: VoltageSource(name, pos, neg, value),
    "I": lambda name, pos, neg, value: CurrentSource(name, pos, neg, value),
}


def _strip_comment(line: str) -> str:
    """Return ``line`` up to the first ``*`` or ``;`` comment character."""
    for index, char in enumerate(line):
        if char in "*;":
            return line[:index]
    return line


def _parse_value(token: str, context: str) -> float:
    match = _VALUE_RE.match(token)
    if match is None:
        raise NetlistError(f"{context}: invalid value {token!r}")
    number, suffix = match.groups()
    value = float(number)
    if suffix:
        value *= _SCALE_FACTORS[suffix]
    return value


def _build_element(
    name: str, node_pos: str, node_neg: str, value_token: str, lineno: int
) -> CircuitElement:
    context = f"line {lineno}"
    kind = name[0].upper()
    factory = _ELEMENT_FACTORIES.get(kind)
    if factory is None:
        raise NetlistError(
            f"{context}: unknown element {name!r} "
            "(element names must start with R, V or I)"
        )
    if node_pos == node_neg:
        raise NetlistError(
            f"{context}: element {name!r} has both terminals on node {node_pos!r}"
        )
    value = _parse_value(value_token, f"{context} (element {name!r})")
    if kind == "R" and value <= 0:
        raise NetlistError(
            f"{context}: resistor {name!r} must have positive resistance, "
            f"got {value!r}"
        )
    return factory(name, node_pos, node_neg, value)


def parse_netlist(text: str) -> Circuit:
    """Parse netlist *text* into a :class:`~circuit_sim.elements.Circuit`.

    Raises:
        NetlistError: If the netlist is malformed, contains an unknown
            element, or describes an element with invalid terminals/values.
    """
    circuit = Circuit()
    seen_names: set[str] = set()
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw_line).strip()
        if not line:
            continue
        if line == ".end":
            break
        tokens = line.split()
        if len(tokens) != 4:
            raise NetlistError(
                f"line {lineno}: expected 4 tokens (name n+ n- value), "
                f"got {len(tokens)}: {line!r}"
            )
        name, node_pos, node_neg, value_token = tokens
        if name in seen_names:
            raise NetlistError(f"line {lineno}: duplicate element name {name!r}")
        element = _build_element(name, node_pos, node_neg, value_token, lineno)
        seen_names.add(name)
        circuit.elements.append(element)
    if not circuit.elements:
        raise NetlistError("netlist contains no elements")
    return circuit


def parse_netlist_file(path: str | Path) -> Circuit:
    """Read and parse the netlist file at *path*."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise NetlistError(f"cannot read netlist {path}: {exc}") from exc
    return parse_netlist(text)


__all__ = ["parse_netlist", "parse_netlist_file", "GROUND"]