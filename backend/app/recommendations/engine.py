"""Actionable retention recommendation engine and financial ROI simulator."""

from __future__ import annotations

from typing import Any, Dict, List


def generate_recommendations(
    risk_category: str,
    segment: str,
    customer_data: Dict[str, Any] | None = None,
) -> List[Dict[str, Any]]:
    """Generate tailored retention playbooks with problem, action, benefit, priority, and reason."""
    data = customer_data or {}
    recency = float(data.get("recency", 0))
    monetary = float(data.get("monetary", 0))
    tickets = float(data.get("support_tickets", 0))
    csat = float(data.get("satisfaction_score", 4.0))
    return_rate = float(data.get("return_rate", 0))
    discount_pct = float(data.get("avg_discount_pct", 0))
    opt_in = bool(data.get("email_opt_in", True))

    recs: List[Dict[str, Any]] = []

    if risk_category == "Critical":
        recs.append({
            "id": "crit-winback",
            "problem": f"Severe inactivity risk ({int(recency)}d recency) in {segment} segment.",
            "action": "Launch immediate 72-hour personalized win-back offer (15-20% voucher + free express shipping) via email & SMS.",
            "benefit": "Historically recovers 18-28% of high-propensity churners within 14 days.",
            "priority": "Critical",
            "reason": f"Churn probability exceeds 80%; lifetime value of ${monetary:,.0f} is at immediate loss risk.",
            "expected_lift_pct": 22.0,
            "estimated_cost_per_customer": 18.0,
            "channel": "Email + SMS + Retargeting",
        })
        if monetary >= 500 or segment in ("Can't Lose Them", "Champions", "Loyal Customers"):
            recs.append({
                "id": "crit-concierge",
                "problem": "High-value relationship slipping without human touchpoint.",
                "action": "Assign customer success concierge for direct outreach call or personalized Loom video check-in.",
                "benefit": "Protects top-decile CLV while uncovering root cause of disengagement.",
                "priority": "Critical",
                "reason": "Direct outreach yields 2.4x higher reactivation for high-CLV accounts than automated email alone.",
                "expected_lift_pct": 31.0,
                "estimated_cost_per_customer": 25.0,
                "channel": "Concierge / Phone",
            })

    elif risk_category == "High":
        recs.append({
            "id": "high-reactivation",
            "problem": f"Engagement velocity declining ({int(recency)} days since last purchase).",
            "action": "Trigger 3-step replenishment & dynamic product recommendation sequence with tiered 10-12% incentive.",
            "benefit": "Re-establishes purchase cadence before account transitions to Critical churn.",
            "priority": "High",
            "reason": "Churn probability is 60-80%; early intervention lowers required discount margin by ~35%.",
            "expected_lift_pct": 16.5,
            "estimated_cost_per_customer": 10.5,
            "channel": "Email Sequence",
        })

    elif risk_category == "Medium":
        recs.append({
            "id": "med-nudge",
            "problem": "Moderate drift from historical ordering cadence.",
            "action": "Send loyalty points reminder, early-access drop invite, or personalized bundle cross-sell (no heavy discount).",
            "benefit": "Increases repeat purchase rate while preserving gross margin.",
            "priority": "Medium",
            "reason": "Customers at 30-60% risk respond well to value-add perks rather than deep discounting.",
            "expected_lift_pct": 11.0,
            "estimated_cost_per_customer": 4.2,
            "channel": "Email + In-App",
        })

    else:  # Low
        recs.append({
            "id": "low-advocacy",
            "problem": "Low churn risk; opportunity to grow share-of-wallet and referrals.",
            "action": "Enroll in VIP tier / referral rewards program ('Give $20, Get $20') and invite product reviews.",
            "benefit": "Expands CLV by 12-18% and lowers blended acquisition cost via organic referrals.",
            "priority": "Low",
            "reason": "Healthy engagement profile makes this cohort ideal for expansion & advocacy rather than discounts.",
            "expected_lift_pct": 14.0,
            "estimated_cost_per_customer": 3.0,
            "channel": "VIP Email + Referral Portal",
        })

    # Behavioral trigger add-ons
    if tickets >= 2 or csat < 3.4:
        recs.append({
            "id": "beh-service-recovery",
            "problem": f"Service friction detected ({int(tickets)} support tickets, {csat:.1f}/5 CSAT).",
            "action": "Trigger automated service-recovery apology with priority support routing and goodwill credit.",
            "benefit": "Eliminates silent detractor churn and lifts CSAT by +0.7 points on average.",
            "priority": "High" if risk_category in ("High", "Critical") else "Medium",
            "reason": "Unresolved support friction is one of the strongest compounding drivers of permanent churn.",
            "expected_lift_pct": 15.0,
            "estimated_cost_per_customer": 12.0,
            "channel": "Support Outreach",
        })

    if return_rate >= 0.15:
        recs.append({
            "id": "beh-fit-guidance",
            "problem": f"Elevated return rate ({return_rate*100:.1f}%) eroding net retention.",
            "action": "Deliver size/fit guides, post-purchase usage tips, and exchange-first return workflow.",
            "benefit": "Reduces avoidable returns by up to 22% and improves repeat confidence.",
            "priority": "Medium",
            "reason": "High return ratios correlate strongly with declining repeat purchase probability.",
            "expected_lift_pct": 9.0,
            "estimated_cost_per_customer": 2.5,
            "channel": "Post-Purchase Email",
        })

    if not opt_in:
        recs.append({
            "id": "beh-channel-expansion",
            "problem": "Customer opted out of marketing email channel.",
            "action": "Use non-email retention touchpoints: paid social custom audiences, SMS consent prompt, or packing-slip QR offer.",
            "benefit": "Prevents blind spots for unreachable at-risk segments.",
            "priority": "Medium",
            "reason": "Standard lifecycle email sequences cannot reach opted-out buyers.",
            "expected_lift_pct": 8.0,
            "estimated_cost_per_customer": 6.0,
            "channel": "Paid Social / Direct Mail",
        })

    if discount_pct >= 18.0:
        recs.append({
            "id": "beh-margin-guard",
            "problem": f"Heavy discount dependency ({discount_pct:.1f}% avg discount).",
            "action": "Shift offer structure from percentage discounts to value-adds (free gift, bonus points, bundle shipping).",
            "benefit": "Protects contribution margin while sustaining retention lift.",
            "priority": "Low",
            "reason": "Repeated steep discounting trains price sensitivity and reduces net CLV.",
            "expected_lift_pct": 7.5,
            "estimated_cost_per_customer": 4.0,
            "channel": "CRM Offer Engine",
        })

    return recs


def get_segment_playbooks() -> List[Dict[str, Any]]:
    """Return strategic retention playbooks across all 4 risk tiers."""
    return [
        {
            "risk_category": "Critical",
            "threshold": "> 80%",
            "color": "#ef4444",
            "headline": "Emergency Win-Back & Concierge Rescue",
            "recommendations": generate_recommendations("Critical", "Can't Lose Them", {"recency": 145, "monetary": 1200, "support_tickets": 2, "satisfaction_score": 2.9}),
        },
        {
            "risk_category": "High",
            "threshold": "60% – 80%",
            "color": "#f97316",
            "headline": "Proactive Reactivation & Replenishment",
            "recommendations": generate_recommendations("High", "At Risk", {"recency": 88, "monetary": 680, "support_tickets": 1, "satisfaction_score": 3.4}),
        },
        {
            "risk_category": "Medium",
            "threshold": "30% – 60%",
            "color": "#f59e0b",
            "headline": "Margin-Safe Nudge & Cross-Sell",
            "recommendations": generate_recommendations("Medium", "Need Attention", {"recency": 46, "monetary": 510, "return_rate": 0.16, "satisfaction_score": 3.8}),
        },
        {
            "risk_category": "Low",
            "threshold": "< 30%",
            "color": "#10b981",
            "headline": "VIP Loyalty, Expansion & Advocacy",
            "recommendations": generate_recommendations("Low", "Champions", {"recency": 14, "monetary": 1450, "satisfaction_score": 4.6}),
        },
    ]


def simulate_financial_impact(
    num_targeted: int,
    response_rate: float,
    retention_rate: float,
    avg_customer_value: float,
    discount_pct: float,
    campaign_cost_per_customer: float,
) -> Dict[str, Any]:
    """Calculate live ROI and financial recovery metrics for a retention campaign."""
    responded = num_targeted * (response_rate / 100.0)
    retained = responded * (retention_rate / 100.0)
    gross_recovered = retained * avg_customer_value
    discount_cost = gross_recovered * (discount_pct / 100.0)
    campaign_cost = num_targeted * campaign_cost_per_customer
    total_cost = campaign_cost + discount_cost
    net_benefit = gross_recovered - total_cost
    roi_pct = (net_benefit / total_cost * 100.0) if total_cost > 0 else 0.0
    payback_ratio = (gross_recovered / total_cost) if total_cost > 0 else 0.0

    # Break-even retention rate given response_rate, discount, cost, value
    net_unit_value = avg_customer_value * (1.0 - discount_pct / 100.0)
    if responded > 0 and net_unit_value > 0:
        breakeven_retained = campaign_cost / net_unit_value
        breakeven_ret_pct = min(100.0, breakeven_retained / responded * 100.0)
    else:
        breakeven_ret_pct = 100.0

    return {
        "num_targeted": int(num_targeted),
        "responded_customers": int(round(responded)),
        "retained_customers": int(round(retained)),
        "gross_recovered_revenue": round(gross_recovered, 2),
        "discount_cost": round(discount_cost, 2),
        "campaign_cost": round(campaign_cost, 2),
        "total_cost": round(total_cost, 2),
        "net_benefit": round(net_benefit, 2),
        "roi_pct": round(roi_pct, 1),
        "breakeven_retention_rate": round(breakeven_ret_pct, 1),
        "payback_ratio": round(payback_ratio, 2),
    }
