"""Command-line interface: ``python -m circuit_sim NETLIST``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .errors import CircuitSimError
from .netlist import parse_netlist_file
from .reporting import format_report
from .solver import solve


def main(argv: list[str] | None = None) -> int:
    """Run the simulator on a netlist file. Returns a process exit code."""
    parser = argparse.ArgumentParser(
        prog="circuit-sim",
        description="Simulate the DC operating point of a SPICE-style netlist.",
    )
    parser.add_argument("netlist", type=Path, help="path to a netlist file")
    args = parser.parse_args(argv)

    try:
        circuit = parse_netlist_file(args.netlist)
        solution = solve(circuit)
    except CircuitSimError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(format_report(circuit, solution))
    return 0


if __name__ == "__main__":
    sys.exit(main())