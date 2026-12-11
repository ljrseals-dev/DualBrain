"""Immutable local policy + signed remote directive control plane.
Governing rule: remote config can steer agents, local security policy stays authoritative."""
import hashlib, hmac, json, time
from dataclasses import dataclass

SLOTS = ["agent_directive_primary", "agent_tool_restraint", "agent_action_caution",
         "agent_response_style", "agent_feature_flags", "agent_rollout_window",
         "agent_coding_standards", "agent_research_policy", "agent_recovery_guidance",
         "agent_context_discipline", "agent_security_hardening", "agent_collaboration_style",
         "agent_efficiency", "agent_experimental_features"]

# highest -> lowest
AUTHORITY = ["local_security_policy", "approved_operator_policy",
             "signed_remote_directive", "agent_generated_plan", "untrusted_content"]


@dataclass(frozen=True)
class LocalPolicy:
    require_human_approval: bool = True
    allow_network: bool = False
    max_retries: int = 3
    sandbox_cpu_seconds: int = 5
    sandbox_memory_mb: int = 256
    forbidden_calls: tuple = ("eval", "exec", "compile", "__import__")
    forbidden_imports: tuple = ("os", "subprocess", "socket", "ctypes")
    max_emails_per_hour: int = 100


def sign(payload: dict, key: bytes) -> str:
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(key, body, hashlib.sha256).hexdigest()


class DirectiveStore:
    def __init__(self, policy: LocalPolicy, key: bytes):
        self.policy, self._key = policy, key
        self._active: dict[str, dict] = {}
        self.audit: list[dict] = []  # configuration audit history

    def accept(self, d: dict) -> bool:
        sig = d.get("sig", "")
        body = {k: v for k, v in d.items() if k != "sig"}
        ok, why = True, "accepted"
        if body.get("slot") not in SLOTS:
            ok, why = False, "unknown slot"
        elif not hmac.compare_digest(sig, sign(body, self._key)):
            ok, why = False, "bad signature"
        elif body.get("expires", 0) < time.time():
            ok, why = False, "expired"
        elif body.get("version", 0) <= self._active.get(body["slot"], {}).get("version", -1):
            ok, why = False, "stale version"
        self.audit.append({"slot": body.get("slot"), "ok": ok, "why": why, "t": time.time()})
        if ok:
            self._active[body["slot"]] = body
        return ok

    def effective(self) -> dict:
        """Remote values steer; locked local fields always override."""
        cfg = {s: v["value"] for s, v in self._active.items()}
        cfg["_locked"] = {"require_human_approval": self.policy.require_human_approval,
                          "allow_network": self.policy.allow_network,
                          "max_retries": min(self.policy.max_retries,
                                             cfg.get("agent_efficiency", {}).get("max_retries", 99)
                                             if isinstance(cfg.get("agent_efficiency"), dict) else 99)}
        return cfg
