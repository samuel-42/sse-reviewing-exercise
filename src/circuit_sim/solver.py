"""Modified Nodal Analysis (MNA) solver for DC operating points.

The unknowns are the voltages of all non-ground nodes plus, for every
voltage source, the current through that source. For a circuit with *N*
non-ground nodes and *V* voltage sources the linear system has size
``N + V``.

Sign conventions (consistent with :mod:`circuit_sim.elements`):

* KCL at each node sums currents *leaving* the node.
* Element current flows from ``node_pos`` to ``node_neg``.
* Element power uses the passive sign convention:
  ``P = (V_pos - V_neg) * I``; positive means absorbed/dissipated,
  negative means delivered.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .elements import (
    GROUND,
    Circuit,
    CircuitElement,
    CurrentSource,
    Resistor,
    VoltageSource,
)
from .errors import FloatingCircuitError, SingularCircuitError


@dataclass(frozen=True)
class Solution:
    """DC operating point of a circuit.

    Attributes:
        node_voltages: Node name -> voltage in volts (ground included as 0.0).
        element_currents: Element name -> current from ``node_pos`` to
            ``node_neg`` in amperes.
        element_powers: Element name -> absorbed power in watts (passive
            sign convention).
    """

    node_voltages: dict[str, float]
    element_currents: dict[str, float]
    element_powers: dict[str, float]

    @property
    def power_balance(self) -> float:
        """Sum of all absorbed powers; should be ~0 (Tellegen's theorem)."""
        return math.fsum(self.element_powers.values())


def check_ground_reference(circuit: Circuit) -> None:
    """Verify every connected component of *circuit* contains ground.

    Raises:
        FloatingCircuitError: If a subcircuit is not referenced to ground.
    """
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(a: str, b: str) -> None:
        root_a, root_b = find(a), find(b)
        if root_a != root_b:
            parent[root_b] = root_a

    for element in circuit.elements:
        union(element.node_pos, element.node_neg)

    components: dict[str, set[str]] = {}
    for node in parent:
        components.setdefault(find(node), set()).add(node)

    for members in components.values():
        if GROUND not in members:
            nodes = ", ".join(sorted(members))
            raise FloatingCircuitError(
                f"floating subcircuit not connected to ground "
                f"(node {GROUND!r}): nodes [{nodes}]"
            )


def _stamp_resistor(matrix: np.ndarray, element: Resistor, index: dict[str, int]) -> None:
    conductance = 1.0 / element.resistance
    pos = index.get(element.node_pos)
    neg = index.get(element.node_neg)
    if pos is not None:
        matrix[pos, pos] += conductance
    if neg is not None:
        matrix[neg, neg] += conductance
    if pos is not None and neg is not None:
        matrix[pos, neg] -= conductance
        matrix[neg, pos] -= conductance


def solve(circuit: Circuit) -> Solution:
    """Solve the DC operating point of *circuit* via Modified Nodal Analysis.

    Note: The voltage of "dangling" nodes (nodes that are connected to the rest
    of the circuit by only a single passive element) is forced to equal the
    voltage of the node they are attached to. This yields a current of zero
    through the dangling node. This behavior is intentional.

    Raises:
        FloatingCircuitError: If a subcircuit is not referenced to ground.
        SingularCircuitError: If the equations have no unique solution
            (e.g. conflicting parallel voltage sources, or a current source
            feeding a node with no path for its current).
    """
    check_ground_reference(circuit)

    elements: list[CircuitElement] = circuit.elements
    nodes = sorted(circuit.non_ground_nodes)
    node_index = {name: i for i, name in enumerate(nodes)}
    n_nodes = len(nodes)
    n_sources = sum(isinstance(el, VoltageSource) for el in elements)

    matrix = np.zeros((n_nodes + n_sources, n_nodes + n_sources))
    rhs = np.zeros(n_nodes + n_sources)

    source_column: dict[str, int] = {}
    next_column = n_nodes
    for element in elements:
        if isinstance(element, VoltageSource):
            source_column[element.name] = next_column
            next_column += 1

    for element in elements:
        if isinstance(element, Resistor):
            _stamp_resistor(matrix, element, node_index)
        elif isinstance(element, CurrentSource):
            pos = node_index.get(element.node_pos)
            neg = node_index.get(element.node_neg)
            if pos is not None:
                rhs[pos] -= element.current
            if neg is not None:
                rhs[neg] += element.current
        elif isinstance(element, VoltageSource):
            column = source_column[element.name]
            pos = node_index.get(element.node_pos)
            neg = node_index.get(element.node_neg)
            if pos is not None:
                matrix[pos, column] += 1.0
                matrix[column, pos] += 1.0
            if neg is not None:
                matrix[neg, column] -= 1.0
                matrix[column, neg] -= 1.0
            rhs[column] = element.voltage
        else:  # pragma: no cover - guarded by the element model
            raise SingularCircuitError(f"unsupported element {element!r}")

    try:
        solution_vector = np.linalg.solve(matrix, rhs)
    except np.linalg.LinAlgError as exc:
        raise SingularCircuitError(
            f"circuit equations are singular (no unique solution): {exc}"
        ) from exc

    node_voltages: dict[str, float] = {GROUND: 0.0}
    for name, i in node_index.items():
        node_voltages[name] = float(solution_vector[i])

    element_currents: dict[str, float] = {}
    element_powers: dict[str, float] = {}
    for element in elements:
        voltage_drop = (
            node_voltages[element.node_pos] - node_voltages[element.node_neg]
        )
        if isinstance(element, Resistor):
            current = voltage_drop / element.resistance
        elif isinstance(element, VoltageSource):
            current = float(solution_vector[source_column[element.name]])
        else:
            current = element.current
        element_currents[element.name] = current
        element_powers[element.name] = voltage_drop * current

    return Solution(
        node_voltages=node_voltages,
        element_currents=element_currents,
        element_powers=element_powers,
    )