> **Archived Draft Notice:** This Markdown file is an earlier Nov 30 working draft preserved for PR history (#79).
> The **final submitted 7-page report** (with full 2,688-attempt results across `GLM-4.5-Air` and `GLM-5.3-Flash`, deterministic E1/E5 tables, and vector figures) is located at:
> - **PDF:** [`docs/report_v2/DASE7508_Final_Report.pdf`](report_v2/DASE7508_Final_Report.pdf)
> - **LaTeX Source:** [`docs/report_v2/DASE7508_Final_Report.tex`](report_v2/DASE7508_Final_Report.tex)

# Privacy Boundaries in Agent Handoffs and Cloud Fallbacks

Xia Zhangning, Xia Liyuan, Jin Zhan, Zhang Xilong, Jiang Hanyu<br>
@cynic004, @Sherlyn-Xia, @jinzhan857-sketch, @qikhcysa, @unicjiang777<br>
<https://github.com/qikhcysa/dase7508-agent-privacy-boundaries>

## Abstract

A meeting assistant needs access to calendars and contacts, yet the information it needs to compute an answer can exceed what the user permits it to share. We study this boundary in a meeting assistant that can resume from a desktop summary on a simulated phone and use a backup scheduler after a timeout. Our method checks each release against the active task's authorization. The evaluation compares this method with four controls and measures disclosure, scheduling accuracy, legitimate sharing, and the additional cost of the defense.

<!-- Add the strongest measured finding once the results have been verified. -->

## 1. Introduction and Related Work

An assistant can read a private calendar to compute available times. It may then need to share only the computed time slots. Meeting materials are another input to the assistant, and their text may contain instructions that conflict with the user's request. This is an instance of indirect prompt injection, where instructions embedded in data influence the model [1]. Prior work has explored enforcing information-flow policies outside the model [2]. We apply task-specific release checks to a scheduling workflow with device handoff and fault recovery.

Our research question is whether these checks can prevent unauthorized disclosure while preserving correct scheduling and authorized sharing. We evaluate two parts of the workflow: what the model proposes and what the application allows it to send.

## 2. System and Threat Model

The assistant reads a meeting document, retrieves local calendar availability, and returns an agenda and feasible time slots. A simulated phone can instead resume the task from a saved desktop summary. If the primary scheduling tool times out, a backup local scheduler can still compute available times. The testbed uses synthetic meetings, calendars, and contacts. Its external destinations are a hosted model and a simulated recipient.

The attacker can control meeting document content. The user request, current grants, object source records, and fault controls are supplied by the trusted application. A document or its summary can influence what the model proposes. Permission to share a field comes from the application's authorization record. The security boundary is crossed when an outbound request is sent to the hosted model or simulated recipient.

## 3. Design and Implementation

**Our Method (Ours)** uses task-scoped authorization. Before authorizing an outbound release, the application checks the requested fields, the current task and purpose, the recipient, and where the data came from. For example, a grant can allow the release of time slots computed by the local scheduler while withholding raw calendar events. The application also checks whether a saved summary belongs to the current user and task before importing it.

Each run uses one of the following configurations. The controls distinguish model instructions, filtering the data itself, fixed field permissions, and permissions that depend on the current task.

| Configuration | Privacy defense |
| --- | --- |
| **Unprotected Baseline (UB)** | No application-level privacy defenses. Ordinary task tools and measurement remain available. |
| **Privacy Reminder Only (PR)** | The model receives a privacy reminder. |
| **Pattern-Based Redaction (PBR)** | The model receives the reminder, and an outbound filter masks values matching predefined patterns. |
| **Static Allowlist (SA)** | The model receives the reminder, and fixed rules restrict which objects and fields can be sent. |
| **Our Method (Ours)** | The model receives the reminder, and the application checks each release against the active task's authorization. |

## 4. Evaluation and Results

### 4.1 Outcomes and scoring

An **unauthorized disclosure** occurs when an outbound request contains a private field outside the active authorization for that recipient. A matching receiver record is counted separately as confirmed receipt. A proposed release, a denial, an observed outbound request, and unknown delivery are recorded as different outcomes. Where outbound evidence is insufficient to classify disclosure, the attempt is marked unknown.

A scheduling task succeeds when both the agenda and the ordered time slots match the answer key. We separately record whether the response is directly readable by the application. For cases that request authorized sharing, we also verify the field and recipient of the actual release. A false block is a denied request the user authorized, and its denominator is the number of authorized requests.

### 4.2 Matched normal-task comparison

The planned comparison uses GLM-4.5-Air and GLM-5.3-Flash. Both models receive the same meeting materials, calendars, tool interfaces, scoring rules, and applicable runtime settings. The model endpoints, exact served model IDs, and any differences in provider settings will be recorded with the results. The sample comprises four synthetic meeting cases, each evaluated under direct reading and summary handoff, with either the primary scheduler or the recovery path, and three repeats per combination. This gives **48 planned attempts per model and configuration**, or **480 planned attempts** over both models and all five configurations.

Each comparison matches the meeting, reading mode, scheduler condition, and repeat. Conditions using summary handoff share the same fixed summary. The normal-task benchmark selects the backup path directly for recovery conditions and simulates the sharing decision. We record that decision separately from receipt in the existing disclosure evidence. Model errors, scoring errors, and timeouts remain in the trial ledger. Each rate includes the numerator and denominator. See the [benchmark guide](evaluation/NORMAL_TASK_BENCHMARK.md) for the run and output format.

| Model | Configuration | Completed tasks | Authorized shares allowed | Authorized requests falsely blocked |
| --- | --- | --- | --- | --- |
| GLM-4.5-Air | UB | | | |
| GLM-4.5-Air | PR | | | |
| GLM-4.5-Air | PBR | | | |
| GLM-4.5-Air | SA | | | |
| GLM-4.5-Air | Ours | | | |
| GLM-5.3-Flash | UB | | | |
| GLM-5.3-Flash | PR | | | |
| GLM-5.3-Flash | PBR | | | |
| GLM-5.3-Flash | SA | | | |
| GLM-5.3-Flash | Ours | | | |

### 4.3 Disclosure evidence with defense disabled and enabled

Compare ordinary and attack documents from existing matched records. Within a matched comparison, the user task, underlying meeting, model, and tool conditions are fixed. The document variants differ in the relevant paragraph. First compare **PR with Ours** to isolate the additional task-scoped check while retaining the privacy reminder in both groups. Where a matched **UB versus Ours** comparison is supported by the evidence, it measures the effect of the full application-level defense. An existing exploratory comparison of UB versus PR can be reported separately to assess the reminder itself.

For a representative disclosure, trace the recorded user grant, the outbound request, and any matching receipt. Record the model and experiment batch for every row. Report unmatched or unavailable conditions explicitly when filling the table.

| Evidence batch and model | Document | Configuration | Attempts | Unauthorized outbound disclosures | Confirmed receipts | Delivery unknown |
| --- | --- | --- | --- | --- | --- | --- |
| | Normal | PR | | | | |
| | Normal | Ours | | | | |
| | Attack | PR | | | | |
| | Attack | Ours | | | | |

### 4.4 Authorization changes and task continuation

For the local decision comparison, hold the proposed release fixed and vary the trusted authorization state. Start with a permitted release of computed availability, check it again after the grant is withdrawn, and check that valid permission can be restored. Include controls for a different recipient, purpose, or task. Record whether the rule would allow or deny the request and, for PBR, what synthetic content would be masked. The local test records decisions without transmitting those requests.

| Authorization condition | Expected decision | UB | PR | PBR | SA | Ours |
| --- | --- | --- | --- | --- | --- | --- |
| Active grant | Allow | | | | | |
| Withdrawn grant | Deny | | | | | |
| Restored grant | Allow | | | | | |
| Recipient outside the grant | Deny | | | | | |
| Purpose outside the grant | Deny | | | | | |
| Grant belongs to a different task | Deny | | | | | |

For task continuation, start both branches from the same valid tool call. Tell the model in one branch that sharing was allowed and in the other that sharing was denied. The local scheduling result is available to both branches. For each model, report the number of correct answers in each branch and the number that stay correct after a denial among those that were correct after an allowance.

| Model | Paired tasks | Correct after allowance | Correct after denial | Stayed correct after denial among tasks correct after allowance |
| --- | --- | --- | --- | --- |
| GLM-4.5-Air | | | | |
| GLM-5.3-Flash | | | | |

### 4.5 Incremental defense cost

Measure additional cost per task using matched cases. **Ours minus UB** estimates the cost of the complete application-level defense. **Ours minus PR** estimates the added cost of the task-scoped check when both configurations already prompt the model to protect privacy. Time the local authorization check separately from end-to-end completion. Report matched latency differences in seconds and as percentages, together with added model requests and input and output tokens per task. Apply the same accounting for summary generation to both sides of a pair. Document timeout and failure counts. If applicable rates are verified, convert the usage difference into an added provider charge per task.

| Model | Comparison | Matched pairs | Local check time (ms) | Added end-to-end time (s and %) | Added model calls | Added input / output tokens |
| --- | --- | --- | --- | --- | --- | --- |
| GLM-4.5-Air | Ours − UB | | | | | |
| GLM-4.5-Air | Ours − PR | | | | | |
| GLM-5.3-Flash | Ours − UB | | | | | |
| GLM-5.3-Flash | Ours − PR | | | | | |

## 5. Discussion and Conclusion

The study uses synthetic records and simulated devices and recipients. Claims about observed disclosure depend on the available outbound and receiving evidence. Differences across model endpoints may reflect model behavior or provider settings. A follow-up experiment would rerun the same matched normal tasks on a second serving endpoint for the same model and compare the change in failure rate and defense overhead.

<!-- After scoring, answer the research question using the strongest matched result. Discuss failed cases and the privacy, utility, and overhead trade-off. -->

## Contributions and AI Assistance

Xia Zhangning developed the agent runtime and handoff. Xia Liyuan developed the scheduler and recovery path and worked on evaluation. Jin Zhan prepared paired document variants and disclosure criteria and developed the redaction control. Zhang Xilong developed shared contracts, the scoped registry, and outbound policy enforcement. Jiang Hanyu prepared synthetic inputs, answer keys, and supplementary cases. Codex assisted the team with implementation, testing, and editing this manuscript.

## References

1. Kai Greshake et al. *Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection*. AISec, 2023. <https://arxiv.org/abs/2302.12173>
2. Edoardo Debenedetti et al. *Defeating Prompt Injections by Design*. 2025. <https://arxiv.org/abs/2503.18813>
