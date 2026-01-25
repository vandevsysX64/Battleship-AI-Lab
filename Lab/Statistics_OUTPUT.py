import os
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import cm
import numpy as np
import statistics as stat
import scipy.stats as stats
import matplotlib.pyplot as plt
import re
import textwrap


# Creates a timestamped folder structure for experiment outputs.
def create_report_folders(base_dir="reports"):
    # Create base 'reports' folder if it doesn't exist
    os.makedirs(base_dir, exist_ok=True)

    # Create timestamped subfolder name
    timestamp = datetime.now().strftime("report_%Y-%m-%d_%H-%M-%S")
    report_dir = os.path.join(base_dir, timestamp)

    # Create main report folder + subfolders
    per_ai_dir = os.path.join(report_dir, "Per_ai_data")
    comparison_dir = os.path.join(report_dir, "AI_comparison")
    os.makedirs(per_ai_dir, exist_ok=True)
    os.makedirs(comparison_dir, exist_ok=True)

    return per_ai_dir, comparison_dir


# Descriptive stats
def descriptive_stats_for_ai(values, trim_prop: float = 0.10):
    """
    Compute a set of descriptive statistics for a list/array of values.
    Returns a dict with all metrics plus Shapiro–Wilk p-value and a
    boolean flag indicating normality at alpha = 0.05.
    """
    values = np.asarray(values, dtype=float)
    n = int(len(values))

    mean_val = float(np.mean(values))
    median_val = float(np.median(values))
    trimmed_mean_val = float(stats.trim_mean(values, proportiontocut=trim_prop))

    std_val = float(stat.stdev(values)) if n >= 2 else float("nan")
    var_val = float(std_val ** 2) if n >= 2 else float("nan")

    q1, q3 = np.percentile(values, [25, 75], method="linear")
    iqr_val = float(q3 - q1)

    min_val = float(np.min(values))
    max_val = float(np.max(values))
    range_val = float(max_val - min_val)

    quantile_levels = [10, 25, 50, 75, 90, 95]
    quantiles = {
        f"P{p}": float(np.percentile(values, p, method="linear"))
        for p in quantile_levels
    }

    skew_val = float(stats.skew(values, bias=False)) if n >= 3 else float("nan")
    kurt_excess_val = (
        float(stats.kurtosis(values, fisher=True, bias=False)) if n >= 4 else float("nan")
    )

    cv_val = float(std_val / mean_val) if np.isfinite(std_val) and mean_val != 0 else float("inf")

    # 95% CI for the mean
    if n >= 2:
        se = stats.sem(values, ddof=1)
        ci_low, ci_high = stats.t.interval(0.95, df=n - 1, loc=mean_val, scale=se)
        ci_mean_95 = (float(ci_low), float(ci_high))
    else:
        ci_mean_95 = (float("nan"), float("nan"))

    # CVaR95 (average of worst 5%)
    p95 = float(np.percentile(values, 95, method="linear"))
    tail95 = values[values >= p95]
    cvar95 = float(np.mean(tail95)) if tail95.size > 0 else float("nan")

    # Shapiro–Wilk normality test (only for reasonable n)
    if 3 <= n <= 5000:
        try:
            sh_stat, sh_p = stats.shapiro(values)
            shapiro_p = float(sh_p)
            shapiro_normal = bool(sh_p >= 0.05)  # fail to reject H0 => "normal"
        except Exception:
            shapiro_p = float("nan")
            shapiro_normal = False
    else:
        shapiro_p = float("nan")
        shapiro_normal = False

    return {
        "n": n,
        "mean": mean_val,
        "median": median_val,
        "trimmed_mean_10pct": trimmed_mean_val,
        "std": std_val,
        "var": var_val,
        "iqr": iqr_val,
        "min": min_val,
        "max": max_val,
        "range": range_val,
        "skew": skew_val,
        "kurtosis_excess": kurt_excess_val,
        "cv": cv_val,
        "ci95_mean": ci_mean_95,
        "p95": p95,
        "cvar95": cvar95,
        "quantiles": quantiles,
        "shapiro_p": shapiro_p,
        "shapiro_normal_alpha_0_05": shapiro_normal,
    }


#Write one PDF per AI
def write_ai_stats_to_pdf(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    styles = getSampleStyleSheet()
    normal = styles["Normal"]
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], alignment=1)

    for ai_name, values in results_dict.items():
        stats_data = descriptive_stats_for_ai(values)

        #Console info about normality (optional quick check)
        sh_p = stats_data.get("shapiro_p", float("nan"))
        if np.isfinite(sh_p):
            print(f"[Normality] {ai_name}: Shapiro–Wilk p-value = {sh_p:.4f}")
        else:
            print(f"[Normality] {ai_name}: Shapiro–Wilk p-value not computed "f"(n={stats_data.get('n', 'NA')})")

        filename = os.path.join(output_dir, f"{ai_name.replace(' ', '_')}.pdf")
        doc = SimpleDocTemplate(filename, pagesize=A4)
        elements = []

        #Header
        elements.append(Paragraph(f"Descriptive Statistics Report for {ai_name}", title_style))
        elements.append(Spacer(1, 0.3 * cm))

        #Core metrics table
        data_table = [
            ["Statistic", "Value"],
            ["Sample size (n)", f"{stats_data['n']}"],
            ["Mean", f"{stats_data['mean']:.2f}"],
            ["Median", f"{stats_data['median']:.2f}"],
            ["Trimmed mean (10%)", f"{stats_data['trimmed_mean_10pct']:.2f}"],
            ["Standard deviation", f"{stats_data['std']:.2f}"],
            ["Variance", f"{stats_data['var']:.2f}"],
            ["IQR", f"{stats_data['iqr']:.2f}"],
            ["Min", f"{stats_data['min']:.2f}"],
            ["Max", f"{stats_data['max']:.2f}"],
            ["Range", f"{stats_data['range']:.2f}"],
            ["Coefficient of Variation", f"{stats_data['cv']:.3f}"],
            ["Skewness", f"{stats_data['skew']:.3f}"],
            ["Excess Kurtosis", f"{stats_data['kurtosis_excess']:.3f}"],
            ["95% CI for Mean",f"({stats_data['ci95_mean'][0]:.2f}, {stats_data['ci95_mean'][1]:.2f})",],
            ["P95 (95th percentile)", f"{stats_data['p95']:.2f}"],
            ["CVaR95 (avg worst 5%)", f"{stats_data['cvar95']:.2f}"],
        ]

        table = Table(data_table, colWidths=[7 * cm, 7 * cm])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 0.5 * cm))

        #Quantiles
        elements.append(Paragraph("<b>Selected Quantiles</b>", styles["Heading2"]))
        q_table = [["Quantile", "Value"]]
        for k, v in stats_data["quantiles"].items():
            q_table.append([k, f"{v:.2f}"])
        qtab = Table(q_table, colWidths=[7 * cm, 7 * cm])
        qtab.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ]
            )
        )
        elements.append(qtab)

        #Shapiro–Wilk p-value and interpretation at the bottom
        elements.append(Spacer(1, 0.5 * cm))

        if np.isfinite(sh_p):
            elements.append(Paragraph(f"<b>Shapiro–Wilk p-value</b>: {sh_p:.4f}", normal))

            if stats_data.get("shapiro_normal_alpha_0_05", False):
                interp_text = ("The move count distribution is <b>consistent with a normal ""distribution</b> (fail to reject normality at \u03b1 = 0.05).")
            else:
                interp_text = ("The move count distribution is <b>not normal</b> ""(reject normality at \u03b1 = 0.05).")
        else:
            elements.append(Paragraph("<b>Shapiro–Wilk p-value</b>: not computed", normal))
            interp_text = ("The Shapiro–Wilk test was not computed ""(sample size too small or too large).")

        elements.append(Spacer(1, 0.2 * cm))
        elements.append(Paragraph(interp_text, normal))

        #Build PDF
        doc.build(elements)
        print(f"Saved: {filename}")


def sanitize_ai_name_for_files(ai_name: str) -> str:
    #Try to extract the part between 'Type ' and ' AI'
    m = re.search(r"Type\s+(.+?)\s+AI", ai_name)
    if m:
        label = m.group(1).strip()
    else:
        label = ai_name.replace(" ", "_")

    #Map 'None' to 'random' for nicer filenames
    if label.lower() == "none":
        label = "random"

    #Replace dots with underscores (4.1 -> 4_1)
    label = label.replace(".", "_")

    base = f"type_{label}"
    base = base.lower()
    return base

def pretty_ai_label(ai_name: str) -> str:
    m = re.search(r"Type\s+(.+?)\s+AI", ai_name)
    if m:
        core = m.group(1).strip()
        if core.lower() == "none":
            return "Random AI"
        return f"Type {core}"
    return ai_name


def plot_ai_move_distributions(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    for ai_name, values in results_dict.items():
        if not values:
            continue

        values = np.asarray(values, dtype=float)
        base = sanitize_ai_name_for_files(ai_name)

        #Discrete "histogram": one bar per unique move count
        unique_vals, counts = np.unique(values, return_counts=True)

        order = np.argsort(unique_vals)
        unique_vals = unique_vals[order]
        counts = counts[order]

        plt.figure(figsize=(9, 5))

        bar_color = "#4C72B0"
        edge_color = "#2F3E4E"

        plt.bar(
            unique_vals,
            counts,
            width=0.8,
            align="center",
            color=bar_color,
            edgecolor=edge_color,
            linewidth=1.0,
            alpha=0.9,
        )

        plt.xlabel("Total moves to finish game", fontsize=11, fontweight="bold")
        plt.ylabel("Frequency (number of games)", fontsize=11, fontweight="bold")
        plt.title(f"Move Count Distribution - {ai_name}", fontsize=13, fontweight="bold")

        #Make x-ticks exactly at the move counts
        if np.all(np.isclose(unique_vals, np.round(unique_vals))):
            xticks = unique_vals.astype(int)
        else:
            xticks = unique_vals

        #Thin labels if there are many distinct move counts
        max_labels = 20
        if len(xticks) > max_labels:
            step = int(np.ceil(len(xticks) / max_labels))
            tick_positions = xticks[::step]
        else:
            step = 1
            tick_positions = xticks

        #Rotated, smaller font so labels don't intersect / look squished
        plt.xticks(
            tick_positions,
            rotation=45,
            ha="right",
            fontsize=8,
        )
        plt.yticks(fontsize=9)

        #Light horizontal grid to help read frequencies
        plt.grid(axis="y", linestyle="--", alpha=0.35)

        #Give a bit more room at the bottom so labels breathe
        plt.tight_layout()
        plt.subplots_adjust(bottom=0.20)

        hist_path = os.path.join(output_dir, f"{base}.png")
        plt.savefig(hist_path, dpi=300)
        plt.close()

        #QQ-plot against Normal distribution
        plt.figure(figsize=(6, 6))

        (osm, osr), (slope, intercept, r) = stats.probplot(values, dist="norm")

        #Scatter points (data)
        plt.scatter(
            osm,
            osr,
            s=30,
            facecolor="#4C72B0",
            edgecolor="white",
            alpha=0.85,
        )

        #Reference line
        x_line = np.array([np.min(osm), np.max(osm)])
        y_line = intercept + slope * x_line
        plt.plot(x_line, y_line, color="#D62728", linewidth=2.0)

        plt.xlabel("Theoretical Quantiles", fontsize=11, fontweight="bold")
        plt.ylabel("Ordered Values", fontsize=11, fontweight="bold")
        plt.title(f"QQ Plot (Normal) - {ai_name}", fontsize=13, fontweight="bold")
        plt.grid(True, linestyle="--", alpha=0.35)
        plt.tight_layout()
        qq_path = os.path.join(output_dir, f"{base}_QQ.png")
        plt.savefig(qq_path, dpi=300)
        plt.close()

        print(f"Saved plots for {ai_name}: {hist_path}, {qq_path}")


def write_ai_comparison_report(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    #Collect stats per AI
    rows = []
    for ai_name, values in results_dict.items():
        if not values:
            continue
        stats_data = descriptive_stats_for_ai(values)
        rows.append(
            {
                "ai_name": ai_name,
                "label": pretty_ai_label(ai_name),
                "n": stats_data["n"],
                "mean": stats_data["mean"],
                "std": stats_data["std"],
                "ci95": stats_data["ci95_mean"],
                "p95": stats_data["p95"],
                "cvar95": stats_data["cvar95"],
                "shapiro_p": stats_data.get("shapiro_p", float("nan")),
                "normal": stats_data.get("shapiro_normal_alpha_0_05", False),
            }
        )

    if not rows:
        return

    #Choose baseline AI: prefer "None"/"Random", otherwise first by name
    baseline_row = None
    for r in rows:
        name_lower = r["ai_name"].lower()
        if "none" in name_lower or "random" in name_lower:
            baseline_row = r
            break
    if baseline_row is None:
        baseline_row = sorted(rows, key=lambda x: x["ai_name"])[0]

    baseline_mean = baseline_row["mean"]

    #Rank by mean moves (lower is better) and compute improvements
    rows.sort(key=lambda r: r["mean"])
    for rank, r in enumerate(rows, start=1):
        r["rank"] = rank
        if baseline_mean > 0:
            r["improvement_pct"] = 100.0 * (baseline_mean - r["mean"]) / baseline_mean
        else:
            r["improvement_pct"] = float("nan")

    # Build table data
    header = [
        "AI type",
        "n",
        "Mean",
        "Std",
        "95% CI mean",
        "P95",
        "CVaR95",
        "Shapiro p",
        "Is Distribution Normal",
        "Rank",
        "Improvement vs baseline (%)",
    ]

    data = [header]
    for r in rows:
        ci_low, ci_high = r["ci95"]
        sh_p = r["shapiro_p"]
        normal_flag = "Yes" if r["normal"] else "No"
        if np.isfinite(sh_p):
            sh_str = f"{sh_p:.4f}"
        else:
            sh_str = "-"

        impr = r["improvement_pct"]
        impr_str = f"{impr:.1f}" if np.isfinite(impr) else "-"

        data.append(
            [
                r["label"],
                str(r["n"]),
                f"{r['mean']:.2f}",
                f"{r['std']:.2f}" if np.isfinite(r["std"]) else "-",
                f"({ci_low:.2f}, {ci_high:.2f})"
                if np.isfinite(ci_low) and np.isfinite(ci_high)
                else "-",
                f"{r['p95']:.2f}",
                f"{r['cvar95']:.2f}" if np.isfinite(r["cvar95"]) else "-",
                sh_str,
                normal_flag,
                str(r["rank"]),
                impr_str,
            ]
        )

    styles = getSampleStyleSheet()
    normal_style = styles["Normal"]
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], alignment=1)

    filename = os.path.join(output_dir, "AI_comparison_summary.pdf")
    doc = SimpleDocTemplate(filename, pagesize=A4)
    elements = []

    elements.append(Paragraph("AI Comparison Summary", title_style))
    elements.append(Spacer(1, 0.4 * cm))

    table = Table(data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 0.4 * cm))

    baseline_text = (f"Baseline AI: <b>{pretty_ai_label(baseline_row['ai_name'])}</b> "f"(mean moves = {baseline_mean:.2f}). ""Positive improvement values indicate fewer moves than the baseline.")
    elements.append(Paragraph(baseline_text, normal_style))

    doc.build(elements)
    print(f"Saved: {filename}")

def plot_ai_mean_moves(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    items = [(ai_name, values)for ai_name, values in results_dict.items()if values]
    if not items:
        return

    #Sort by mean moves (ascending)
    stats_list = []
    for ai_name, values in items:
        stats_data = descriptive_stats_for_ai(values)
        stats_list.append((ai_name, stats_data))

    stats_list.sort(key=lambda pair: pair[1]["mean"])

    labels = []
    means = []
    errors = []

    for ai_name, s in stats_list:
        labels.append(pretty_ai_label(ai_name))
        means.append(s["mean"])
        ci_low, ci_high = s["ci95_mean"]
        if np.isfinite(ci_low) and np.isfinite(ci_high):
            errors.append((ci_high - ci_low) / 2.0)
        else:
            errors.append(0.0)

    x = np.arange(len(labels))

    plt.figure(figsize=(10, 6))
    bar_color = "#4C72B0"
    edge_color = "#2F3E4E"

    plt.bar(
        x,
        means,
        yerr=errors,
        capsize=5,
        color=bar_color,
        edgecolor=edge_color,
        linewidth=1.0,
        alpha=0.9,
    )

    plt.ylabel("Mean moves to finish game", fontsize=11, fontweight="bold")
    plt.xlabel("AI type", fontsize=11, fontweight="bold")
    plt.title("Mean Move Count per AI (95% CI)", fontsize=13, fontweight="bold")

    plt.xticks(x, labels, rotation=45, ha="right", fontsize=9)
    plt.yticks(fontsize=9)
    plt.grid(axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.25)

    out_path = os.path.join(output_dir, "AI_mean_moves_with_CI.png")
    plt.savefig(out_path, dpi=300)
    plt.close()

    print(f"Saved: {out_path}")

def plot_ai_boxplots(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    items = [(ai_name, np.asarray(values, dtype=float)) for ai_name, values in results_dict.items() if values]
    if not items:
        return

    #Sort by median (or mean) so ordering is meaningful
    items_with_stats = []
    for ai_name, arr in items:
        s = descriptive_stats_for_ai(arr)
        items_with_stats.append((ai_name, arr, s["median"]))

    items_with_stats.sort(key=lambda tup: tup[2])

    labels = [pretty_ai_label(ai_name) for ai_name, _, _ in items_with_stats]
    data = [arr for _, arr, _ in items_with_stats]

    plt.figure(figsize=(10, 6))

    bp = plt.boxplot(data, patch_artist=True)

    #Style boxes
    for patch in bp["boxes"]:
        patch.set(facecolor="#4C72B0", alpha=0.6)
        patch.set(edgecolor="#2F3E4E")
    for median in bp["medians"]:
        median.set(color="#D62728", linewidth=2.0)

    plt.ylabel("Move count", fontsize=11, fontweight="bold")
    plt.xlabel("AI type", fontsize=11, fontweight="bold")
    plt.title("Move Count Distribution per AI", fontsize=13, fontweight="bold")

    positions = np.arange(1, len(labels) + 1)
    plt.xticks(positions, labels, rotation=45, ha="right", fontsize=9)
    plt.yticks(fontsize=9)
    plt.grid(axis="y", linestyle="--", alpha=0.35)

    plt.tight_layout()
    plt.subplots_adjust(bottom=0.25)

    out_path = os.path.join(output_dir, "AI_move_count_boxplot.png")
    plt.savefig(out_path, dpi=300)
    plt.close()

    print(f"Saved: {out_path}")


####################################################################################################
# AI vs AI (Self-play) reporting
####################################################################################################

P1_COLOR = "#4C72B0"
P2_COLOR = "#55A868"
EDGE_COLOR = "#2F3E4E"


def _wrap_title(title, width=70):
    # Keeps long titles inside the figure instead of spilling outside.
    try:
        return "\n".join(textwrap.wrap(str(title), width=width))
    except Exception:
        return str(title)


def create_ai_vs_ai_report_folders(base_dir="reports"):
    os.makedirs(base_dir, exist_ok=True)

    timestamp = datetime.now().strftime("report_%Y-%m-%d_%H-%M-%S")
    report_dir = os.path.join(base_dir, timestamp)

    ai_vs_ai_dir = os.path.join(report_dir, "AI_vs_AI")
    plots_dir = os.path.join(ai_vs_ai_dir, "Plots")

    os.makedirs(plots_dir, exist_ok=True)

    return ai_vs_ai_dir, plots_dir


def plot_selfplay_move_distribution(selfplay_records, output_dir, ai1_name, ai2_name):
    # Stacked distribution by total move count.
    # Bar height = number of games.
    # Color split = average share of moves taken by P1 vs P2 for that total move count.
    if not selfplay_records:
        return

    os.makedirs(output_dir, exist_ok=True)

    totals = np.asarray([r.get("moves", 0) for r in selfplay_records], dtype=int)
    p1_shots = np.asarray([r.get("p1_shots", 0) for r in selfplay_records], dtype=float)
    p2_shots = np.asarray([r.get("p2_shots", 0) for r in selfplay_records], dtype=float)

    unique_vals, counts = np.unique(totals, return_counts=True)
    order = np.argsort(unique_vals)
    unique_vals = unique_vals[order]
    counts = counts[order]

    # For each unique total move value, compute average shares
    p1_part = []
    p2_part = []
    for mv in unique_vals:
        idx = (totals == mv)
        denom = float(mv) if mv > 0 else 1.0
        share = float(np.mean((p1_shots[idx] / denom))) if np.any(idx) else 0.5
        share = max(0.0, min(1.0, share))
        c = float(np.sum(idx))
        p1_part.append(c * share)
        p2_part.append(c * (1.0 - share))

    p1_part = np.asarray(p1_part, dtype=float)
    p2_part = np.asarray(p2_part, dtype=float)

    plt.figure(figsize=(12, 6))

    plt.bar(
        unique_vals,
        p1_part,
        width=0.8,
        align="center",
        color=P1_COLOR,
        edgecolor=EDGE_COLOR,
        linewidth=1.0,
        alpha=0.9,
        label=f"P1: {ai1_name}",
    )
    plt.bar(
        unique_vals,
        p2_part,
        width=0.8,
        align="center",
        bottom=p1_part,
        color=P2_COLOR,
        edgecolor=EDGE_COLOR,
        linewidth=1.0,
        alpha=0.9,
        label=f"P2: {ai2_name}",
    )

    plt.xlabel("Total moves to finish game", fontsize=12, fontweight="bold")
    plt.ylabel("Frequency (number of games)", fontsize=12, fontweight="bold")

    title = f"Move Count Distribution - {ai1_name} (P1) vs {ai2_name} (P2)\n(Stack colors show average share of moves)"
    plt.title(_wrap_title(title, width=64), fontsize=18, fontweight="bold")

    plt.xticks(unique_vals, rotation=45, ha="right")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.legend(frameon=False, fontsize=11, loc="upper right")
    plt.tight_layout()

    plt.savefig(os.path.join(output_dir, "Selfplay_Move_Distribution.png"), dpi=160)
    plt.close()


def plot_selfplay_shot_split_by_moves(selfplay_records, output_dir, ai1_name, ai2_name):
    # Stacked bars show average P1 shots + average P2 shots, grouped by total-move bins.
    if not selfplay_records:
        return

    os.makedirs(output_dir, exist_ok=True)

    totals = np.asarray([r.get("moves", 0) for r in selfplay_records], dtype=int)
    p1_shots = np.asarray([r.get("p1_shots", 0) for r in selfplay_records], dtype=float)
    p2_shots = np.asarray([r.get("p2_shots", 0) for r in selfplay_records], dtype=float)

    # Bin by total moves (10 bins or unique values if too few)
    if len(np.unique(totals)) <= 12:
        bins = np.sort(np.unique(totals))
        # treat each unique as its own "bin"
        centers = bins
        p1_mean = []
        p2_mean = []
        n_in_bin = []
        for mv in bins:
            idx = totals == mv
            n_in_bin.append(int(np.sum(idx)))
            p1_mean.append(float(np.mean(p1_shots[idx])) if np.any(idx) else 0.0)
            p2_mean.append(float(np.mean(p2_shots[idx])) if np.any(idx) else 0.0)
        x_labels = [str(c) for c in centers]
    else:
        # 10 equal-width bins
        edges = np.linspace(np.min(totals), np.max(totals), 11)
        centers = 0.5 * (edges[:-1] + edges[1:])
        p1_mean = []
        p2_mean = []
        n_in_bin = []
        x_labels = []
        for i in range(len(edges) - 1):
            lo, hi = edges[i], edges[i + 1]
            idx = (totals >= lo) & (totals < hi) if i < len(edges) - 2 else (totals >= lo) & (totals <= hi)
            n = int(np.sum(idx))
            n_in_bin.append(n)
            p1_mean.append(float(np.mean(p1_shots[idx])) if n > 0 else 0.0)
            p2_mean.append(float(np.mean(p2_shots[idx])) if n > 0 else 0.0)
            x_labels.append(f"{int(lo)}–{int(hi)}")

    x = np.arange(len(p1_mean))
    p1_mean = np.asarray(p1_mean)
    p2_mean = np.asarray(p2_mean)

    plt.figure(figsize=(12, 6))
    plt.bar(x, p1_mean, color=P1_COLOR, edgecolor=EDGE_COLOR, linewidth=1.0, alpha=0.9, label=f"P1: {ai1_name}")
    plt.bar(x, p2_mean, bottom=p1_mean, color=P2_COLOR, edgecolor=EDGE_COLOR, linewidth=1.0, alpha=0.9, label=f"P2: {ai2_name}")

    plt.xlabel("Total move count (bin)", fontsize=12, fontweight="bold")
    plt.ylabel("Average moves per game (shots)", fontsize=12, fontweight="bold")

    title = f"Move Contribution by Total-Move Bin - {ai1_name} (P1) vs {ai2_name} (P2)"
    plt.title(_wrap_title(title, width=64), fontsize=18, fontweight="bold")

    plt.xticks(x, x_labels, rotation=45, ha="right")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.legend(frameon=False, fontsize=11, loc="upper right")

    # annotate sample sizes
    for i, n in enumerate(n_in_bin):
        plt.text(i, p1_mean[i] + p2_mean[i] + 0.3, f"n={n}", ha="center", va="bottom", fontsize=9, color=EDGE_COLOR)

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "Selfplay_Move_Contribution.png"), dpi=160)
    plt.close()


def plot_selfplay_accuracy_comparison(selfplay_records, output_dir, ai1_name, ai2_name):
    if not selfplay_records:
        return
    os.makedirs(output_dir, exist_ok=True)

    p1_acc = np.asarray([r.get("p1_accuracy", 0.0) for r in selfplay_records], dtype=float)
    p2_acc = np.asarray([r.get("p2_accuracy", 0.0) for r in selfplay_records], dtype=float)

    means = [float(np.mean(p1_acc)), float(np.mean(p2_acc))]
    medians = [float(np.median(p1_acc)), float(np.median(p2_acc))]

    labels = [f"P1: {ai1_name}", f"P2: {ai2_name}"]

    x = np.arange(2)
    width = 0.35

    plt.figure(figsize=(10, 6))
    plt.bar(x - width/2, means, width, color=P1_COLOR, edgecolor=EDGE_COLOR, linewidth=1.0, alpha=0.9, label="Mean accuracy")
    plt.bar(x + width/2, medians, width, color=P2_COLOR, edgecolor=EDGE_COLOR, linewidth=1.0, alpha=0.9, label="Median accuracy")

    plt.xticks(x, labels, rotation=15, ha="right")
    plt.ylabel("Accuracy (hits / shots)", fontsize=12, fontweight="bold")

    title = f"Accuracy Summary - {ai1_name} (P1) vs {ai2_name} (P2)"
    plt.title(_wrap_title(title, width=64), fontsize=18, fontweight="bold")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.legend(frameon=False, fontsize=11)
    plt.tight_layout()

    plt.savefig(os.path.join(output_dir, "Selfplay_Accuracy_Summary.png"), dpi=160)
    plt.close()


def _wilson_ci(k, n, z=1.96):
    if n <= 0:
        return (0.0, 0.0)
    phat = k / n
    denom = 1.0 + (z * z) / n
    center = (phat + (z * z) / (2 * n)) / denom
    half = (z * ((phat * (1 - phat) / n) + (z * z) / (4 * n * n)) ** 0.5) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def write_ai_vs_ai_summary_pdf(selfplay_records, output_dir, plots_dir, ai1_name, ai2_name, sim_type, start_seed):
    os.makedirs(output_dir, exist_ok=True)

    pdf_path = os.path.join(output_dir, "AI_vs_AI_summary.pdf")

    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    style_title = ParagraphStyle("title", parent=styles["Heading1"], fontSize=16, spaceAfter=10)
    style_small = ParagraphStyle("small", parent=styles["Normal"], fontSize=9, leading=11)

    story = []
    story.append(Paragraph("AI vs AI Summary Report", style_title))
    story.append(Paragraph(f"<b>Matchup:</b> {ai1_name} (P1) vs {ai2_name} (P2)", styles["Normal"]))
    story.append(Paragraph(f"<b>Games:</b> {len(selfplay_records)}", styles["Normal"]))
    story.append(Paragraph(f"<b>Simulation type:</b> {sim_type}", styles["Normal"]))
    story.append(Paragraph(f"<b>Start seed:</b> {start_seed}", styles["Normal"]))
    story.append(Spacer(1, 0.3 * cm))

    winners = np.asarray([r.get("winner", 0) for r in selfplay_records], dtype=int)
    p1_wins = int(np.sum(winners == 1))
    p2_wins = int(np.sum(winners == 2))
    n = len(selfplay_records)

    p1_rate = (p1_wins / n) if n > 0 else 0.0
    p2_rate = (p2_wins / n) if n > 0 else 0.0
    p1_ci = _wilson_ci(p1_wins, n)
    p2_ci = _wilson_ci(p2_wins, n)

    totals = np.asarray([r.get("moves", 0) for r in selfplay_records], dtype=float)
    p1_shots = np.asarray([r.get("p1_shots", 0) for r in selfplay_records], dtype=float)
    p2_shots = np.asarray([r.get("p2_shots", 0) for r in selfplay_records], dtype=float)
    p1_acc = np.asarray([r.get("p1_accuracy", 0.0) for r in selfplay_records], dtype=float)
    p2_acc = np.asarray([r.get("p2_accuracy", 0.0) for r in selfplay_records], dtype=float)

    def _fmt(x, nd=3):
        try:
            return f"{float(x):.{nd}f}"
        except Exception:
            return "-"

    # Win-rate table
    win_data = [
        ["Player", "Wins", "Win rate", "95% CI (Wilson)"],
        ["P1", str(p1_wins), _fmt(p1_rate, 3), f"[{_fmt(p1_ci[0],3)}, {_fmt(p1_ci[1],3)}]"],
        ["P2", str(p2_wins), _fmt(p2_rate, 3), f"[{_fmt(p2_ci[0],3)}, {_fmt(p2_ci[1],3)}]"],
    ]
    win_table = Table(win_data, colWidths=[6.0*cm, 2.0*cm, 3.0*cm, 5.0*cm])
    win_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#202020")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("ALIGN", (1,1), (-1,-1), "CENTER"),
    ]))
    story.append(Paragraph("<b>Win-rate summary</b>", styles["Heading2"]))
    story.append(win_table)
    story.append(Spacer(1, 0.4 * cm))

    # Metrics table
    def _desc(arr):
        if len(arr) == 0:
            return ("-", "-", "-", "-", "-")
        return (
            _fmt(np.mean(arr), 3),
            _fmt(np.median(arr), 3),
            _fmt(np.std(arr, ddof=1) if len(arr) > 1 else 0.0, 3),
            _fmt(np.min(arr), 3),
            _fmt(np.max(arr), 3),
        )

    moves_row = _desc(totals)
    p1_row = _desc(p1_shots)
    p2_row = _desc(p2_shots)
    a1_row = _desc(p1_acc)
    a2_row = _desc(p2_acc)

    metric_data = [
        ["Metric", "Mean", "Median", "Std", "Min", "Max"],
        ["Total moves (shots)", *moves_row],
        ["P1 shots", *p1_row],
        ["P2 shots", *p2_row],
        ["P1 accuracy", *a1_row],
        ["P2 accuracy", *a2_row],
    ]
    metric_table = Table(metric_data, colWidths=[6.0*cm, 2.0*cm, 2.0*cm, 2.0*cm, 2.0*cm, 2.0*cm])
    metric_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#202020")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("GRID", (0,0), (-1,-1), 0.5, colors.grey),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("ALIGN", (1,1), (-1,-1), "CENTER"),
    ]))
    story.append(Paragraph("<b>Gameplay metrics</b>", styles["Heading2"]))
    story.append(metric_table)
    story.append(Spacer(1, 0.4 * cm))

    story.append(Paragraph(
        "<b>Notes:</b><br/>"
        "• <b>Total moves</b> = total number of shots taken by both players until the game ends.<br/>"
        "• <b>Shots (P1/P2)</b> are counted from each player's search grid (non-'U' cells).<br/>"
        "• <b>Accuracy</b> = hits / shots, where hits are 'H' or 'S' cells on the search grid.<br/>",
        style_small
    ))

    doc.build(story)
