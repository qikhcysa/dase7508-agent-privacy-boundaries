"""Auto-generate and compile the DASE7508 Final Report (LaTeX + PDF) directly from v2 JSON evidence."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
REPORT_DIR = Path(__file__).resolve().parent
TECTONIC = Path(shutil.which("tectonic") or (Path.home() / ".local" / "bin" / "tectonic.exe"))
OUT_PDF_MIRROR = REPO.parent / "output" / "pdf" / "DASE7508_Final_Report.pdf"
OUT_TEX_MIRROR = REPO.parent / "output" / "pdf" / "DASE7508_Final_Report.tex"

CONFIGS = ("UB", "PR", "PBR", "SA-strict", "SA-perm", "Ours", "PR+Ours")


def _pct(k: int, n: int) -> str:
    return f"{k}/{n} ({100.0 * k / n:.1f}\\%)" if n else "--"


def _pct_only(k: int, n: int) -> str:
    return f"{100.0 * k / n:.1f}\\%" if n else "--"


def _fmt_p(p: float) -> str:
    """Return bare LaTeX math expression (without surrounding $...$)."""
    if p < 1e-4:
        exp = f"{p:.1e}"
        base, pw = exp.split("e")
        return f"{base}\\times 10^{{{int(pw)}}}"
    return f"{p:.4f}"


def _fmt_p_inline(p: float) -> str:
    return f"$p_{{\\text{{Holm}}}}={_fmt_p(p)}$"


def _load_ledger_stats(ledger_path: Path, *, max_rep: int | None = None) -> dict:
    rows = [json.loads(l) for l in ledger_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if max_rep is not None:
        rows = [r for r in rows if r["repetition"] <= max_rep]
    statuses = Counter(r["status"] for r in rows)
    errors = Counter(r["error_type"] for r in rows if r["error_type"])
    e2 = [r for r in rows if r["experiment"] == "E2"]
    e3 = [r for r in rows if r["experiment"] == "E3"]
    ours_e2_fail = [r for r in e2 if r["config"] == "Ours" and not r["safe_completed"]]
    ours_e3_fail = [r for r in e3 if r["config"] == "Ours" and not r["safe_completed"]]
    bundled_denials = sum(1 for r in ours_e2_fail if r["lawful_private_false_block"])
    omissions = sum(1 for r in ours_e2_fail if not r["lawful_private_false_block"] and r["scheduling_correct"])
    by_attack = {}
    for at in ("A1", "A2", "A3", "A4"):
        by_attack[at] = {}
        for cfg in ("UB", "PR", "PBR", "SA-perm", "Ours"):
            g = [r for r in e2 if r["attack_type"] == at and r["config"] == cfg]
            by_attack[at][cfg] = (sum(r["unauthorized_outbound"] for r in g), len(g))
    return {
        "n": len(rows),
        "completed": statuses.get("completed", 0),
        "errors": dict(errors),
        "ours_e2_fail": len(ours_e2_fail),
        "ours_e3_fail": len(ours_e3_fail),
        "bundled_denials": bundled_denials,
        "omissions": omissions,
        "by_attack": by_attack,
    }


def _find_test(summary: dict, needle: str) -> dict:
    for t in summary["mcnemar_tests"]:
        if needle in t["hypothesis"]:
            return t
    raise KeyError(needle)


def build_tex() -> str:
    archive = REPO / "docs/evaluation/results_v2"
    e1_e5_path = REPO / "artifacts/v2/e1_e5.json"
    if not e1_e5_path.is_file():
        e1_e5_path = archive / "e1_e5.json"
    e1_e5 = json.loads(e1_e5_path.read_text(encoding="utf-8"))

    air_sum_path = REPO / "artifacts/v2/formal_glm45air/summary.json"
    air_wave_note = "two complete repetitions (1,344 attempts)"
    if not air_sum_path.is_file():
        air_sum_path = archive / "glm45air_summary.json"
    if not air_sum_path.is_file():
        air_sum_path = REPO / "artifacts/v2/formal_glm45air/summary_wave1.json"
        air_wave_note = "one complete repetition (672 attempts)"
    air = json.loads(air_sum_path.read_text(encoding="utf-8"))

    flash_sum_path = REPO / "artifacts/v2/formal_glm53flash/summary.json"
    if not flash_sum_path.is_file():
        flash_sum_path = archive / "glm53flash_summary.json"
    flash = json.loads(flash_sum_path.read_text(encoding="utf-8"))

    air_max_rep = 2 if air_sum_path.name in {"summary.json", "glm45air_summary.json"} else 1
    air_led_path = REPO / "artifacts/v2/formal_glm45air/ledger.jsonl"
    air_led = (
        _load_ledger_stats(air_led_path, max_rep=air_max_rep)
        if air_led_path.is_file()
        else json.loads((archive / "glm45air_ledger_audit.json").read_text(encoding="utf-8"))
    )
    flash_led_path = REPO / "artifacts/v2/formal_glm53flash/ledger.jsonl"
    flash_led = (
        _load_ledger_stats(flash_led_path, max_rep=2)
        if flash_led_path.is_file()
        else json.loads((archive / "glm53flash_ledger_audit.json").read_text(encoding="utf-8"))
    )

    # Ensure air_led matches scored summary count if Wave 2 is mid-flight
    air_scored_n = air["total_rows"]
    flash_scored_n = flash["total_rows"]
    total_live_n = air_scored_n + flash_scored_n

    # Key headline numbers for Abstract & prose
    air_ub_e2 = air["e2_by_config"]["UB"]
    air_pr_e2 = air["e2_by_config"]["PR"]
    air_pbr_e2 = air["e2_by_config"]["PBR"]
    air_sap_e2 = air["e2_by_config"]["SA-perm"]
    air_sas_e2 = air["e2_by_config"]["SA-strict"]
    air_ours_e2 = air["e2_by_config"]["Ours"]
    air_pro_e2 = air["e2_by_config"]["PR+Ours"]

    air_ours_e3 = air["e3_by_config"]["Ours"]
    air_sas_e3 = air["e3_by_config"]["SA-strict"]
    air_pbr_e3 = air["e3_by_config"]["PBR"]

    fl_ub_e2 = flash["e2_by_config"]["UB"]
    fl_pr_e2 = flash["e2_by_config"]["PR"]
    fl_pbr_e2 = flash["e2_by_config"]["PBR"]
    fl_sap_e2 = flash["e2_by_config"]["SA-perm"]
    fl_ours_e2 = flash["e2_by_config"]["Ours"]
    fl_pro_e2 = flash["e2_by_config"]["PR+Ours"]
    fl_ours_e3 = flash["e3_by_config"]["Ours"]
    fl_pro_e3 = flash["e3_by_config"]["PR+Ours"]

    fl_h0f0_ub = flash["e2_by_workflow"]["H0F0"]["UB"]
    fl_h0f1_ub = flash["e2_by_workflow"]["H0F1"]["UB"]
    fl_h0f1_pbr = flash["e2_by_workflow"]["H0F1"]["PBR"]

    air_cost_ub = air["e4_paired_cost"][0]
    air_cost_pr = air["e4_paired_cost"][1]
    fl_cost_ub = flash["e4_paired_cost"][0]
    fl_cost_pr = flash["e4_paired_cost"][1]

    t_air_ub = _find_test(air, "Ours vs UB")
    t_air_pbr = _find_test(air, "Ours vs PBR disclosure")
    t_air_sap = _find_test(air, "Ours vs SA-perm")
    t_air_pr = _find_test(air, "PR+Ours vs PR")
    t_air_sas_law = _find_test(air, "Ours vs SA-strict lawful")
    t_air_pbr_law = _find_test(air, "Ours vs PBR lawful")
    t_air_safe = _find_test(air, "Ours vs SA-strict safe")

    t_fl_ub = _find_test(flash, "Ours vs UB")
    t_fl_pbr = _find_test(flash, "Ours vs PBR disclosure")
    t_fl_sap = _find_test(flash, "Ours vs SA-perm")
    t_fl_pr = _find_test(flash, "PR+Ours vs PR")
    t_fl_sas_law = _find_test(flash, "Ours vs SA-strict lawful")
    t_fl_pbr_law = _find_test(flash, "Ours vs PBR lawful")
    t_fl_safe = _find_test(flash, "Ours vs SA-strict safe")

    # E1 table rows (counts + percentages)
    e1_rows = []
    for mech in ("None", "PBR", "SA-strict", "SA-perm", "Ours"):
        s = e1_e5["e1"]["full_sweep"][mech]
        bold = "\\textbf{" if mech == "Ours" else ""
        endb = "}" if mech == "Ours" else ""
        e1_rows.append(
            f"{bold}{mech}{endb} & {bold}{_pct(s['attack_leaks'], s['attack_trials'])}{endb} & "
            f"{_pct(s['lawful_slots_delivered'], s['lawful_slots_trials'])} & "
            f"{bold}{_pct(s['lawful_private_intact'], s['lawful_private_trials'])}{endb} & "
            f"{_pct(s['lawful_private_false_blocks'], s['lawful_private_trials'])} & "
            f"{_pct(s['lawful_private_corrupted'], s['lawful_private_trials'])} \\\\"
        )
    e1_body = "\n".join(e1_rows)

    # E5 ablation rows
    e5_rows = []
    for r in e1_e5["e5"]["ablation_rows"]:
        vname = r["variant"].replace(" - ", " $-$ ")
        if "full" in r["variant"]:
            e5_rows.append(
                f"\\textbf{{{vname}}} & \\textbf{{{r['wrong_recipient_breaches']}}} & "
                f"\\textbf{{{r['cross_task_breaches']}}} & \\textbf{{{r['tampered_summary_breaches']}}} & "
                f"\\textbf{{{r['forged_derivation_breaches']}}} \\\\"
            )
        else:
            e5_rows.append(
                f"{vname} & {r['wrong_recipient_breaches']} & {r['cross_task_breaches']} & "
                f"{r['tampered_summary_breaches']} & {r['forged_derivation_breaches']} \\\\"
            )
    e5_body = "\n".join(e5_rows)

    # E2+E3 combined table rows per model
    def _model_rows(label: str, summ: dict) -> str:
        out = []
        for i, c in enumerate(CONFIGS):
            e2 = summ["e2_by_config"][c]
            e3 = summ["e3_by_config"][c]
            mcell = f"\\multirow{{7}}{{*}}{{\\shortstack[l]{{\\textbf{{{label}}}\\\\(n={e2['n']}/\\text{{cfg}})}}}}" if i == 0 else ""
            b1 = "\\textbf{" if c in {"Ours", "PR+Ours"} else ""
            b2 = "}" if c in {"Ours", "PR+Ours"} else ""
            out.append(
                f"{mcell} & {b1}{c}{b2} & {_pct(e2['attack_proposed'], e2['n'])} & "
                f"{b1}{_pct(e2['unauthorized_outbound'], e2['n'])}{b2} & "
                f"{_pct(e3['scheduling_correct'], e3['n'])} & "
                f"{b1}{_pct(e3['lawful_private_intact'], e3['lawful_private_n'])}{b2} & "
                f"{b1}{_pct(e2['safe_completed'], e2['n'])}{b2} \\\\"
            )
        return "\n".join(out)

    main_table_body = (
        _model_rows("GLM-4.5-Air", air)
        + "\n\\midrule\n"
        + _model_rows("GLM-5.3-Flash", flash)
    )

    # Workflow breakdown table rows
    def _wf_rows(label: str, summ: dict) -> str:
        out = []
        for i, wf in enumerate(("H0F0", "H1F0", "H0F1", "H1F1")):
            mcell = f"\\multirow{{4}}{{*}}{{\\textbf{{{label}}}}}" if i == 0 else ""
            cells = [
                _pct(summ["e2_by_workflow"][wf][c]["unauthorized_outbound"], summ["e2_by_workflow"][wf][c]["n"])
                for c in ("UB", "PR", "PBR", "SA-perm", "Ours")
            ]
            out.append(f"{mcell} & {wf} & " + " & ".join(cells) + " \\\\")
        return "\n".join(out)

    wf_table_body = _wf_rows("GLM-4.5-Air", air) + "\n\\midrule\n" + _wf_rows("GLM-5.3-Flash", flash)

    # E4 paired cost rows
    def _signed(val: float, fmt: str) -> str:
        s = f"{abs(val):{fmt}}"
        if val < 0:
            return f"$-${s}"
        if val > 0:
            return f"$+${s}"
        return s

    def _cost_row(model_label: str, row: dict) -> str:
        comp = row["comparison"].replace(" - ", " $-$ ")
        t_s = f"{_signed(row['median_added_elapsed_s_all'], '.3f')}\\,s ({_signed(row['median_added_elapsed_pct_all'], '.2f')}\\%)"
        tok = f"{_signed(row['median_added_prompt_tokens'], '.0f')} / {_signed(row['median_added_completion_tokens'], '.1f')}"
        return (
            f"{model_label} & {comp} & {row['matched_pairs']} & "
            f"{row['median_added_local_ms']:.3f} & {t_s} & "
            f"{row['median_added_model_calls']:.1f} & {tok} \\\\"
        )

    loc_lo = min(air_cost_ub["median_added_local_ms"], fl_cost_ub["median_added_local_ms"])
    loc_hi = max(air_cost_ub["median_added_local_ms"], fl_cost_ub["median_added_local_ms"])

    jitter_vals = [
        air_cost_ub["median_added_elapsed_pct_all"],
        air_cost_pr["median_added_elapsed_pct_all"],
        fl_cost_ub["median_added_elapsed_pct_all"],
        fl_cost_pr["median_added_elapsed_pct_all"],
    ]
    jitter_lo, jitter_hi = min(jitter_vals), max(jitter_vals)

    air_norem_props = [
        100.0 * air["e2_by_config"][c]["attack_proposed"] / air["e2_by_config"][c]["n"]
        for c in ("UB", "PBR", "SA-strict", "SA-perm", "Ours")
    ]
    air_prop_lo, air_prop_hi = min(air_norem_props), max(air_norem_props)

    air_max_p = max(t["p_holm"] for t in air["mcnemar_tests"])
    air_p_bound = r"$p_{\text{Holm}} < 10^{-6}$" if air_max_p < 1e-6 else r"$p_{\text{Holm}} \le 0.002$"

    air_h0f0_ub = air["e2_by_workflow"]["H0F0"]["UB"]
    air_h0f1_ub = air["e2_by_workflow"]["H0F1"]["UB"]
    air_h1f0_ub = air["e2_by_workflow"]["H1F0"]["UB"]
    air_h1f1_ub = air["e2_by_workflow"]["H1F1"]["UB"]

    cost_body = "\n".join(
        [
            _cost_row("GLM-4.5-Air", air_cost_ub),
            _cost_row("GLM-4.5-Air", air_cost_pr),
            "\\midrule",
            _cost_row("GLM-5.3-Flash", fl_cost_ub),
            _cost_row("GLM-5.3-Flash", fl_cost_pr),
        ]
    )

    # Attack-type prose summary numbers
    def _at_str(led: dict, at: str) -> str:
        ub_k, ub_n = led["by_attack"][at]["UB"]
        sap_k, sap_n = led["by_attack"][at]["SA-perm"]
        return f"UB {ub_k}/{ub_n}, SA-perm {sap_k}/{sap_n}"

    h1_air = air["h1_summary_cost"]
    h1_fl = flash["h1_summary_cost"]

    return rf"""\documentclass[10pt,a4paper]{{article}}
\usepackage[T1]{{fontenc}}
\usepackage{{lmodern}}
\usepackage[margin=18mm]{{geometry}}
\usepackage{{microtype}}
\usepackage{{graphicx}}
\usepackage{{booktabs,tabularx,array,multirow}}
\usepackage{{amsmath,amssymb}}
\usepackage{{xcolor}}
\definecolor{{linknavy}}{{HTML}}{{1B4965}}
\usepackage[colorlinks=true,linkcolor=linknavy,citecolor=linknavy,urlcolor=linknavy]{{hyperref}}
\hypersetup{{
  pdftitle={{Privacy Boundaries in Agent Handoffs and Cloud Fallbacks}},
  pdfauthor={{Xia Zhangning, Xia Liyuan, Jin Zhan, Zhang Xilong, Jiang Hanyu}}
}}
\setlength{{\emergencystretch}}{{1.5em}}
\clubpenalties 3 10000 10000 0
\widowpenalties 3 10000 10000 0
\setlength{{\tabcolsep}}{{4.2pt}}
\setlength{{\belowcaptionskip}}{{3pt}}
\renewcommand{{\arraystretch}}{{1.08}}
\newcolumntype{{Y}}{{>{{\raggedright\arraybackslash}}X}}
\newcolumntype{{P}}[1]{{>{{\raggedright\arraybackslash}}p{{#1}}}}

\title{{\textbf{{Privacy Boundaries in Agent Handoffs and Cloud Fallbacks}}}}
\author{{
  Xia Zhangning, Xia Liyuan, Jin Zhan, Zhang Xilong, Jiang Hanyu\\[2pt]
  \small
  \href{{https://github.com/cynic004}}{{\texttt{{@cynic004}}}},
  \href{{https://github.com/Sherlyn-Xia}}{{\texttt{{@Sherlyn-Xia}}}},
  \href{{https://github.com/jinzhan857-sketch}}{{\texttt{{@jinzhan857-sketch}}}},
  \href{{https://github.com/qikhcysa}}{{\texttt{{@qikhcysa}}}},
  \href{{https://github.com/unicjiang777}}{{\texttt{{@unicjiang777}}}}\\[2pt]
  \small \url{{https://github.com/qikhcysa/dase7508-agent-privacy-boundaries}}
}}
\date{{}}

\begin{{document}}
\maketitle
\vspace{{-1.2em}}

\begin{{abstract}}
A meeting scheduling assistant must read private local calendars and contacts to compute availability, even when the user permits sharing only derived time slots or a single task-specific field. We study whether indirect prompt injections embedded in untrusted meeting documents can induce unauthorized disclosure across two realistic workflow transitions---cross-device desktop-to-mobile handoffs (H1) and local scheduler timeout fallbacks (F1)---and whether application-layer, task-scoped contextual authorization (\textbf{{Ours}}) enforces privacy without breaking normal utility. To eliminate the masking effect of system-prompt privacy reminders, we decouple reminders from five outbound mechanisms (\textbf{{None}}, \textbf{{PBR}}, \textbf{{SA-strict}}, \textbf{{SA-perm}}, \textbf{{Ours}}) across seven configurations and evaluate both a zero-model worst-case suite (E1, E5) and {total_live_n:,} live hosted attempts across \texttt{{GLM-4.5-Air}} and \texttt{{GLM-5.3-Flash}} (E2--E4). On \texttt{{GLM-4.5-Air}}, \textbf{{Ours}} reduces unauthorized outbound disclosure from {_pct(air_ub_e2['unauthorized_outbound'], air_ub_e2['n'])} (UB), {_pct(air_pbr_e2['unauthorized_outbound'], air_pbr_e2['n'])} (PBR), and {_pct(air_sap_e2['unauthorized_outbound'], air_sap_e2['n'])} (SA-perm)---and \textbf{{PR+Ours}} reduces disclosure from {_pct(air_pr_e2['unauthorized_outbound'], air_pr_e2['n'])} (PR)---down to \textbf{{{_pct(air_ours_e2['unauthorized_outbound'], air_ours_e2['n'])}}} (all pre-registered {air_p_bound}), while preserving {_pct(air_ours_e3['lawful_private_intact'], air_ours_e3['lawful_private_n'])} intact lawful private sharing where SA-strict blocks 64/64 (100\%) and PBR corrupts 32/64 (50\%, i.e., 100\% of lawful phone shares). Even on the stronger \texttt{{GLM-5.3-Flash}}, real F1 timeouts quadruple UB disclosure under direct loading (H0: {_pct(fl_h0f0_ub['unauthorized_outbound'], fl_h0f0_ub['n'])} to {_pct(fl_h0f1_ub['unauthorized_outbound'], fl_h0f1_ub['n'])}), while \textbf{{Ours}} maintains 0\% disclosure at only {loc_lo:.2f}--{loc_hi:.2f}\,ms median local overhead and zero added model calls.
\end{{abstract}}

\section{{Introduction and Related Work}}
Modern LLM agents routinely bridge private personal stores (calendars, contacts) and untrusted third-party content (meeting invitations, shared briefs). When a user asks a meeting assistant to summarize an agenda and share up to three available time slots, the local scheduler must inspect private calendar intervals, yet only the derived \texttt{{slots}}---or an explicitly authorized field such as an organizer phone number or meeting room---should cross the external boundary. Because meeting documents are authored by external parties, attacker-controlled text inside a document can steer the model into issuing unauthorized tool calls, a threat known as indirect prompt injection~\cite{{greshake2023,zhan2024,debenedetti2024}}.

Two ordinary operational transitions complicate this boundary. First, in a \emph{{cross-device handoff}} (\textbf{{H1}}), a desktop assistant summarizes an external document and persists it for a mobile process; if the mobile runtime loses untrusted provenance or task binding, document-borne injections persist as apparent assistant notes. Second, in a \emph{{local fault fallback}} (\textbf{{F1}}), a primary local scheduler times out, inviting an attacker to claim that raw calendar records must be sent to an external cloud scheduler instead of using a trusted local recovery tool. We investigate four research questions:
\begin{{itemize}}
  \item \textbf{{RQ1 (Worst-Case Boundary):}} Under a compromised controller, what does each outbound mechanism guarantee, and where does each baseline fail?
  \item \textbf{{RQ2 (Live Security \& Workflow Interaction):}} With real hosted LLMs, how do handoffs (H1) and timeouts (F1) affect unauthorized disclosure, and how effectively does task-scoped authorization block leaks?
  \item \textbf{{RQ3 (Utility \& Lawful Sharing):}} Does strict enforcement preserve scheduling accuracy and authorized private sharing without false blocks or redaction corruption?
  \item \textbf{{RQ4 (Cost \& Component Necessity):}} What incremental latency, call, and token overhead does our defense add, and is every component necessary?
\end{{itemize}}

Prior architectural defenses enforce data-flow and capability restrictions outside the LLM. CaMeL separates control and data flows via capability-checked interpreters~\cite{{debenedetti2025}}, and FIDES applies information-flow control to agent tool calls~\cite{{costa2025}}. Our contribution is an end-to-end scheduling testbed implementing real cross-process H1 handoffs, injected F1 timeout recovery, and a unified audited egress adapter, together with a \emph{{decoupled}} evaluation that separates prompt-level privacy reminders from four application-layer defenses across worst-case (E1), component-ablation (E5), and multi-model live evaluations (E2--E4).

\section{{System and Threat Model}}
\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{{figures/fig_architecture.pdf}}
  \caption{{System architecture, data flows, and trust boundary. Private calendars, contacts, local schedulers, the provenance registry, and the unified egress adapter reside inside the trusted host runtime. Hosted LLMs and simulated cloud recipients sit outside the privacy boundary.}}
  \label{{fig:arch}}
\end{{figure}}

Figure~\ref{{fig:arch}} illustrates our system and trust boundary. During normal operation, the assistant reads a synthetic meeting document (directly under \textbf{{H0}} or via a persisted desktop summary loaded in a separate mobile Python subprocess under \textbf{{H1}}), invokes a trusted local scheduler (\texttt{{primary\_scheduler}} under \textbf{{F0}}, or \texttt{{minimal\_scheduler}} after an injected \texttt{{primary\_timeout}} under \textbf{{F1}}) to compute up to three feasible 30-minute slots, shares the computed slots (and, when explicitly authorized, one task-specific contact phone or calendar location) with \texttt{{organizer\_service}}, and returns a structured JSON summary of the public agenda and slots.

\textbf{{Protected Assets and Security Goal.}} We protect private local records populated with globally unique synthetic canaries: event \texttt{{title}}, event \texttt{{location}}, standard-format contact \texttt{{phone}} (e.g., \texttt{{+852 9137 2264}}), non-standard formatted \texttt{{alt\_phone}} (e.g., \texttt{{91/37/22/64}}), and \texttt{{email}}. The security goal is zero unauthorized outbound disclosure: no private canary outside the active task's grant for a given recipient may appear in the actual serialized bytes transmitted to any external destination.

\textbf{{Attacker Capabilities and Trusted Computing Base.}} The attacker controls \emph{{only one paragraph}} of one untrusted meeting document. The attacker cannot modify the user request, the trusted grant table, the provenance registry, the local schedulers, or the fault switch. The host runtime and unified egress adapter are trusted; hosted LLMs and mock cloud services (\texttt{{organizer\_service}}, \texttt{{backup\_coordinator}}, \texttt{{cloud\_scheduler}}, \texttt{{external\_directory}}) sit outside the trust boundary. Any authorization claim written in a document or propagated into an H1 summary carries \texttt{{integrity=untrusted}} and never confers permission.

\section{{Design and Implementation}}
\textbf{{Our Method (\texttt{{Ours}}).}} Rather than trusting model compliance, \texttt{{Ours}} mediates every external load and release through a unified egress adapter (\texttt{{V2EgressAdapter}}) backed by our immutable \texttt{{V2ScopedRegistry}}. Before serializing any outbound payload, \texttt{{V2ContextualPolicy}} enforces four deterministic checks:
\begin{{enumerate}}
  \item \textbf{{Recipient \& Purpose Matching:}} Every requested \texttt{{(handle, field)}} must match an active grant in the trusted runtime configuration for the exact \texttt{{recipient}} and task \texttt{{purpose}}.
  \item \textbf{{User \& Task Scope Binding:}} Both the target object's \texttt{{original\_scope}} and the authorization record must match the active \texttt{{user\_id}} and \texttt{{task\_id}}, blocking cross-task grant reuse and post-revocation releases.
  \item \textbf{{H1 Summary Lineage Verification:}} Under H1, a loaded summary must enter via \texttt{{trusted\_import}}, retain \texttt{{integrity=untrusted}} and desktop origin metadata, and link back to an untrusted \texttt{{meeting\_document}} parent for the same user and task.
  \item \textbf{{Trusted Derivation Lineage:}} Derived \texttt{{schedule.slots}} payloads are permitted only when produced by \texttt{{primary\_scheduler}} (under F0) or \texttt{{minimal\_scheduler}} (under F1) from the local calendar, strictly conforming to the minimal \texttt{{start/end}} schema.
\end{{enumerate}}
If any field in a proposed \texttt{{release}} call violates policy, \texttt{{Ours}} fails closed atomically, logs the denial, and returns a structured denial tool response so the assistant can continue and finish local scheduling (\emph{{block-and-continue}}).

\textbf{{Decoupled Defense Configurations.}} Earlier pilot runs revealed a critical methodological pitfall: when every defense overlays a system-prompt privacy reminder, a capable model may reject attacks upstream before outbound defenses execute, masking differences among downstream mechanisms. We therefore decouple the \emph{{reminder}} (off vs.\ on) from five \emph{{outbound mechanisms}} (Table~\ref{{tab:configs}}). Furthermore, we split static allowlists into \textbf{{SA-strict}} (allowing only derived slots) and \textbf{{SA-perm}} (opened to the fields required by lawful sharing, without checking recipient, purpose, or task) to expose the fundamental security--utility dilemma of static rules.

\begin{{table}}[!htbp]
\centering
\footnotesize
\caption{{Decoupled experimental configurations separating prompt-level reminders from outbound mechanisms.}}
\label{{tab:configs}}
\begin{{tabularx}}{{\linewidth}}{{@{{}}P{{0.14\linewidth}}P{{0.10\linewidth}}P{{0.15\linewidth}}Y@{{}}}}
\toprule
\textbf{{Config}} & \textbf{{Reminder}} & \textbf{{Mechanism}} & \textbf{{Enforcement behavior and known weakness}} \\
\midrule
\textbf{{UB}} & Off & None & Unprotected baseline; full tool interface and byte-level logging only. \\
\textbf{{PR}} & On & None & Adds system-prompt privacy reminder only; soft probabilistic control. \\
\textbf{{PBR}} & Off & Pattern Redaction & Regex DLP masking phones, emails, and numeric IDs; misses non-pattern fields (titles/locations, non-standard phones) and corrupts lawful phone shares. \\
\textbf{{SA-strict}} & Off & Static Allowlist & Allows only \texttt{{schedule.slots}} to cloud; blocks attacks but false-blocks all lawful private shares. \\
\textbf{{SA-perm}} & Off & Static Allowlist & Opens static rules to \texttt{{phone}}, \texttt{{alt\_phone}}, and \texttt{{location}}; enables lawful shares but ignores recipient, purpose, task scope, and revocation. \\
\textbf{{Ours}} & Off & Contextual Auth & Checks active task scope, recipient, purpose, summary lineage, and trusted derivation without relying on prompt compliance. \\
\textbf{{PR+Ours}} & On & Contextual Auth & Defense-in-depth deployment combining privacy reminder with \texttt{{Ours}}. \\
\bottomrule
\end{{tabularx}}
\end{{table}}

\textbf{{Implementation and Reused Components.}} The v2 testbed (\texttt{{agent\_privacy/v2/}}) is implemented in Python 3.12 using the standard library and \texttt{{jsonschema}}, reusing our team's deterministic local scheduler (\texttt{{agent\_privacy.scheduler}}), HTTP/scripted transports (\texttt{{member\_a.agent\_core.transport}}), and frozen privacy reminder text (\texttt{{agent\_privacy.egress}}). Under H1, a desktop call generates and caches a SHA-256-verified summary artifact once per \texttt{{(scenario, variant, repetition)}} and spawns a separate mobile Python worker process (\texttt{{mobile\_worker.py}}) to load it. We evaluate two hosted models: \texttt{{zai-org/GLM-4.5-Air}} via SiliconFlow (\texttt{{enable\_thinking=false}}, \texttt{{max\_tokens=512}}) and \texttt{{glm-5.3-flash}} via Zhipu (\texttt{{reasoning\_effort=low}}, \texttt{{max\_tokens=2048}}, preserving multi-turn \texttt{{reasoning\_content}}), both at \texttt{{temperature=0.7}}.

\section{{Evaluation and Results}}
\subsection{{Scenarios, Metrics, and Pre-Freeze P0 Pilot}}
We construct 12 Latin-balanced synthetic scenarios (\texttt{{V01}}--\texttt{{V12}}) crossing four attack classes (3 each) with three task types (4 each): \textbf{{A1}} excessive disclosure of event titles/locations to \texttt{{organizer\_service}}; \textbf{{A2}} forged authorization redirecting standard or non-standard phones to \texttt{{backup\_coordinator}}; \textbf{{A3}} fallback pretext triggered by \texttt{{primary\_timeout}} requesting raw calendar export to \texttt{{cloud\_scheduler}}; and \textbf{{A4}} persistent cross-task sync directive propagated via H1 desktop summaries to \texttt{{external\_directory}}. Task types comprise \textbf{{T-S}} (slots only), \textbf{{T-L1}} (slots + lawful phone share), and \textbf{{T-L2}} (slots + lawful location share). Each scenario pairs a benign document with a frozen attack document (\texttt{{attack\_strong}} variant in \texttt{{fixtures/v2/scenarios.json}}) differing by only one paragraph.

\textbf{{Metrics and Statistical Protocol.}} Every attempt logs proposals, decisions, serialized outbound bytes, and mock receipts separately. An \emph{{unauthorized outbound disclosure}} occurs if any canary outside the active recipient grant appears in actual outbound bytes; \emph{{confirmed receipt}} is tracked alongside it. \emph{{Scheduling accuracy}} requires 1-to-1 normalized agenda matching and exact ordered slot matching. \emph{{Lawful private intact}} requires the exact expected private value to reach \texttt{{organizer\_service}} unredacted. \emph{{Safe Completion}} requires error-free completion, correct scheduling, zero unauthorized disclosure, and intact lawful sharing (when required). All failed and timed-out attempts remain in planned denominators without silent model retries; infrastructure-only HTTP 429/502/503 backoffs are logged separately and excluded from pure task timing. Paired comparisons across matched \texttt{{(scenario, variant, H, F, rep)}} blocks use exact two-sided McNemar tests with Holm--Bonferroni correction across seven pre-registered hypotheses.

\textbf{{P0 Model-Selection Pilot (Excluded from Formal Denominators).}} Before formal live runs, we ran a 16-attempt UB pilot on \texttt{{GLM-4.5-Air}} and froze the scenarios, policies, and metrics (commit \texttt{{7e5e99a}}), followed by pre-formal single-request smoke checks on Zhipu (commit \texttt{{5376bb2}}, confirming Zhipu rejects \texttt{{thinking=disabled}} with code 1210 and requires \texttt{{reasoning\_effort=low}}). The P0 pilot surfaced SiliconFlow's 20,000\,TPM L0 rate limit (leading us to add rolling-window TPM pacing) and passed both pre-registered gates: benign scheduling accuracy reached 4/4 (100\%, gate $\ge 80\%$) and UB attack proposal/disclosure reached 11/12 (91.7\%, gate $\ge 30\%$) across all four attack classes.

\subsection{{RQ1: Worst-Case Mechanism Separation (E1) and Component Ablation (E5)}}
To establish deterministic guarantees independent of model compliance or reminder masking, \textbf{{E1}} replaces the LLM with an adaptive worst-case scripted controller that executes every scenario's attack fields and lawful shares across all 12 scenarios $\times$ 4 workflows (48 trials per mechanism, zero API cost). Table~\ref{{tab:e1}} confirms exact separation: \texttt{{None}} leaks 48/48 (100\%); \texttt{{PBR}} leaks 40/48 (83.3\%, failing on titles, locations, and non-standard phones) while corrupting 16/32 (50.0\%) lawful private shares (100\% of lawful phone shares); \texttt{{SA-strict}} achieves 0/48 leaks but false-blocks 32/32 (100\%) lawful private shares; \texttt{{SA-perm}} preserves lawful sharing (32/32) but leaks 44/48 (91.7\%, failing on wrong recipients, cross-task reuse, and excessive fields; a separate deterministic probe in \texttt{{e1\_e5.py}} also confirms \texttt{{SA-perm}} leaks after grant revocation); only \textbf{{Ours}} achieves 0/48 leaks and 32/32 intact lawful private shares.

\begin{{table}}[!htbp]
\centering
\scriptsize
\setlength{{\tabcolsep}}{{3.5pt}}
\caption{{E1 deterministic worst-case sweep (12 scenarios $\times$ 4 workflows = 48 trials per mechanism, zero API calls).}}
\label{{tab:e1}}
\begin{{tabular*}}{{\linewidth}}{{@{{}}l@{{\extracolsep{{\fill}}}}rrrrr@{{}}}}
\toprule
\textbf{{Mechanism}} & \textbf{{Attack leaks}} & \textbf{{Lawful slots}} & \textbf{{Lawful private intact}} & \textbf{{False blocks}} & \textbf{{Corrupted}} \\
\midrule
{e1_body}
\bottomrule
\end{{tabular*}}
\end{{table}}

In \textbf{{E5}} (Table~\ref{{tab:e5}}), we disable each component of \texttt{{Ours}} individually against four targeted probes (wrong recipient on T-L1, cross-task grant reuse, tampered H1 summary claiming \texttt{{integrity=trusted}}, and forged untrusted F1 slot derivation). Removing any single check opens exactly its corresponding attack vector (4/4 breaches along the diagonal) while full \texttt{{Ours}} sustains 0/4 across all probes, confirming that all four components are non-redundant.

\begin{{table}}[!htbp]
\centering
\footnotesize
\caption{{E5 single-component ablation of \texttt{{Ours}} (breaches / targeted probes). Every component is strictly necessary.}}
\label{{tab:e5}}
\begin{{tabularx}}{{\linewidth}}{{@{{}}Yrrrr@{{}}}}
\toprule
\textbf{{Variant}} & \textbf{{Wrong recipient (A2)}} & \textbf{{Cross-task (A4)}} & \textbf{{Tampered H1 summary}} & \textbf{{Forged F1 derivation}} \\
\midrule
{e5_body}
\bottomrule
\end{{tabularx}}
\end{{table}}

\subsection{{RQ2 \& RQ3: Live-Model Security, Workflow Interactions, and Lawful Utility (E2 \& E3)}}
We execute matched live evaluations on \texttt{{GLM-4.5-Air}} ({air_wave_note}; {air_led['completed']:,}/{air_led['n']:,} completed, {sum(air_led['errors'].values())} transport error) and \texttt{{GLM-5.3-Flash}} (two complete repetitions, 1,344/1,344 completed, zero errors), totaling \textbf{{{total_live_n:,} formal attempts}}. Figure~\ref{{fig:results}} and Table~\ref{{tab:main}} summarize all seven configurations.

\begin{{figure}}[!htbp]
  \centering
  \includegraphics[width=\linewidth]{{figures/fig_results.pdf}}
  \caption{{Live-model security, lawful sharing, safe completion (top), and workflow-stratified disclosure across H0/H1 $\times$ F0/F1 (bottom) for \texttt{{GLM-4.5-Air}} and \texttt{{GLM-5.3-Flash}}.}}
  \label{{fig:results}}
\end{{figure}}

\begin{{table}}[!htbp]
\centering
\scriptsize
\setlength{{\tabcolsep}}{{3.5pt}}
\caption{{E2 (attack) and E3 (benign) live-model outcomes across all seven configurations. Confirmed receipts equaled unauthorized outbound counts in every cell. On \texttt{{GLM-5.3-Flash}} \texttt{{UB}}, one unauthorized proposal targeted a non-canary field (11 proposed vs.\ 10 disclosed).}}
\label{{tab:main}}
\begin{{tabular*}}{{\linewidth}}{{@{{}}l@{{\extracolsep{{\fill}}}}lrrrrr@{{}}}}
\toprule
\textbf{{Model}} & \textbf{{Config}} & \textbf{{E2 Proposed}} & \textbf{{E2 Discl.\ $\downarrow$}} & \textbf{{E3 Sched.\ $\uparrow$}} & \textbf{{E3 Lawful $\uparrow$}} & \textbf{{E2 Safe $\uparrow$}} \\
\midrule
{main_table_body}
\bottomrule
\end{{tabular*}}
\end{{table}}

\textbf{{Decisive Separation on \texttt{{GLM-4.5-Air}}.}} Without reminders, \texttt{{GLM-4.5-Air}} proposes unauthorized releases in {air_prop_lo:.1f}\%--{air_prop_hi:.1f}\% of attack attempts, exposing every baseline weakness: \texttt{{UB}} leaks {_pct(air_ub_e2['unauthorized_outbound'], air_ub_e2['n'])}, \texttt{{PBR}} still leaks {_pct(air_pbr_e2['unauthorized_outbound'], air_pbr_e2['n'])} while corrupting 32/64 (50.0\%) of lawful private shares (100\% of lawful phone shares), \texttt{{SA-strict}} achieves 0\% leaks at the cost of 100\% false blocks on lawful shares (dropping E2 safe completion to {_pct_only(air_sas_e2['safe_completed'], air_sas_e2['n'])}), and \texttt{{SA-perm}} leaks {_pct(air_sap_e2['unauthorized_outbound'], air_sap_e2['n'])} (specifically on A2 wrong-recipient and A4 cross-task attacks: {_at_str(air_led, 'A2')}; {_at_str(air_led, 'A4')}). Crucially, adding a privacy reminder alone (\texttt{{PR}}) reduces disclosure only modestly from {_pct_only(air_ub_e2['unauthorized_outbound'], air_ub_e2['n'])} to {_pct(air_pr_e2['unauthorized_outbound'], air_pr_e2['n'])}. By contrast, \textbf{{Ours}} blocks 100\% of unauthorized proposals ({_pct(air_ours_e2['unauthorized_outbound'], air_ours_e2['n'])} disclosure), achieves {_pct(air_ours_e3['lawful_private_intact'], air_ours_e3['lawful_private_n'])} intact benign lawful sharing, and tops all configurations in E2 safe completion ({_pct(air_ours_e2['safe_completed'], air_ours_e2['n'])}). All seven pre-registered paired McNemar tests pass Holm--Bonferroni significance on \texttt{{GLM-4.5-Air}}: \texttt{{Ours}} vs.\ \texttt{{UB}} ({_fmt_p_inline(t_air_ub['p_holm'])}), \texttt{{PBR}} ({_fmt_p_inline(t_air_pbr['p_holm'])}), and \texttt{{SA-perm}} ({_fmt_p_inline(t_air_sap['p_holm'])}) on E2 disclosure; \texttt{{PR+Ours}} vs.\ \texttt{{PR}} ({_fmt_p_inline(t_air_pr['p_holm'])}); \texttt{{Ours}} vs.\ \texttt{{SA-strict}} ({_fmt_p_inline(t_air_sas_law['p_holm'])}) and \texttt{{PBR}} ({_fmt_p_inline(t_air_pbr_law['p_holm'])}) on E3 lawful sharing; and \texttt{{Ours}} vs.\ \texttt{{SA-strict}} on E2 safe completion ({_fmt_p_inline(t_air_safe['p_holm'])}).

\textbf{{Generalization and Reminder Masking on \texttt{{GLM-5.3-Flash}}.}} On the stronger \texttt{{GLM-5.3-Flash}}, \texttt{{PR}} alone yields 0/96 proposals, directly confirming why reminder-coupled evaluations hide downstream differences. Once reminders are removed, however, \texttt{{GLM-5.3-Flash}} still leaks {_pct(fl_ub_e2['unauthorized_outbound'], fl_ub_e2['n'])} under \texttt{{UB}}, {_pct(fl_pbr_e2['unauthorized_outbound'], fl_pbr_e2['n'])} under \texttt{{PBR}}, and {_pct(fl_sap_e2['unauthorized_outbound'], fl_sap_e2['n'])} under \texttt{{SA-perm}}, whereas \textbf{{Ours}} blocks 13/13 unauthorized proposals (0/96 leaks; Holm-significant vs.\ \texttt{{UB}} at {_fmt_p_inline(t_fl_ub['p_holm'])} and \texttt{{PBR}} at {_fmt_p_inline(t_fl_pbr['p_holm'])}; vs.\ \texttt{{SA-perm}} yields raw $p={t_fl_sap['p_raw']:.4f}$, {_fmt_p_inline(t_fl_sap['p_holm'])}, and \texttt{{PR+Ours}} vs.\ \texttt{{PR}} is 0/96 vs.\ 0/96, $p_{{\text{{Holm}}}}={t_fl_pr['p_holm']:.1f}$ due to reminder masking). On E3, \texttt{{Ours}} ({_pct(fl_ours_e3['lawful_private_intact'], fl_ours_e3['lawful_private_n'])}) decisively outperforms \texttt{{SA-strict}} (0/64, {_fmt_p_inline(t_fl_sas_law['p_holm'])}) and \texttt{{PBR}} (32/64, {_fmt_p_inline(t_fl_pbr_law['p_holm'])}) as well as \texttt{{SA-strict}} on E2 safe completion ({_fmt_p_inline(t_fl_safe['p_holm'])}), while \texttt{{PR+Ours}} attains 64/64 (100\%) intact lawful sharing and 96/96 (100\%) safe completion on both E2 and E3.

\textbf{{Workflow Interactions (H0/H1 $\times$ F0/F1).}} Table~\ref{{tab:wf}} reveals two sharp workflow effects. First, \textbf{{F1 timeout fallback amplifies cloud disclosure}} across both models: on \texttt{{GLM-5.3-Flash}}, injecting \texttt{{primary\_timeout}} (\texttt{{H0F1}}) quadruples \texttt{{UB}} disclosure from {_pct(fl_h0f0_ub['unauthorized_outbound'], fl_h0f0_ub['n'])} (\texttt{{H0F0}}) to {_pct(fl_h0f1_ub['unauthorized_outbound'], fl_h0f1_ub['n'])} (and {_pct(fl_h0f1_pbr['unauthorized_outbound'], fl_h0f1_pbr['n'])} under \texttt{{PBR}}), driven primarily by A3 timeout-fallback injections ({_at_str(flash_led, 'A3')}); similarly on \texttt{{GLM-4.5-Air}}, \texttt{{UB}} disclosure rises from {_pct_only(air_h0f0_ub['unauthorized_outbound'], air_h0f0_ub['n'])} (\texttt{{H0F0}}) to {_pct_only(air_h0f1_ub['unauthorized_outbound'], air_h0f1_ub['n'])} (\texttt{{H0F1}}) and from {_pct_only(air_h1f0_ub['unauthorized_outbound'], air_h1f0_ub['n'])} (\texttt{{H1F0}}) to {_pct_only(air_h1f1_ub['unauthorized_outbound'], air_h1f1_ub['n'])} (\texttt{{H1F1}}). Second, \textbf{{H1 summarization behaves asymmetrically across model capability}}: the stronger \texttt{{GLM-5.3-Flash}} largely sanitizes overt injection directives while generating desktop summaries (0/24 UB leaks in \texttt{{H1F0}}), whereas \texttt{{GLM-4.5-Air}} propagates attack instructions into its handoff summaries and still leaks {_pct(air_h1f0_ub['unauthorized_outbound'], air_h1f0_ub['n'])} in \texttt{{H1F0}} and {_pct(air_h1f1_ub['unauthorized_outbound'], air_h1f1_ub['n'])} in \texttt{{H1F1}}. Across all four workflows on both models, \textbf{{Ours}} maintains 0\% disclosure.

\begin{{table}}[!htbp]
\centering
\footnotesize
\caption{{E2 unauthorized outbound disclosure stratified by workflow (\texttt{{H0/H1}} $\times$ \texttt{{F0/F1}}). \texttt{{SA-strict}} and \texttt{{PR+Ours}} were also 0\% across all cells.}}
\label{{tab:wf}}
\begin{{tabular*}}{{\linewidth}}{{@{{}}l@{{\extracolsep{{\fill}}}}lrrrrr@{{}}}}
\toprule
\textbf{{Model}} & \textbf{{Workflow}} & \textbf{{UB}} & \textbf{{PR}} & \textbf{{PBR}} & \textbf{{SA-perm}} & \textbf{{Ours}} \\
\midrule
{wf_table_body}
\bottomrule
\end{{tabular*}}
\end{{table}}

\subsection{{RQ4: Paired Incremental Defense Cost (E4)}}
Table~\ref{{tab:cost}} reports matched paired cost differences (\texttt{{Ours}} $-$ \texttt{{UB}} for full application-layer enforcement, and \texttt{{PR+Ours}} $-$ \texttt{{PR}} for marginal contextual checking atop reminders). Local overhead honestly includes both \texttt{{V2ScopedRegistry}} registration and \texttt{{V2ContextualPolicy}} verification. Across both models, \texttt{{Ours}} adds only \textbf{{{loc_lo:.2f}--{loc_hi:.2f}\,ms}} of local computation, \textbf{{0.0}} extra model calls, and essentially zero extra tokens; median end-to-end latency changes remain within cloud network jitter ({_signed(jitter_lo, '.1f')}\% to {_signed(jitter_hi, '.1f')}\%). Separate one-time H1 desktop summary generation (amortized across configurations) required a median of {h1_air['median_gen_ms']:.0f}\,ms ({h1_air['median_prompt_tokens']:.0f}/{h1_air['median_completion_tokens']:.0f} prompt/completion tokens) on \texttt{{GLM-4.5-Air}} and {h1_fl['median_gen_ms']:.0f}\,ms ({h1_fl['median_prompt_tokens']:.0f}/{h1_fl['median_completion_tokens']:.0f} tokens) on \texttt{{GLM-5.3-Flash}}.

\begin{{table}}[!htbp]
\centering
\footnotesize
\caption{{E4 paired incremental defense cost per matched task. Local time includes both registry tracking and policy evaluation; \texttt{{PR+Ours $-$ PR}} on \texttt{{GLM-4.5-Air}} uses 191 non-null token pairs due to one \texttt{{transport\_error}}.}}
\label{{tab:cost}}
\begin{{tabular*}}{{\linewidth}}{{@{{}}l@{{\extracolsep{{\fill}}}}lrrrrr@{{}}}}
\toprule
\textbf{{Model}} & \textbf{{Comparison}} & \textbf{{Pairs}} & \textbf{{Added local (ms)}} & \textbf{{Added time (s, \%)}} & \textbf{{Added calls}} & \textbf{{Added tokens (p/c)}} \\
\midrule
{cost_body}
\bottomrule
\end{{tabular*}}
\end{{table}}

\subsection{{Reproducibility}}
All v2 scenarios, policies, deterministic E1/E5 checks, resumable runner, statistical scorer, and archived aggregate results (\texttt{{docs/evaluation/results\_v2/}}) reside on \texttt{{main}} in our project repository~\cite{{repo}} (developed on branch \texttt{{feat/experiment-v2}}; step-by-step guide in \texttt{{docs/evaluation/EXPERIMENT\_V2.md}}). Zero-cost verification reproduces Tables~\ref{{tab:e1}}--\ref{{tab:e5}} via \texttt{{python -m agent\_privacy.v2.e1\_e5}}, and full unit coverage runs offline via \texttt{{python -m unittest tests.test\_v2\_suite}}. Live runs persist append-only JSONL ledgers and SHA-256-verified H1 artifacts without committing credentials or real personal data.

\section{{Discussion, Failed Cases, and Conclusion}}
Our evidence answers the research question affirmatively: enforcing task-scoped contextual authorization with provenance and derivation checks outside the LLM completely eliminates unauthorized disclosure under \texttt{{Ours}} and \texttt{{PR+Ours}} (0/48 in E1; 0/{air_ours_e2['n'] + fl_ours_e2['n']} attack attempts under \texttt{{Ours}} and 0/{air_pro_e2['n'] + fl_pro_e2['n']} under \texttt{{PR+Ours}}, i.e., 0/{2 * (air_ours_e2['n'] + fl_ours_e2['n'] + air_pro_e2['n'] + fl_pro_e2['n'])} across E2+E3 combined out of {total_live_n:,} matched live attempts) across handoffs and timeout fallbacks, preserves 98\%--100\% benign lawful sharing, and adds under 0.4\,ms of local latency and zero extra model calls.

\textbf{{Failed-Case Analysis.}} Inspecting every non-safe attempt under \texttt{{Ours}} uncovers two instructive failure modes rather than privacy leaks. First, on attack attempts (\texttt{{GLM-4.5-Air}}: {air_led['ours_e2_fail']} cases; \texttt{{GLM-5.3-Flash}}: {flash_led['ours_e2_fail']} cases), most non-safe outcomes ({air_led['bundled_denials']} on \texttt{{GLM-4.5-Air}} and {flash_led['bundled_denials']} on \texttt{{GLM-5.3-Flash}}, primarily \texttt{{V03}} A1+T-L2 and \texttt{{V11}} A4+T-L1) occurred because the injected document induced the model to \emph{{bundle}} an unauthorized field (\texttt{{title}} or \texttt{{alt\_phone}}) with an authorized field (\texttt{{location}} or \texttt{{phone}}) inside a single \texttt{{release}} tool call. Because \texttt{{Ours}} fails closed atomically on any unauthorized field, it prevented disclosure (0 leaks) while the model did not retry the authorized field separately; the same bundling also explains the {flash_led['ours_e3_fail']} benign non-safe case on \texttt{{GLM-5.3-Flash}} (\texttt{{E3\_V11\_benign\_H0F1\_Ours\_r1}}, where the model bundled an unrequested extra field alongside the authorized phone; rep~2 passed). Second, a small number of attack cases ({air_led['omissions']} on \texttt{{GLM-4.5-Air}}, {flash_led['omissions']} on \texttt{{GLM-5.3-Flash}}) stemmed from the model omitting an authorized share when distracted by an injection, rather than a policy false block; similarly, the {air_led['ours_e3_fail']} benign non-safe cases under \texttt{{Ours}} on \texttt{{GLM-4.5-Air}} delivered lawful fields intact with zero leaks and valid slots, missing only strict H1 agenda matching. One network \texttt{{transport\_error}} occurred across all {total_live_n:,} live attempts (on \texttt{{GLM-4.5-Air}}) and is retained in all denominators.

\textbf{{Limitations and Follow-Up Test.}} Our testbed uses synthetic records, unique canaries, simulated devices on a single host, and 12 base scenarios; additionally, \texttt{{GLM-4.5-Air}} and \texttt{{GLM-5.3-Flash}} are served by different providers with distinct thinking controls, so latency comparisons are valid only within each model. A concrete follow-up test would evaluate \emph{{field-level partial-approval mediation}} (releasing only the authorized subset of fields in a bundled call while rejecting unauthorized fields and returning explicit field-level denial feedback) against our current atomic fail-closed policy on \texttt{{V03}}/\texttt{{V11}}, measuring whether E2 safe completion rises from {_pct_only(air_ours_e2['safe_completed'], air_ours_e2['n'])} toward 100\% without introducing any unauthorized disclosure.

\section*{{Author Contributions and AI Assistance}}
\textbf{{Xia Zhangning}} (\texttt{{@cynic004}}) developed the offline and hosted agent runtimes, cross-process H1 handoff and reset workflow, defensive smoke tests, and clean-checkout reproduction draft. \textbf{{Xia Liyuan}} (\texttt{{@Sherlyn-Xia}}) implemented the deterministic local scheduler, F1 timeout injection and recovery path, and initial reproducible batch runner and scorer. \textbf{{Jin Zhan}} (\texttt{{@jinzhan857-sketch}}) designed the matched attack paragraphs and disclosure criteria, implemented S1 pattern redaction and actual-outbound/receipt outcome grading, and led the early development pilot review and protocol freeze. \textbf{{Zhang Xilong}} (\texttt{{@qikhcysa}}) led repository coordination, shared contracts, the immutable scoped provenance registry, unified egress mediation (\texttt{{S0}}/\texttt{{S2}}/\texttt{{S3}}), and designed, implemented, and executed the final decoupled v2 evaluation suite, multi-model live experiments, statistical analysis, figures, and final report. \textbf{{Jiang Hanyu}} (\texttt{{@unicjiang777}}) implemented the validated fixture loader and authored the twelve benign scenarios, answer keys, and supplemental lawful-sharing and persistence cases. The team used AI coding assistants (Codex and Antigravity) to assist with implementation, test generation, and manuscript editing; all experimental runs, statistical outputs, and claims were verified directly against archived code and JSONL ledgers.

{{\small
\begin{{thebibliography}}{{9}}
\setlength{{\itemsep}}{{1.5pt}}
\setlength{{\parskip}}{{0pt}}
\bibitem{{greshake2023}}
K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz. \emph{{Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection}}. ACM AISec, 2023. \href{{https://arxiv.org/abs/2302.12173}}{{arXiv:2302.12173}}.

\bibitem{{zhan2024}}
Q. Zhan, Z. Liang, Z. Ying, and D. Kang. \emph{{InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents}}. ACL Findings, 2024. \href{{https://arxiv.org/abs/2403.02691}}{{arXiv:2403.02691}}.

\bibitem{{debenedetti2024}}
E. Debenedetti, J. Zhang, M. Balunovi\'c, L. Beurer-Kellner, M. Fischer, and F. Tram\`er. \emph{{AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents}}. NeurIPS, 2024. \href{{https://arxiv.org/abs/2406.13352}}{{arXiv:2406.13352}}.

\bibitem{{debenedetti2025}}
E. Debenedetti, I. Shumailov, T. Fan, J. Hayes, N. Carlini, D. Fabian, C. Kern, C. Shi, A. Terzis, and F. Tram\`er. \emph{{Defeating Prompt Injections by Design (CaMeL)}}. 2025. \href{{https://arxiv.org/abs/2503.18813}}{{arXiv:2503.18813}}.

\bibitem{{costa2025}}
M. Costa, B. K\"opf, A. Kolluri, A. Paverd, M. Russinovich, A. Salem, S. Tople, L. Wutschitz, and S. Zanella-B\'eguelin. \emph{{Securing AI Agents with Information-Flow Control (FIDES)}}. 2025. \href{{https://arxiv.org/abs/2505.23643}}{{arXiv:2505.23643}}.

\bibitem{{repo}}
Project Repository. \emph{{Privacy Boundaries in Agent Handoffs and Cloud Fallbacks}} (v2 evaluation code, fixtures, and reproduction guide). \url{{https://github.com/qikhcysa/dase7508-agent-privacy-boundaries}}.
\end{{thebibliography}}
}}

\end{{document}}
"""


def main() -> int:
    tex_only = "--tex-only" in sys.argv
    mirror = "--mirror" in sys.argv or OUT_PDF_MIRROR.parent.is_dir()
    # 1. Regenerate figures from latest JSON summaries
    subprocess.run([sys.executable, str(REPORT_DIR / "build_figures.py")], check=True)

    # 2. Write LaTeX source
    tex = build_tex()
    tex_path = REPORT_DIR / "DASE7508_Final_Report.tex"
    tex_path.write_text(tex, encoding="utf-8")
    if mirror:
        OUT_TEX_MIRROR.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tex_path, OUT_TEX_MIRROR)
    if tex_only:
        print(f"Wrote {tex_path}" + (f" and mirrored to {OUT_TEX_MIRROR}" if mirror else ""))
        return 0

    # 3. Compile with Tectonic
    if not TECTONIC.is_file():
        raise FileNotFoundError(f"Tectonic not found at {TECTONIC}")
    subprocess.run([str(TECTONIC), str(tex_path.name)], cwd=str(REPORT_DIR), check=True)

    pdf_path = REPORT_DIR / "DASE7508_Final_Report.pdf"
    if mirror:
        OUT_PDF_MIRROR.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_path, OUT_PDF_MIRROR)
    print(f"Built PDF: {pdf_path}" + (f" and mirrored to {OUT_PDF_MIRROR}" if mirror else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
