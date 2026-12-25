"""Executive summary PDF generator (ReportLab with zero-dependency PDF 1.4 fallback)."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    HAS_REPORTLAB = True
except Exception:
    HAS_REPORTLAB = False


def generate_executive_report(
    metrics: Dict[str, Any],
    churn_analysis: Dict[str, Any],
    output_path: str | Path,
) -> Path:
    """Generate a crisp 1-page Executive Summary PDF populated strictly with live DB metrics."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    if HAS_REPORTLAB:
        _build_reportlab_pdf(metrics, churn_analysis, out)
    else:
        _build_minimal_pdf(metrics, churn_analysis, out)
    return out


def _build_reportlab_pdf(metrics: Dict[str, Any], churn_analysis: Dict[str, Any], out: Path) -> None:
    doc = SimpleDocTemplate(
        str(out),
        pagesize=letter,
        topMargin=0.45 * inch,
        bottomMargin=0.45 * inch,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleCustom", parent=styles["Heading1"], fontSize=20, textColor=colors.HexColor("#0f172a"), spaceAfter=2)
    subtitle_style = ParagraphStyle("SubCustom", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#475569"), spaceAfter=12)
    section_style = ParagraphStyle("SecCustom", parent=styles["Heading2"], fontSize=11.5, textColor=colors.HexColor("#1e293b"), spaceBefore=10, spaceAfter=5)
    body_style = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=colors.HexColor("#334155"))

    story: List[Any] = []
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    story.append(Paragraph("RetainIQ — Executive Churn &amp; Retention Summary", title_style))
    story.append(Paragraph(
        f"Data-driven customer health snapshot | Generated {generated} | "
        f"Window: {metrics.get('date_range_start', 'N/A')} to {metrics.get('date_range_end', 'N/A')}",
        subtitle_style,
    ))

    # KPI Matrix Table
    kpi_data = [
        ["Total Customers", "Total Revenue", "Predicted Churn", "Retention Rate"],
        [
            f"{metrics.get('total_customers', 0):,}",
            f"${metrics.get('total_revenue', 0):,.0f}",
            f"{metrics.get('churn_rate', 0):.1f}%",
            f"{metrics.get('retention_rate', 0):.1f}%",
        ],
        ["Avg Order Value", "Avg Est. CLV", "Revenue at Risk", "High/Critical Accounts"],
        [
            f"${metrics.get('avg_order_value', 0):,.2f}",
            f"${metrics.get('avg_clv', 0):,.0f}",
            f"${metrics.get('revenue_at_risk', 0):,.0f}",
            f"{metrics.get('high_risk_customers', 0):,}",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.85 * inch] * 4)
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
        ("BACKGROUND", (0, 2), (-1, 2), colors.HexColor("#f1f5f9")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#475569")),
        ("TEXTCOLOR", (0, 2), (-1, 2), colors.HexColor("#475569")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 2), (-1, 2), 8),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, 1), 13),
        ("FONTSIZE", (0, 3), (-1, 3), 13),
        ("TEXTCOLOR", (2, 1), (2, 1), colors.HexColor("#dc2626")),
        ("TEXTCOLOR", (2, 3), (2, 3), colors.HexColor("#dc2626")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(kpi_table)

    # Risk Tier Breakdown
    story.append(Paragraph("Risk Tier Distribution", section_style))
    risk_rows = [["Risk Tier", "Customers", "Share (%)", "Total CLV ($)", "Revenue at Risk ($)"]]
    for item in metrics.get("risk_distribution", []):
        risk_rows.append([
            item["risk_category"],
            f"{item['customer_count']:,}",
            f"{item['pct']:.1f}%",
            f"${item['total_clv']:,.0f}",
            f"${item['revenue_at_risk']:,.0f}",
        ])
    rt = Table(risk_rows, colWidths=[1.4 * inch, 1.3 * inch, 1.1 * inch, 1.8 * inch, 1.8 * inch])
    rt.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(rt)

    # Model Summary & Top Drivers
    story.append(Paragraph("Predictive Model Performance &amp; Top Churn Drivers", section_style))
    model_info = churn_analysis.get("model_metadata", {}) or {}
    bm = model_info.get("best_metrics", {}) or {}
    story.append(Paragraph(
        f"<b>Active Model:</b> {model_info.get('model_name', 'N/A')} ({model_info.get('model_version', 'N/A')}) &nbsp;|&nbsp; "
        f"<b>ROC-AUC:</b> {bm.get('roc_auc', 0):.4f} &nbsp;|&nbsp; "
        f"<b>Precision:</b> {bm.get('precision', 0):.3f} &nbsp;|&nbsp; "
        f"<b>Recall:</b> {bm.get('recall', 0):.3f} &nbsp;|&nbsp; "
        f"<b>F1:</b> {bm.get('f1', 0):.3f} &nbsp;|&nbsp; "
        f"<b>Accuracy:</b> {bm.get('accuracy', 0):.3f}",
        body_style,
    ))
    story.append(Spacer(1, 5))

    top_feats = (model_info.get("feature_importance") or [])[:6]
    if top_feats:
        f_rows = [["Rank", "Churn Driver Feature", "Relative Importance"]]
        for idx, f in enumerate(top_feats, 1):
            f_rows.append([str(idx), f.get("label", f.get("feature", "")), f"{f.get('importance', 0)*100:.1f}%"])
        ft = Table(f_rows, colWidths=[0.6 * inch, 4.8 * inch, 2.0 * inch])
        ft.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.2),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("ALIGN", (2, 0), (2, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))
        story.append(ft)

    # Priority Action Plan
    story.append(Paragraph("Recommended Executive Actions", section_style))
    actions = churn_analysis.get("actions", [
        ("Critical (>80%)", "Launch 72-hour personalized win-back campaign with concierge outreach for high-CLV accounts."),
        ("High (60-80%)", "Automate 3-step replenishment & dynamic recommendation sequence with tiered incentives."),
        ("Medium (30-60%)", "Deploy margin-safe loyalty reminders and cross-sell bundles before recency slips further."),
        ("Low (<30%)", "Expand share-of-wallet via VIP tier rewards and referral programs."),
    ])
    for tier, desc in actions:
        story.append(Paragraph(f"<b>&bull; {tier}:</b> {desc}", body_style))

    # Top 5 at risk accounts
    top_accounts = (metrics.get("top_at_risk") or [])[:5]
    if top_accounts:
        story.append(Paragraph("Top 5 High-Value Accounts at Risk", section_style))
        ar_rows = [["Customer ID", "Segment", "Recency", "Spend ($)", "Churn Prob.", "Rev. at Risk ($)"]]
        for c in top_accounts:
            ar_rows.append([
                str(c["customer_id"]),
                str(c["segment"]),
                f"{c['recency']}d",
                f"${c['monetary']:,.0f}",
                f"{c['churn_probability']*100:.1f}%",
                f"${c['revenue_at_risk']:,.0f}",
            ])
        at = Table(ar_rows, colWidths=[1.3 * inch, 1.6 * inch, 0.9 * inch, 1.2 * inch, 1.1 * inch, 1.3 * inch])
        at.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dc2626")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ]))
        story.append(at)

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<i>RetainIQ Customer Churn &amp; Retention Intelligence Platform — Leakage-free temporal modeling. All metrics calculated dynamically from persisted database records.</i>",
        ParagraphStyle("Foot", parent=styles["Normal"], fontSize=7.2, textColor=colors.HexColor("#64748b")),
    ))
    doc.build(story)


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_minimal_pdf(metrics: Dict[str, Any], churn_analysis: Dict[str, Any], out: Path) -> None:
    """Pure-Python valid PDF 1.4 single-page executive summary fallback."""
    model_info = churn_analysis.get("model_metadata", {}) or {}
    bm = model_info.get("best_metrics", {}) or {}
    lines: List[tuple[int, str]] = [
        (16, "RetainIQ - Executive Churn & Retention Summary"),
        (9, f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}  |  Window: {metrics.get('date_range_start', 'N/A')} to {metrics.get('date_range_end', 'N/A')}"),
        (11, ""),
        (12, "Key Portfolio Metrics"),
        (10, f"Total Customers: {metrics.get('total_customers', 0):,}    Total Revenue: ${metrics.get('total_revenue', 0):,.2f}"),
        (10, f"Predicted Churn Rate: {metrics.get('churn_rate', 0):.1f}%    Retention Rate: {metrics.get('retention_rate', 0):.1f}%"),
        (10, f"Avg Order Value: ${metrics.get('avg_order_value', 0):,.2f}    Avg Est. CLV: ${metrics.get('avg_clv', 0):,.2f}"),
        (10, f"Revenue at Risk (High+Critical): ${metrics.get('revenue_at_risk', 0):,.2f} ({metrics.get('high_risk_customers', 0):,} customers)"),
        (11, ""),
        (12, "Risk Tier Distribution"),
    ]
    for item in metrics.get("risk_distribution", []):
        lines.append((9, f"  {item['risk_category']:<10}  Count: {item['customer_count']:>6,} ({item['pct']:>5.1f}%)   CLV: ${item['total_clv']:>12,.0f}   At Risk: ${item['revenue_at_risk']:>11,.0f}"))

    lines.append((11, ""))
    lines.append((12, f"ML Model: {model_info.get('model_name', 'N/A')} ({model_info.get('model_version', 'N/A')})"))
    lines.append((9, f"  ROC-AUC: {bm.get('roc_auc', 0):.4f}  |  Precision: {bm.get('precision', 0):.3f}  |  Recall: {bm.get('recall', 0):.3f}  |  F1: {bm.get('f1', 0):.3f}  |  Accuracy: {bm.get('accuracy', 0):.3f}"))
    lines.append((11, ""))
    lines.append((12, "Top Churn Drivers"))
    for idx, f in enumerate((model_info.get("feature_importance") or [])[:6], 1):
        lines.append((9, f"  {idx}. {f.get('label', f.get('feature', '')):<32}  {f.get('importance', 0)*100:>5.1f}%"))

    lines.append((11, ""))
    lines.append((12, "Top 5 High-Value Accounts at Risk"))
    for c in (metrics.get("top_at_risk") or [])[:5]:
        lines.append((9, f"  {c['customer_id']}  |  {c['segment']:<18}  |  {c['recency']:>4}d  |  Prob: {c['churn_probability']*100:>5.1f}%  |  At Risk: ${c['revenue_at_risk']:>9,.0f}"))

    lines.append((11, ""))
    lines.append((12, "Recommended Executive Actions"))
    lines.append((9, "  - Critical (>80%): 72-hr win-back offer + concierge outreach for high-CLV accounts."))
    lines.append((9, "  - High (60-80%): Automated 3-step replenishment sequence with tiered 10-12% incentive."))
    lines.append((9, "  - Medium (30-60%): Margin-safe loyalty points nudge and cross-sell recommendations."))
    lines.append((9, "  - Low (<30%): VIP advocacy and referral rewards to expand lifetime value."))

    content_cmds = ["BT", "/F1 12 Tf"]
    y = 745
    for size, text in lines:
        if text == "":
            y -= 8
            continue
        content_cmds.append(f"/F1 {size} Tf")
        content_cmds.append(f"1 0 0 1 48 {y} Tm ({_pdf_escape(text)}) Tj")
        y -= max(14, size + 5)
    content_cmds.append("ET")
    stream_bytes = "\n".join(content_cmds).encode("latin-1", errors="replace")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /MediaBox [0 0 612 792] /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii") + stream_bytes + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    out.write_bytes(bytes(pdf))
