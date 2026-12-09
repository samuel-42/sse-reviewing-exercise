# circuit-sim

A small DC circuit simulator written in Python. It parses SPICE-style netlists
and solves the DC operating point using **Modified Nodal Analysis (MNA)** with numpy.

Built for the [reviewing exercise](https://github.com/Simulation-Software-Engineering/Lecture-Material/blob/main/04_documentation/reviewing_exercise.md) of the Simulation Software Engineering course.

## Features

- **Elements:** resistors, independent voltage sources, independent current
  sources
- **Analysis:** DC operating point (node voltages, branch currents, element
  powers)
- **Validation:** malformed netlists, duplicate names, invalid values, and
  floating (groundless) subcircuits are reported with clear error messages
- **Power balance check:** confirms Tellegen's theorem (sum of absorbed
  powers ≈ 0) as a solution sanity check

## Setup

Requires Python ≥ 3.10 and numpy.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
```

## Usage

Simulate a netlist file:

```bash
.venv/bin/circuit-sim examples/divider.net
# or, without installing:
PYTHONPATH=src python3 -m circuit_sim examples/divider.net
```

Example output for `examples/divider.net` (12 V across 1 kΩ + 2 kΩ):

```
Node voltages
Node  Voltage
----  -------
0     0 V
in    12 V
out   8 V

Elements
Element  Type            Current  Power (absorbed)
-------  --------------  -------  ----------------
V1       voltage source  -4 mA    -48 mW
R1       resistor        4 mA     16 mW
R2       resistor        4 mA     32 mW

Power balance: 0 W (sum of absorbed powers, expected ~0; ok)
```

As a library:

```python
from circuit_sim import format_report, parse_netlist, solve

circuit = parse_netlist("V1 in 0 12\nR1 in out 1k\nR2 out 0 2k\n")
solution = solve(circuit)

print(solution.node_voltages)  # {'0': 0.0, 'in': 12.0, 'out': 8.0}
print(solution.element_powers["R1"])  # 0.016 W dissipated
print(format_report(circuit, solution))
```

## Running with Docker

Build the runtime image:

```bash
docker build -t circuit-sim .
```

Run it (defaults to the voltage-divider example):

```bash
docker run --rm circuit-sim
docker run --rm circuit-sim examples/bridge.net
```

Simulate your own netlist by mounting it read-only:

```bash
docker run --rm -v "$PWD/my-circuit.net:/data/my-circuit.net:ro" \
    circuit-sim /data/my-circuit.net
```

Run the test suite (dev image with pytest):

```bash
docker build --target dev -t circuit-sim:dev .
docker run --rm circuit-sim:dev
```

The runtime container runs as the unprivileged `nobody` user and exits with
code 1 on invalid input.

## Netlist format

One element per line: `NAME NODE+ NODE- VALUE`, where the first letter of
`NAME` (case-insensitive) selects the type:

| Prefix | Element          | Value meaning                          |
|--------|------------------|----------------------------------------|
| `R`    | resistor         | resistance in ohms (must be > 0)       |
| `V`    | voltage source   | volts; enforces `V(NODE+) - V(NODE-)`  |
| `I`    | current source   | amperes, flowing `NODE+` → `NODE-`     |

- Node `0` is ground; every other node name is arbitrary.
- `*` or `;` start a comment (rest of line). `.end` terminates the netlist.
- Values accept SPICE scale suffixes (case matters: `M` = mega, `m` = milli):
  `T, G, M/meg, k/K, m, u, n, p, f`, e.g. `1k`, `4.7k`, `2meg`, `10u`, `1e3`.

Example:

```
* Balanced Wheatstone bridge
V1 a 0 12
R1 a b 1k
R2 b 0 1k
R3 a c 2k
R4 c 0 2k
R5 b c 1k    ; bridge resistor carries no current when balanced
.end
```

## Conventions

- Element currents flow from the positive to the negative terminal.
- Element power uses the passive sign convention: `P = (V+ − V−) · I`.
  Positive = absorbed (resistors always dissipate), negative = delivered
  (typical for sources).

## Project layout

```
src/circuit_sim/
├── elements.py    # element dataclasses + Circuit container
├── netlist.py     # SPICE-style netlist parser + validation
├── solver.py      # MNA assembly, numpy solve, Solution results
├── simulator.py   # high-level API (netlist text/file -> Solution)
├── reporting.py   # SI-formatted text reports
├── __main__.py    # CLI: python -m circuit_sim NETLIST
└── errors.py      # exception hierarchy
examples/          # runnable example netlists
tests/             # pytest suite (parser, solver, integration, reporting)
```

## Testing

```bash
.venv/bin/python -m pytest
```

The solver tests use hand-computed circuits (voltage dividers, series/parallel
combinations, balanced bridges) plus error-path tests (floating subcircuits,
conflicting parallel voltage sources, current sources with no return path).

## Limitations

- DC analysis only (no transient or AC/frequency-domain simulation)
- Independent sources only (no dependent/controlled sources)
- Linear elements only (no diodes, transistors, nonlinear models)
