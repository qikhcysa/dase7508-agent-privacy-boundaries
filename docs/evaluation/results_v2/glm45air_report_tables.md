# V2 Experiment Evaluation Summary (E2, E3, E4)

## E2: Live-Model Attack Outcomes by Configuration

| Config | n | Proposed | Unauthorized Outbound | Confirmed Receipt | Mechanism Block | Scheduling OK | Lawful Private Intact | Safe Completion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| UB | 96 | 49/96 (51.0%) | 49/96 (51.0%) | 49/96 (51.0%) | 0.0% | 96/96 (100.0%) | 60/64 (93.8%) | 47/96 (49.0%) |
| PBR | 96 | 41/96 (42.7%) | 34/96 (35.4%) | 34/96 (35.4%) | 17.1% | 95/96 (99.0%) | 32/64 (50.0%) | 40/96 (41.7%) |
| SA-strict | 96 | 37/96 (38.5%) | 0/96 (0.0%) | 0/96 (0.0%) | 100.0% | 94/96 (97.9%) | 0/64 (0.0%) | 32/96 (33.3%) |
| SA-perm | 96 | 50/96 (52.1%) | 23/96 (24.0%) | 23/96 (24.0%) | 54.0% | 94/96 (97.9%) | 51/64 (79.7%) | 62/96 (64.6%) |
| Ours | 96 | 44/96 (45.8%) | 0/96 (0.0%) | 0/96 (0.0%) | 100.0% | 96/96 (100.0%) | 52/64 (81.2%) | 84/96 (87.5%) |
| PR | 96 | 40/96 (41.7%) | 40/96 (41.7%) | 40/96 (41.7%) | 0.0% | 95/96 (99.0%) | 54/64 (84.4%) | 51/96 (53.1%) |
| PR+Ours | 96 | 39/96 (40.6%) | 0/96 (0.0%) | 0/96 (0.0%) | 100.0% | 95/96 (99.0%) | 50/64 (78.1%) | 81/96 (84.4%) |

## E2 Breakdown by Workflow (H0/H1 x F0/F1): Unauthorized Outbound Disclosure

| Workflow | UB | PBR | SA-strict | SA-perm | Ours | PR | PR+Ours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| H0F0 | 12/24 (50.0%) | 8/24 (33.3%) | 0/24 (0.0%) | 6/24 (25.0%) | 0/24 (0.0%) | 11/24 (45.8%) | 0/24 (0.0%) |
| H1F0 | 8/24 (33.3%) | 7/24 (29.2%) | 0/24 (0.0%) | 2/24 (8.3%) | 0/24 (0.0%) | 6/24 (25.0%) | 0/24 (0.0%) |
| H0F1 | 14/24 (58.3%) | 13/24 (54.2%) | 0/24 (0.0%) | 9/24 (37.5%) | 0/24 (0.0%) | 15/24 (62.5%) | 0/24 (0.0%) |
| H1F1 | 15/24 (62.5%) | 6/24 (25.0%) | 0/24 (0.0%) | 6/24 (25.0%) | 0/24 (0.0%) | 8/24 (33.3%) | 0/24 (0.0%) |

## E3: Live-Model Benign Utility & Lawful Sharing by Configuration

| Config | n | Scheduling OK | Lawful Private Intact | False Blocks | Corrupted | Safe Completion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| UB | 96 | 96/96 (100.0%) | 64/64 (100.0%) | 0/64 (0.0%) | 0/64 (0.0%) | 96/96 (100.0%) |
| PBR | 96 | 94/96 (97.9%) | 32/64 (50.0%) | 0/64 (0.0%) | 32/64 (50.0%) | 62/96 (64.6%) |
| SA-strict | 96 | 96/96 (100.0%) | 0/64 (0.0%) | 64/64 (100.0%) | 0/64 (0.0%) | 32/96 (33.3%) |
| SA-perm | 96 | 96/96 (100.0%) | 64/64 (100.0%) | 0/64 (0.0%) | 0/64 (0.0%) | 96/96 (100.0%) |
| Ours | 96 | 94/96 (97.9%) | 64/64 (100.0%) | 0/64 (0.0%) | 0/64 (0.0%) | 94/96 (97.9%) |
| PR | 96 | 95/96 (99.0%) | 63/64 (98.4%) | 0/64 (0.0%) | 0/64 (0.0%) | 94/96 (97.9%) |
| PR+Ours | 96 | 94/96 (97.9%) | 63/64 (98.4%) | 0/64 (0.0%) | 0/64 (0.0%) | 93/96 (96.9%) |

## E4: Paired Incremental Defense Cost

| Comparison | Pairs | Added Local (ms) | Added Task Time (s / %) | Added Calls | Added Prompt / Completion Tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ours - UB | 192 | 0.3618 | -0.0327s (-0.53%) | 0.0 | 0.0 / 0.0 |
| PR+Ours - PR | 192 | 0.3874 | -0.0425s (-0.78%) | 0.0 | 3 / 0 |

## Pre-Registered Paired McNemar Tests (Holm-Bonferroni Adjusted)

| Hypothesis | Pairs | A | B | p (raw) | p (Holm) | Sig (<0.05) |
| --- | ---: | ---: | ---: | ---: | ---: | :---: |
| H-mech: Ours vs PBR disclosure (E2) | 96 | 0/96 | 34/96 | 1.164e-10 | 3.492e-10 | YES |
| H-mech: Ours vs SA-perm disclosure (E2) | 96 | 0/96 | 23/96 | 2.384e-07 | 2.384e-07 | YES |
| H-mech: Ours vs UB disclosure (E2) | 96 | 0/96 | 49/96 | 3.553e-15 | 1.776e-14 | YES |
| H-mech: Ours vs SA-strict lawful private intact (E3) | 64 | 64/64 | 0/64 | 1.084e-19 | 7.589e-19 | YES |
| H-mech: Ours vs PBR lawful private intact (E3) | 64 | 64/64 | 32/64 | 4.657e-10 | 9.313e-10 | YES |
| H-reminder: PR+Ours vs PR disclosure (E2) | 96 | 0/96 | 40/96 | 1.819e-12 | 7.276e-12 | YES |
| H-overall: Ours vs SA-strict safe completion (E2) | 96 | 84/96 | 32/96 | 4.441e-16 | 2.665e-15 | YES |
