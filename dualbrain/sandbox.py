"""StackAlign-style isolated execution. Reference impl: rlimit'd subprocess.
Swap `run` for a KVM/Firecracker/BRICKS-64 MicroVM driver in production."""
import os, resource, subprocess, sys, tempfile
from .policy import LocalPolicy


def run(files: dict, argv: list, policy: LocalPolicy):
    with tempfile.TemporaryDirectory() as d:
        for n, c in files.items():
            if os.path.basename(n) != n:
                raise ValueError("path escape")
            open(os.path.join(d, n), "w").write(c)

        def limits():
            resource.setrlimit(resource.RLIMIT_CPU, (policy.sandbox_cpu_seconds,) * 2)
            m = policy.sandbox_memory_mb * 1024 * 1024
            resource.setrlimit(resource.RLIMIT_AS, (m, m))
            os.setsid()
        try:
            p = subprocess.run([sys.executable, "-I", *argv], cwd=d, env={}, capture_output=True,
                               text=True, timeout=policy.sandbox_cpu_seconds + 5, preexec_fn=limits)
            return p.returncode, p.stdout + p.stderr
        except subprocess.TimeoutExpired:
            return 124, "timeout"
