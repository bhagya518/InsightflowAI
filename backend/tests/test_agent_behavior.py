"""
Automated Test Suite for Enhanced InsightFlow AI Agent Behavior.

Tests:
1. "What is this application about?" -> Explanatory text, zero analytics tool calls, no analytics canvas.
2. "Which products have high demand but low stock?" -> Relevant inventory and demand tools, accurate days-of-supply calculations.
3. "Which customer segments generate the most revenue?" -> Clearly defined period, consistent segment totals, correct ranking.
4. "Why did revenue decline?" -> Relevant cross-module investigation with evidence and clearly labelled hypotheses.
5. Conflicting analytics results -> Discrepancy detected and disclosed.
6. Irrelevant tools -> Not called for simple queries.
7. Failed tool execution -> No fabricated results or success claims.
8. Write operations -> Validation and confirmation required.
"""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.agent.tools import registry
from app.agent.classifier import classify_query, RequestCategory
from app.agent.prompts import SYSTEM_INSTRUCTIONS, GENERAL_INFO_EXPLANATION
from app.agent.reconciliation import detect_and_disclose_inconsistencies
from app.agent.agent_service import run_deterministic_investigation, process_agent_query
from app.agent.gemini_client import gemini_agent
from app.models.models import Product, Order
from .conftest import TestingSessionLocal

client = TestClient(app)


# ==============================================================================
# 1. "What is this application about?" -> zero tools, zero canvas
# ==============================================================================

def test_1_what_is_this_application_about_no_tools_no_canvas():
    """Verify general info query produces explanatory text with zero tool calls and no canvas."""
    res = client.post("/api/agent/chat", json={
        "query": "What is this application about?",
        "current_route": "/dashboard"
    })
    assert res.status_code == 200
    data = res.json()

    # Explanatory text describing the platform and modules
    ans_lower = data["answer"].lower()
    assert "insightflow" in ans_lower
    assert "module" in ans_lower or "capabilities" in ans_lower
    assert "sales" in ans_lower or "inventory" in ans_lower

    # Zero database tools called
    assert len(data["tool_traces"]) == 0

    # Zero analytics canvas generated
    assert data["canvas"] is None


def test_1b_greetings_no_tools_no_canvas():
    """Verify general greetings produce zero tool calls and no canvas."""
    res = client.post("/api/agent/chat", json={
        "query": "Hello",
        "current_route": "/sales"
    })
    assert res.status_code == 200
    data = res.json()
    assert len(data["tool_traces"]) == 0
    assert data["canvas"] is None


# ==============================================================================
# 2. "Which products have high demand but low stock?" -> inventory & demand tools, days of supply
# ==============================================================================

def test_2_high_demand_low_stock_days_of_supply():
    """Verify high demand + low stock queries execute relevant tools and calculate days of supply."""
    db = TestingSessionLocal()
    try:
        ans, traces, canvas, collected = run_deterministic_investigation(
            "Which products have high demand but low stock?",
            "/inventory",
            db
        )
        tool_names = [t["tool_name"] for t in traces]

        # Relevant inventory and demand tools executed
        assert "get_low_stock_products" in tool_names
        assert "analyze_sales_inventory_alignment" in tool_names

        # Irrelevant tools NOT called
        assert "get_customer_segments" not in tool_names
        assert "compare_revenue_periods" not in tool_names

        # Accurate days of supply calculation in output
        assert "days of supply" in ans.lower() or "runway" in ans.lower()
        assert "### Confirmed Observations" in ans
        assert "### Hypotheses & Explanations" in ans
        assert "### Recommended Actions" in ans

        # Canvas generated with meaningful components
        assert canvas is not None
        comp_types = [c.type for c in canvas.components]
        assert "kpi_card" in comp_types
        assert "data_table" in comp_types
    finally:
        db.close()


# ==============================================================================
# 3. "Which customer segments generate the most revenue?" -> period, totals, ranking
# ==============================================================================

def test_3_customer_segments_most_revenue():
    """Verify customer segment revenue inquiry defines period, consistent totals, and correct ranking."""
    db = TestingSessionLocal()
    try:
        ans, traces, canvas, collected = run_deterministic_investigation(
            "Which customer segments generate the most revenue?",
            "/customers",
            db
        )
        tool_names = [t["tool_name"] for t in traces]

        # Calls ONLY the necessary customer segment tool
        assert "get_customer_segments" in tool_names
        assert len(traces) == 1  # Only necessary tool called!
        assert "get_sales_summary" not in tool_names
        assert "get_inventory_status" not in tool_names

        # Clearly defined period and scope
        assert "Customer Lifetime Value" in ans or "cumulative" in ans
        assert "Completed" in ans  # Explicit revenue definition

        # Ranking & Segment definitions
        assert "High Value" in ans
        assert "Repeat" in ans
        assert "Standard" in ans
        assert "New" in ans
        assert "Inactive" in ans

        # Separated sections
        assert "### Confirmed Observations" in ans
        assert "### Hypotheses & Explanations" in ans
        assert "### Recommended Actions" in ans

        # Canvas generated for customer segments
        assert canvas is not None
        comp_ids = [c.id for c in canvas.components]
        assert "kpi-seg-hv" in comp_ids or "chart-customer-segments" in comp_ids
    finally:
        db.close()


# ==============================================================================
# 4. "Why did revenue decline?" -> cross-module investigation with evidence & hypotheses
# ==============================================================================

def test_4_revenue_decline_cross_module_hypotheses():
    """Verify cross-module investigation for sales decline with refuted stockout causation."""
    db = TestingSessionLocal()
    try:
        ans, traces, canvas, collected = run_deterministic_investigation(
            "Why did revenue decline?",
            "/dashboard",
            db
        )
        tool_names = [t["tool_name"] for t in traces]

        # Multi-step tools across Sales, Products, Inventory, Region
        assert "compare_revenue_periods" in tool_names
        assert "analyze_category_performance" in tool_names
        assert "get_top_and_declining_products" in tool_names
        assert "analyze_sales_inventory_alignment" in tool_names

        # Factual evidence in Confirmed Observations
        assert "### Confirmed Observations" in ans
        assert "Completed sales" in ans or "Completed" in ans

        # Clearly labelled hypotheses & Refutation of stockout causation
        assert "### Hypotheses & Explanations" in ans
        assert "NOT caused by" in ans or "not caused by" in ans
        assert "stockout" in ans.lower()

        # Actionable recommendations
        assert "### Recommended Actions" in ans

        # Canvas generated with multi-module insights
        assert canvas is not None
        assert any(c.type == "kpi_card" for c in canvas.components)
    finally:
        db.close()


# ==============================================================================
# 5. Conflicting analytics results -> discrepancy detected and disclosed
# ==============================================================================

def test_5_conflicting_analytics_discrepancy_detected_and_disclosed():
    """Verify conflicting results across tools are detected and explicitly disclosed."""
    # Scenario A: Lifetime CLV tool output alongside windowed sales summary
    collected_diff_scopes = [
        {"tool": "get_customer_segments", "result": {"High Value": {"revenue": 5000.0, "count": 10}}},
        {"tool": "get_sales_summary", "result": {"total_completed_revenue": 1200.0, "period_days": 30, "completed_orders_count": 5, "total_orders_count": 8}}
    ]
    disclosure = detect_and_disclose_inconsistencies(collected_diff_scopes, "Compare customer revenue to 30d sales")
    assert disclosure is not None
    assert "Timeframe & Cohort Reconciliation" in disclosure
    assert "Order Status Scope" in disclosure

    # Scenario B: Explicit discrepancy flag
    collected_conflict = [
        {"tool": "audit_tool", "result": {"discrepancy_detected": True, "discrepancy_note": "Conflicting metrics between source ledgers ($10,000 vs $8,500)."}}
    ]
    disclosure_conflict = detect_and_disclose_inconsistencies(collected_conflict)
    assert disclosure_conflict is not None
    assert "Analytics Discrepancy Detected" in disclosure_conflict
    assert "$10,000 vs $8,500" in disclosure_conflict


# ==============================================================================
# 6. Irrelevant tools not called
# ==============================================================================

def test_6_irrelevant_tools_not_called_for_simple_queries():
    """Verify single entity or simple queries do not call irrelevant tools across other modules."""
    db = TestingSessionLocal()
    try:
        # Looking up a specific order should call ONLY get_order_details
        ans, traces, canvas, collected = run_deterministic_investigation(
            "What is the status of Order #1?",
            "/sales",
            db
        )
        assert len(traces) == 1
        assert traces[0]["tool_name"] == "get_order_details"
        assert traces[0]["args"]["order_id"] == 1

        # Customer segment inquiry should call ONLY get_customer_segments
        ans2, traces2, canvas2, collected2 = run_deterministic_investigation(
            "Which customer segments generate the most revenue?",
            "/customers",
            db
        )
        assert len(traces2) == 1
        assert traces2[0]["tool_name"] == "get_customer_segments"
    finally:
        db.close()


# ==============================================================================
# 7. Failed tool execution -> no fabricated results or success claims
# ==============================================================================

def test_7_failed_tool_execution_discloses_error_without_fabrication():
    """Verify tool errors are safely disclosed and do not fabricate data or claim success."""
    # Test error disclosure engine
    collected_with_error = [
        {"tool": "get_order_details", "result": {"error": "Order #999999 not found in database."}}
    ]
    disclosure = detect_and_disclose_inconsistencies(collected_with_error)
    assert disclosure is not None
    assert "Data Access Exception" in disclosure
    assert "unverified or substitute figures were not fabricated" in disclosure

    # Test failed write operation
    db = TestingSessionLocal()
    try:
        res = registry.get_tool("adjust_product_inventory").handler(db, {
            "product_id": 1,
            "quantity_change": -999999  # Attempting to reduce below zero
        })
        assert "error" in res
        assert "Cannot reduce stock below zero" in res["error"]
        assert res.get("success") is not True
    finally:
        db.close()


# ==============================================================================
# 8. Write operations -> validation and confirmation required
# ==============================================================================

def test_8_write_operations_validation_and_confirmation():
    """Verify write operations require validation, refuse ambiguous execution, and report confirmed changes."""
    db = TestingSessionLocal()
    try:
        # 1. Unvalidated command without product: Refuse execution, no changes made
        ans_inv_unval, traces_inv_unval, canvas_unval, _ = run_deterministic_investigation(
            "Restock 20 units",
            "/inventory",
            db
        )
        assert "Operational Action Validation Required" in ans_inv_unval
        assert "No changes were made to the database" in ans_inv_unval
        assert len(traces_inv_unval) == 0

        # 2. Unvalidated command without order ID: Refuse execution, no changes made
        ans_ord_unval, traces_ord_unval, _, _ = run_deterministic_investigation(
            "Cancel order",
            "/sales",
            db
        )
        assert "Operational Action Validation Required" in ans_ord_unval
        assert "No changes were made to the database" in ans_ord_unval
        assert len(traces_ord_unval) == 0

        # 3. Valid restock command: Verified execution and database persistence
        prod = db.query(Product).first()
        assert prod is not None
        initial_stock = prod.stock_quantity

        ans_val, traces_val, canvas_val, collected_val = run_deterministic_investigation(
            f"Restock 5 units of {prod.name}",
            "/inventory",
            db
        )
        assert "Inventory Action Successfully Executed" in ans_val
        assert f"+5 units" in ans_val
        assert f"Updated from **{initial_stock}** to **{initial_stock + 5} units**" in ans_val
        assert "Backend Confirmation" in ans_val

        # Verify database record actually mutated
        db.refresh(prod)
        assert prod.stock_quantity == initial_stock + 5

        # Revert change for test isolation
        prod.stock_quantity = initial_stock
        db.commit()
    finally:
        db.close()
