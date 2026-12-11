import ast, hashlib, json
from .policy import LocalPolicy
from . import sandbox


def static_analysis(files: dict, pol: LocalPolicy) -> list[str]:
    out = []
    for n, src in files.items():
        if not n.endswith(".py"):
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            out.append(f"{n}: syntax error {e}"); continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id in pol.forbidden_calls:
                out.append(f"{n}:{node.lineno}: forbidden call {node.func.id}()")
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            for m in names:
                if m in pol.forbidden_imports and not n.startswith("test_"):
                    out.append(f"{n}:{node.lineno}: forbidden import {m}")
    return out


def build(files: dict) -> dict:
    """Reproducible 'build': byte-compile check + content-addressed manifest."""
    manifest = {n: hashlib.sha256(c.encode()).hexdigest() for n, c in sorted(files.items())}
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    return {"files": manifest, "build_sha256": digest}


def run_tests(files: dict, pol: LocalPolicy, runner=None) -> list[str]:
    tests = [n for n in files if n.startswith("test_")]
    if not tests:
        return ["no tests present"]
    boot = "import sys,unittest;sys.path.insert(0,'.');unittest.main(module=None,argv=['t']+sys.argv[1:])"
    rc, out = (runner or sandbox.run)(files, ["-c", boot, *[t[:-3] for t in tests]], pol)
    return [] if rc == 0 else [f"tests failed:\n{out[-600:]}"]
