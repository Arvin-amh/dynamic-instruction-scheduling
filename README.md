# Scoreboard and Tomasulo Instruction Scheduling

Two Python simulators step through the same instruction stream using Scoreboarding and Tomasulo scheduling. They expose instruction timing, resource contention, and cycle-by-cycle state.

## What it does

- Loads an assembly-like instruction stream, unit counts, execution latencies, reservation stations, and initial registers from JSON.
- Scoreboarding tracks issue, operand reads, execution, and writeback with functional-unit and register-result tables, handling RAW, WAR, and WAW dependencies.
- Tomasulo uses reservation stations, register renaming, and a one-result-per-cycle common data bus.
- Produces per-instruction timing CSVs and cycle logs for side-by-side comparison.

## Repository contents

- `src/main.py` — Simulation CLI and output writer.
- `src/scoreboard.py` — Scoreboard state and scheduling rules.
- `src/tomasulo.py` — Reservation stations, register renaming, and common data bus.
- `inputs/test_program.json` — Instruction stream, registers, units, and latency configuration.
- `outputs/` — Recorded timing CSVs and cycle logs.

## Run or reproduce

With Python 3, run `python3 src/main.py --mode both` from the repository root. Set `--mode scoreboard` or `--mode tomasulo` to run one model, and check `--help` for other options.

## Notes

Tomasulo permits one common-data-bus result per cycle. When several results are ready, the oldest instruction in program order broadcasts first.
