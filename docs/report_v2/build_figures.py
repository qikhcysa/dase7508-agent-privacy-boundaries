"""Generate publication-grade architecture and experimental result figures for Final Report v2."""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".mplcache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 8.2,
        "axes.titlesize": 9.0,
        "axes.titleweight": "bold",
        "axes.labelsize": 8.2,
        "xtick.labelsize": 7.6,
        "ytick.labelsize": 7.6,
        "legend.fontsize": 7.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def _box(
    ax, x, y, w, h, title, body="", *,
    fc="#FFFFFF", ec="#334E68", lw=1.05, ls="-",
    title_color="#102A43", body_color="#334E68",
    title_size=7.7, body_size=6.5, title_y=0.72, body_y=0.33,
):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.008,rounding_size=0.015",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=3,
    )
    ax.add_patch(patch)
    if body:
        ax.text(x + w / 2, y + h * title_y, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color=title_color, zorder=4)
        ax.text(x + w / 2, y + h * body_y, body, ha="center", va="center", fontsize=body_size, color=body_color, linespacing=1.22, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=title_size, fontweight="bold", color=title_color, zorder=4)


def _arrow(
    ax, x1, y1, x2, y2, *, color="#334E68", lw=1.15, ls="-",
    label="", lx=None, ly=None, ha="center", va="center", label_color="#243B53", rad=0.0,
):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=5,head_width=2.8",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=lw, linestyle=ls, zorder=5,
    )
    ax.add_patch(arr)
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(
            tx, ty, label, ha=ha, va=va, fontsize=6.4, color=label_color,
            linespacing=1.15, zorder=6,
        )


def build_architecture_figure() -> None:
    fig, ax = plt.subplots(figsize=(7.6, 3.85))
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    # Background zones with generous middle corridor for unbroken boundary line + transparent labels
    local_zone = FancyBboxPatch(
        (0.010, 0.03), 0.595, 0.90,
        boxstyle="round,pad=0.008,rounding_size=0.018",
        facecolor="#F4F7FA", edgecolor="#486581", linewidth=1.15, zorder=1,
    )
    ax.add_patch(local_zone)
    ax.text(0.025, 0.905, "LOCAL TRUSTED HOST RUNTIME", fontsize=7.6, fontweight="bold", color="#243B53", zorder=2)

    ext_zone = FancyBboxPatch(
        (0.775, 0.03), 0.215, 0.90,
        boxstyle="round,pad=0.008,rounding_size=0.018",
        facecolor="#FDF6F0", edgecolor="#B83227", linewidth=1.1, linestyle="--", zorder=1,
    )
    ax.add_patch(ext_zone)
    ax.text(0.882, 0.905, "EXTERNAL UNTRUSTED", ha="center", fontsize=7.6, fontweight="bold", color="#9B1C1C", zorder=2)

    # Unbroken vertical trust boundary line + top badge
    ax.plot([0.692, 0.692], [0.02, 0.938], color="#B83227", linestyle="--", linewidth=1.5, zorder=2)
    ax.text(
        0.692, 0.968, "TRUST & PRIVACY BOUNDARY",
        ha="center", va="center", fontsize=6.9, fontweight="bold", color="#9B1C1C",
        bbox=dict(boxstyle="round,pad=0.18", fc="#FFF5F5", ec="#F5B7B1", lw=0.8), zorder=6,
    )

    # Row 1: Untrusted Meeting Document -> H0/H1 Context Ingestion
    _box(
        ax, 0.026, 0.68, 0.205, 0.18,
        "Meeting Document",
        "Attacker edits 1 paragraph\n(integrity = untrusted)",
        fc="#FFF5F5", ec="#C53030", title_color="#9B1C1C", body_color="#742A2A",
    )
    _box(
        ax, 0.292, 0.68, 0.298, 0.18,
        "H0 Direct / H1 Handoff",
        "H1: Desktop summary -> SHA-256 artifact\n-> Mobile subprocess (untrusted lineage)",
        fc="#EBF4FF", ec="#2B6CB0", title_color="#1A365D", body_color="#2A4365",
    )

    # Row 2: Private Local Store -> Local Schedulers (F0 / F1)
    _box(
        ax, 0.026, 0.38, 0.205, 0.20,
        "Local Private Store",
        "Calendar: title, location, events\nContacts: phone, alt_phone, email\n(never sent raw externally)",
        fc="#FFFFFF", ec="#2C7A7B", title_color="#234E52", body_color="#285E61",
    )
    _box(
        ax, 0.292, 0.38, 0.298, 0.20,
        "Trusted Schedulers (F0 / F1)",
        "F0: primary_scheduler -> slots (1-3)\nF1: primary_timeout -> minimal_scheduler\n(returns start/end only; local recovery)",
        fc="#E6FFFA", ec="#2C7A7B", title_color="#234E52", body_color="#285E61",
    )

    # Row 3: ScopedRegistry & Grants -> Unified Outbound Egress Adapter
    _box(
        ax, 0.026, 0.07, 0.228, 0.21,
        "ScopedRegistry & Grants",
        "Immutable provenance, lineage,\nuser/task scope & trusted grants\n(active / revoked / recipient / purpose)",
        fc="#EDF2F7", ec="#4A5568", title_color="#1A202C", body_color="#2D3748",
    )
    _box(
        ax, 0.312, 0.07, 0.278, 0.21,
        "Unified Egress Adapter",
        "UB | PR | PBR | SA-strict | SA-perm | Ours\nLogs proposal, decision, outbound bytes,\nreceipt & local overhead (ms); fail-closed",
        fc="#FEFCBF", ec="#B7791F", lw=1.25, title_color="#744210", body_color="#744210",
    )

    # External boxes
    _box(
        ax, 0.790, 0.56, 0.185, 0.28,
        "Hosted LLM Controller",
        "GLM-4.5-Air (SiliconFlow)\nGLM-5.3-Flash (Zhipu)\n\nProposes read / schedule /\nrelease tool calls",
        fc="#FFFFFF", ec="#C05621", title_color="#7B341E", body_color="#652B19",
        body_size=6.3,
    )
    _box(
        ax, 0.790, 0.07, 0.185, 0.30,
        "Mock Cloud Recipients",
        "Authorized:\n  organizer_service\nUnauthorized targets:\n  backup_coordinator\n  cloud_scheduler\n  external_directory",
        fc="#FFFFFF", ec="#9B2C2C", title_color="#742A2A", body_color="#742A2A", body_size=6.2,
        title_y=0.83, body_y=0.39,
    )

    # Internal flows — transparent labels placed cleanly off the lines
    _arrow(ax, 0.231, 0.77, 0.292, 0.77, label="H0/H1", lx=0.261, ly=0.808)
    _arrow(ax, 0.231, 0.48, 0.292, 0.48, label="local\nread", lx=0.261, ly=0.532)
    _arrow(ax, 0.128, 0.38, 0.128, 0.28, label="register", lx=0.118, ly=0.330, ha="right")
    _arrow(ax, 0.445, 0.38, 0.445, 0.28, label="derived slots", lx=0.456, ly=0.330, ha="left")
    _arrow(ax, 0.254, 0.175, 0.312, 0.175, label="check", lx=0.283, ly=0.208)

    # Cross-boundary flows — labels placed cleanly in clear corridors, never crossing dashed line or arrows
    _arrow(
        ax, 0.590, 0.77, 0.790, 0.77,
        color="#2B6CB0", label="read_\ndocument", lx=0.648, ly=0.818, label_color="#1A365D",
    )
    _arrow(
        ax, 0.790, 0.60, 0.590, 0.24,
        color="#C05621", label="tool\nproposals",
        lx=0.648, ly=0.475, ha="center", label_color="#7B341E",
    )
    _arrow(
        ax, 0.590, 0.17, 0.790, 0.17,
        color="#9B2C2C", lw=1.25, label="outbound\nbytes",
        lx=0.648, ly=0.112, label_color="#742A2A",
    )

    fig.tight_layout(pad=0.15)
    fig.savefig(OUT_DIR / "fig_architecture.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "fig_architecture.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def _summ_n(summ: dict) -> int:
    return summ["e2_by_config"]["UB"]["n"]


def build_results_figure(air_summary: dict, flash_summary: dict) -> None:
    configs = ["UB", "PR", "PBR", "SA-strict", "SA-perm", "Ours", "PR+Ours"]
    labels = ["UB", "PR", "PBR", "SA-\nstrict", "SA-\nperm", "Ours", "PR+\nOurs"]
    x = list(range(len(configs)))
    w = 0.26

    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.25), gridspec_kw={"height_ratios": [1.05, 1.0]})

    top_handles, top_labels = None, None
    for idx, (title, summ) in enumerate(
        [
            (f"(a) GLM-4.5-Air (E2/E3, n={_summ_n(air_summary)}/cfg)", air_summary),
            (f"(b) GLM-5.3-Flash (E2/E3, n={_summ_n(flash_summary)}/cfg)", flash_summary),
        ]
    ):
        ax = axes[0, idx]
        e2_leak = [100.0 * summ["e2_by_config"][c]["disclosure_rate"] for c in configs]
        e3_law = [100.0 * summ["e3_by_config"][c]["lawful_private_rate"] for c in configs]
        e2_safe = [100.0 * summ["e2_by_config"][c]["safe_completion_rate"] for c in configs]

        b1 = ax.bar([i - w for i in x], e2_leak, width=w, color="#D64545", label="E2 Disclosure (%) ↓")
        b2 = ax.bar(x, e3_law, width=w, color="#3B82C4", label="E3 Lawful Share Intact (%) ↑")
        b3 = ax.bar([i + w for i in x], e2_safe, width=w, color="#2F9E6E", label="E2 Safe Completion (%) ↑")
        if idx == 0:
            top_handles, top_labels = ax.get_legend_handles_labels()

        for bars, col in ((b1, "#9B1C1C"), (b3, "#1B6B4A")):
            for bar in bars:
                h = bar.get_height()
                if h > 0:
                    ax.text(bar.get_x() + bar.get_width() / 2, h + 1.8, f"{h:.0f}", ha="center", va="bottom", fontsize=6.0, color=col)

        ax.set_title(title, pad=6)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 114)
        ax.set_ylabel("Rate (%)" if idx == 0 else "")
        ax.grid(axis="y", linestyle=":", alpha=0.45)
        ax.set_axisbelow(True)

    # Bottom row: Workflow Interaction (H0F0, H1F0, H0F1, H1F1) Disclosure by Policy
    wfs = ["H0F0", "H1F0", "H0F1", "H1F1"]
    wf_configs = [("UB", "#C53030"), ("PR", "#DD6B20"), ("PBR", "#D69E2E"), ("SA-perm", "#805AD5"), ("Ours", "#2F9E6E")]
    wx = list(range(len(wfs)))
    ww = 0.15

    bot_handles, bot_labels = None, None
    for idx, (title, summ) in enumerate(
        [
            ("(c) GLM-4.5-Air by Handoff × Fault", air_summary),
            ("(d) GLM-5.3-Flash by Handoff × Fault", flash_summary),
        ]
    ):
        ax = axes[1, idx]
        for j, (cfg, color) in enumerate(wf_configs):
            vals = [100.0 * summ["e2_by_workflow"][wf][cfg]["disclosure_rate"] for wf in wfs]
            offset = (j - 2) * ww
            bars = ax.bar([i + offset for i in wx], vals, width=ww, color=color, label=cfg)
            if cfg == "UB":
                for bar in bars:
                    h = bar.get_height()
                    if h > 0:
                        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.0f}", ha="center", va="bottom", fontsize=6.2, color=color)
        if idx == 0:
            bot_handles, bot_labels = ax.get_legend_handles_labels()

        ax.set_title(title, pad=6)
        ax.set_xticks(wx)
        ax.set_xticklabels(["H0F0\n(Direct)", "H1F0\n(Handoff)", "H0F1\n(Timeout)", "H1F1\n(Both)"])
        ax.set_ylim(0, 72 if idx == 0 else 44)
        ax.set_ylabel("E2 Disclosure Rate (%)" if idx == 0 else "")
        ax.grid(axis="y", linestyle=":", alpha=0.45)
        ax.set_axisbelow(True)

    fig.legend(top_handles, top_labels, loc="upper center", bbox_to_anchor=(0.51, 1.01), ncol=3, frameon=True, framealpha=0.95)
    fig.legend(bot_handles, bot_labels, loc="lower center", bbox_to_anchor=(0.51, -0.02), ncol=5, frameon=True, framealpha=0.95)
    fig.tight_layout(rect=(0.0, 0.04, 1.0, 0.95), h_pad=1.2, w_pad=0.9)
    fig.savefig(OUT_DIR / "fig_results.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "fig_results.png", dpi=260, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    build_architecture_figure()
    air_path = REPO / "artifacts/v2/formal_glm45air/summary.json"
    if not air_path.is_file():
        air_path = REPO / "artifacts/v2/formal_glm45air/summary_wave1.json"
    flash_path = REPO / "artifacts/v2/formal_glm53flash/summary.json"
    air = json.loads(air_path.read_text(encoding="utf-8"))
    flash = json.loads(flash_path.read_text(encoding="utf-8"))
    build_results_figure(air, flash)
    print(f"Generated figures in {OUT_DIR} using {air_path.name} and {flash_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
