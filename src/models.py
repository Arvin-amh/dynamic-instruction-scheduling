from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any

def fu_type(op: str) -> str:
    if op in ("ADD", "SUB"):
        return "ALU"
    if op in ("MUL", "DIV"):
        return "MULT"
    if op in ("LOAD", "STORE"):
        return "LOAD"
    raise ValueError(f"Unknown operation: {op}")

@dataclass
class Instruction:
    id: str
    op: str
    dst: Optional[str]
    src1: Optional[str]
    src2: Optional[str]
    address: Optional[str] = None
    latency: int = 1
    fu: str = ""
    issue: Optional[int] = None
    read: Optional[int] = None
    exec_start: Optional[int] = None
    exec_end: Optional[int] = None
    write: Optional[int] = None
    status: str = "Not Issued"
    remaining: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any], latencies: Dict[str, int]):
        op = data["op"]
        return cls(
            id=data["id"],
            op=op,
            dst=data.get("dst"),
            src1=data.get("src1"),
            src2=data.get("src2"),
            address=data.get("address"),
            latency=latencies[op],
            fu=fu_type(op)
        )

def format_instruction(inst: Instruction) -> str:
    if inst.op == "LOAD":
        return f'{inst.id}: LOAD {inst.dst}, {inst.address}'
    if inst.op == "STORE":
        return f'{inst.id}: STORE {inst.src1}, {inst.address}'
    return f'{inst.id}: {inst.op} {inst.dst}, {inst.src1}, {inst.src2}'
