from typing import Dict, List, Optional
from copy import deepcopy
from models import Instruction, format_instruction

class TomasuloSimulator:
    """
    Educational Tomasulo simulator.
    Assumptions:
    - One instruction issue per cycle.
    - One result can be broadcast on the CDB per cycle.
    - CDB arbitration: oldest instruction first.
    - Register renaming is modeled using reservation-station tags.
    """

    def __init__(self, instructions: List[Instruction], fu_counts: Dict[str, int],
                 rs_counts: Dict[str, int], initial_registers: Dict[str, int]):
        self.instructions = instructions
        self.fu_counts = fu_counts
        self.rs_counts = rs_counts
        self.reg_file = {r: {"value": v, "tag": None} for r, v in initial_registers.items()}
        self.rs = []
        for fu_type, count in rs_counts.items():
            for i in range(count):
                self.rs.append({
                    "name": f"{fu_type}_RS{i+1}",
                    "type": fu_type,
                    "busy": False,
                    "op": None,
                    "inst": None,
                    "Vj": None, "Vk": None,
                    "Qj": None, "Qk": None,
                    "dest": None,
                    "remaining": None,
                    "executing": False,
                    "done_waiting_cdb": False
                })
        self.busy_fu = {fu_type: 0 for fu_type in fu_counts}
        self.cycle = 0
        self.next_issue_index = 0
        self.logs = []
        self.cdb_history = []

    def free_rs(self, fu_type: str):
        for rs in self.rs:
            if rs["type"] == fu_type and not rs["busy"]:
                return rs
        return None

    def operand_fields(self, reg: Optional[str]):
        if reg is None:
            return None, None
        if reg not in self.reg_file:
            self.reg_file[reg] = {"value": 0, "tag": None}
        tag = self.reg_file[reg]["tag"]
        if tag:
            return None, tag
        return self.reg_file[reg]["value"], None

    def issue_one(self):
        if self.next_issue_index >= len(self.instructions):
            return
        inst = self.instructions[self.next_issue_index]
        rs = self.free_rs(inst.fu)
        if rs is None:
            return

        vj, qj = self.operand_fields(inst.src1)
        vk, qk = self.operand_fields(inst.src2)

        rs.update({
            "busy": True,
            "op": inst.op,
            "inst": inst,
            "Vj": vj, "Vk": vk,
            "Qj": qj, "Qk": qk,
            "dest": inst.dst,
            "remaining": inst.latency,
            "executing": False,
            "done_waiting_cdb": False
        })

        inst.issue = self.cycle
        inst.status = f"Issued to {rs['name']}"

        if inst.dst is not None:
            self.reg_file.setdefault(inst.dst, {"value": 0, "tag": None})
            self.reg_file[inst.dst]["tag"] = rs["name"]

        self.next_issue_index += 1

    def start_and_execute(self):
        for rs in self.rs:
            inst = rs["inst"]
            if not rs["busy"] or inst is None or rs["done_waiting_cdb"]:
                continue

            ready = rs["Qj"] is None and rs["Qk"] is None
            if not ready:
                inst.status = "Waiting Operands"
                continue

            if not rs["executing"]:
                if self.busy_fu[rs["type"]] >= self.fu_counts[rs["type"]]:
                    inst.status = "Waiting FU"
                    continue
                self.busy_fu[rs["type"]] += 1
                rs["executing"] = True
                inst.exec_start = self.cycle
                inst.status = "Executing"

            if rs["remaining"] and rs["remaining"] > 0:
                rs["remaining"] -= 1

            if rs["remaining"] == 0 and inst.exec_end is None:
                inst.exec_end = self.cycle
                rs["done_waiting_cdb"] = True
                self.busy_fu[rs["type"]] -= 1
                inst.status = "Waiting CDB"

    def broadcast_one(self):
        completed = []
        for rs in self.rs:
            inst = rs["inst"]
            if rs["busy"] and inst is not None and rs["done_waiting_cdb"] and inst.write is None:
                completed.append((self.instructions.index(inst), rs))
        if not completed:
            self.cdb_history.append({"cycle": self.cycle, "broadcast": "-"})
            return

        completed.sort(key=lambda x: x[0])
        rs = completed[0][1]
        inst = rs["inst"]
        tag = rs["name"]
        result_value = f"Result({inst.id})"

        for other in self.rs:
            if other["Qj"] == tag:
                other["Vj"] = result_value
                other["Qj"] = None
            if other["Qk"] == tag:
                other["Vk"] = result_value
                other["Qk"] = None

        if inst.dst is not None and self.reg_file[inst.dst]["tag"] == tag:
            self.reg_file[inst.dst]["value"] = result_value
            self.reg_file[inst.dst]["tag"] = None

        inst.write = self.cycle
        inst.status = "Written via CDB"
        self.cdb_history.append({"cycle": self.cycle, "broadcast": f"{tag} broadcasts {inst.id}"})

        rs.update({
            "busy": False,
            "op": None,
            "inst": None,
            "Vj": None, "Vk": None,
            "Qj": None, "Qk": None,
            "dest": None,
            "remaining": None,
            "executing": False,
            "done_waiting_cdb": False
        })

    def snapshot(self):
        inst_rows = []
        for inst in self.instructions:
            inst_rows.append({
                "inst": format_instruction(inst),
                "status": inst.status,
                "issue": inst.issue,
                "exec_start": inst.exec_start,
                "exec_end": inst.exec_end,
                "write": inst.write
            })
        rs_rows = []
        for rs in self.rs:
            rs_rows.append({
                "RS": rs["name"],
                "Busy": rs["busy"],
                "Op": rs["op"],
                "Inst": rs["inst"].id if rs["inst"] else None,
                "Vj": rs["Vj"],
                "Vk": rs["Vk"],
                "Qj": rs["Qj"],
                "Qk": rs["Qk"],
                "Dest": rs["dest"],
                "Remaining": rs["remaining"]
            })
        self.logs.append({
            "cycle": self.cycle,
            "instructions": deepcopy(inst_rows),
            "reservation_stations": deepcopy(rs_rows),
            "register_file": deepcopy(self.reg_file),
            "cdb": self.cdb_history[-1] if self.cdb_history else {"cycle": self.cycle, "broadcast": "-"}
        })

    def done(self):
        return all(inst.write is not None for inst in self.instructions)

    def run(self, max_cycles=300):
        while not self.done() and self.cycle < max_cycles:
            self.cycle += 1
            self.broadcast_one()
            self.start_and_execute()
            self.issue_one()
            self.snapshot()
        return self.logs

    def timing_table(self):
        return [{
            "Instruction": format_instruction(inst),
            "Issue": inst.issue,
            "Exec Start": inst.exec_start,
            "Exec End": inst.exec_end,
            "Write Result / CDB": inst.write
        } for inst in self.instructions]
