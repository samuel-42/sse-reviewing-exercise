"""circuit_sim: a small DC circuit simulator using Modified Nodal Analysis."""

from .elements import (
    GROUND,
    Circuit,
    CircuitElement,
    CurrentSource,
    Resistor,
    VoltageSource,
)
from .errors import (
    CircuitSimError,
    FloatingCircuitError,
    NetlistError,
    SingularCircuitError,
)
from .netlist import parse_netlist, parse_netlist_file
from .reporting import format_report
from .simulator import simulate_file, simulate_netlist
from .solver import Solution, solve

__version__ = "0.1.0"

__all__ = [
    "GROUND",
    "Circuit",
    "CircuitElement",
    "Resistor",
    "VoltageSource",
    "CurrentSource",
    "CircuitSimError",
    "NetlistError",
    "SingularCircuitError",
    "FloatingCircuitError",
    "parse_netlist",
    "parse_netlist_file",
    "solve",
    "Solution",
    "simulate_netlist",
    "simulate_file",
    "format_report",
    "__version__",
]