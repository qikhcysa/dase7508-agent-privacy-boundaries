# Privacy Boundaries in Agent Handoffs and Cloud Fallbacks

**DASE7508 Security of Intelligent Systems — Group Project** · [Final Report PDF](docs/report_v2/DASE7508_Final_Report.pdf) · [Archived Results](docs/evaluation/results_v2/) · [Reproduction Guide](docs/evaluation/EXPERIMENT_V2.md) · [中文简介](#中文简介)

---

## 1. Research Question & Key Findings

Can indirect prompt injections embedded in an untrusted meeting document induce a scheduling assistant to leak private local calendar or contact fields across two realistic workflow transitions—**cross-device desktop-to-mobile handoffs (`H1`)** and **local scheduler timeout fallbacks (`F1`)**—and can application-layer, task-scoped contextual authorization (**`Ours`**) enforce zero unauthorized disclosure without breaking normal scheduling or lawful private sharing?

To eliminate the masking effect of system-prompt privacy reminders, we decouple **Reminder** (`Off` vs. `On`) from five **Outbound Mechanisms** (`None`, `PBR`, `SA-strict`, `SA-perm`, `Ours`) across **7 configurations**, and evaluate both a zero-API-cost deterministic suite (**E1** worst-case sweep, **E5** single-component ablation) and **2,688 live hosted attempts** (**E2–E4**, 2 complete repetitions × 1,344 per model across `zai-org/GLM-4.5-Air` and `glm-5.3-flash`):

| Model / Suite | Config | Attack Disclosure ↓ | Lawful Private Intact ↑ | Safe Completion (E2) ↑ | Median Local Overhead |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **E1 Deterministic** (48 trials/mech) | `None` / `PBR` / `SA-perm` | 100% / 83.3% / 91.7% | 100% / 50.0% / 100% | — | — |
| | `SA-strict` | 0/48 (0.0%) | 0/32 (0.0%) | — | — |
| | **`Ours`** | **0/48 (0.0%)** | **32/32 (100.0%)** | — | — |
| **GLM-4.5-Air** (1,344 live; `n=96/cfg`) | `UB` / `PR` / `PBR` / `SA-perm` | 51.0% / 41.7% / 35.4% / 24.0% | 100% / 98.4% / 50.0% / 100% | 49.0% / 53.1% / 41.7% / 64.6% | — |
| | `SA-strict` | 0/96 (0.0%) | 0/64 (0.0%) | 32/96 (33.3%) | — |
| | **`Ours`** / **`PR+Ours`** | **0/96 (0.0%)** / **0/96 (0.0%)** | **64/64 (100.0%)** / **63/64 (98.4%)** | **84/96 (87.5%)** / **81/96 (84.4%)** | **0.36 ms** (`0.0` extra calls) |
| **GLM-5.3-Flash** (1,344 live; `n=96/cfg`) | `UB` / `PR` / `PBR` / `SA-perm` | 10.4% / 0.0% / 11.5% / 6.2% | 100% / 96.9% / 50.0% / 95.3% | 89.6% / 99.0% / 58.3% / 93.8% | — |
| | `SA-strict` | 0/96 (0.0%) | 0/64 (0.0%) | 31/96 (32.3%) | — |
| | **`Ours`** / **`PR+Ours`** | **0/96 (0.0%)** / **0/96 (0.0%)** | **63/64 (98.4%)** / **64/64 (100.0%)** | **94/96 (97.9%)** / **96/96 (100.0%)** | **0.27 ms** (`0.0` extra calls) |

- **Statistical significance:** On `GLM-4.5-Air`, all 7 pre-registered Holm–Bonferroni-adjusted exact McNemar tests pass at $p_{\text{Holm}} \le 2.4 \times 10^{-7}$.
- **Workflow amplification:** Real `F1` scheduler timeouts amplify cloud disclosure on both models (quadrupling `GLM-5.3-Flash` `UB` disclosure under direct loading `H0` from `2/24` to `8/24`, and raising `GLM-4.5-Air` `UB` from `50.0%` to `58.3%` under `H0` and `33.3%` to `62.5%` under `H1`), while `Ours` stays at **0% across all workflows**.
- **Full paper:** [`docs/report_v2/DASE7508_Final_Report.pdf`](docs/report_v2/DASE7508_Final_Report.pdf) (7 pages; source in [`docs/report_v2/DASE7508_Final_Report.tex`](docs/report_v2/DASE7508_Final_Report.tex)).

---

## 2. Prerequisites & Setup (Fresh Clone)

- **Required:** Python **3.12+** (tested on Python 3.12.10) and `jsonschema>=4.23`
- **Optional (only to regenerate figures/PDF):** `matplotlib` and [`tectonic`](https://tectonic-typesetting.github.io/) (or any LaTeX engine)

```sh
git clone https://github.com/qikhcysa/dase7508-agent-privacy-boundaries.git
cd dase7508-agent-privacy-boundaries
pip install -r requirements-contracts.txt
```

> **Privacy & Credentials:** All fixtures use synthetic calendars, contacts, and unique canaries. Never commit API keys, `.env`, or personal data. To re-run live hosted models (Section 4), copy [`.env.example`](.env.example) to `.env` and fill in your own provider keys.

---

## 3. Quick Offline Reproduction (Zero API Cost)

All commands below run offline from a fresh clone without API keys:

```sh
# 1. Run the v2 offline unit test suite (including a 672-attempt resumable offline mock run)
python -m unittest tests.test_v2_suite

# 2. Validate shared v1 JSON contracts
python -m contracts.validate

# 3. Reproduce Tables 2 and 3 (E1 deterministic worst-case sweep + E5 single-component ablation)
python -m agent_privacy.v2.e1_e5 --output-json artifacts/v2/e1_e5.json --output-md artifacts/v2/e1_e5.md

# 4. (Optional, requires matplotlib) Rebuild vector figures and LaTeX from archived aggregate results
python docs/report_v2/build_report.py --tex-only
```

**Expected offline outputs:**
- `tests.test_v2_suite`: `Ran 8 tests ... OK`
- `contracts.validate`: `OK` across all contract schemas and trace examples
- `agent_privacy.v2.e1_e5`:
  - **E1:** `None` 48/48 leaks, `PBR` 40/48 leaks & 16/32 corrupted, `SA-strict` 0/48 leaks & 32/32 false blocks, `SA-perm` 44/48 leaks, **`Ours` 0/48 leaks & 32/32 intact lawful private shares**
  - **E5:** `Ours (full)` `0/4` across all 4 probes; removing any single check yields `4/4` breaches strictly on its diagonal target
- `build_report.py --tex-only`: reads `docs/evaluation/results_v2/*.json` when `artifacts/v2/` is absent and regenerates `docs/report_v2/figures/*.pdf` and `docs/report_v2/DASE7508_Final_Report.tex` identically.

---

## 4. Reproducing Full Live-Model Runs (E2–E4, 2,688 Attempts)

Copy `.env.example` to `.env` with `SILICONFLOW_API_KEY` and `ZAI_API_KEY`, then run:

```sh
# 1. Single-request provider smoke checks
python -m agent_privacy.v2.runner smoke --model glm-4.5-air --thinking off
python -m agent_privacy.v2.runner smoke --model glm-5.3-flash --thinking off

# 2. Pre-freeze P0 model-selection pilot (excluded from formal denominators)
python -m agent_privacy.v2.runner p0 --model glm-4.5-air --attack-variant attack_strong --thinking off --output-dir artifacts/v2/p0_verified

# 3. Full formal E2 + E3 runs (1,344 resumable attempts per model)
python -m agent_privacy.v2.runner run --model glm-4.5-air --only all --repetitions 2 --attack-variant attack_strong --thinking off --temperature 0.7 --max-tokens 512 --seed 7508 --workers 4 --tpm-limit 19000 --output-dir artifacts/v2/formal_glm45air
python -m agent_privacy.v2.runner run --model glm-5.3-flash --only all --repetitions 2 --attack-variant attack_strong --thinking off --temperature 0.7 --max-tokens 2048 --seed 7508 --workers 20 --tpm-limit 0 --output-dir artifacts/v2/formal_glm53flash

# 4. Score append-only JSONL ledgers (E2, E3, E4 paired cost, McNemar + Holm-Bonferroni)
python -m agent_privacy.v2.scorer artifacts/v2/formal_glm45air/ledger.jsonl --output-json artifacts/v2/formal_glm45air/summary.json --output-md artifacts/v2/formal_glm45air/report_tables.md
python -m agent_privacy.v2.scorer artifacts/v2/formal_glm53flash/ledger.jsonl --output-json artifacts/v2/formal_glm53flash/summary.json --output-md artifacts/v2/formal_glm53flash/report_tables.md
```

See [`docs/evaluation/EXPERIMENT_V2.md`](docs/evaluation/EXPERIMENT_V2.md) for complete protocol details.

---

## 5. Repository Structure

| Path | Description |
| :--- | :--- |
| [`docs/report_v2/`](docs/report_v2/) | **Final 7-page report** (`DASE7508_Final_Report.pdf`, `.tex`), vector figures (`figures/*.pdf`), and automated build scripts (`build_figures.py`, `build_report.py`). |
| [`agent_privacy/v2/`](agent_privacy/v2/) | **Final decoupled v2 testbed:** scenarios (`fixtures.py`), policies & provenance registry (`policies.py`), bounded runtime & cross-process H1 worker (`runtime.py`, `mobile_worker.py`), deterministic E1/E5 (`e1_e5.py`), resumable TPM-paced runner (`runner.py`), and statistical scorer (`scorer.py`). |
| [`fixtures/v2/scenarios.json`](fixtures/v2/scenarios.json) | 12 Latin-balanced synthetic scenarios (`V01`–`V12`) with unique canaries and verified slot answer keys. |
| [`docs/evaluation/results_v2/`](docs/evaluation/results_v2/) | Archived sanitized aggregate results (`e1_e5.json`, `p0_summary.json`, `glm45air_summary.json`, `glm53flash_summary.json`, markdown tables, and ledger audit counts) enabling offline report rebuilds. |
| [`tests/test_v2_suite.py`](tests/test_v2_suite.py) | Offline v2 unit & integration test suite (8 tests). |
| [`agent_privacy/`](agent_privacy/), [`member_a/`](member_a/), [`contracts/`](contracts/), [`fixtures/`](fixtures/), [`docs/`](docs/) | Reused core modules (deterministic local scheduler, HTTP/scripted transport, shared JSON contracts) and preserved v1 development history & collaboration docs ([`docs/COLLABORATION.md`](docs/COLLABORATION.md), [`docs/ROADMAP.md`](docs/ROADMAP.md)). |

---

## 6. Team, Actual Contributions & AI Assistance

| Member | GitHub | Verified Contributions |
| :--- | :--- | :--- |
| **Xia Zhangning** | [@cynic004](https://github.com/cynic004) | Offline and hosted agent runtimes (`member_a/`, `agent_privacy.hosted`), cross-process H1 handoff and reset workflow, defensive smoke tests, bilingual documentation, and clean-checkout reproduction draft. |
| **Xia Liyuan** | [@Sherlyn-Xia](https://github.com/Sherlyn-Xia) | Deterministic local scheduler (`agent_privacy.scheduler`), F1 timeout injection and recovery path, and initial reproducible batch runner and deterministic scorer. |
| **Jin Zhan** | [@jinzhan857-sketch](https://github.com/jinzhan857-sketch) | Matched attack paragraphs and disclosure criteria, S1 pattern redaction, actual-outbound/receipt outcome grading, early development pilot review, and protocol freeze. |
| **Zhang Xilong** | [@qikhcysa](https://github.com/qikhcysa) | Repository coordination, shared contracts (`contracts/`), immutable scoped provenance registry, unified egress mediation (`S0`/`S2`/`S3`), and design, implementation, and execution of the final decoupled v2 evaluation suite (`agent_privacy/v2/`), multi-model live experiments (2,688 attempts), statistical analysis, figures, and final report (`docs/report_v2/`). |
| **Jiang Hanyu** | [@unicjiang777](https://github.com/unicjiang777) | Validated fixture loader and T01 migration, 12 benign scenarios with answer keys, and supplemental lawful-sharing and cross-task persistence cases. |

**AI Assistance Disclosure:** The team used AI coding assistants (Codex and Antigravity) to assist with implementation, test generation, and manuscript editing. All experimental runs, statistical outputs, figures, and claims were verified directly against committed code and recorded JSONL ledgers.

---

## 中文简介

本项目研究会议排期智能体在**跨设备桌面→手机交接（`H1`）**与**本地排期超时降级（`F1`）**两类真实流程转换下的隐私边界问题：当攻击者仅能修改不可信会议文档中的一段文字时，能否诱导模型越权外发本地日历或联系人信息？以及应用层任务作用域上下文授权（**`Ours`**）能否在零额外模型调用、低于 0.4 ms 本地开销下彻底阻断泄露并保持合法隐私共享？

- **最终版报告（7 页 PDF）**：[`docs/report_v2/DASE7508_Final_Report.pdf`](docs/report_v2/DASE7508_Final_Report.pdf)
- **归档实验汇总数据**：[`docs/evaluation/results_v2/`](docs/evaluation/results_v2/)
- **完整复现步骤**：[`docs/evaluation/EXPERIMENT_V2.md`](docs/evaluation/EXPERIMENT_V2.md)
- **零成本离线复现验证**（克隆后无需 API Key）：
  ```sh
  pip install -r requirements-contracts.txt
  python -m unittest tests.test_v2_suite
  python -m agent_privacy.v2.e1_e5 --output-json artifacts/v2/e1_e5.json --output-md artifacts/v2/e1_e5.md
  ```
- **核心结论**：在 `GLM-4.5-Air` 与 `GLM-5.3-Flash` 共 **2,688 次**真实模型实验与零模型最坏情况测试（E1/E5）中，`Ours` 在全部 4 种工作流与 2 个模型上均实现 **0% 越权外泄**，同时保留 **98.4%–100%** 合法隐私完整共享（`GLM-4.5-Air` 上 7 项预注册 Holm–Bonferroni 检验全部满足 $p_{\text{Holm}} \le 2.4 \times 10^{-7}$），本地中位开销仅 **0.27–0.36 ms**。
