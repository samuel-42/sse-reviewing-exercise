"""Exception types raised by :mod:`circuit_sim`."""


class CircuitSimError(Exception):
    """Base class for all circuit_sim errors."""


class NetlistError(CircuitSimError):
    """The netlist is malformed or describes an invalid circuit."""


class SingularCircuitError(CircuitSimError):
    """The circuit equations have no unique solution."""


class FloatingCircuitError(SingularCircuitError):
    """A subcircuit is not referenced to ground (floating)."""