# ACA Project #2 - Dynamic Instruction Scheduling Simulator - Arvin Amirhosseini 00000000

This project implements a unified simulator for two dynamic instruction scheduling mechanisms:

1. Scoreboard-based dynamic scheduling
2. Tomasulo-based dynamic scheduling with Reservation Stations and CDB

## How to Run

From the project root:

```bash
python3 src/main.py --mode both
```

Run only Scoreboard:

```bash
python3 src/main.py --mode scoreboard
```

Run only Tomasulo:

```bash
python3 src/main.py --mode tomasulo
```

## Input File

Default input file:

```text
inputs/test_program.json
```

The input contains:

- Instruction sequence
- Functional unit counts
- Operation latencies
- Reservation station counts
- Initial register values

## Generated Outputs

After running the program, output files are created in:

```text
outputs/
```

Important files:

- scoreboard_timing.csv
- tomasulo_timing.csv
- scoreboard_cycle_log.txt
- tomasulo_cycle_log.txt

## CDB Arbitration Policy

The Tomasulo simulator assumes one CDB broadcast per cycle. If multiple instructions complete in the same cycle, the oldest instruction in program order broadcasts first.
