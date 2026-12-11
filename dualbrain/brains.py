"""Brain-C: authority/planning/policy. Brain-L: research, candidate generation, tools."""
from typing import Callable
from .policy import LocalPolicy

Backend = Callable[[str, list], dict]   # (task, feedback) -> {filename: source}


def demo_backend(task: str, feedback: list) -> dict:
    """Stand-in for GLM / local LLM / PyTorch research. First try is deliberately flawed
    so the reject-report-retry loop is demonstrable."""
    if not feedback:
        code = "def add(a, b):\n    return eval(f'{a}+{b}')\n"
    else:
        code = "def add(a, b):\n    return a + b\n"
    test = ("import unittest\nfrom solution import add\n\n"
            "class T(unittest.TestCase):\n    def test_add(self):\n"
            "        self.assertEqual(add(2, 3), 5)\n\nif __name__ == '__main__':\n    unittest.main()\n")
    return {"solution.py": code, "test_solution.py": test}


class BrainC:
    def __init__(self, policy: LocalPolicy):
        self.policy = policy

    def plan(self, prompt: str, evidence: list[str]) -> dict:
        return {"goal": prompt, "evidence": evidence,
                "steps": ["generate", "isolate", "build", "gate", "sign", "approve", "deliver"],
                "max_retries": self.policy.max_retries}

    def revise(self, plan: dict, findings: list[str]) -> dict:
        plan = dict(plan); plan["findings"] = findings; return plan


class BrainL:
    def __init__(self, backend: Backend = demo_backend):
        self.backend = backend

    def generate(self, plan: dict, feedback: list[str]) -> dict:
        return self.backend(plan["goal"], feedback)
