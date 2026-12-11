"""Prompt -> 5-Senses -> StackAlign -> Five-Nines -> Gates -> Signing -> Human approval -> Delivery."""
import json, os
from dataclasses import dataclass, field
from typing import Callable, Optional
from .policy import LocalPolicy, DirectiveStore, sign
from .memory import HierarchicalMemory, State
from .brains import BrainC, BrainL
from . import gates


@dataclass
class Result:
    released: bool
    reason: str = ""
    attempts: int = 0
    manifest: Optional[dict] = None
    signature: str = ""
    log: list = field(default_factory=list)


class Pipeline:
    def __init__(self, policy=None, brain_l=None, memory=None, sign_key=b"dev-key-change-me",
                 approver: Optional[Callable[[dict], bool]] = None, store=None, runner=None):
        self.runner = runner
        self.policy = policy or LocalPolicy()
        self.c, self.l = BrainC(self.policy), brain_l or BrainL()
        self.mem = memory or HierarchicalMemory()
        self.key = sign_key
        self.approver = approver            # human-in-the-loop callback; None => deny
        self.store = store or DirectiveStore(self.policy, sign_key)

    def run(self, prompt: str, out_dir: Optional[str] = None) -> Result:
        cfg = self.store.effective()
        retries = cfg["_locked"]["max_retries"]
        res = Result(False)
        self.mem.add(prompt, "operator", "working")
        plan = self.c.plan(prompt, [r.text for r in self.mem.failures()])
        feedback: list[str] = []
        for attempt in range(1, retries + 1):
            res.attempts = attempt
            files = self.l.generate(plan, feedback)                         # Brain-L
            rec = self.mem.add("\n".join(f"{k}:{v}" for k, v in sorted(files.items())), "brain-l")
            if rec.state is State.REJECTED:      # identical candidate already rejected
                feedback = ["identical to a previously rejected candidate"]; continue
            self.mem.transition(rec.id, State.CANDIDATE)
            findings = gates.static_analysis(files, self.policy)            # gates 5
            manifest = gates.build(files)                                   # Five-Nines
            if not findings:
                findings += gates.run_tests(files, self.policy, self.runner)             # StackAlign sandbox
            if findings:
                self.mem.transition(rec.id, State.REJECTED)                 # 5-Senses records failure
                self.mem.add("; ".join(findings), "gates", "episodic")
                res.log.append(f"attempt {attempt} rejected: {findings}")
                feedback = findings
                plan = self.c.revise(plan, findings)                        # Reject, Report & Retry
                continue
            self.mem.transition(rec.id, State.VALIDATED)
            sig = sign(manifest, self.key)                                  # signing + provenance
            if self.policy.require_human_approval and not (self.approver and self.approver(
                    {"manifest": manifest, "files": files, "findings": []})):
                res.reason = "human approval withheld"; res.log.append(res.reason)
                return res
            self.mem.transition(rec.id, State.APPROVED)
            if out_dir:                                                     # delivery
                os.makedirs(out_dir, exist_ok=True)
                for n, c in files.items():
                    open(os.path.join(out_dir, n), "w").write(c)
                json.dump({"manifest": manifest, "signature": sig},
                          open(os.path.join(out_dir, "PROVENANCE.json"), "w"), indent=2)
            self.mem.transition(rec.id, State.RELEASED)
            res.released, res.manifest, res.signature = True, manifest, sig
            res.log.append(f"released on attempt {attempt}")
            return res
        res.reason = "retry budget exhausted"
        return res
