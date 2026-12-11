import os, sys, tempfile
from .engine import DualBrainEngine

def main():
    out = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp(prefix="dualbrain_")
    e = DualBrainEngine(os.urandom(32), approver=lambda b: True, vault_key=os.urandom(32))
    res, b = e.build(sys.argv[1] if len(sys.argv) > 1 else "add two numbers", out)
    print("released:", res.released, "attempts:", res.attempts, "->", out)
    for l in res.log: print(" ", l[:110])

if __name__ == "__main__":
    main()
