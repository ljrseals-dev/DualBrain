import json, os, tempfile, unittest
from dualbrain import DualBrainEngine, WeightVault
from dualbrain.policy import sign

class T(unittest.TestCase):
    def test_end_to_end(self):
        d = tempfile.mkdtemp(); k = os.urandom(32)
        doc = os.path.join(d, "spec.txt"); open(doc, "w").write("Local policy is authoritative. " * 80)
        e = DualBrainEngine(k, approver=lambda b: True, vault_key=os.urandom(32))
        self.assertGreater(len(e.ingest(doc)), 1)
        res, b = e.build("add two numbers", os.path.join(d, "out"))
        self.assertTrue(res.released)
        body = {x: y for x, y in b.items() if x not in ("directive_audit", "signature")}
        self.assertEqual(sign(body, k), b["signature"])
        p = e.protect("weights.bin", b"secret", d)
        self.assertEqual(e.vault.open("weights.bin", open(p, "rb").read()), b"secret")

    def test_vault_tamper(self):
        v = WeightVault(os.urandom(16)); blob = bytearray(v.seal("w", b"abc")); blob[-1] ^= 1
        with self.assertRaises(Exception): v.open("w", bytes(blob))
        with self.assertRaises(ValueError): v.open("other", v.seal("w", b"abc"))

if __name__ == "__main__": unittest.main()
