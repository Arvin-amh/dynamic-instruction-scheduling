from typing import Dict, List, Optional
from copy import deepcopy
from models import Instruction, format_instruction

class ScoreboardSimulator:
    """
    Cycle-accurate educational Scoreboard simulator.
    Stages: Issue -> Read Operands -> Execute -> Write Result.
    Assumptions:
    - One instruction can be issued per cycle.
    - Each functional unit instance can execute one instruction at a time.
    - WAW is checked at issue.
    - RAW is checked at read operands.
    - WAR is checked before write-back.
    """

    def __init__(self, instructions: List[Instruction], fu_counts: Dict[str, int]):
        self.instructions = instructions
        self.fus = []
        for fu_type, count in fu_counts.items():
            for i in range(count):
                self.fus.append({
                    "name": f"{fu_type}{i+1}",
                    "type": fu_type,
                    "busy": False,
                    "op": None,
                    "inst": None,
                    "fi": None,
                    "fj": None,
                    "fk": None,
                    "remaining": 0
                })
        self.reg_result = {}
        self.cycle = 0
        self.next_issue_index = 0
        self.logs = []

    def available_fu(self, fu_type: str):
        for fu in self.fus:
            if fu["type"] == fu_type and not fu["busy"]:
                return fu
        return None

    def has_waw(self, inst: Instruction) -> bool:
        if inst.dst is None:
            return False
        return inst.dst in self.reg_result

    def has_raw(self, inst: Instruction) -> bool:
        for src in [inst.src1, inst.src2]:
            if src is not None and src in self.reg_result:
                return True
        return False

    def has_war_for_writer(self, writer: Instruction) -> bool:
        if writer.dst is None:
            return False
        writer_index = self.instructions.index(writer)
        for older in self.instructions[:writer_index]:
            if older.issue is not None and older.read is None:
                if older.src1 == writer.dst or older.src2 == writer.dst:
                    return True
        return False

    def issue_one(self):
        if self.next_issue_index >= len(self.instructions):
            return
        inst = self.instructions[self.next_issue_index]
        fu = self.available_fu(inst.fu)
        if fu is None:
            return
        if self.has_waw(inst):
            return
        inst.issue = self.cycle
        inst.status = "Issued"
        fu.update({
            "busy": True,
            "op": inst.op,
            "inst": inst,
            "fi": inst.dst,
            "fj": inst.src1,
            "fk": inst.src2,
            "remaining": 0
        })
        if inst.dst:
            self.reg_result[inst.dst] = fu["name"]
        self.next_issue_index += 1

    def read_operands(self):
        for inst in self.instructions:
            if inst.issue is not None and inst.read is None:
                if not self.has_raw(inst):
                    inst.read = self.cycle
                    inst.status = "Operands Read"
                    inst.remaining = inst.latency

    def execute(self):
        for fu in self.fus:
            inst = fu["inst"]
            if inst is None or inst.read is None or inst.write is not None:
                continue
            if inst.exec_start is None:
                inst.exec_start = self.cycle
                inst.status = "Executing"
            if inst.remaining and inst.remaining > 0:
                inst.remaining -= 1
                fu["remaining"] = inst.remaining
            if inst.remaining == 0 and inst.exec_end is None:
                inst.exec_end = self.cycle
                inst.status = "Execution Complete"

    def write_back(self):
        for fu in self.fus:
            inst = fu["inst"]
            if inst is None or inst.exec_end is None or inst.write is not None:
                continue
            if self.has_war_for_writer(inst):
                inst.status = "Waiting WB (WAR)"
                continue
            inst.write = self.cycle
            inst.status = "Written"
            if inst.dst and self.reg_result.get(inst.dst) == fu["name"]:
                del self.reg_result[inst.dst]
            fu.update({
                "busy": False,
                "op": None,
                "inst": None,
                "fi": None,
                "fj": None,
                "fk": None,
                "remaining": 0
            })

    def snapshot(self):
        inst_rows = []
        for inst in self.instructions:
            inst_rows.append({
                "inst": format_instruction(inst),
                "status": inst.status,
                "issue": inst.issue,
                "read": inst.read,
                "exec_start": inst.exec_start,
                "exec_end": inst.exec_end,
                "write": inst.write
            })
        fu_rows = []
        for fu in self.fus:
            fu_rows.append({
                "name": fu["name"],
                "busy": fu["busy"],
                "op": fu["op"],
                "inst": fu["inst"].id if fu["inst"] else None,
                "Fi": fu["fi"],
                "Fj": fu["fj"],
                "Fk": fu["fk"],
                "remaining": fu["remaining"]
            })
        self.logs.append({
            "cycle": self.cycle,
            "instructions": deepcopy(inst_rows),
            "functional_units": deepcopy(fu_rows),
            "register_result_status": deepcopy(self.reg_result)
        })

    def done(self):
        return all(inst.write is not None for inst in self.instructions)

    def run(self, max_cycles=200):
        while not self.done() and self.cycle < max_cycles:
            self.cycle += 1
            # Order chosen to make state transitions easy to follow in a report.
            self.write_back()
            self.execute()
            self.read_operands()
            self.issue_one()
            self.snapshot()
        return self.logs

    def timing_table(self):
        return [{
            "Instruction": format_instruction(inst),
            "Issue": inst.issue,
            "Read Operands": inst.read,
            "Exec Start": inst.exec_start,
            "Exec End": inst.exec_end,
            "Write Back": inst.write
        } for inst in self.instructions]
