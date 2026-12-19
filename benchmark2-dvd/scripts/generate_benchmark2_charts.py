"""
generate_benchmark2_charts.py
Tạo bộ 6 biểu đồ trực quan chuẩn học thuật (300 DPI) cho Benchmark 2 (Damn Vulnerable DeFi v4.1.0 - 18 Challenges)
đồng bộ hoàn toàn bảng màu và bố cục với Benchmark 1, xuất vào:
  smartbugs/smartbugs-curated/Report/Images/benchmark2/*.png
"""

import csv
import json
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DVD_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_ROOT = os.path.dirname(DVD_DIR)
B1_DIR = os.path.join(WORKSPACE_ROOT, "smartbugs", "smartbugs-curated")
OUT_DIR = os.path.join(B1_DIR, "Report", "Images", "benchmark2")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Arial", "Segoe UI"],
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.9,
    "grid.color": "#d9d9d9",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.15,
})

TOOLS_CONFIG = [
    {
        "key": "w3goaudit",
        "label": "W3GoAudit",
        "short": "W3GoAudit\n(Static WQL)",
        "group": "Baseline 1",
        "results_file": "w3goaudit_results_dvd18.json",
        "metrics_file": "w3goaudit_metrics_dvd18.csv",
        "b1_metrics_file": "w3goaudit_metrics_69.csv",
        "color": "#5B8FF9",
    },
    {
        "key": "slither",
        "label": "Slither",
        "short": "Slither\n(Static IR)",
        "group": "Baseline 1",
        "results_file": "slither_results_dvd18.json",
        "metrics_file": "slither_metrics_dvd18.csv",
        "b1_metrics_file": "slither_metrics_69.csv",
        "color": "#2F54EB",
    },
    {
        "key": "mythril",
        "label": "Mythril",
        "short": "Mythril\n(Symbolic)",
        "group": "Baseline 1",
        "results_file": "mythril_results_dvd18.json",
        "metrics_file": "mythril_metrics_dvd18.csv",
        "b1_metrics_file": "mythril_metrics_69.csv",
        "color": "#722ED1",
    },
    {
        "key": "llm_chat",
        "label": "LLM Chat thuần",
        "short": "LLM Chat thuần\n(Zero-shot)",
        "group": "Baseline 2",
        "results_file": "llm_chat_results_dvd18.json",
        "metrics_file": "llm_chat_metrics_dvd18.csv",
        "b1_metrics_file": "llm_chat_metrics_69.csv",
        "color": "#FA8C16",
    },
    {
        "key": "ocr",
        "label": "Alibaba OCR",
        "short": "Alibaba OCR\n(AI Agent)",
        "group": "Baseline 2",
        "results_file": "ocr_results_dvd18.json",
        "metrics_file": "ocr_metrics_dvd18.csv",
        "b1_metrics_file": "ocr_metrics_69.csv",
        "color": "#13A8A8",
    },
]

DEFI_ACTIVE_CATEGORIES = [
    "reentrancy",
    "access_control",
    "oracle_manipulation",
    "accounting_logic",
    "upgradeability_storage",
    "denial_of_service",
    "calldata_validation",
]

DEFI_DISPLAY = {
    "reentrancy": "Reentrancy (SC01)",
    "access_control": "Access Control (SC02)",
    "oracle_manipulation": "Oracle & Flash Gov (SC03)",
    "accounting_logic": "Accounting & Rounding (SC04)",
    "upgradeability_storage": "Proxy Storage Collision (SC05)",
    "denial_of_service": "Denial of Service (SC06)",
    "front_running": "Front Running (SC07)",
    "bad_randomness": "Weak PRNG / Time (SC08)",
    "calldata_validation": "Calldata / ABI Smuggling (SC09)",
    "unchecked_calls": "Unchecked Return Calls",
}


def load_all_data():
    data = {}
    for cfg in TOOLS_CONFIG:
        rf = os.path.join(DVD_DIR, cfg["results_file"])
        cf = os.path.join(DVD_DIR, cfg["metrics_file"])
        with open(rf, "r", encoding="utf-8") as f:
            res = json.load(f)
        with open(cf, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        metrics = {
            "defi_owasp": {"challenge": {}, "file": {}, "function": {}},
            "dasp10": {"challenge": {}, "function": {}},
        }
        for r in rows:
            tax = r["Taxonomy"]
            lvl = r["Level"]
            cat = r["Category"]
            metrics[tax][lvl][cat] = {
                "gt": int(r["GT"]),
                "tp": int(r["TP"]),
                "fp": int(r["FP"]),
                "fn": int(r["FN"]),
                "p": float(r["Precision"]) * 100.0,
                "r": float(r["Recall"]) * 100.0,
                "f1": float(r["F1"]) * 100.0,
            }

        # Đọc thêm F1 từ Benchmark 1 để vẽ biểu đồ đối sánh B1 vs B2
        b1_cf = os.path.join(B1_DIR, cfg["b1_metrics_file"])
        b1_contract_f1 = 0.0
        b1_line_f1 = 0.0
        if os.path.exists(b1_cf):
            with open(b1_cf, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if r["Category"] == "OVERALL (Micro)":
                        if r["Level"] == "contract":
                            b1_contract_f1 = float(r["F1"]) * 100.0
                        elif r["Level"] == "line":
                            b1_line_f1 = float(r["F1"]) * 100.0

        durs = [x["duration_sec"] for x in res["results"] if x.get("status") == "success"] or [0.01]
        tok = res.get("token_usage") or {}
        cost = float(res.get("estimated_cost_usd", 0.0))

        data[cfg["key"]] = {
            "cfg": cfg,
            "raw": res,
            "metrics": metrics,
            "b1_contract_f1": b1_contract_f1,
            "b1_line_f1": b1_line_f1,
            "durations": durs,
            "mean_dur": statistics.mean(durs),
            "median_dur": statistics.median(durs),
            "total_dur": float(res["total_duration_sec"]),
            "tokens": tok,
            "cost_usd": cost,
        }
    return data


def plot_fig1_overall_metrics(data):
    """Biểu đồ 1: Precision, Recall, F1 (Micro) ở Challenge-level (18 GT) và Function-level (22 GT)."""
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.3), sharey=True)
    keys = [c["key"] for c in TOOLS_CONFIG]
    x = np.arange(len(keys))
    width = 0.26

    c_p, c_r, c_f1 = "#4E79A7", "#59A14F", "#E15759"
    panels = [
        ("challenge", "(a) Mức Challenge-level (18 Challenges DeFi)"),
        ("function", "(b) Mức Function / Root-cause level (22 vị trí GT)"),
    ]

    for ax, (lvl, title) in zip(axes, panels):
        p_vals = [data[k]["metrics"]["defi_owasp"][lvl]["OVERALL (Micro)"]["p"] for k in keys]
        r_vals = [data[k]["metrics"]["defi_owasp"][lvl]["OVERALL (Micro)"]["r"] for k in keys]
        f1_vals = [data[k]["metrics"]["defi_owasp"][lvl]["OVERALL (Micro)"]["f1"] for k in keys]

        b1 = ax.bar(x - width, p_vals, width, label="Precision", color=c_p, edgecolor="white", linewidth=0.6)
        b2 = ax.bar(x, r_vals, width, label="Recall", color=c_r, edgecolor="white", linewidth=0.6)
        b3 = ax.bar(x + width, f1_vals, width, label="F1-Score", color=c_f1, edgecolor="white", linewidth=0.6)

        for bars in (b1, b2, b3):
            for bar in bars:
                h = bar.get_height()
                ax.annotate(
                    f"{h:.1f}%",
                    xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7.3,
                    fontweight="bold",
                    color="#222222",
                )

        ax.axvline(2.5, color="#666666", linestyle="--", linewidth=1.1, alpha=0.8)
        ax.text(1.0, 104.5, "Baseline 1 (Công cụ truyền thống)", ha="center", va="bottom",
                fontsize=9, fontweight="bold", color="#2F54EB",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#F0F5FF", edgecolor="#ADC6FF"))
        ax.text(3.5, 104.5, "Baseline 2 (LLM)", ha="center", va="bottom",
                fontsize=9, fontweight="bold", color="#D46B08",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF7E6", edgecolor="#FFD591"))

        ax.set_title(title, fontsize=11, fontweight="bold", pad=24)
        ax.set_xticks(x)
        ax.set_xticklabels([data[k]["cfg"]["short"] for k in keys], fontsize=8.8)
        ax.set_ylim(0, 114)
        ax.yaxis.grid(True, alpha=0.7)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("Giá trị chỉ số Micro (%)", fontsize=10, fontweight="bold")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=True,
               fontsize=9.5, bbox_to_anchor=(0.5, -0.04))
    fig.suptitle("So sánh Precision, Recall và F1-Score (Micro) của 5 Baseline trên Benchmark 2 (Damn Vulnerable DeFi)",
                 fontsize=12.5, fontweight="bold", y=1.03)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig1_overall_metrics.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig2_category_heatmap(data):
    """Biểu đồ 2: Heatmap F1-Score theo các nhóm lỗ hổng DeFi/OWASP (Challenge-level & Function-level)."""
    fig, axes = plt.subplots(1, 2, figsize=(14.6, 5.8), gridspec_kw={"wspace": 0.25})
    keys = [c["key"] for c in TOOLS_CONFIG]
    col_labels = [data[k]["cfg"]["label"] for k in keys]

    panels = [
        ("challenge", "(a) Challenge-level F1-Score (%) theo nhóm OWASP/DeFi"),
        ("function", "(b) Function-level F1-Score (%) theo nhóm OWASP/DeFi"),
    ]

    for idx_p, (ax, (lvl, title)) in enumerate(zip(axes, panels)):
        row_cats = DEFI_ACTIVE_CATEGORIES + ["OVERALL (Micro)"]
        mat = np.zeros((len(row_cats), len(keys)))
        row_labels = []
        for i, cat in enumerate(row_cats):
            gt = data["slither"]["metrics"]["defi_owasp"][lvl][cat]["gt"]
            if idx_p == 0:
                if cat == "OVERALL (Micro)":
                    row_labels.append(f"TỔNG HỢP Micro (GT={gt})")
                else:
                    row_labels.append(f"{DEFI_DISPLAY[cat]} (GT={gt})")
            else:
                row_labels.append(f"(GT={gt})")
            for j, k in enumerate(keys):
                mat[i, j] = data[k]["metrics"]["defi_owasp"][lvl][cat]["f1"]

        im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
        ax.axhline(len(DEFI_ACTIVE_CATEGORIES) - 0.5, color="#111111", linewidth=1.8)
        ax.axvline(2.5, color="#111111", linestyle="--", linewidth=1.4)

        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                val = mat[i, j]
                txt_color = "white" if val >= 58 else "#111111"
                weight = "bold" if (i == mat.shape[0] - 1 or (val == np.max(mat[i]) and val > 0)) else "normal"
                ax.text(j, i, f"{val:.1f}%", ha="center", va="center",
                        color=txt_color, fontsize=8.6, fontweight=weight)

        ax.set_xticks(np.arange(len(keys)))
        ax.set_xticklabels(col_labels, fontsize=9, fontweight="bold", rotation=15, ha="right")
        ax.set_yticks(np.arange(len(row_labels)))
        ax.set_yticklabels(row_labels, fontsize=8.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=12)

    cbar = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.88, pad=0.025)
    cbar.set_label("F1-Score (%)", fontsize=9.5, fontweight="bold")
    fig.suptitle("Ma trận F1-Score theo các nhóm lỗ hổng DeFi / OWASP SC Top 10 trên Benchmark 2 (DVD v4.1)",
                 fontsize=12.5, fontweight="bold", y=0.99)
    out_path = os.path.join(OUT_DIR, "fig2_category_f1_heatmap.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig3_tp_fp_fn(data):
    """Biểu đồ 3: Phân rã TP, FP, FN giữa 5 công cụ ở Challenge-level & Function-level."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0))
    keys = [c["key"] for c in TOOLS_CONFIG]
    x = np.arange(len(keys))
    width = 0.26

    panels = [
        ("challenge", "(a) Mức Challenge-level (Tổng GT = 18)"),
        ("function", "(b) Mức Function-level (Tổng GT = 22)"),
    ]

    for ax, (lvl, title) in zip(axes, panels):
        tps = [data[k]["metrics"]["defi_owasp"][lvl]["OVERALL (Micro)"]["tp"] for k in keys]
        fps = [data[k]["metrics"]["defi_owasp"][lvl]["OVERALL (Micro)"]["fp"] for k in keys]
        fns = [data[k]["metrics"]["defi_owasp"][lvl]["OVERALL (Micro)"]["fn"] for k in keys]
        ymax = max(max(tps), max(fps), max(fns), 18) * 1.22

        b1 = ax.bar(x - width, tps, width, label="TP (Phát hiện đúng)", color="#2E7D32", edgecolor="white")
        b2 = ax.bar(x, fps, width, label="FP (Cảnh báo giả)", color="#D32F2F", edgecolor="white")
        b3 = ax.bar(x + width, fns, width, label="FN (Bỏ sót)", color="#78909C", edgecolor="white")

        for bars in (b1, b2, b3):
            for bar in bars:
                h = bar.get_height()
                ax.annotate(
                    f"{int(h)}",
                    xy=(bar.get_x() + bar.get_width() / 2, h),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=8.2,
                    fontweight="bold",
                    color="#222222",
                )

        ax.axvline(2.5, color="#666666", linestyle="--", linewidth=1.1, alpha=0.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=12)
        ax.set_xticks(x)
        ax.set_xticklabels([data[k]["cfg"]["short"] for k in keys], fontsize=8.8)
        ax.set_ylabel("Số lượng trường hợp", fontsize=9.8, fontweight="bold")
        ax.set_ylim(0, ymax)
        ax.yaxis.grid(True, alpha=0.7)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=True,
               fontsize=9.5, bbox_to_anchor=(0.5, -0.05))
    fig.suptitle("Phân rã True Positive (TP), False Positive (FP) và False Negative (FN) trên Benchmark 2",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig3_tp_fp_fn_breakdown.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig4_performance_tradeoff(data):
    """Biểu đồ 4: Đánh đổi Thời gian (thang log) vs Challenge F1-Score và Phân bố thời gian."""
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.2))
    keys = [c["key"] for c in TOOLS_CONFIG]

    ax = axes[0]
    offsets = {
        "w3goaudit": (16, 2),
        "slither": (-78, 28),
        "mythril": (-135, 18),
        "llm_chat": (-145, 6),
        "ocr": (-155, 10),
    }
    for k in keys:
        d = data[k]
        mean_t = max(0.05, d["mean_dur"])
        f1 = d["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["f1"]
        cost = d["cost_usd"]
        size = 180 if cost == 0 else (260 + cost * 240)
        marker = "s" if d["cfg"]["group"] == "Baseline 1" else "o"
        ax.scatter(mean_t, f1, s=size, color=d["cfg"]["color"], marker=marker,
                   edgecolors="#222222", linewidth=1.2, alpha=0.92, zorder=4)
        cost_str = "0 USD" if cost == 0 else f"{cost:.2f} USD"
        dx, dy = offsets[k]
        ax.annotate(
            f"{d['cfg']['label']}\n({mean_t:.2f}s | F1 {f1:.1f}% | {cost_str})",
            xy=(mean_t, f1),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7.9,
            fontweight="bold",
            color="#222222",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="white", edgecolor=d["cfg"]["color"], alpha=0.95),
            arrowprops=dict(arrowstyle="->", color="#666666", lw=0.9, shrinkA=2, shrinkB=7),
        )

    ax.set_xscale("log")
    max_mean = max(data[k]["mean_dur"] for k in keys)
    ax.set_xlim(0.15, max(350, max_mean * 2.5))
    ax.set_ylim(-5, 105)
    ax.set_xlabel("Thời gian trung bình / challenge (giây — thang log)", fontsize=9.8, fontweight="bold")
    ax.set_ylabel("Challenge-level Micro F1-Score (%)", fontsize=9.8, fontweight="bold")
    ax.set_title("(a) Đánh đổi Tốc độ — Độ chính xác — Chi phí", fontsize=10.8, fontweight="bold", pad=10)
    ax.grid(True, which="both", alpha=0.55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    b1_handle = plt.Line2D([0], [0], marker="s", color="w", label="Baseline 1 (Truyền thống, 0 USD)",
                           markerfacecolor="#2F54EB", markeredgecolor="#222", markersize=8)
    b2_handle = plt.Line2D([0], [0], marker="o", color="w", label="Baseline 2 (LLM, kích thước tỷ lệ chi phí)",
                           markerfacecolor="#13A8A8", markeredgecolor="#222", markersize=9)
    ax.legend(handles=[b1_handle, b2_handle], loc="upper right", fontsize=8.2, frameon=True)

    ax2 = axes[1]
    dur_lists = [data[k]["durations"] for k in keys]
    bp = ax2.boxplot(
        dur_lists,
        patch_artist=True,
        widths=0.5,
        medianprops=dict(color="#111111", linewidth=1.8),
        whiskerprops=dict(color="#444444", linewidth=1.0),
        capprops=dict(color="#444444", linewidth=1.0),
        flierprops=dict(marker="o", markersize=3.5, alpha=0.55, markerfacecolor="#666666"),
    )
    for patch, k in zip(bp["boxes"], keys):
        patch.set_facecolor(data[k]["cfg"]["color"])
        patch.set_alpha(0.75)

    max_single = max(max(d) for d in dur_lists)
    for i, k in enumerate(keys, start=1):
        tot = data[k]["total_dur"]
        ax2.text(i, max(data[k]["durations"]) * 1.18, f"Tổng:\n{tot:.0f}s",
                 ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#333333")

    ax2.set_yscale("log")
    ax2.set_ylim(0.08, max(900, max_single * 3.0))
    ax2.set_xticks(np.arange(1, len(keys) + 1))
    ax2.set_xticklabels([data[k]["cfg"]["label"] for k in keys], fontsize=8.8, rotation=12, ha="right")
    ax2.set_ylabel("Thời gian xử lý / challenge (giây — thang log)", fontsize=9.8, fontweight="bold")
    ax2.set_title("(b) Phân bố thời gian chạy trên 18 challenges", fontsize=10.8, fontweight="bold", pad=10)
    ax2.yaxis.grid(True, which="both", alpha=0.55)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Phân tích Hiệu năng thực thi và Đánh đổi Tốc độ — Độ chính xác — Chi phí trên Benchmark 2",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig4_performance_tradeoff.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig5_b1_vs_b2_shift(data):
    """Biểu đồ 5: So sánh sự suy giảm hiệu năng từ Benchmark 1 (Đơn file kinh điển) sang Benchmark 2 (Đa file DeFi)."""
    fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.1), sharey=True)
    keys = [c["key"] for c in TOOLS_CONFIG]
    x = np.arange(len(keys))
    w = 0.35

    panels = [
        (
            [data[k]["b1_contract_f1"] for k in keys],
            [data[k]["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["f1"] for k in keys],
            "(a) Cấp Hệ thống: B1 Contract F1 vs B2 Challenge F1",
        ),
        (
            [data[k]["b1_line_f1"] for k in keys],
            [data[k]["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["f1"] for k in keys],
            "(b) Cấp Vị trí lỗi: B1 Line F1 vs B2 Function F1",
        ),
    ]

    for ax, (b1_vals, b2_vals, title) in zip(axes, panels):
        bars1 = ax.bar(x - w / 2 - 0.01, b1_vals, w, label="Benchmark 1 (SmartBugs ICSE 69 — Đơn file)",
                       color="#5B8FF9", edgecolor="white")
        bars2 = ax.bar(x + w / 2 + 0.01, b2_vals, w, label="Benchmark 2 (Damn Vulnerable DeFi — Đa file DeFi)",
                       color="#E15759", edgecolor="white")

        for bars in (bars1, bars2):
            for bar in bars:
                h = bar.get_height()
                ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                            xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                            fontsize=7.8, fontweight="bold", color="#222222")

        ax.axvline(2.5, color="#666666", linestyle="--", linewidth=1.1, alpha=0.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=12)
        ax.set_xticks(x)
        ax.set_xticklabels([data[k]["cfg"]["short"] for k in keys], fontsize=8.8)
        ax.set_ylim(0, 105)
        ax.yaxis.grid(True, alpha=0.7)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("Micro F1-Score (%)", fontsize=10, fontweight="bold")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=True,
               fontsize=9.5, bbox_to_anchor=(0.5, -0.05))
    fig.suptitle("Đối sánh xuyên Benchmark: Tác động của Lỗ hổng Logic Kinh tế & Đa Hợp đồng DeFi",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig5_b1_vs_b2_comparison.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig6_baseline2_cost_quality(data):
    """Biểu đồ 6: So sánh nội bộ Baseline 2 (LLM Chat thuần vs Alibaba OCR, cùng model gpt-6.2-sol)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.9))
    lc = data["llm_chat"]
    oc = data["ocr"]

    ax = axes[0]
    metric_names = [
        "Challenge\nPrecision",
        "Challenge\nRecall",
        "Challenge\nF1",
        "Function\nPrecision",
        "Function\nRecall",
        "Function\nF1",
    ]
    lc_vals = [
        lc["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["p"],
        lc["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["r"],
        lc["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["f1"],
        lc["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["p"],
        lc["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["r"],
        lc["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["f1"],
    ]
    oc_vals = [
        oc["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["p"],
        oc["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["r"],
        oc["metrics"]["defi_owasp"]["challenge"]["OVERALL (Micro)"]["f1"],
        oc["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["p"],
        oc["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["r"],
        oc["metrics"]["defi_owasp"]["function"]["OVERALL (Micro)"]["f1"],
    ]

    x = np.arange(len(metric_names))
    w = 0.36
    b1 = ax.bar(x - w / 2 - 0.01, lc_vals, w, label="LLM Chat thuần (Zero-shot)", color="#FA8C16", edgecolor="white")
    b2 = ax.bar(x + w / 2 + 0.01, oc_vals, w, label="Alibaba OCR (AI Agent)", color="#13A8A8", edgecolor="white")

    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 3), textcoords="offset points", ha="center", va="bottom",
                        fontsize=7.6, fontweight="bold")

    ax.axvline(2.5, color="#888888", linestyle="--", linewidth=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(metric_names, fontsize=8.8)
    ax.set_ylim(0, 108)
    ax.set_ylabel("Chỉ số Micro (%)", fontsize=9.8, fontweight="bold")
    ax.set_title("(a) Chất lượng phát hiện (cùng model gpt-6.2-sol)", fontsize=10.8, fontweight="bold", pad=10)
    ax.yaxis.grid(True, alpha=0.6)
    ax.set_axisbelow(True)
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax2 = axes[1]
    labels = ["LLM Chat thuần\n(Zero-shot)", "Alibaba OCR\n(AI Agent)"]
    lc_tok, oc_tok = lc["tokens"], oc["tokens"]

    uncached_in = [
        max(0, lc_tok.get("input_tokens", 0) - lc_tok.get("cache_read_tokens", 0)) / 1000.0,
        max(0, oc_tok.get("input_tokens", 0) - oc_tok.get("cache_read_tokens", 0)) / 1000.0,
    ]
    cached_in = [lc_tok.get("cache_read_tokens", 0) / 1000.0, oc_tok.get("cache_read_tokens", 0) / 1000.0]
    out_tok = [lc_tok.get("output_tokens", 0) / 1000.0, oc_tok.get("output_tokens", 0) / 1000.0]
    costs = [lc["cost_usd"], oc["cost_usd"]]
    totals = [max(0.1, lc_tok.get("total_tokens", 0) / 1000.0), max(0.1, oc_tok.get("total_tokens", 0) / 1000.0)]

    x2 = np.arange(2)
    w2 = 0.45
    ax2.bar(x2, uncached_in, w2, label="Input không cache (2.00 USD/1M)", color="#4E79A7", edgecolor="white")
    ax2.bar(x2, cached_in, w2, bottom=uncached_in, label="Cache Read (0.10 USD/1M)", color="#76B7B2", edgecolor="white")
    bottom_out = [u + c for u, c in zip(uncached_in, cached_in)]
    ax2.bar(x2, out_tok, w2, bottom=bottom_out, label="Output (10.00 USD/1M)", color="#E15759", edgecolor="white")

    for i, (tot_k, cost) in enumerate(zip(totals, costs)):
        ax2.annotate(
            f"Tổng: {tot_k:.1f}K tokens\nChi phí: {cost:.2f} USD ({cost/18:.4f} USD/bài)",
            xy=(i, tot_k),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8.4,
            fontweight="bold",
            color="#222222",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#FFFBE6", edgecolor="#FFE58F"),
        )

    ax2.set_xticks(x2)
    ax2.set_xticklabels(labels, fontsize=9.5, fontweight="bold")
    ax2.set_ylim(0, max(totals) * 1.28)
    ax2.set_ylabel("Lượng token tiêu thụ (nghìn tokens)", fontsize=9.8, fontweight="bold")
    ax2.set_title("(b) Phân rã Token tiêu thụ và Chi phí thực tế (18 challenges)", fontsize=10.8, fontweight="bold", pad=10)
    ax2.yaxis.grid(True, alpha=0.6)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper left", fontsize=8.3, frameon=True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("So sánh nội bộ Baseline 2 trên Benchmark 2 (cùng model gpt-6.2-sol)",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig6_baseline2_cost_quality.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def main():
    data = load_all_data()
    paths = [
        plot_fig1_overall_metrics(data),
        plot_fig2_category_heatmap(data),
        plot_fig3_tp_fp_fn(data),
        plot_fig4_performance_tradeoff(data),
        plot_fig5_b1_vs_b2_shift(data),
        plot_fig6_baseline2_cost_quality(data),
    ]
    print(f"Đã tạo thành công {len(paths)} biểu đồ Benchmark 2 tại '{OUT_DIR}':")
    for p in paths:
        print(" -", os.path.basename(p))


if __name__ == "__main__":
    main()
