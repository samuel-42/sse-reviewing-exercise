"""Circuit element models and the circuit container.

Conventions
-----------
* Node ``"0"`` is reserved as ground.
* Every element has a positive terminal (``node_pos``) and a negative
  terminal (``node_neg``). Element currents are reported as flowing from
  ``node_pos`` to ``node_neg`` through the element.
"""

from __future__ import annotations

from dataclasses import dataclass, field

GROUND = "0"


@dataclass(frozen=True)
class CircuitElement:
    """Base class for all two-terminal circuit elements.

    Attributes:
        name: Unique element name (e.g. ``R1``). The first character of the
            name encodes the element type in the netlist format (R/V/I).
        node_pos: Name of the positive terminal node.
        node_neg: Name of the negative terminal node.
    """

    name: str
    node_pos: str
    node_neg: str


@dataclass(frozen=True)
class Resistor(CircuitElement):
    """Linear resistor. ``resistance`` in ohms (must be > 0)."""

    resistance: float


@dataclass(frozen=True)
class VoltageSource(CircuitElement):
    """Ideal independent voltage source.

    ``voltage`` in volts enforces ``V(node_pos) - V(node_neg) == voltage``.
    """

    voltage: float


@dataclass(frozen=True)
class CurrentSource(CircuitElement):
    """Ideal independent current source.

    ``current`` in amperes flows from ``node_pos`` to ``node_neg`` through
    the source.
    """

    current: float


@dataclass
class Circuit:
    """A parsed circuit: its elements and the nodes they reference.

    Attributes:
        elements: All circuit elements, in netlist order.
    """

    elements: list[CircuitElement] = field(default_factory=list)

    @property
    def nodes(self) -> set[str]:
        """All node names referenced by any element (including ground)."""
        nodes: set[str] = set()
        for element in self.elements:
            nodes.add(element.node_pos)
            nodes.add(element.node_neg)
        return nodes

    @property
    def non_ground_nodes(self) -> set[str]:
        """All node names referenced by any element, excluding ground."""
        return self.nodes - {GROUND}


__all__ = ["CircuitElement", "Resistor", "VoltageSource", "CurrentSource", "Circuit"]
