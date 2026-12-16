import asyncio
import os
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from google.genai import types

from app.database import Base, get_db
from app.main import app
from app.agent.tools import registry
from app.agent.session_store import session_store
from app.agent.agent_service import process_agent_query
from app.agent.gemini_client import gemini_agent
from app.schemas.schemas import CanvasSpecification
from .conftest import TestingSessionLocal

client = TestClient(app)

def make_genai_fc_response(tool_name: str, tool_args: dict):
    """Helper to mock a Google Gen AI SDK tool-call response."""
    mock_resp = MagicMock()
    mock_fc = MagicMock()
    mock_fc.name = tool_name
    mock_fc.args = tool_args
    mock_resp.function_calls = [mock_fc]
    mock_cand = MagicMock()
    mock_cand.content = types.Content(
        role="model",
        parts=[types.Part(function_call=types.FunctionCall(name=tool_name, args=tool_args))]
    )
    mock_resp.candidates = [mock_cand]
    mock_resp.text = None
    return mock_resp

def make_genai_multi_fc_response(calls: list):
    """Helper to mock multiple Google Gen AI SDK tool calls in a single turn."""
    mock_resp = MagicMock()
    fc_list = []
    parts = []
    for name, args in calls:
        mfc = MagicMock()
        mfc.name = name
        mfc.args = args
        fc_list.append(mfc)
        parts.append(types.Part(function_call=types.FunctionCall(name=name, args=args)))
    mock_resp.function_calls = fc_list
    mock_cand = MagicMock()
    mock_cand.content = types.Content(role="model", parts=parts)
    mock_resp.candidates = [mock_cand]
    mock_resp.text = None
    return mock_resp

def make_genai_text_response(text: str):
    """Helper to mock a Google Gen AI SDK final text response."""
    mock_resp = MagicMock()
    mock_resp.function_calls = None
    mock_resp.candidates = [
        MagicMock(content=types.Content(role="model", parts=[types.Part.from_text(text=text)]))
    ]
    mock_resp.text = text
    return mock_resp


# ==============================================================================
# TEST CRITERIA 1-10 (As defined in prompt section H)
# ==============================================================================

def test_1_basic_question_reaches_agent_service():
    """Criterion 1: A basic question reaches the agent service and returns structured response."""
    res = client.post("/api/agent/chat", json={
        "query": "What is our current business activity?",
        "current_route": "/dashboard"
    })
    assert res.status_code == 200
    data = res.json()
    assert "conversation_id" in data
    assert "answer" in data
    assert len(data["answer"]) > 0
    assert "tool_traces" in data
    assert len(data["tool_traces"]) > 0


def test_2_gemini_requests_approved_tool_receives_real_result():
    """Criterion 2: Gemini can request an approved tool and receive its real result."""
    async def _async_test():
        db = TestingSessionLocal()
        mock_client = MagicMock()
        mock_client.aio.models.generate_content = AsyncMock(side_effect=[
            make_genai_fc_response("get_sales_summary", {"days": 30}),
            make_genai_text_response("Confirmed: Recent 30-day sales reached substantial revenue across completed orders.")
        ])

        gemini_agent.set_client(mock_client)
        try:
            ans, traces, collected = await gemini_agent.run_investigation_loop(
                query="What was our recent revenue?",
                history=[],
                current_route="/sales",
                db=db
            )
            assert "Confirmed:" in ans
            assert len(traces) == 1
            assert traces[0]["tool_name"] == "get_sales_summary"
            assert traces[0]["status"] == "success"
            # Verify real data returned from actual database
            assert "total_completed_revenue" in collected[0]["result"]
            assert collected[0]["result"]["completed_orders_count"] > 0
        finally:
            gemini_agent.set_client(None)
            db.close()

    asyncio.run(_async_test())


def test_3_multiple_tools_called_in_one_investigation():
    """Criterion 3: Multiple tools can be called in one investigation."""
    async def _async_test():
        db = TestingSessionLocal()
        mock_client = MagicMock()
        mock_client.aio.models.generate_content = AsyncMock(side_effect=[
            make_genai_multi_fc_response([
                ("compare_revenue_periods", {"period_days": 30}),
                ("get_low_stock_products", {"limit": 5})
            ]),
            make_genai_text_response("Multi-module analysis shows revenue contraction alongside critical stockout risks.")
        ])

        gemini_agent.set_client(mock_client)
        try:
            ans, traces, collected = await gemini_agent.run_investigation_loop(
                query="Why did sales drop and which products are low in stock?",
                history=[],
                current_route="/dashboard",
                db=db
            )
            assert len(traces) == 2
            executed_names = [t["tool_name"] for t in traces]
            assert "compare_revenue_periods" in executed_names
            assert "get_low_stock_products" in executed_names
            assert len(collected) == 2
            assert "Multi-module analysis" in ans
        finally:
            gemini_agent.set_client(None)
            db.close()

    asyncio.run(_async_test())


def test_4_query_from_customers_page_queries_sales_and_inventory():
    """Criterion 4: A request from the Customers page can query Sales and Inventory."""
    res = client.post("/api/agent/chat", json={
        "query": "Why did sales decline this month?",
        "current_route": "/customers"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["current_route_context"] == "/customers"

    executed_tools = [t["tool_name"] for t in data["tool_traces"]]
    # Proves cross-module reach into Sales and Inventory from Customers route
    assert "compare_revenue_periods" in executed_tools or "analyze_category_performance" in executed_tools
    assert "analyze_sales_inventory_alignment" in executed_tools
    assert data["canvas"] is not None


def test_5_tool_arguments_validated_and_unknown_rejected():
    """Criterion 5: Tool arguments are validated and unknown tools are rejected."""
    db = TestingSessionLocal()
    # 1. Unknown tool rejected safely
    result, log = registry.execute("unregistered_exploit_tool", db, {"code": "import os"})
    assert "error" in result
    assert "not in approved tool registry" in result["error"]
    assert log.status == "error"

    # 2. Clamped arguments
    res_clamped = registry.get_tool("get_sales_summary").handler(db, {"days": -99})
    assert res_clamped["period_days"] >= 1

    res_max = registry.get_tool("get_sales_summary").handler(db, {"days": 99999})
    assert res_max["period_days"] <= 180

    # 3. Non-existent ID handled safely
    order_none = registry.get_tool("get_order_details").handler(db, {"order_id": 999999})
    assert "error" in order_none
    db.close()


def test_6_followup_questions_preserve_conversation_context():
    """Criterion 6: Follow-up questions preserve conversation context."""
    conv_id = "test-session-followup-context"
    # Turn 1
    res1 = client.post("/api/agent/chat", json={
        "query": "Why did sales decline this month?",
        "conversation_id": conv_id,
        "current_route": "/dashboard"
    })
    assert res1.status_code == 200
    assert res1.json()["conversation_id"] == conv_id

    # Turn 2
    res2 = client.post("/api/agent/chat", json={
        "query": "Which category contributed most to this decline?",
        "conversation_id": conv_id,
        "current_route": "/sales"
    })
    assert res2.status_code == 200
    assert res2.json()["conversation_id"] == conv_id

    # Retrieve history
    hist_res = client.get(f"/api/agent/conversations/{conv_id}")
    assert hist_res.status_code == 200
    hist = hist_res.json()
    assert len(hist["messages"]) >= 4  # 2 user queries + 2 assistant answers


def test_7_returned_canvas_passes_existing_schema():
    """Criterion 7: The returned canvas passes the existing Pydantic schema."""
    res = client.post("/api/agent/chat", json={
        "query": "Which products have declining sales and high inventory?",
        "current_route": "/inventory"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["canvas"] is not None

    # Validate strictly against CanvasSpecification Pydantic schema
    canvas_obj = CanvasSpecification.model_validate(data["canvas"])
    assert canvas_obj.title is not None
    assert len(canvas_obj.components) > 0
    # Verify supported component types
    types_in_canvas = [c.type for c in canvas_obj.components]
    assert "kpi_card" in types_in_canvas
    assert "insight_card" in types_in_canvas or "data_table" in types_in_canvas


def test_8_api_failure_triggers_existing_fallback():
    """Criterion 8: API failure triggers the existing fallback without breaking."""
    mock_client = MagicMock()
    mock_client.aio.models.generate_content = AsyncMock(side_effect=Exception("Google Gen AI 503 Overloaded"))
    gemini_agent.set_client(mock_client)

    try:
        res = client.post("/api/agent/chat", json={
            "query": "Which regions have the strongest revenue growth?",
            "current_route": "/reports"
        })
        assert res.status_code == 200
        data = res.json()
        assert data["is_llm_powered"] is False
        assert "fallback" in data["model_used"] or "deterministic" in data["model_used"]
        assert "Asia Pacific" in data["answer"]
    finally:
        gemini_agent.set_client(None)


def test_9_missing_configuration_handled_clearly():
    """Criterion 9: Missing configuration is handled clearly with transparent fallback."""
    with patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
        gemini_agent._client = None
        gemini_agent.api_key = ""
        assert gemini_agent.is_configured() is False

        res = client.post("/api/agent/chat", json={
            "query": "Show revenue trends and low stock alerts",
            "current_route": "/inventory"
        })
        assert res.status_code == 200
        data = res.json()
        assert data["is_llm_powered"] is False
        assert data["model_used"] == "rule-based-deterministic-fallback"
        assert len(data["tool_traces"]) > 0


def test_10_tools_registry_listing_and_coverage():
    """Verify tool registry completeness across all business modules."""
    tools = registry.get_all_declarations()
    assert len(tools) >= 15
    tool_names = [t["name"] for t in tools]

    expected = [
        "get_sales_summary", "get_sales_trend", "compare_revenue_periods",
        "get_sales_by_category", "get_sales_by_region", "get_sales_by_channel",
        "get_order_details", "get_product_performance", "get_top_and_declining_products",
        "get_inventory_status", "get_low_stock_products", "get_inventory_movements",
        "get_customer_analytics", "get_customer_segments", "get_customer_purchase_history",
        "analyze_sales_inventory_alignment", "analyze_category_performance",
        "analyze_regional_performance", "get_business_activity"
    ]
    for fn in expected:
        assert fn in tool_names, f"Missing tool: {fn}"

    res = client.get("/api/agent/tools")
    assert res.status_code == 200
    assert len(res.json()) == len(tools)
