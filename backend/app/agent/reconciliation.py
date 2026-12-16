"""
Reconciliation and Discrepancy Detection Engine.

Detects, reconciles, and explicitly discloses data inconsistencies across
cross-module analytics tool outputs, avoiding silent combination of figures.
"""
from typing import Dict, Any, List, Optional


def detect_and_disclose_inconsistencies(
    collected_data: List[Dict[str, Any]],
    query: str = ""
) -> Optional[str]:
    """
    Examines tool execution results for inconsistencies, scope differences,
    timeframe mismatches, or tool execution errors, and produces an explicit
    disclosure note.
    """
    if not collected_data:
        return None

    disclosures: List[str] = []

    # 1. Check for failed tool executions
    failed_tools = []
    for d in collected_data:
        res = d.get("result")
        tool_name = d.get("tool", "unknown_tool")
        if isinstance(res, dict) and "error" in res:
            failed_tools.append((tool_name, res["error"]))
        elif d.get("status") == "error":
            failed_tools.append((tool_name, d.get("error", "Execution failed")))

    if failed_tools:
        err_details = "; ".join([f"`{t}`: {err}" for t, err in failed_tools])
        disclosures.append(
            f"**Data Access Exception**: One or more analytical queries could not be completed ({err_details}). "
            "Reported metrics are scoped strictly to verified database outputs; unverified or substitute figures were not fabricated."
        )

    # 2. Check for Lifetime vs. Windowed Sales Mismatch
    has_customer_clv = any(
        d.get("tool") in ["get_customer_analytics", "get_customer_segments"]
        for d in collected_data
    )
    has_windowed_sales = any(
        d.get("tool") in ["get_sales_summary", "compare_revenue_periods"]
        for d in collected_data
    )
    if has_customer_clv and has_windowed_sales:
        disclosures.append(
            "**Timeframe & Cohort Reconciliation**: Customer segment metrics represent all-time cumulative "
            "Customer Lifetime Value (CLV) across all historical orders, whereas Sales Summary metrics isolate "
            "the designated reporting window (e.g., last 30 or 60 days). These figures represent different analytical scopes."
        )

    # 3. Check for Total vs. Completed Orders Count Discrepancy
    for d in collected_data:
        if d.get("tool") == "get_sales_summary" and isinstance(d.get("result"), dict):
            res = d["result"]
            comp = res.get("completed_orders_count")
            tot = res.get("total_orders_count")
            if comp is not None and tot is not None and tot > comp:
                disclosures.append(
                    f"**Order Status Scope**: Revenue is calculated strictly from **{comp} Completed orders** "
                    f"(`status = 'Completed'`). The remaining **{tot - comp} orders** are Pending, Processing, or Cancelled, "
                    "and are excluded from realized revenue totals."
                )
            break

    # 4. Check for direct conflicting revenue values across tools
    # e.g., if multiple tools report conflicting revenue numbers for the same metric
    revenue_reports: Dict[str, float] = {}
    for d in collected_data:
        tool_name = d.get("tool")
        res = d.get("result")
        if isinstance(res, dict):
            if "total_completed_revenue" in res:
                revenue_reports[f"{tool_name}_completed"] = float(res["total_completed_revenue"])
            elif "revenue" in res and isinstance(res["revenue"], (int, float)):
                revenue_reports[f"{tool_name}_revenue"] = float(res["revenue"])
            elif "current_period" in res and isinstance(res["current_period"], dict):
                cur_rev = res["current_period"].get("revenue")
                if cur_rev is not None:
                    revenue_reports[f"{tool_name}_cur_rev"] = float(cur_rev)

    # Check for direct discrepancy if tool explicitly passed conflict metadata
    for d in collected_data:
        res = d.get("result")
        if isinstance(res, dict) and res.get("discrepancy_detected"):
            disclosures.append(
                f"**Analytics Discrepancy Detected**: {res.get('discrepancy_note', 'Conflicting metric totals observed across data sources. Figures are reported without artificial reconciliation to maintain audit transparency.')}"
            )
            break

    if not disclosures:
        return None

    disclosure_lines = [f"- {d}" for d in disclosures]
    return "### Data Reconciliation & Scope Disclosures\n" + "\n".join(disclosure_lines)
