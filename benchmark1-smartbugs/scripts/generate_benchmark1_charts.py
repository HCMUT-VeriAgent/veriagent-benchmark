"""
generate_benchmark1_charts.py
Tạo bộ biểu đồ trực quan chuẩn học thuật (300 DPI) từ dữ liệu thực nghiệm thực tế
của Benchmark 1 (SmartBugs Curated - ICSE 69) cho Chương 5 báo cáo đồ án VeriAgent.

Đầu ra: Report/Images/benchmark1/*.png
"""

import csv
import json
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# Đảm bảo import được các module evaluate_* cùng thư mục gốc
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import evaluate_slither as ev_slither
import evaluate_w3goaudit as ev_w3
import evaluate_mythril as ev_mythril
import evaluate_ocr as ev_ocr

OUT_DIR = os.path.join(BASE_DIR, "Report", "Images", "benchmark1")
os.makedirs(OUT_DIR, exist_ok=True)

# Cấu hình font hỗ trợ đầy đủ tiếng Việt & thẩm mỹ học thuật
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
        "results_file": "w3goaudit_results_69.json",
        "metrics_file": "w3goaudit_metrics_69.csv",
        "color": "#5B8FF9",
    },
    {
        "key": "slither",
        "label": "Slither",
        "short": "Slither\n(Static IR)",
        "group": "Baseline 1",
        "results_file": "slither_results_69.json",
        "metrics_file": "slither_metrics_69.csv",
        "color": "#2F54EB",
    },
    {
        "key": "mythril",
        "label": "Mythril",
        "short": "Mythril\n(Symbolic)",
        "group": "Baseline 1",
        "results_file": "mythril_results_69.json",
        "metrics_file": "mythril_metrics_69.csv",
        "color": "#722ED1",
    },
    {
        "key": "llm_chat",
        "label": "LLM Chat thuần",
        "short": "LLM Chat thuần\n(Zero-shot)",
        "group": "Baseline 2",
        "results_file": "llm_chat_results_69.json",
        "metrics_file": "llm_chat_metrics_69.csv",
        "color": "#FA8C16",
    },
    {
        "key": "ocr",
        "label": "Alibaba OCR",
        "short": "Alibaba OCR\n(AI Agent)",
        "group": "Baseline 2",
        "results_file": "ocr_results_69.json",
        "metrics_file": "ocr_metrics_69.csv",
        "color": "#13A8A8",
    },
]

DASP_CATEGORIES = [
    "access_control",
    "arithmetic",
    "bad_randomness",
    "denial_of_service",
    "front_running",
    "reentrancy",
    "short_addresses",
    "time_manipulation",
    "unchecked_low_level_calls",
    "other",
]

DASP_DISPLAY = {
    "access_control": "Access Control",
    "arithmetic": "Arithmetic",
    "bad_randomness": "Bad Randomness",
    "denial_of_service": "Denial of Service",
    "front_running": "Front Running",
    "reentrancy": "Reentrancy",
    "short_addresses": "Short Addresses",
    "time_manipulation": "Time Manipulation",
    "unchecked_low_level_calls": "Unchecked Calls",
    "other": "Other",
}


def load_all_data():
    data = {}
    for cfg in TOOLS_CONFIG:
        rf = os.path.join(BASE_DIR, cfg["results_file"])
        cf = os.path.join(BASE_DIR, cfg["metrics_file"])
        with open(rf, "r", encoding="utf-8") as f:
            res = json.load(f)
        with open(cf, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        metrics = {"contract": {}, "line": {}}
        for r in rows:
            lvl = r["Level"]
            cat = r["Category"]
            metrics[lvl][cat] = {
                "gt": int(r["GT"]),
                "tp": int(r["TP"]),
                "fp": int(r["FP"]),
                "fn": int(r["FN"]),
                "p": float(r["Precision"]) * 100.0,
                "r": float(r["Recall"]) * 100.0,
                "f1": float(r["F1"]) * 100.0,
            }

        durs = [x["duration_sec"] for x in res["results"] if x.get("status") == "success"]
        tok = res.get("token_usage") or {}
        if cfg["key"] == "ocr":
            inp = tok.get("input_tokens", 0)
            cached = tok.get("cache_read_tokens", 0)
            out = tok.get("output_tokens", 0)
            cost = ((max(0, inp - cached)) / 1e6) * 2.0 + (cached / 1e6) * 0.10 + (out / 1e6) * 10.0
        else:
            cost = float(res.get("estimated_cost_usd", 0.0))

        data[cfg["key"]] = {
            "cfg": cfg,
            "raw": res,
            "metrics": metrics,
            "durations": durs,
            "mean_dur": statistics.mean(durs),
            "median_dur": statistics.median(durs),
            "total_dur": float(res["total_duration_sec"]),
            "tokens": tok,
            "cost_usd": cost,
        }
    return data


def plot_fig1_overall_metrics(data):
    """Biểu đồ 1: So sánh Precision, Recall, F1 (Micro) ở Contract-level và Line-level."""
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.3), sharey=True)
    keys = [c["key"] for c in TOOLS_CONFIG]
    x = np.arange(len(keys))
    width = 0.26

    c_p, c_r, c_f1 = "#4E79A7", "#59A14F", "#E15759"
    panels = [
        ("contract", "(a) Mức Contract / Category-level (69 GT)"),
        ("line", "(b) Mức Line-level — khớp chính xác dòng (114 GT)"),
    ]

    for ax, (lvl, title) in zip(axes, panels):
        p_vals = [data[k]["metrics"][lvl]["OVERALL (Micro)"]["p"] for k in keys]
        r_vals = [data[k]["metrics"][lvl]["OVERALL (Micro)"]["r"] for k in keys]
        f1_vals = [data[k]["metrics"][lvl]["OVERALL (Micro)"]["f1"] for k in keys]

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

        # Vạch phân tách Baseline 1 và Baseline 2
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
    fig.suptitle("So sánh Precision, Recall và F1-Score (Micro) của 5 Baseline trên Benchmark 1",
                 fontsize=12.5, fontweight="bold", y=1.03)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig1_overall_metrics.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig2_category_heatmap(data):
    """Biểu đồ 2: Heatmap F1-Score theo 10 nhóm DASP Top 10 (Contract-level & Line-level)."""
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 6.3), gridspec_kw={"wspace": 0.26})
    keys = [c["key"] for c in TOOLS_CONFIG]
    col_labels = [data[k]["cfg"]["label"] for k in keys]

    panels = [
        ("contract", "(a) Contract-level F1-Score (%) theo nhóm DASP"),
        ("line", "(b) Line-level F1-Score (%) theo nhóm DASP"),
    ]

    for idx_p, (ax, (lvl, title)) in enumerate(zip(axes, panels)):
        row_cats = DASP_CATEGORIES + ["OVERALL (Micro)"]
        mat = np.zeros((len(row_cats), len(keys)))
        row_labels = []
        for i, cat in enumerate(row_cats):
            gt = data["slither"]["metrics"][lvl][cat]["gt"]
            if idx_p == 0:
                if cat == "OVERALL (Micro)":
                    row_labels.append(f"TỔNG HỢP Micro (GT={gt})")
                else:
                    row_labels.append(f"{DASP_DISPLAY[cat]} (GT={gt})")
            else:
                row_labels.append(f"(GT={gt})")
            for j, k in enumerate(keys):
                mat[i, j] = data[k]["metrics"][lvl][cat]["f1"]

        im = ax.imshow(mat, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")

        # Đường ngăn giữa 10 nhóm DASP và hàng Tổng hợp
        ax.axhline(len(DASP_CATEGORIES) - 0.5, color="#111111", linewidth=1.8)
        # Đường ngăn giữa Baseline 1 và Baseline 2
        ax.axvline(2.5, color="#111111", linestyle="--", linewidth=1.4)

        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                val = mat[i, j]
                txt_color = "white" if val >= 58 else "#111111"
                weight = "bold" if (i == mat.shape[0] - 1 or (val == np.max(mat[i]) and val > 0)) else "normal"
                ax.text(j, i, f"{val:.1f}%", ha="center", va="center",
                        color=txt_color, fontsize=8.5, fontweight=weight)

        ax.set_xticks(np.arange(len(keys)))
        ax.set_xticklabels(col_labels, fontsize=9, fontweight="bold", rotation=15, ha="right")
        ax.set_yticks(np.arange(len(row_labels)))
        ax.set_yticklabels(row_labels, fontsize=8.8)
        ax.set_title(title, fontsize=10.8, fontweight="bold", pad=12)

    cbar = fig.colorbar(im, ax=axes.ravel().tolist(), shrink=0.88, pad=0.025)
    cbar.set_label("F1-Score (%)", fontsize=9.5, fontweight="bold")
    fig.suptitle("Ma trận F1-Score theo 10 nhóm lỗ hổng DASP Top 10 trên Benchmark 1 (ICSE 69)",
                 fontsize=12.5, fontweight="bold", y=0.99)
    out_path = os.path.join(OUT_DIR, "fig2_category_f1_heatmap.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig3_tp_fp_fn(data):
    """Biểu đồ 3: Phân rã TP, FP, FN giữa 5 công cụ (làm rõ over-reporting và lọc nhiễu)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.0))
    keys = [c["key"] for c in TOOLS_CONFIG]
    x = np.arange(len(keys))
    width = 0.26

    panels = [
        ("contract", "(a) Mức Contract-level (Tổng GT = 69)", 105),
        ("line", "(b) Mức Line-level (Tổng GT = 114)", 168),
    ]

    for ax, (lvl, title, ymax) in zip(axes, panels):
        tps = [data[k]["metrics"][lvl]["OVERALL (Micro)"]["tp"] for k in keys]
        fps = [data[k]["metrics"][lvl]["OVERALL (Micro)"]["fp"] for k in keys]
        fns = [data[k]["metrics"][lvl]["OVERALL (Micro)"]["fn"] for k in keys]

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
    fig.suptitle("Phân rã True Positive (TP), False Positive (FP) và False Negative (FN) của 5 Baseline",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig3_tp_fp_fn_breakdown.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig4_performance_tradeoff(data):
    """Biểu đồ 4: Đánh đổi Thời gian (thang log) vs F1-Score và Phân bố thời gian thực thi."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.2))
    keys = [c["key"] for c in TOOLS_CONFIG]

    # Panel (a): Scatter Trade-off (Mean duration log-scale vs Contract F1)
    ax = axes[0]
    offsets = {
        "w3goaudit": (16, 12),
        "slither": (-48, 22),
        "mythril": (-120, -34),
        "llm_chat": (-145, 18),
        "ocr": (-155, -2),
    }
    for k in keys:
        d = data[k]
        mean_t = d["mean_dur"]
        f1 = d["metrics"]["contract"]["OVERALL (Micro)"]["f1"]
        cost = d["cost_usd"]
        size = 180 if cost == 0 else (260 + cost * 260)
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
            fontsize=8.0,
            fontweight="bold",
            color="#222222",
            bbox=dict(boxstyle="round,pad=0.26", facecolor="white", edgecolor=d["cfg"]["color"], alpha=0.95),
            arrowprops=dict(arrowstyle="->", color="#666666", lw=0.9, shrinkA=2, shrinkB=7),
        )

    ax.set_xscale("log")
    ax.set_xlim(0.12, 110)
    ax.set_ylim(20, 92)
    ax.set_xlabel("Thời gian trung bình / contract (giây — thang log)", fontsize=9.8, fontweight="bold")
    ax.set_ylabel("Contract-level Micro F1-Score (%)", fontsize=9.8, fontweight="bold")
    ax.set_title("(a) Đánh đổi Tốc độ — Độ chính xác — Chi phí", fontsize=10.8, fontweight="bold", pad=10)
    ax.grid(True, which="both", alpha=0.55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Legend phân biệt hình dạng Baseline 1 vs Baseline 2
    b1_handle = plt.Line2D([0], [0], marker="s", color="w", label="Baseline 1 (Truyền thống, 0 USD)",
                           markerfacecolor="#2F54EB", markeredgecolor="#222", markersize=8)
    b2_handle = plt.Line2D([0], [0], marker="o", color="w", label="Baseline 2 (LLM, kích thước tỷ lệ chi phí)",
                           markerfacecolor="#13A8A8", markeredgecolor="#222", markersize=9)
    ax.legend(handles=[b1_handle, b2_handle], loc="lower left", fontsize=8.3, frameon=True)

    # Panel (b): Boxplot phân bố thời gian xử lý mỗi contract (thang log)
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

    for i, k in enumerate(keys, start=1):
        med = data[k]["median_dur"]
        tot = data[k]["total_dur"]
        ax2.text(i, max(data[k]["durations"]) * 1.22, f"Tổng:\n{tot:.0f}s",
                 ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#333333")

    ax2.set_yscale("log")
    ax2.set_ylim(0.08, 650)
    ax2.set_xticks(np.arange(1, len(keys) + 1))
    ax2.set_xticklabels([data[k]["cfg"]["label"] for k in keys], fontsize=8.8, rotation=12, ha="right")
    ax2.set_ylabel("Thời gian xử lý / contract (giây — thang log)", fontsize=9.8, fontweight="bold")
    ax2.set_title("(b) Phân bố thời gian chạy trên 69 contracts", fontsize=10.8, fontweight="bold", pad=10)
    ax2.yaxis.grid(True, which="both", alpha=0.55)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Phân tích Hiệu năng thực thi và Đánh đổi Tốc độ — Độ chính xác — Chi phí",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig4_performance_tradeoff.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def get_contract_hits(results_file, mapper):
    with open(os.path.join(BASE_DIR, results_file), "r", encoding="utf-8") as f:
        d = json.load(f)
    hits = set()
    for r in d["results"]:
        gt_cats = {v["category"] for v in r["ground_truth"]}
        pred_cats = set()
        for finding in r["findings"]:
            mapped = mapper(finding)
            if isinstance(mapped, list):
                pred_cats.update(mapped)
            elif mapped:
                pred_cats.add(mapped)
        for c in gt_cats & pred_cats:
            hits.add((r["path"], c))
    return hits


def plot_fig5_baseline1_complementarity(data):
    """Biểu đồ 5: Phân tích tính bổ trợ giữa 3 công cụ Baseline 1 (Slither, W3GoAudit, Mythril)."""
    h_sl = get_contract_hits("slither_results_69.json", lambda f: ev_slither.SLITHER_TO_DASP.get(f["check"]))
    h_w3 = get_contract_hits("w3goaudit_results_69.json", lambda f: ev_w3.W3GOAUDIT_TO_DASP.get(f["check"]))
    h_my = get_contract_hits("mythril_results_69.json", lambda f: ev_mythril.MYTHRIL_TO_DASP.get(f["check"]))

    only_sl = len(h_sl - h_w3 - h_my)
    only_w3 = len(h_w3 - h_sl - h_my)
    only_my = len(h_my - h_sl - h_w3)
    sl_w3 = len((h_sl & h_w3) - h_my)
    sl_my = len((h_sl & h_my) - h_w3)
    w3_my = len((h_w3 & h_my) - h_sl)
    all_three = len(h_sl & h_w3 & h_my)
    union_b1 = len(h_sl | h_w3 | h_my)
    missed_b1 = 69 - union_b1

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 4.8))

    # Panel (a): Tăng trưởng Recall khi kết hợp các công cụ Baseline 1
    ax = axes[0]
    combos = [
        "W3GoAudit\n(đơn lẻ)",
        "Slither\n(đơn lẻ)",
        "Slither ∪ W3GoAudit\n(Đa động cơ tĩnh)",
        "Mythril\n(đơn lẻ)",
        "Hợp cả 3 công cụ\nBaseline 1 (Union)",
    ]
    counts = [len(h_w3), len(h_sl), len(h_sl | h_w3), len(h_my), union_b1]
    pcts = [c / 69 * 100 for c in counts]
    colors = ["#5B8FF9", "#2F54EB", "#1D39C4", "#722ED1", "#08979C"]

    y = np.arange(len(combos))
    bars = ax.barh(y, pcts, color=colors, height=0.56, edgecolor="white")
    for bar, cnt, pct in zip(bars, counts, pcts):
        ax.text(pct + 1.5, bar.get_y() + bar.get_height() / 2,
                f"{cnt}/69 ({pct:.1f}%)", va="center", ha="left",
                fontsize=9, fontweight="bold", color="#222222")

    ax.set_yticks(y)
    ax.set_yticklabels(combos, fontsize=9)
    ax.set_xlim(0, 102)
    ax.set_xlabel("Contract-level Recall (%)", fontsize=9.8, fontweight="bold")
    ax.set_title("(a) Gia tăng độ phủ khi kết hợp Baseline 1", fontsize=10.8, fontweight="bold", pad=10)
    ax.xaxis.grid(True, alpha=0.6)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel (b): Phân tách đóng góp độc nhất và giao thoa trên 69 contracts
    ax2 = axes[1]
    seg_labels = [
        "Chỉ Mythril phát hiện",
        "Chỉ Slither phát hiện",
        "Chỉ W3GoAudit phát hiện",
        "Cả 3 cùng phát hiện",
        "Slither ∩ Mythril",
        "Slither ∩ W3GoAudit",
        "W3GoAudit ∩ Mythril",
        "Bỏ sót bởi cả 3",
    ]
    seg_vals = [only_my, only_sl, only_w3, all_three, sl_my, sl_w3, w3_my, missed_b1]
    seg_colors = ["#722ED1", "#2F54EB", "#5B8FF9", "#13A8A8", "#9254DE", "#69C0FF", "#B37FEB", "#BFBFBF"]

    y2 = np.arange(len(seg_labels))
    bars2 = ax2.barh(y2, seg_vals, color=seg_colors, height=0.6, edgecolor="white")
    for bar, val in zip(bars2, seg_vals):
        ax2.text(val + 0.5, bar.get_y() + bar.get_height() / 2,
                 f"{val} ({val/69*100:.1f}%)", va="center", ha="left",
                 fontsize=8.6, fontweight="bold", color="#222222")

    ax2.set_yticks(y2)
    ax2.set_yticklabels(seg_labels, fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, max(seg_vals) + 6)
    ax2.set_xlabel("Số lượng contract (trên tổng 69)", fontsize=9.8, fontweight="bold")
    ax2.set_title("(b) Đóng góp độc nhất và vùng giao thoa trong Baseline 1", fontsize=10.8, fontweight="bold", pad=10)
    ax2.xaxis.grid(True, alpha=0.6)
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Phân tích tính bổ trợ giữa các công cụ truyền thống trong Baseline 1",
                 fontsize=12.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out_path = os.path.join(OUT_DIR, "fig5_baseline1_complementarity.png")
    fig.savefig(out_path)
    plt.close(fig)
    return out_path


def plot_fig6_baseline2_cost_quality(data):
    """Biểu đồ 6: So sánh trực tiếp nội bộ Baseline 2 (LLM Chat thuần vs Alibaba OCR, cùng gpt-6.2-sol)."""
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.9))
    lc = data["llm_chat"]
    oc = data["ocr"]

    # Panel (a): Quality metrics comparison (Contract P/R/F1 and Line P/R/F1)
    ax = axes[0]
    metric_names = ["Contract\nPrecision", "Contract\nRecall", "Contract\nF1", "Line\nPrecision", "Line\nRecall", "Line\nF1"]
    lc_vals = [
        lc["metrics"]["contract"]["OVERALL (Micro)"]["p"],
        lc["metrics"]["contract"]["OVERALL (Micro)"]["r"],
        lc["metrics"]["contract"]["OVERALL (Micro)"]["f1"],
        lc["metrics"]["line"]["OVERALL (Micro)"]["p"],
        lc["metrics"]["line"]["OVERALL (Micro)"]["r"],
        lc["metrics"]["line"]["OVERALL (Micro)"]["f1"],
    ]
    oc_vals = [
        oc["metrics"]["contract"]["OVERALL (Micro)"]["p"],
        oc["metrics"]["contract"]["OVERALL (Micro)"]["r"],
        oc["metrics"]["contract"]["OVERALL (Micro)"]["f1"],
        oc["metrics"]["line"]["OVERALL (Micro)"]["p"],
        oc["metrics"]["line"]["OVERALL (Micro)"]["r"],
        oc["metrics"]["line"]["OVERALL (Micro)"]["f1"],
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

    # Panel (b): Stacked Token Consumption + Cost USD annotation
    ax2 = axes[1]
    labels = ["LLM Chat thuần\n(Zero-shot)", "Alibaba OCR\n(AI Agent)"]
    lc_tok, oc_tok = lc["tokens"], oc["tokens"]

    uncached_in = [
        (lc_tok["input_tokens"] - lc_tok["cache_read_tokens"]) / 1000.0,
        (oc_tok["input_tokens"] - oc_tok["cache_read_tokens"]) / 1000.0,
    ]
    cached_in = [lc_tok["cache_read_tokens"] / 1000.0, oc_tok["cache_read_tokens"] / 1000.0]
    out_tok = [lc_tok["output_tokens"] / 1000.0, oc_tok["output_tokens"] / 1000.0]
    costs = [lc["cost_usd"], oc["cost_usd"]]
    totals = [lc_tok["total_tokens"] / 1000.0, oc_tok["total_tokens"] / 1000.0]

    x2 = np.arange(2)
    w2 = 0.45
    ax2.bar(x2, uncached_in, w2, label="Input không cache (2.00 USD/1M)", color="#4E79A7", edgecolor="white")
    ax2.bar(x2, cached_in, w2, bottom=uncached_in, label="Cache Read (0.10 USD/1M)", color="#76B7B2", edgecolor="white")
    bottom_out = [u + c for u, c in zip(uncached_in, cached_in)]
    ax2.bar(x2, out_tok, w2, bottom=bottom_out, label="Output (10.00 USD/1M)", color="#E15759", edgecolor="white")

    for i, (tot_k, cost) in enumerate(zip(totals, costs)):
        ax2.annotate(
            f"Tổng: {tot_k:.1f}K tokens\nChi phí: {cost:.2f} USD ({cost/69:.4f} USD/file)",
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
    ax2.set_ylim(0, max(totals) * 1.25)
    ax2.set_ylabel("Lượng token tiêu thụ (nghìn tokens)", fontsize=9.8, fontweight="bold")
    ax2.set_title("(b) Phân rã Token tiêu thụ và Chi phí thực tế (69 files)", fontsize=10.8, fontweight="bold", pad=10)
    ax2.yaxis.grid(True, alpha=0.6)
    ax2.set_axisbelow(True)
    ax2.legend(loc="upper left", fontsize=8.3, frameon=True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("So sánh nội bộ Baseline 2: Tác động của kiến trúc Agent trên cùng mô hình gpt-6.2-sol",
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
        plot_fig5_baseline1_complementarity(data),
        plot_fig6_baseline2_cost_quality(data),
    ]
    print(f"Đã tạo thành công {len(paths)} biểu đồ tại '{OUT_DIR}':")
    for p in paths:
        print(" -", os.path.basename(p))


if __name__ == "__main__":
    main()
