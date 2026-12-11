"""DualBrainEngine: the whole diagram wired together.
Operator request -> knowledge ingestion (5-Senses) -> Brain-C/L -> StackAlign runner ->
Five-Nines gates -> signed evidence bundle -> (optional) secure-llm vault -> human approval ->
delivery -> marketing arm. Local policy is authoritative throughout."""
import json, os, time
from .policy import LocalPolicy, DirectiveStore, sign
from .memory import HierarchicalMemory
from .brains import BrainL
from .pipeline import Pipeline
from .marketing import MarketingArm
from .securellm import WeightVault
from . import docintel, sandbox

REPOS = {  # ownership map from the diagram
    "5-Senses": "knowledge & memory", "StackAlign": "isolated execution",
    "BRICKS-64-MicroVM": "execution boundary", "Five-Nines": "build/verify",
    "secure-llm": "model security", "Secure-LLM-Construction-Protocol": "policy & governance",
    "Cipherforge": "orchestration", "5-Senses--defensive-harness": "validation",
    "hierarchical-memory-agent": "long-term knowledge"}


class DualBrainEngine:
    def __init__(self, key: bytes, policy=None, backend=None, approver=None,
                 runner=None, vault_key: bytes = None):
        self.policy = policy or LocalPolicy()
        self.key = key
        self.mem = HierarchicalMemory()
        self.store = DirectiveStore(self.policy, key)
        self.pipe = Pipeline(self.policy, BrainL(backend) if backend else None, self.mem,
                             key, approver, self.store, runner or sandbox.run)
        self.mail = MarketingArm(self.policy)
        self.vault = WeightVault(vault_key) if vault_key else None

    def ingest(self, *paths, ocr=None):
        return [i for p in paths for i in docintel.ingest(p, self.mem, ocr=ocr)]

    def build(self, prompt: str, out_dir: str):
        res = self.pipe.run(prompt, out_dir)
        bundle = {"prompt": prompt, "released": res.released, "attempts": res.attempts,
                  "manifest": res.manifest, "log": res.log, "t": time.time(),
                  "memory": {r.id: [r.state.value, r.source, r.sha256] for r in self.mem.records.values()},
                  "directive_audit": self.store.audit, "repos": REPOS}
        bundle["signature"] = sign({k: v for k, v in bundle.items() if k != "directive_audit"}, self.key)
        os.makedirs(out_dir, exist_ok=True)
        json.dump(bundle, open(os.path.join(out_dir, "EVIDENCE_BUNDLE.json"), "w"), indent=2, default=str)
        return res, bundle

    def protect(self, name: str, data: bytes, out_dir: str) -> str:
        if not self.vault:
            raise RuntimeError("no vault key configured")
        p = os.path.join(out_dir, name + ".sealed")
        open(p, "wb").write(self.vault.seal(name, data)); return p
