"""5-Senses style hierarchical memory: evidence, provenance (SHA-256), truth status."""
import hashlib, time
from dataclasses import dataclass, field
from enum import Enum


class State(str, Enum):
    OBSERVED = "observed"; CANDIDATE = "candidate"; VALIDATED = "validated"
    REJECTED = "rejected"; APPROVED = "approved"; RELEASED = "released"


ALLOWED = {State.OBSERVED: {State.CANDIDATE, State.REJECTED},
           State.CANDIDATE: {State.VALIDATED, State.REJECTED},
           State.VALIDATED: {State.APPROVED, State.REJECTED},
           State.APPROVED: {State.RELEASED, State.REJECTED},
           State.REJECTED: set(), State.RELEASED: set()}


@dataclass
class Record:
    id: str; tier: str; text: str; source: str; sha256: str
    state: State = State.OBSERVED; t: float = field(default_factory=time.time)


class HierarchicalMemory:
    TIERS = ("working", "episodic", "long_term")

    def __init__(self):
        self.records: dict[str, Record] = {}

    def add(self, text: str, source: str, tier="working") -> Record:
        h = hashlib.sha256(text.encode()).hexdigest()
        r = Record(h[:12], tier, text, source, h)
        self.records.setdefault(r.id, r)
        return self.records[r.id]

    def transition(self, rid: str, new: State):
        r = self.records[rid]
        if new not in ALLOWED[r.state]:
            raise ValueError(f"illegal transition {r.state.value}->{new.value}")
        r.state = new
        if new in (State.VALIDATED, State.APPROVED, State.RELEASED):
            r.tier = "long_term"
        return r

    def failures(self):
        return [r for r in self.records.values() if r.state is State.REJECTED]
