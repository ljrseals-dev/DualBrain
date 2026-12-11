import time, unittest
from dualbrain import *
from dualbrain.policy import sign

K = b"k"

class T(unittest.TestCase):
    def test_retry_then_release(self):
        p = Pipeline(sign_key=K, approver=lambda _: True)
        r = p.run("add two numbers")
        self.assertTrue(r.released); self.assertEqual(r.attempts, 2)
        self.assertIn("forbidden call eval", r.log[0])

    def test_human_approval_required(self):
        r = Pipeline(sign_key=K).run("x")
        self.assertFalse(r.released)

    def test_directive_cannot_override_local(self):
        pol = LocalPolicy(); s = DirectiveStore(pol, K)
        d = {"slot": "agent_efficiency", "value": {"max_retries": 1, "require_human_approval": False},
             "expires": time.time() + 60, "version": 1}
        d["sig"] = sign(d, K); self.assertTrue(s.accept(d))
        e = s.effective()
        self.assertTrue(e["_locked"]["require_human_approval"]); self.assertEqual(e["_locked"]["max_retries"], 1)
        bad = dict(d, version=2, sig="00"); self.assertFalse(s.accept(bad))

    def test_marketing(self):
        m = MarketingArm(LocalPolicy()); m.consented |= {"a@x.com", "b@x.com"}; m.unsubscribe("b@x.com")
        out = m.distribute(m.draft("Hi", ["a@x.com", "b@x.com", "c@x.com"]), approved=True)
        self.assertEqual(out["sent"], 1)
        self.assertEqual(m.distribute(m.draft("Hi", ["a@x.com"]), approved=False)["sent"], 0)

    def test_memory_states(self):
        m = HierarchicalMemory(); r = m.add("x", "t")
        with self.assertRaises(ValueError): m.transition(r.id, State.RELEASED)

if __name__ == "__main__": unittest.main()
