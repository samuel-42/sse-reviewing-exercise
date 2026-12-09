"""Tests for the Modified Nodal Analysis solver, with hand-computed results."""

from __future__ import annotations

import pytest

from circuit_sim import (
    Circuit,
    CurrentSource,
    FloatingCircuitError,
    Resistor,
    SingularCircuitError,
    VoltageSource,
    solve,
)


def test_voltage_divider():
    """12 V across 1k + 2k in series: V(out) = 8 V, I = 4 mA."""
    circuit = Circuit(
        [
            VoltageSource("V1", "in", "0", 12.0),
            Resistor("R1", "in", "out", 1000.0),
            Resistor("R2", "out", "0", 2000.0),
        ]
    )
    solution = solve(circuit)
    assert solution.node_voltages == pytest.approx(
        {"0": 0.0, "in": 12.0, "out": 8.0}
    )
    assert solution.element_currents["R1"] == pytest.approx(4e-3)
    assert solution.element_currents["R2"] == pytest.approx(4e-3)
    assert solution.element_currents["V1"] == pytest.approx(-4e-3)  # a -> 0
    assert solution.element_powers["R1"] == pytest.approx(16e-3)
    assert solution.element_powers["R2"] == pytest.approx(32e-3)
    assert solution.element_powers["V1"] == pytest.approx(-48e-3)  # delivers
    assert solution.power_balance == pytest.approx(0.0, abs=1e-12)


def test_series_parallel_resistors():
    """12 V, R1 in series with (R2 || R3): V(b) = 6 V."""
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "0", 12.0),
            Resistor("R1", "a", "b", 1000.0),
            Resistor("R2", "b", "0", 2000.0),
            Resistor("R3", "b", "0", 2000.0),
        ]
    )
    solution = solve(circuit)
    assert solution.node_voltages["b"] == pytest.approx(6.0)
    assert solution.element_currents["R1"] == pytest.approx(6e-3)
    assert solution.element_currents["R2"] == pytest.approx(3e-3)
    assert solution.element_currents["R3"] == pytest.approx(3e-3)


def test_current_source_into_resistor():
    """1 mA from ground into a 1k resistor to ground: V = 1 V."""
    circuit = Circuit(
        [
            CurrentSource("I1", "0", "n", 1e-3),
            Resistor("R1", "n", "0", 1000.0),
        ]
    )
    solution = solve(circuit)
    assert solution.node_voltages["n"] == pytest.approx(1.0)
    # The source pushes 1 mA from 0 into n; the same 1 mA returns n -> 0
    # through the resistor.
    assert solution.element_currents["I1"] == pytest.approx(1e-3)
    assert solution.element_currents["R1"] == pytest.approx(1e-3)


def test_voltage_source_between_two_non_ground_nodes():
    """V1 a->b = 5 V, R1 a->0 = 1k, R2 b->0 = 2k.

    Hand solution: V(b) = -10/3 V, V(a) = 5/3 V, I(V1) = -5/3 mA.
    """
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "b", 5.0),
            Resistor("R1", "a", "0", 1000.0),
            Resistor("R2", "b", "0", 2000.0),
        ]
    )
    solution = solve(circuit)
    assert solution.node_voltages["a"] == pytest.approx(5.0 / 3.0)
    assert solution.node_voltages["b"] == pytest.approx(-10.0 / 3.0)
    assert solution.element_currents["V1"] == pytest.approx(-5.0 / 3.0 * 1e-3)


def test_dangling_resistor_is_solvable():
    """A resistor with one open terminal carries no current; node floats to V(a)."""
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "0", 5.0),
            Resistor("R1", "a", "b", 1000.0),  # 'b' is dangling
        ]
    )
    solution = solve(circuit)
    assert solution.node_voltages["b"] == pytest.approx(5.0)
    assert solution.element_currents["R1"] == pytest.approx(0.0)


def test_floating_subcircuit_raises():
    circuit = Circuit([Resistor("R1", "a", "b", 1000.0)])
    with pytest.raises(FloatingCircuitError, match="floating subcircuit"):
        solve(circuit)


def test_disconnected_floating_pair_raises():
    """Grounded divider plus an unconnected resistor pair: still floating."""
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "0", 5.0),
            Resistor("R1", "a", "0", 1000.0),
            Resistor("R2", "x", "y", 2000.0),  # floating pair
        ]
    )
    with pytest.raises(FloatingCircuitError, match=r"\[x, y\]"):
        solve(circuit)


def test_conflicting_parallel_voltage_sources_raise():
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "0", 5.0),
            VoltageSource("V2", "a", "0", 10.0),
        ]
    )
    with pytest.raises(SingularCircuitError):
        solve(circuit)


def test_parallel_voltage_sources_same_value_still_singular():
    """Identical parallel sources leave the shared current indeterminate."""
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "0", 5.0),
            VoltageSource("V2", "a", "0", 5.0),
        ]
    )
    with pytest.raises(SingularCircuitError):
        solve(circuit)


def test_current_source_into_dead_node_raises():
    """A current source whose current has nowhere to go makes the system singular."""
    circuit = Circuit([CurrentSource("I1", "a", "0", 1e-3)])
    with pytest.raises(SingularCircuitError):
        solve(circuit)


def test_power_balance_on_bridge():
    """Balanced Wheatstone bridge: dissipated power equals delivered power."""
    circuit = Circuit(
        [
            VoltageSource("V1", "a", "0", 12.0),
            Resistor("R1", "a", "b", 1000.0),
            Resistor("R2", "b", "0", 1000.0),
            Resistor("R3", "a", "c", 2000.0),
            Resistor("R4", "c", "0", 2000.0),
            Resistor("R5", "b", "c", 1000.0),
        ]
    )
    solution = solve(circuit)
    assert solution.node_voltages["b"] == pytest.approx(6.0)
    assert solution.node_voltages["c"] == pytest.approx(6.0)
    assert solution.element_currents["R5"] == pytest.approx(0.0)
    dissipated = sum(
        p for name, p in solution.element_powers.items() if name.startswith("R")
    )
    assert dissipated == pytest.approx(108e-3)
    assert solution.power_balance == pytest.approx(0.0, abs=1e-12)