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

#Creates a timestamped folder structure for experiment outputs.
def create_report_folders(base_dir="reports"):
    #Create base 'reports' folder if it doesn't exist
    os.makedirs(base_dir, exist_ok=True)

    #Create timestamped subfolder name
    timestamp = datetime.now().strftime("report_%Y-%m-%d_%H-%M-%S")
    report_dir = os.path.join(base_dir, timestamp)

    #Create main report folder + subfolders
    per_ai_dir = os.path.join(report_dir, "Per_ai_data")
    comparison_dir = os.path.join(report_dir, "AI_comparison")
    os.makedirs(per_ai_dir, exist_ok=True)
    os.makedirs(comparison_dir, exist_ok=True)

    return per_ai_dir, comparison_dir

#Descriptive stats
def descriptive_stats_for_ai(values, trim_prop=0.10):
    n = len(values)
    mean_val = float(np.mean(values))
    median_val = float(np.median(values))
    trimmed_mean_val = float(stats.trim_mean(values, proportiontocut=trim_prop))
    std_val = float(stat.stdev(values)) if n >= 2 else float('nan')
    var_val = std_val**2 if n >= 2 else float('nan')
    q1, q3 = np.percentile(values, [25, 75], method="linear")
    iqr_val = float(q3 - q1)
    min_val = float(np.min(values))
    max_val = float(np.max(values))
    range_val = float(max_val - min_val)
    quantile_levels = [10, 25, 50, 75, 90, 95]
    quantiles = {f"P{p}": float(np.percentile(values, p, method="linear")) for p in quantile_levels}
    skew_val = float(stats.skew(values, bias=False)) if n >= 3 else float('nan')
    kurt_excess_val = float(stats.kurtosis(values, fisher=True, bias=False)) if n >= 4 else float('nan')
    cv_val = float(std_val / mean_val) if np.isfinite(std_val) and mean_val != 0 else float('inf')
    if n >= 2:
        se = stats.sem(values, ddof=1)
        ci_low, ci_high = stats.t.interval(0.95, df=n-1, loc=mean_val, scale=se)
        ci_mean_95 = (float(ci_low), float(ci_high))
    else:
        ci_mean_95 = (float('nan'), float('nan'))
    p95 = float(np.percentile(values, 95, method="linear"))
    tail95 = [value for value in values if value >= p95]
    cvar95 = float(np.mean(tail95)) if len(tail95) > 0 else float('nan')
    
    return {
        "n": n, "mean": mean_val, "median": median_val, "trimmed_mean_10pct": trimmed_mean_val,
        "std": std_val, "var": var_val, "iqr": iqr_val, "min": min_val, "max": max_val,
        "range": range_val, "skew": skew_val, "kurtosis_excess": kurt_excess_val, "cv": cv_val,
        "ci95_mean": ci_mean_95, "p95": p95, "cvar95": cvar95, "quantiles": quantiles}

#Write one PDF per AI
def write_ai_stats_to_pdf(results_dict, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    styles = getSampleStyleSheet()
    normal = styles['Normal']
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], alignment=1)

    for ai_name, values in results_dict.items():
        stats_data = descriptive_stats_for_ai(values)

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
            ["95% CI for Mean", f"({stats_data['ci95_mean'][0]:.2f}, {stats_data['ci95_mean'][1]:.2f})"],
            ["P95 (95th percentile)", f"{stats_data['p95']:.2f}"],
            ["CVaR95 (avg worst 5%)", f"{stats_data['cvar95']:.2f}"],
        ]

        table = Table(data_table, colWidths=[7 * cm, 7 * cm])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(table)
        elements.append(Spacer(1, 0.5 * cm))

        #Quantiles
        elements.append(Paragraph("<b>Selected Quantiles</b>", styles['Heading2']))
        q_table = [["Quantile", "Value"]]
        for k, v in stats_data["quantiles"].items():
            q_table.append([k, f"{v:.2f}"])
        qtab = Table(q_table, colWidths=[7 * cm, 7 * cm])
        qtab.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey)
        ]))
        elements.append(qtab)

        #Build PDF
        doc.build(elements)
        print(f"Saved: {filename}")

