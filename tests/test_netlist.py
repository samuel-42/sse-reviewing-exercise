"""Tests for the netlist parser."""

from __future__ import annotations

import pytest

from circuit_sim import (
    Circuit,
    CurrentSource,
    NetlistError,
    Resistor,
    VoltageSource,
    parse_netlist,
    parse_netlist_file,
)

DIVIDER = """\
* Voltage divider example
V1 in 0 12
R1 in out 1k    ; 1 kohm
R2 out 0 2k
.end
"""


def test_parse_voltage_divider():
    circuit = parse_netlist(DIVIDER)
    assert isinstance(circuit, Circuit)
    assert len(circuit.elements) == 3
    v1, r1, r2 = circuit.elements
    assert v1 == VoltageSource("V1", "in", "0", 12.0)
    assert r1 == Resistor("R1", "in", "out", 1000.0)
    assert r2 == Resistor("R2", "out", "0", 2000.0)
    assert circuit.nodes == {"in", "out", "0"}


def test_parse_current_source():
    circuit = parse_netlist("I1 0 n1 2.5m\n")
    (source,) = circuit.elements
    assert source == CurrentSource("I1", "0", "n1", 2.5e-3)


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("1k", 1e3),
        ("1K", 1e3),
        ("4.7k", 4.7e3),
        ("10u", 1e-5),
        ("2M", 2e6),
        ("2meg", 2e6),
        ("1n", 1e-9),
        ("3p", 3e-12),
        ("1e3", 1e3),
        (".5", 0.5),
        ("-5", -5.0),
        ("12", 12.0),
        ("0.001", 1e-3),
    ],
)
def test_value_parsing_with_scale_factors(token, expected):
    # A voltage source is used so that negative values are also valid input.
    circuit = parse_netlist(f"V1 a 0 {token}\n")
    (source,) = circuit.elements
    assert source.voltage == pytest.approx(expected)


def test_comments_and_blank_lines_ignored():
    text = """\

    * full line comment
    R1 a 0 100 ; trailing comment
    ; another full-line comment
    R2 b 0 200
    """.replace("\n    ", "\n")
    circuit = parse_netlist(text)
    assert [el.name for el in circuit.elements] == ["R1", "R2"]


def test_end_terminates_parsing():
    text = "R1 a 0 100\n.end\nR2 b 0 200\n"
    circuit = parse_netlist(text)
    assert [el.name for el in circuit.elements] == ["R1"]


def test_element_type_letter_case_insensitive():
    circuit = parse_netlist("r1 a 0 100\nv2 a 0 5\ni3 a 0 1m\n")
    assert [type(el) for el in circuit.elements] == [Resistor, VoltageSource, CurrentSource]


@pytest.mark.parametrize(
    "text",
    [
        "",  # empty
        "\n* only comments\n",  # no elements
        "X1 a 0 1\n",  # unknown element type
        "R1 a 0\n",  # too few tokens
        "R1 a 0 100 extra\n",  # too many tokens
        "R1 a 0 100\nR1 b 0 200\n",  # duplicate name
        "R1 a 0 abc\n",  # invalid value
        "R1 a 0 12V\n",  # unit suffix not supported
        "R1 a 0 1x\n",  # invalid suffix
        "R1 a a 100\n",  # both terminals on same node
        "R1 a 0 -1k\n",  # negative resistance
        "R1 a 0 0\n",  # zero resistance
    ],
)
def test_invalid_netlists_raise(text):
    with pytest.raises(NetlistError):
        parse_netlist(text)


def test_parse_netlist_file_missing(tmp_path):
    with pytest.raises(NetlistError, match="cannot read"):
        parse_netlist_file(tmp_path / "does_not_exist.net")


def test_parse_netlist_file_roundtrip(tmp_path):
    path = tmp_path / "circuit.net"
    path.write_text(DIVIDER, encoding="utf-8")
    circuit = parse_netlist_file(path)
    assert len(circuit.elements) == 3