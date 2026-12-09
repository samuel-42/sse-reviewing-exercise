"""End-to-end tests: example netlists through parse -> solve -> report/CLI."""

from __future__ import annotations

from pathlib import Path

import pytest

from circuit_sim import NetlistError, format_report, parse_netlist_file, solve
from circuit_sim.__main__ import main

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_divider_example():
    circuit = parse_netlist_file(EXAMPLES / "divider.net")
    solution = solve(circuit)
    assert solution.node_voltages == pytest.approx({"0": 0.0, "in": 12.0, "out": 8.0})
    assert solution.element_currents["R1"] == pytest.approx(4e-3)
    assert solution.power_balance == pytest.approx(0.0, abs=1e-12)


def test_bridge_example():
    solution = solve(parse_netlist_file(EXAMPLES / "bridge.net"))
    assert solution.node_voltages == pytest.approx(
        {"0": 0.0, "a": 12.0, "b": 6.0, "c": 6.0}
    )
    assert solution.element_currents["R5"] == pytest.approx(0.0)


def test_current_source_example():
    solution = solve(parse_netlist_file(EXAMPLES / "current_source.net"))
    assert solution.node_voltages["n1"] == pytest.approx(5.0 / 6.0)
    assert solution.node_voltages["n2"] == pytest.approx(0.5)


def test_mixed_sources_example():
    solution = solve(parse_netlist_file(EXAMPLES / "mixed_sources.net"))
    assert solution.node_voltages == pytest.approx({"0": 0.0, "a": 5.0, "b": 1.0})
    assert solution.element_currents["R1"] == pytest.approx(4e-3)
    assert solution.element_currents["R2"] == pytest.approx(2e-3)


def test_cli_success(capsys):
    exit_code = main([str(EXAMPLES / "divider.net")])
    assert exit_code == 0
    output = capsys.readouterr().out
    assert "Node voltages" in output
    assert "8 V" in output  # V(out)
    assert "Power balance" in output


def test_cli_error_exit_code(capsys, tmp_path):
    bad = tmp_path / "bad.net"
    bad.write_text("X1 a 0 1\n", encoding="utf-8")
    exit_code = main([str(bad)])
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "error:" in captured.err
    assert captured.out == ""


def test_report_contains_results():
    circuit = parse_netlist_file(EXAMPLES / "divider.net")
    report = format_report(circuit, solve(circuit))
    for expected in ("Node", "Voltage", "in", "out", "Element", "Type", "Current", "ok"):
        assert expected in report


def test_all_example_files_are_valid():
    """Sanity check: every shipped example parses and solves."""
    for path in sorted(EXAMPLES.glob("*.net")):
        solution = solve(parse_netlist_file(path))
        assert solution.power_balance == pytest.approx(0.0, abs=1e-9), path


def test_missing_file_raises_netlist_error(tmp_path):
    with pytest.raises(NetlistError):
        solve(parse_netlist_file(tmp_path / "nope.net"))