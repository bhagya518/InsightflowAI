from typing import List, Optional, Any, Dict, Union
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

# ----------------- Customer Schemas -----------------
class CustomerBase(BaseModel):
    name: str
    email: str
    region: str

class CustomerCreate(CustomerBase):
    pass

class CustomerResponse(CustomerBase):
    id: int
    registration_date: datetime
    created_at: datetime
    total_orders: int = 0
    total_revenue: float = 0.0
    last_order_date: Optional[datetime] = None
    segment: str = "New"

    model_config = ConfigDict(from_attributes=True)

class CustomerDetailResponse(CustomerResponse):
    recent_orders: List[Dict[str, Any]] = []
    category_preferences: List[Dict[str, Any]] = []
    monthly_spend: List[Dict[str, Any]] = []

# ----------------- Product Schemas -----------------
class ProductBase(BaseModel):
    name: str
    category: str
    selling_price: float
    unit_cost: float
    stock_quantity: int
    reorder_threshold: int = 10

class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: datetime
    units_sold: int = 0
    revenue: float = 0.0
    gross_profit: float = 0.0
    gross_margin_percent: float = 0.0
    stock_status: str = "In Stock"  # In Stock, Low Stock, Out of Stock
    inventory_value: float = 0.0

    model_config = ConfigDict(from_attributes=True)

class ProductDetailResponse(ProductResponse):
    sales_history: List[Dict[str, Any]] = []
    inventory_movements: List[Dict[str, Any]] = []

# ----------------- Order Item & Order Schemas -----------------
class OrderItemResponse(BaseModel):
    id: int
    order_id: int
    product_id: int
    product_name: str
    category: str
    quantity: int
    unit_price: float
    unit_cost_at_sale: float
    total_price: float

    model_config = ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    id: int
    customer_id: int
    customer_name: str
    customer_email: str
    order_date: datetime
    region: str
    sales_channel: str
    status: str
    created_at: datetime
    total_amount: float
    total_items: int
    items_summary: str

    model_config = ConfigDict(from_attributes=True)

class OrderDetailResponse(OrderResponse):
    items: List[OrderItemResponse] = []

# ----------------- Inventory Schemas -----------------
class StockAdjustmentRequest(BaseModel):
    quantity_change: int = Field(..., description="Positive to add, negative to deduct")
    movement_type: str = Field("Adjustment", description="Restock, Adjustment, Return, etc.")
    reason: Optional[str] = "Manual stock update"

class InventoryMovementResponse(BaseModel):
    id: int
    product_id: int
    product_name: Optional[str] = None
    quantity_change: int
    movement_type: str
    reason: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class InventoryAlertResponse(BaseModel):
    product_id: int
    product_name: str
    category: str
    current_stock: int
    reorder_threshold: int
    stock_status: str
    urgency: str  # Critical, Warning

# ----------------- Business Activity -----------------
class BusinessActivityResponse(BaseModel):
    id: int
    activity_type: str
    entity_type: str
    entity_id: Optional[int] = None
    description: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ----------------- Dashboard & Analytics Schemas -----------------
class KPICardData(BaseModel):
    title: str
    value: Union[float, int, str]
    formatted_value: str
    previous_value: Optional[Union[float, int, str]] = None
    change_percentage: Optional[float] = None
    trend: str = "neutral"  # up, down, neutral
    period_label: str = "vs previous period"

class DashboardSummaryResponse(BaseModel):
    total_sales: KPICardData
    revenue_growth: KPICardData
    units_sold: KPICardData
    low_stock_products: KPICardData
    top_selling_products: List[Dict[str, Any]] = []
    recent_sales: List[OrderResponse] = []
    low_stock_alerts: List[InventoryAlertResponse] = []
    recent_activities: List[BusinessActivityResponse] = []

class RevenueTrendPoint(BaseModel):
    period: str
    revenue: float
    order_count: int
    units_sold: int

class CategoryBreakdownPoint(BaseModel):
    category: str
    revenue: float
    percentage: float
    orders_count: int

class SalesAnalyticsResponse(BaseModel):
    total_revenue: float
    total_orders: int
    average_order_value: float
    revenue_trend: List[RevenueTrendPoint]
    by_category: List[CategoryBreakdownPoint]
    by_region: List[Dict[str, Any]]
    by_channel: List[Dict[str, Any]]

# ----------------- Reports Schemas -----------------
class ReportSummary(BaseModel):
    id: str
    title: str
    description: str
    kpis: List[KPICardData]
    data: List[Dict[str, Any]]
    definitions: Dict[str, str]

class CrossModuleInsight(BaseModel):
    id: str
    title: str
    type: str  # inventory_risk, growth_opportunity, sales_anomaly, customer_concentration
    severity: str  # info, warning, high, positive
    description: str
    metrics: Dict[str, Any]
    target_route: str
    target_id: Optional[Union[int, str]] = None

# ----------------- Canvas Schemas (Typed JSON Schema) -----------------
class CanvasComponent(BaseModel):
    id: str
    type: str  # kpi_card, line_chart, bar_chart, donut_chart, data_table, insight_card, detail_link, action_button
    title: Optional[str] = None
    description: Optional[str] = None
    layout: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Grid col span, ordering")
    props: Dict[str, Any] = Field(default_factory=dict)

class CanvasSpecification(BaseModel):
    version: str = "1.0"
    layout: str = "responsive_grid"
    title: str
    subtitle: Optional[str] = None
    components: List[CanvasComponent]

class AnalysisRunRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    current_route: Optional[str] = None
    analysis_type: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = Field(default_factory=dict)

class AnalysisRunResponse(BaseModel):
    query: str
    is_rule_based: bool = True
    explanation: str
    insights: List[CrossModuleInsight] = []
    canvas: CanvasSpecification
    conversation_id: Optional[str] = None
    tool_traces: List[Dict[str, Any]] = []
    action_executed: Optional[Dict[str, Any]] = None

# ----------------- Global Agent Assistant Schemas -----------------
class ToolTraceItem(BaseModel):
    tool_name: str
    args: Dict[str, Any]
    duration_ms: float
    status: str
    result_summary: Optional[str] = None
    error: Optional[str] = None

class AgentChatRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    current_route: Optional[str] = None

class AgentChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    query: str
    answer: str
    is_llm_powered: bool
    model_used: str
    current_route_context: Optional[str] = None
    tool_traces: List[ToolTraceItem] = []
    canvas: Optional[CanvasSpecification] = None
    action_executed: Optional[Dict[str, Any]] = None

class ConversationMessageResponse(BaseModel):
    id: str
    role: str
    content: str
    tool_traces: List[Dict[str, Any]] = []
    canvas: Optional[Dict[str, Any]] = None
    action_executed: Optional[Dict[str, Any]] = None
    is_llm_powered: bool = False
    created_at: str

class ConversationSessionResponse(BaseModel):
    conversation_id: str
    messages: List[ConversationMessageResponse]
    created_at: str
    updated_at: str
