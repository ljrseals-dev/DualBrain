"""Server-side email marketing arm. Controls: consent, suppression, unsubscribe, rate limit,
human approval. Transport is injected; default is dry-run (nothing is sent)."""
import time
from dataclasses import dataclass, field
from .policy import LocalPolicy


@dataclass
class MarketingArm:
    policy: LocalPolicy
    consented: set = field(default_factory=set)
    suppressed: set = field(default_factory=set)
    sent_times: list = field(default_factory=list)
    audit: list = field(default_factory=list)
    transport: callable = lambda to, subj, body: None   # inject SMTP/API sender

    def unsubscribe(self, addr): self.suppressed.add(addr.lower())

    def draft(self, campaign: str, audience: list[str]) -> dict:
        return {"campaign": campaign, "audience": [a.lower() for a in audience],
                "subject": campaign,
                "body": f"{campaign}\n\nTo stop receiving these emails, reply STOP or use the unsubscribe link."}

    def distribute(self, d: dict, approved: bool, dry_run=True) -> dict:
        if not approved:
            return {"sent": 0, "error": "campaign not approved"}
        now, sent, skipped = time.time(), 0, []
        self.sent_times = [t for t in self.sent_times if now - t < 3600]
        for a in d["audience"]:
            if a in self.suppressed or a not in self.consented:
                skipped.append((a, "no consent/suppressed")); continue
            if len(self.sent_times) >= self.policy.max_emails_per_hour:
                skipped.append((a, "rate limit")); continue
            if not dry_run:
                self.transport(a, d["subject"], d["body"])
            self.sent_times.append(now); sent += 1
            self.audit.append((now, a, d["campaign"], "dry" if dry_run else "sent"))
        return {"sent": sent, "skipped": skipped, "dry_run": dry_run}
