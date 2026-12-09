"""High-level API: netlist text or file -> simulated :class:`Solution`."""

from __future__ import annotations

from pathlib import Path

from .netlist import parse_netlist, parse_netlist_file
from .solver import Solution, solve


def simulate_netlist(text: str) -> Solution:
    """Parse netlist *text* and solve its DC operating point."""
    return solve(parse_netlist(text))


def simulate_file(path: str | Path) -> Solution:
    """Parse the netlist file at *path* and solve its DC operating point."""
    return solve(parse_netlist_file(path))


__all__ = ["simulate_netlist", "simulate_file", "Solution"]