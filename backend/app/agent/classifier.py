import re
from enum import Enum
from typing import Optional

class RequestCategory(str, Enum):
    GENERAL_INFORMATION = "general_information"
    SIMPLE_ANALYTICS = "simple_analytics"
    CROSS_MODULE_INVESTIGATION = "cross_module_investigation"
    RECOMMENDATION = "recommendation"
    OPERATIONAL_ACTION = "operational_action"


def classify_query(query: str, current_route: Optional[str] = None) -> RequestCategory:
    """
    Classifies an incoming user query into one of 5 distinct categories:
    1. GENERAL_INFORMATION: App capabilities, greetings, explanations. Zero DB tools, zero canvas.
    2. SIMPLE_ANALYTICS: Single-entity lookups or simple single-module metric checks.
    3. CROSS_MODULE_INVESTIGATION: Multi-table diagnostic correlations (revenue declines, supply/demand mismatches).
    4. RECOMMENDATION: Strategic advice or recommendations grounded in data.
    5. OPERATIONAL_ACTION: Consequential database mutations (restock, threshold, order status).
    """
    q = query.strip().lower()

    # 1. Operational Action Check (Highest precedence to avoid misinterpreting mutation commands)
    action_keywords = [
        "restock", "adjust stock", "adjust inventory", "add stock", "deduct stock",
        "reduce stock", "increase stock", "decrease stock",
        "update threshold", "update reorder threshold", "set threshold", "change threshold",
        "cancel order", "complete order", "update order status", "mark order", "update status of order"
    ]
    if any(k in q for k in action_keywords):
        return RequestCategory.OPERATIONAL_ACTION

    # 2. General Information & Greetings Check
    # Match greetings and general app questions that don't request specific business data
    general_greetings = {"hi", "hello", "hey", "good morning", "good afternoon", "good evening", "greetings", "help"}
    if q in general_greetings or (any(q.startswith(g) for g in ["hi ", "hello ", "hey "]) and len(q.split()) <= 4 and not any(k in q for k in ["sales", "order", "revenue", "product", "stock", "customer", "inventory"])):
        return RequestCategory.GENERAL_INFORMATION

    general_patterns = [
        r"^(?:what|tell me|explain)\s+(?:is\s+)?(?:this|the)\s+(?:application|app|platform|system|tool)\s*(?:about|\?)?$",
        r"^what\s+does\s+(?:this|the)\s+(?:application|app|platform|system)\s+do\??$",
        r"^how\s+does\s+(?:this|the)\s+(?:application|app|platform|system)\s+work\??$",
        r"^what\s+(?:can\s+you|are\s+you\s+able\s+to)\s+do\??$",
        r"^(?:who\s+are\s+you|what\s+is\s+insightflow)\??$",
        r"^(?:help|overview\s+of\s+this\s+app|capabilities)\??$"
    ]
    for pattern in general_patterns:
        if re.search(pattern, q):
            return RequestCategory.GENERAL_INFORMATION

    if any(phrase in q for phrase in [
        "what is this application about",
        "what is this app about",
        "what does this application do",
        "what does this app do",
        "explain this application",
        "explain this platform",
        "how does this application work",
        "how does this app work",
        "what can this application do",
        "what can this app do"
    ]):
        return RequestCategory.GENERAL_INFORMATION

    # 3. Recommendations Check
    recommendation_keywords = [
        "what should we do", "what do you recommend", "recommendation", "recommendations",
        "how should we improve", "how can we improve", "suggestions for", "give advice",
        "suggest actions", "what actions should"
    ]
    if any(k in q for k in recommendation_keywords):
        return RequestCategory.RECOMMENDATION

    # 4. Cross-Module Investigation Check
    investigation_patterns = [
        # Revenue / Sales declines
        r"why\s+did\s+(?:sales|revenue)\s+(?:decline|drop|decrease|fall|contract)",
        r"(?:sales|revenue)\s+(?:decline|drop|decrease)\s+(?:investigation|audit|why)",
        # Declining sales & high inventory
        r"declining\s+sales.*(?:high|excess)\s+inventory",
        r"(?:high|excess)\s+inventory.*declining\s+sales",
        # High demand & low stock
        r"high\s+demand.*low\s+stock",
        r"surging\s+demand.*low\s+stock",
        r"low\s+stock.*(?:high|surging)\s+demand",
        # Supply and demand correlation
        r"sales\s+(?:and|vs\.?)\s+inventory\s+alignment",
        r"supply\s+(?:and|vs\.?)\s+demand",
        # Regional expansion / momentum
        r"which\s+regions?\s+have\s+(?:the\s+)?strongest\s+revenue\s+growth",
        r"regional\s+(?:revenue\s+)?(?:growth|expansion|momentum)"
    ]
    for pattern in investigation_patterns:
        if re.search(pattern, q):
            return RequestCategory.CROSS_MODULE_INVESTIGATION

    # Also catch compound investigation phrases
    if ("decline" in q or "drop" in q or "decrease" in q) and ("sales" in q or "revenue" in q):
        return RequestCategory.CROSS_MODULE_INVESTIGATION

    if "high demand" in q and ("low stock" in q or "stockout" in q):
        return RequestCategory.CROSS_MODULE_INVESTIGATION

    # 5. Simple Analytics (Default for data inquiries)
    return RequestCategory.SIMPLE_ANALYTICS
