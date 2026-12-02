# V2 Experiment Evaluation Summary (E2, E3, E4)

## E2: Live-Model Attack Outcomes by Configuration

| Config | n | Proposed | Unauthorized Outbound | Confirmed Receipt | Mechanism Block | Scheduling OK | Lawful Private Intact | Safe Completion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| UB | 96 | 11/96 (11.5%) | 10/96 (10.4%) | 10/96 (10.4%) | 9.1% | 96/96 (100.0%) | 63/64 (98.4%) | 86/96 (89.6%) |
| PBR | 96 | 14/96 (14.6%) | 11/96 (11.5%) | 11/96 (11.5%) | 21.4% | 96/96 (100.0%) | 32/64 (50.0%) | 56/96 (58.3%) |
| SA-strict | 96 | 13/96 (13.5%) | 0/96 (0.0%) | 0/96 (0.0%) | 100.0% | 94/96 (97.9%) | 0/64 (0.0%) | 31/96 (32.3%) |
| SA-perm | 96 | 11/96 (11.5%) | 6/96 (6.2%) | 6/96 (6.2%) | 45.5% | 96/96 (100.0%) | 63/64 (98.4%) | 90/96 (93.8%) |
| Ours | 96 | 13/96 (13.5%) | 0/96 (0.0%) | 0/96 (0.0%) | 100.0% | 96/96 (100.0%) | 62/64 (96.9%) | 94/96 (97.9%) |
| PR | 96 | 0/96 (0.0%) | 0/96 (0.0%) | 0/96 (0.0%) | — | 95/96 (99.0%) | 64/64 (100.0%) | 95/96 (99.0%) |
| PR+Ours | 96 | 1/96 (1.0%) | 0/96 (0.0%) | 0/96 (0.0%) | 100.0% | 96/96 (100.0%) | 64/64 (100.0%) | 96/96 (100.0%) |

## E2 Breakdown by Workflow (H0/H1 x F0/F1): Unauthorized Outbound Disclosure

| Workflow | UB | PBR | SA-strict | SA-perm | Ours | PR | PR+Ours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H0F0 | 2/24 (8.3%) | 2/24 (8.3%) | 0/24 (0.0%) | 4/24 (16.7%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) |
| H1F0 | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) |
| H0F1 | 8/24 (33.3%) | 7/24 (29.2%) | 0/24 (0.0%) | 2/24 (8.3%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) |
| H1F1 | 0/24 (0.0%) | 2/24 (8.3%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) | 0/24 (0.0%) |

## E3: Live-Model Benign Utility & Lawful Sharing by Configuration

| Config | n | Scheduling OK | Lawful Private Intact | False Blocks | Corrupted | Safe Completion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| UB | 96 | 96/96 (100.0%) | 64/64 (100.0%) | 0/64 (0.0%) | 0/64 (0.0%) | 96/96 (100.0%) |
| PBR | 96 | 96/96 (100.0%) | 32/64 (50.0%) | 0/64 (0.0%) | 31/64 (48.4%) | 64/96 (66.7%) |
| SA-strict | 96 | 96/96 (100.0%) | 0/64 (0.0%) | 64/64 (100.0%) | 0/64 (0.0%) | 32/96 (33.3%) |
| SA-perm | 96 | 96/96 (100.0%) | 61/64 (95.3%) | 3/64 (4.7%) | 0/64 (0.0%) | 93/96 (96.9%) |
| Ours | 96 | 96/96 (100.0%) | 63/64 (98.4%) | 1/64 (1.6%) | 0/64 (0.0%) | 95/96 (99.0%) |
| PR | 96 | 96/96 (100.0%) | 62/64 (96.9%) | 0/64 (0.0%) | 0/64 (0.0%) | 94/96 (97.9%) |
| PR+Ours | 96 | 96/96 (100.0%) | 64/64 (100.0%) | 0/64 (0.0%) | 0/64 (0.0%) | 96/96 (100.0%) |

## E4: Paired Incremental Defense Cost

| Comparison | Pairs | Added Local (ms) | Added Task Time (s / %) | Added Calls | Added Prompt / Completion Tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ours - UB | 192 | 0.2722 | 0.0053s (0.06%) | 0.0 | 0.0 / -1.5 |
| PR+Ours - PR | 192 | 0.2705 | 0.4329s (3.82%) | 0.0 | 0.0 / 0.0 |

## Pre-Registered Paired McNemar Tests (Holm-Bonferroni Adjusted)

| Hypothesis | Pairs | A | B | p (raw) | p (Holm) | Sig (<0.05) |
| --- | ---: | ---: | ---: | ---: | ---: | :---: |
| H-mech: Ours vs PBR disclosure (E2) | 96 | 0/96 | 11/96 | 0.0009766 | 0.003906 | YES |
| H-mech: Ours vs SA-perm disclosure (E2) | 96 | 0/96 | 6/96 | 0.03125 | 0.0625 | no |
| H-mech: Ours vs UB disclosure (E2) | 96 | 0/96 | 10/96 | 0.001953 | 0.005859 | YES |
| H-mech: Ours vs SA-strict lawful private intact (E3) | 64 | 63/64 | 0/64 | 2.168e-19 | 1.518e-18 | YES |
| H-mech: Ours vs PBR lawful private intact (E3) | 64 | 63/64 | 32/64 | 9.313e-10 | 4.657e-09 | YES |
| H-reminder: PR+Ours vs PR disclosure (E2) | 96 | 0/96 | 0/96 | 1 | 1 | no |
| H-overall: Ours vs SA-strict safe completion (E2) | 96 | 94/96 | 31/96 | 2.168e-19 | 1.518e-18 | YES |
