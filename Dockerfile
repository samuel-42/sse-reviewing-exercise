# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Stage 1: install the package (shared base)
# ---------------------------------------------------------------------------
FROM python:3.13-slim AS base

WORKDIR /app

# Install the package first so that later source edits do not invalidate
# the dependency layer.
COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install --no-cache-dir .

# ---------------------------------------------------------------------------
# Stage 2: development/test image (build with --target dev)
# ---------------------------------------------------------------------------
FROM base AS dev

RUN pip install --no-cache-dir ".[dev]"
COPY tests/ tests/
COPY examples/ examples/

CMD ["pytest"]

# ---------------------------------------------------------------------------
# Stage 3: runtime image (default target)
# ---------------------------------------------------------------------------
FROM base

COPY examples/ examples/

# Run as an unprivileged user.
USER nobody

# Default: simulate the voltage-divider example.
# Override with e.g. `docker run --rm circuit-sim examples/bridge.net`
ENTRYPOINT ["circuit-sim"]
CMD ["examples/divider.net"]