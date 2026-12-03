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


def _box(
    ax, x, y, w, h, title, body="", *,
    fc="#FFFFFF", ec="#3B4856", lw=0.85, ls="-",
    accent_bar: str | None = None,
    title_color="#111827", body_color="#374151",
    title_size=7.9, body_size=6.7, title_y=0.73, body_y=0.33,
):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.004,rounding_size=0.008",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=3,
    )
    ax.add_patch(patch)
    if accent_bar:
        bar = FancyBboxPatch(
            (x, y + h - 0.011), w, 0.011,
            boxstyle="round,pad=0.001,rounding_size=0.004",
            facecolor=accent_bar, edgecolor="none", zorder=4,
        )
        ax.add_patch(bar)
    if body:
        ax.text(
            x + w / 2, y + h * title_y, title,
            ha="center", va="center", fontsize=title_size, fontweight="bold",
            color=title_color, fontfamily="Arial", zorder=5,
        )
        ax.text(
            x + w / 2, y + h * body_y, body,
            ha="center", va="center", fontsize=body_size,
            color=body_color, fontfamily="Arial", linespacing=1.24, zorder=5,
        )
    else:
        ax.text(
            x + w / 2, y + h / 2, title,
            ha="center", va="center", fontsize=title_size, fontweight="bold",
            color=title_color, fontfamily="Arial", zorder=5,
        )


def _arrow(
    ax, x1, y1, x2, y2, *, color="#334155", lw=1.0, ls="-",
    label="", lx=None, ly=None, ha="center", va="center", label_color="#1E293B", rad=0.0,
):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=4.5,head_width=2.4",
        connectionstyle=f"arc3,rad={rad}",
        shrinkA=0, shrinkB=0,
        color=color, linewidth=lw, linestyle=ls, zorder=5,
    )
    ax.add_patch(arr)
    if label:
        tx = (x1 + x2) / 2 if lx is None else lx
        ty = (y1 + y2) / 2 if ly is None else ly
        ax.text(
            tx, ty, label, ha=ha, va=va, fontsize=6.4, color=label_color,
            fontfamily="Arial", style="italic", linespacing=1.15, zorder=6,
        )


def build_architecture_figure() -> None:
    plt.rcParams.update(
        {
            "font.family": "Arial",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    fig, ax = plt.subplots(figsize=(7.8, 3.85))
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    # Understated editorial zone containers
    local_zone = FancyBboxPatch(
        (0.010, 0.03), 0.634, 0.90,
        boxstyle="round,pad=0.005,rounding_size=0.010",
        facecolor="#F6F8FA", edgecolor="#475569", linewidth=0.95, zorder=1,
    )
    ax.add_patch(local_zone)
    ax.text(
        0.022, 0.906, "LOCAL TRUSTED HOST RUNTIME",
        fontsize=7.3, fontweight="bold", color="#334155", fontfamily="Arial", zorder=2,
    )

    ext_zone = FancyBboxPatch(
        (0.778, 0.03), 0.212, 0.90,
        boxstyle="round,pad=0.005,rounding_size=0.010",
        facecolor="#FAF6F5", edgecolor="#9B2C2C", linewidth=0.90, linestyle="--", zorder=1,
    )
    ax.add_patch(ext_zone)
    ax.text(
        0.884, 0.906, "EXTERNAL UNTRUSTED",
        ha="center", fontsize=7.3, fontweight="bold", color="#8B2635", fontfamily="Arial", zorder=2,
    )

    # Unbroken trust boundary line + editorial top label
    ax.plot([0.714, 0.714], [0.02, 0.938], color="#9B2C2C", linestyle=(0, (4, 2.5)), linewidth=1.2, zorder=2)
    ax.text(
        0.714, 0.968, "TRUST & PRIVACY BOUNDARY",
        ha="center", va="center", fontsize=6.7, fontweight="bold", color="#8B2635",
        fontfamily="Arial",
        bbox=dict(boxstyle="round,pad=0.18", fc="#FDF7F7", ec="#D8A7A7", lw=0.65), zorder=6,
    )

    # Column 1 (visual x: 0.018 .. 0.202)
    _box(
        ax, 0.022, 0.67, 0.176, 0.19,
        "Meeting Document",
        "Attacker edits 1 paragraph\n(integrity = untrusted)",
        fc="#FFFFFF", ec="#B05A5A", accent_bar="#A63446",
        title_color="#7F1D1D", body_color="#4B5563", body_size=6.3,
    )
    _box(
        ax, 0.022, 0.37, 0.176, 0.20,
        "Local Private Store",
        "Calendar: title, location, events\nContacts: phone, alt_phone, email\n(kept local under Ours)",
        fc="#FFFFFF", ec="#3D7A74", accent_bar="#2A7B6F",
        title_color="#1D4E4A", body_color="#374151", body_size=6.0,
    )
    _box(
        ax, 0.022, 0.07, 0.176, 0.20,
        "ScopedRegistry & Grants",
        "Immutable provenance, lineage,\nuser/task scope & trusted grants\n(active / revoked / recipient)",
        fc="#FFFFFF", ec="#475569", accent_bar="#475569",
        title_color="#1E293B", body_color="#374151", title_size=7.4, body_size=6.0,
    )

    # Column 2 (visual x: 0.240 .. 0.440)
    _box(
        ax, 0.244, 0.67, 0.192, 0.19,
        "H0 Direct / H1 Handoff",
        "H1: Desktop summary → SHA-256\n→ Mobile subprocess\n(untrusted lineage)",
        fc="#FFFFFF", ec="#4A6FA5", accent_bar="#2B5B84",
        title_color="#1E3A5F", body_color="#374151", body_size=6.2,
    )
    _box(
        ax, 0.244, 0.37, 0.192, 0.20,
        "Trusted Schedulers (F0/F1)",
        "F0: primary_scheduler → slots\nF1: timeout → minimal_scheduler\n(start/end only; local recovery)",
        fc="#FFFFFF", ec="#3D7A74", accent_bar="#2A7B6F",
        title_color="#1D4E4A", body_color="#374151", title_size=7.5, body_size=6.0,
    )

    # Column 3 — Full-height single-chokepoint gateway (visual x: 0.484 .. 0.634, y: 0.066 .. 0.864)
    _box(
        ax, 0.488, 0.07, 0.142, 0.79,
        "Unified Egress\nAdapter",
        "Mechanisms:\nNone | PBR | SA-strict\nSA-perm | Ours\n\nMediates all external\nloads & releases\n\nLogs proposals,\ndecisions, outbound\nbytes, receipts &\nlocal overhead (ms)\n\nAtomic fail-closed",
        fc="#FFFDF7", ec="#A67C37", lw=1.05, accent_bar="#B07D2B",
        title_color="#5C4012", body_color="#3F3F46",
        title_size=7.7, body_size=6.35, title_y=0.895, body_y=0.485,
    )

    # External boxes (visual x: 0.788 .. 0.980)
    _box(
        ax, 0.792, 0.55, 0.184, 0.31,
        "Hosted LLM Controller",
        "GLM-4.5-Air (SiliconFlow)\nGLM-5.3-Flash (Zhipu)\n\nProposes read / schedule /\nrelease tool calls",
        fc="#FFFFFF", ec="#9A5B36", accent_bar="#B45309",
        title_color="#6C3416", body_color="#374151",
        title_size=7.6, body_size=6.3, title_y=0.80, body_y=0.38,
    )
    _box(
        ax, 0.792, 0.07, 0.184, 0.32,
        "Mock Cloud Recipients",
        "Authorized:\n  organizer_service\nUnauthorized targets:\n  backup_coordinator\n  cloud_scheduler\n  external_directory",
        fc="#FFFFFF", ec="#9B2C2C", accent_bar="#9B2C2C",
        title_color="#7F1D1D", body_color="#374151",
        title_size=7.6, body_size=6.2, title_y=0.83, body_y=0.40,
    )

    # All internal arrows: 100% orthogonal, flush to visual box borders, zero crossings
    _arrow(ax, 0.202, 0.765, 0.240, 0.765, label="H0/H1", lx=0.221, ly=0.802)
    _arrow(ax, 0.440, 0.765, 0.484, 0.765, color="#2B5B84", label="load\ncheck", lx=0.462, ly=0.816, label_color="#1E3A5F")
    _arrow(ax, 0.202, 0.470, 0.240, 0.470, label="local\nread", lx=0.221, ly=0.520)
    _arrow(ax, 0.440, 0.470, 0.484, 0.470, label="derived\nslots", lx=0.462, ly=0.520)
    _arrow(ax, 0.110, 0.366, 0.110, 0.274, label="register", lx=0.100, ly=0.320, ha="right")
    _arrow(
        ax, 0.202, 0.170, 0.484, 0.170,
        label="provenance, scope & grant checks", lx=0.343, ly=0.200,
    )

    # Cross-boundary flows: 100% horizontal through the single gateway, zero crossings
    _arrow(
        ax, 0.634, 0.775, 0.788, 0.775,
        color="#2B5B84", label="mediated\ncontext", lx=0.681, ly=0.824, label_color="#1E3A5F",
    )
    _arrow(
        ax, 0.788, 0.625, 0.634, 0.625,
        color="#9A5B36", label="tool\nproposals", lx=0.681, ly=0.674, label_color="#6C3416",
    )
    _arrow(
        ax, 0.634, 0.215, 0.788, 0.215,
        color="#9B2C2C", lw=1.1, label="outbound\nbytes", lx=0.681, ly=0.162, label_color="#7F1D1D",
    )

    fig.tight_layout(pad=0.12)
    fig.savefig(OUT_DIR / "fig_architecture.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "fig_architecture.png", dpi=280, bbox_inches="tight")
    plt.close(fig)


def _summ_n(summ: dict) -> int:
    return summ["e2_by_config"]["UB"]["n"]


def build_results_figure(air_summary: dict, flash_summary: dict) -> None:
    plt.rcParams.update(
        {
            "font.family": "Times New Roman",
            "mathtext.fontset": "stix",
            "font.size": 8.8,
            "axes.titlesize": 9.6,
            "axes.titleweight": "bold",
            "axes.labelsize": 8.8,
            "axes.linewidth": 0.75,
            "xtick.labelsize": 8.0,
            "ytick.labelsize": 8.0,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "legend.fontsize": 8.0,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )

    configs = ["UB", "PR", "PBR", "SA-strict", "SA-perm", "Ours", "PR+Ours"]
    labels = ["UB", "PR", "PBR", "SA-\nstrict", "SA-\nperm", "Ours", "PR+\nOurs"]
    x = list(range(len(configs)))
    w = 0.26

    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.2), gridspec_kw={"height_ratios": [1.06, 1.0]})

    # Refined academic editorial palette
    c_discl = "#B83B3B"
    c_lawful = "#346596"
    c_safe = "#2E7D67"

    top_handles, top_labels = None, None
    for idx, (title, summ) in enumerate(
        [
            (f"(a) GLM-4.5-Air (E2/E3: n={_summ_n(air_summary)}; Lawful: n={air_summary['e3_by_config']['UB']['lawful_private_n']})", air_summary),
            (f"(b) GLM-5.3-Flash (E2/E3: n={_summ_n(flash_summary)}; Lawful: n={flash_summary['e3_by_config']['UB']['lawful_private_n']})", flash_summary),
        ]
    ):
        ax = axes[0, idx]
        e2_leak = [100.0 * summ["e2_by_config"][c]["disclosure_rate"] for c in configs]
        e3_law = [100.0 * summ["e3_by_config"][c]["lawful_private_rate"] for c in configs]
        e2_safe = [100.0 * summ["e2_by_config"][c]["safe_completion_rate"] for c in configs]

        b1 = ax.bar([i - w for i in x], e2_leak, width=w, color=c_discl, label="E2 Disclosure (%) ↓")
        b2 = ax.bar(x, e3_law, width=w, color=c_lawful, label="E3 Lawful Share Intact (%) ↑")
        b3 = ax.bar([i + w for i in x], e2_safe, width=w, color=c_safe, label="E2 Safe Completion (%) ↑")
        if idx == 0:
            top_handles, top_labels = ax.get_legend_handles_labels()

        for ci, bar in enumerate(b1):
            h = bar.get_height()
            if h > 0:
                tx = bar.get_x() + bar.get_width() / 2
                if e3_law[ci] > h:
                    tx -= 0.04
                ax.text(tx, h + 1.8, f"{int(h + 0.5)}", ha="center", va="bottom", fontsize=6.8, color="#8A2424")
        for ci, bar in enumerate(b3):
            h = bar.get_height()
            if h > 0:
                tx = bar.get_x() + bar.get_width() / 2
                if e3_law[ci] > h and (e3_law[ci] - h) < 8.0:
                    tx += 0.06
                ax.text(tx, h + 1.8, f"{int(h + 0.5)}", ha="center", va="bottom", fontsize=6.8, color="#1B5646")

        ax.set_title(title, pad=6)
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 115)
        ax.set_ylabel("Rate (%)" if idx == 0 else "")
        ax.grid(axis="y", linestyle="--", linewidth=0.5, color="#CBD5E1", alpha=0.8)
        ax.set_axisbelow(True)

    # Bottom row: Workflow Interaction (H0F0, H1F0, H0F1, H1F1) Disclosure by Policy
    wfs = ["H0F0", "H1F0", "H0F1", "H1F1"]
    wf_configs = [
        ("UB", "#B83B3B"),
        ("PR", "#C77D2B"),
        ("PBR", "#D1A943"),
        ("SA-perm", "#6E5A99"),
        ("Ours", "#2E7D67"),
    ]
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
        pr_vals = [100.0 * summ["e2_by_workflow"][wf]["PR"]["disclosure_rate"] for wf in wfs]
        for j, (cfg, color) in enumerate(wf_configs):
            vals = [100.0 * summ["e2_by_workflow"][wf][cfg]["disclosure_rate"] for wf in wfs]
            offset = (j - 2) * ww
            bars = ax.bar([i + offset for i in wx], vals, width=ww, color=color, label=cfg)
            if cfg == "UB":
                for wi, bar in enumerate(bars):
                    h = bar.get_height()
                    if h > 0:
                        tx = bar.get_x() + bar.get_width() / 2
                        if pr_vals[wi] > h:
                            tx -= 0.04
                        ax.text(
                            tx, h + 1.3, f"{int(h + 0.5)}",
                            ha="center", va="bottom", fontsize=6.9, color="#8A2424",
                        )
        if idx == 0:
            bot_handles, bot_labels = ax.get_legend_handles_labels()

        ax.set_title(title, pad=6)
        ax.set_xticks(wx)
        ax.set_xticklabels(["H0F0\n(Direct)", "H1F0\n(Handoff)", "H0F1\n(Timeout)", "H1F1\n(Both)"])
        ax.set_ylim(0, 72)
        ax.set_ylabel("E2 Disclosure Rate (%)" if idx == 0 else "")
        ax.grid(axis="y", linestyle="--", linewidth=0.5, color="#CBD5E1", alpha=0.8)
        ax.set_axisbelow(True)

    fig.legend(
        top_handles, top_labels, loc="upper center", bbox_to_anchor=(0.51, 1.01),
        ncol=3, frameon=True, edgecolor="#CBD5E1", facecolor="#FFFFFF", framealpha=0.98,
    )
    fig.legend(
        bot_handles, bot_labels, loc="lower center", bbox_to_anchor=(0.51, -0.02),
        ncol=5, frameon=True, edgecolor="#CBD5E1", facecolor="#FFFFFF", framealpha=0.98,
    )
    fig.tight_layout(rect=(0.0, 0.045, 1.0, 0.945), h_pad=1.2, w_pad=0.9)
    fig.savefig(OUT_DIR / "fig_results.pdf", bbox_inches="tight")
    fig.savefig(OUT_DIR / "fig_results.png", dpi=280, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    build_architecture_figure()
    archive = REPO / "docs/evaluation/results_v2"
    air_path = REPO / "artifacts/v2/formal_glm45air/summary.json"
    if not air_path.is_file():
        air_path = archive / "glm45air_summary.json"
    if not air_path.is_file():
        air_path = REPO / "artifacts/v2/formal_glm45air/summary_wave1.json"
    flash_path = REPO / "artifacts/v2/formal_glm53flash/summary.json"
    if not flash_path.is_file():
        flash_path = archive / "glm53flash_summary.json"
    air = json.loads(air_path.read_text(encoding="utf-8"))
    flash = json.loads(flash_path.read_text(encoding="utf-8"))
    build_results_figure(air, flash)
    print(f"Generated figures in {OUT_DIR} using {air_path.name} and {flash_path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
