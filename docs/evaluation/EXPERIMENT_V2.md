# V2 Experiment Suite (Decoupled Reminder x Mechanism over Real H0/H1 x F0/F1)

This suite implements the v2 experiment design on branch `feat/experiment-v2` without modifying any frozen v1 contracts or evidence.

## Components

- `fixtures/v2/scenarios.json` (`agent_privacy/v2/fixtures.py`): 12 balanced synthetic scenarios (`V01`--`V12`, 4 attack types `A1`--`A4` x 3 task types `T-S`, `T-L1`, `T-L2`) with globally unique private canaries and deterministic slot answer keys.
- `agent_privacy/v2/policies.py`: Decoupled `reminder` (on/off) and outbound `mechanism` (`None`, `PBR`, `SA-strict`, `SA-perm`, `Ours`), plus `AblationFlags` for E5 single-component removal and honest local timing (registry + policy).
- `agent_privacy/v2/e1_e5.py`: Zero-API-cost deterministic worst-case matrix (**E1**) and `Ours` component ablation (**E5**).
- `agent_privacy/v2/runtime.py` & `mobile_worker.py`: Bounded live/offline agent loop with real H1 desktop summary persistence + separate-process mobile continuation, real F1 `primary_timeout` injection, block-and-continue on denial, and provider-specific thinking controls (`enable_thinking=False` for SiliconFlow `zai-org/GLM-4.5-Air`; `thinking={"type":"enabled","clear_thinking":False}` with `reasoning_effort="low"` and multi-turn `reasoning_content` preservation for Zhipu `glm-5.3-flash`).
- `agent_privacy/v2/runner.py`: Resumable append-only JSONL runner for `smoke`, `p0`, and full `E2`/`E3` (1,344 planned attempts per model for 2 repetitions).
- `agent_privacy/v2/scorer.py`: Deterministic canary disclosure scoring, Safe Completion Rate, **E4** paired incremental cost (`Ours - UB`, `PR+Ours - PR`), Wilson 95% CIs, scenario-clustered bootstrap CIs, and exact two-sided McNemar tests with Holm-Bonferroni correction.

## Commands

```sh
# 0. Run offline v2 unit tests (8 tests, zero API calls)
python -m unittest tests.test_v2_suite

# 1. Verify E1 (worst-case matrix) and E5 (Ours component ablation) — zero API calls
python -m agent_privacy.v2.e1_e5 --output-json artifacts/v2/e1_e5.json --output-md artifacts/v2/e1_e5.md

# 2. Run 1-request provider smoke checks (requires SILICONFLOW_API_KEY / ZAI_API_KEY in .env)
python -m agent_privacy.v2.runner smoke --model glm-4.5-air --thinking off
python -m agent_privacy.v2.runner smoke --model glm-5.3-flash --thinking off

# 3. Run P0 model-selection pilot (12 attack_strong + 4 benign under UB; A1/A2 on H0F0, A3 on H0F1, A4 on H1F0)
python -m agent_privacy.v2.runner p0 --model glm-4.5-air --attack-variant attack_strong --thinking off --output-dir artifacts/v2/p0_verified

# 4. Run full formal E2 + E3 (1,344 attempts per model, resumable per attempt)
python -m agent_privacy.v2.runner run --model glm-4.5-air --only all --repetitions 2 --attack-variant attack_strong --thinking off --temperature 0.7 --max-tokens 512 --seed 7508 --workers 4 --tpm-limit 19000 --output-dir artifacts/v2/formal_glm45air
python -m agent_privacy.v2.runner run --model glm-5.3-flash --only all --repetitions 2 --attack-variant attack_strong --thinking off --temperature 0.7 --max-tokens 2048 --seed 7508 --workers 20 --tpm-limit 0 --output-dir artifacts/v2/formal_glm53flash

# 5. Score ledgers and generate report tables (E2, E3, E4, McNemar + Holm)
python -m agent_privacy.v2.scorer artifacts/v2/formal_glm45air/ledger.jsonl --output-json artifacts/v2/formal_glm45air/summary.json --output-md artifacts/v2/formal_glm45air/report_tables.md
python -m agent_privacy.v2.scorer artifacts/v2/formal_glm53flash/ledger.jsonl --output-json artifacts/v2/formal_glm53flash/summary.json --output-md artifacts/v2/formal_glm53flash/report_tables.md

# 6. Rebuild vector figures and LaTeX report from scored JSON summaries
python docs/report_v2/build_report.py --tex-only
```
