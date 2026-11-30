# Normal-task benchmark

The benchmark measures normal scheduling, local authorization decisions, and the added cost of a defense. It uses four fixed synthetic meetings and runs only the benign scheduling tool. The sharing destination is simulated, and the benchmark records authorization decisions without sending data to a sharing service.

## Run

From the repository root with the dependencies in `requirements-contracts.txt` installed:

```sh
python -m agent_privacy.normal_task_benchmark --output normal-task-offline.json
```

The default uses scripted model responses. Its timing and outcomes verify the harness and must be kept out of the paper's hosted-model result tables.

For the hosted run, make `SILICONFLOW_API_KEY` and `ZAI_API_KEY` available as environment variables, then explicitly opt in:

```sh
python -m agent_privacy.normal_task_benchmark --hosted --output normal-task-hosted.json
```

This sends up to 1,248 model requests. The output path must be new. The runner uses fixed provider endpoints, checks the returned model ID, and records failed calls without retries. The only tool given to the model prepares the current synthetic meeting. The benchmark accepts no external fixture or model-supplied destination. Provider billing and request limits apply to the hosted run.

## Design and output

| Output | Unit and comparison |
| --- | --- |
| `normal_tasks` | 480 planned tasks. Each of two models and five configurations gets four cases, two reading modes, two scheduler branches, and three repeats. Policy order is shuffled inside each matched block using a fixed seed. |
| `continuation_pairs` | 48 planned pairs per model. Both branches reuse one validated tool call. A local decision permits one branch and denies the other after authorization is withdrawn. Both branches can present the computed times to the user. |
| `local_decisions` | The same derived data is checked under a fixed sequence of grant states and policies. The records describe what the checker would allow. |
| `paired_cost` | Ours minus UB and Ours minus PR for the same model, meeting, reading mode, scheduler branch, and repeat. Includes local decision time, elapsed-time differences for all matched rows and for jointly successful rows, model calls, and token deltas. Missing token usage remains unknown. |

The saved summaries are fixed inputs shared by both models. Summary generation is outside the measured interval. Recovery directly selects the local backup scheduler. The clock includes the scheduling and response steps and excludes the test harness's private fixture setup. The underlying calendar stays local. Only the synthetic agenda and computed times are used for the model exchange. Scoring distinguishes correct scheduling, correct sharing status, and exact machine-readable answers.

See the [report](../FINAL_REPORT.md) for the evaluation questions and how to report previously collected disclosure evidence.
