# DualBrain
Reference implementation of the DualBrain → 5-Senses → StackAlign → Five-Nines pipeline.
Brain-C (authority/policy) and Brain-L (generation) feed a gated, self-correcting build loop;
local policy always overrides signed remote directives. Swap `sandbox.run` for BRICKS-64/KVM,
`brains.demo_backend` for GLM/local LLM, and `HierarchicalMemory` for 5-Senses.
Run: `python -m unittest discover tests`

## Integrated layout (diagram → module)
| Diagram block | Module |
|---|---|
| Knowledge Ingestion / Document Intelligence | `docintel.py` → `memory.py` (5-Senses adapter point) |
| Remote Prompt Control Plane + Immutable Local Policy | `policy.py` |
| Brain-C / Brain-L | `brains.py` |
| StackAlign isolated execution (BRICKS-64 / KVM) | `sandbox.py` (`runner=` hook) |
| Five-Nines verified software | `gates.py`, `pipeline.py`, signed `EVIDENCE_BUNDLE.json` |
| secure-llm weight protection | `securellm.py` (AES-256/128-GCM) |
| Marketing arm | `marketing.py` |
| Everything wired | `engine.py`, `python -m dualbrain "task" outdir` |
