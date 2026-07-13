import argparse
import json
import csv
from pathlib import Path
from copy import deepcopy
from models import Instruction
from scoreboard import ScoreboardSimulator
from tomasulo import TomasuloSimulator

ROOT = Path(__file__).resolve().parents[1]

def load_program(path):
    with open(path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    instructions = [Instruction.from_dict(x, cfg["latencies"]) for x in cfg["instructions"]]
    return cfg, instructions

def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

def write_log(path, logs, mode):
    with open(path, "w", encoding="utf-8") as f:
        for snap in logs:
            f.write(f"\n================ Cycle {snap['cycle']} ================\n")
            f.write("\nInstruction Status:\n")
            for row in snap["instructions"]:
                f.write(str(row) + "\n")

            if mode == "scoreboard":
                f.write("\nFunctional Unit Status:\n")
                for row in snap["functional_units"]:
                    f.write(str(row) + "\n")
                f.write("\nRegister Result Status:\n")
                f.write(str(snap["register_result_status"]) + "\n")
            else:
                f.write("\nReservation Stations:\n")
                for row in snap["reservation_stations"]:
                    f.write(str(row) + "\n")
                f.write("\nRegister File:\n")
                f.write(str(snap["register_file"]) + "\n")
                f.write("\nCDB Activity:\n")
                f.write(str(snap["cdb"]) + "\n")

def print_timing(rows, title):
    print("\n" + title)
    print("-" * len(title))
    for row in rows:
        print(row)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["scoreboard", "tomasulo", "both"], default="both")
    parser.add_argument("--input", default=str(ROOT / "inputs" / "test_program.json"))
    args = parser.parse_args()

    out_dir = ROOT / "outputs"
    out_dir.mkdir(exist_ok=True)

    if args.mode in ("scoreboard", "both"):
        cfg, insts = load_program(args.input)
        sim = ScoreboardSimulator(insts, cfg["functional_units"])
        logs = sim.run()
        timing = sim.timing_table()
        write_csv(out_dir / "scoreboard_timing.csv", timing)
        write_log(out_dir / "scoreboard_cycle_log.txt", logs, "scoreboard")
        print_timing(timing, "Scoreboard Final Timing Table")
        print(f"\nScoreboard total cycles: {sim.cycle}")

    if args.mode in ("tomasulo", "both"):
        cfg, insts = load_program(args.input)
        sim = TomasuloSimulator(insts, cfg["functional_units"],
                                cfg["reservation_stations"], cfg["registers"])
        logs = sim.run()
        timing = sim.timing_table()
        write_csv(out_dir / "tomasulo_timing.csv", timing)
        write_log(out_dir / "tomasulo_cycle_log.txt", logs, "tomasulo")
        print_timing(timing, "Tomasulo Final Timing Table")
        print(f"\nTomasulo total cycles: {sim.cycle}")

if __name__ == "__main__":
    main()
