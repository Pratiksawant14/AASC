import enum
import uuid
from datetime import datetime, UTC

from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, JSON, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.base import Base


def _id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8].upper()}"


def _now() -> datetime:
    return datetime.now(UTC)


class ExceptionStatus(str, enum.Enum):
    DRAFT = "Draft"
    ANALYSIS_IN_PROGRESS = "Analysis in Progress"
    RECOMMENDATION_READY = "Recommendation Ready"
    PENDING_APPROVAL = "Pending Approval"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    EXECUTION_PREPARED = "Execution Prepared"
    SIMULATED = "Simulated"
    EXECUTED = "Executed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


class AgentExecutionStatus(str, enum.Enum):
    WAITING = "Waiting"
    RUNNING = "Running"
    COMPLETED = "Completed"
    FAILED = "Failed"
    SKIPPED = "Skipped"


class ApprovalDecision(str, enum.Enum):
    APPROVED = "Approved"
    REJECTED = "Rejected"
    MODIFIED = "Modified"


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("USR"))
    email: Mapped[str] = mapped_column(String, unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, nullable=False, default="Supply Chain Planner")
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    gender: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("SUP"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str] = mapped_column(String, nullable=True)
    contact_email: Mapped[str] = mapped_column(String, nullable=True)
    payment_terms_days: Mapped[int] = mapped_column(Integer, default=30)
    outstanding_payable: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String, default="Active")
    lead_time_days: Mapped[int] = mapped_column(Integer, default=0)
    reliability_score: Mapped[float] = mapped_column(Float, default=100.0)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    purchase_orders: Mapped[list["PurchaseOrder"]] = relationship(back_populates="supplier")


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("MAT"))
    sku: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    category: Mapped[str] = mapped_column(String, default="Electronics")
    brand: Mapped[str] = mapped_column(String, default="Generic")
    unit: Mapped[str] = mapped_column(String, default="unit")
    unit_cost: Mapped[float] = mapped_column(Float, default=0.0)
    wholesale_price: Mapped[float] = mapped_column(Float, default=0.0)
    gst_rate: Mapped[float] = mapped_column(Float, default=18.0)
    market_price: Mapped[float] = mapped_column(Float, nullable=True)
    monthly_depreciation_rate: Mapped[float] = mapped_column(Float, default=0.03)
    is_dead_stock: Mapped[bool] = mapped_column(Boolean, default=False)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("WH"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    location: Mapped[str] = mapped_column(String, nullable=True)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)


class Inventory(Base):
    __tablename__ = "inventory"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("INV"))
    material_id: Mapped[str] = mapped_column(ForeignKey("materials.id"), nullable=False)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    current_stock: Mapped[int] = mapped_column(Integer, default=0)
    reserved_stock: Mapped[int] = mapped_column(Integer, default=0)
    incoming_stock: Mapped[int] = mapped_column(Integer, default=0)
    reorder_point: Mapped[int] = mapped_column(Integer, default=0)
    rack_bin: Mapped[str] = mapped_column(String, nullable=True)
    batch_number: Mapped[str] = mapped_column(String, nullable=True)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    material: Mapped["Material"] = relationship()
    warehouse: Mapped["Warehouse"] = relationship()

    @property
    def available_stock(self) -> int:
        return max(0, self.current_stock - (self.reserved_stock or 0))

    @property
    def status(self) -> str:
        if self.current_stock <= 0:
            return "Critical"
        if self.current_stock < self.reorder_point * 0.5:
            return "Critical"
        if self.current_stock < self.reorder_point:
            return "Low Stock"
        if self.reorder_point > 0 and self.current_stock > self.reorder_point * 3:
            return "Overstock"
        return "Healthy"


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("PO"))
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    material_id: Mapped[str] = mapped_column(ForeignKey("materials.id"), nullable=False)
    status: Mapped[str] = mapped_column(String, default="Pending")
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    expected_delivery_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    supplier: Mapped["Supplier"] = relationship(back_populates="purchase_orders")
    material: Mapped["Material"] = relationship()


class Exception_(Base):
    __tablename__ = "exceptions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("EXC"))
    title: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[str] = mapped_column(String, nullable=False)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    purchase_order_id: Mapped[str] = mapped_column(ForeignKey("purchase_orders.id"), nullable=True)
    status: Mapped[str] = mapped_column(Enum(ExceptionStatus, native_enum=False), default=ExceptionStatus.DRAFT)
    severity: Mapped[str] = mapped_column(String, nullable=False)
    priority: Mapped[str] = mapped_column(String, nullable=False)
    delay_days: Mapped[int] = mapped_column(Integer, default=0)
    original_delivery_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    revised_delivery_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    selected_option_id: Mapped[str] = mapped_column(String, nullable=True)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)
    financial_exposure_inr: Mapped[float] = mapped_column(Float, default=0.0)
    impact_score: Mapped[float] = mapped_column(Float, default=0.0)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    supplier: Mapped["Supplier"] = relationship()
    purchase_order: Mapped["PurchaseOrder"] = relationship()


class ImpactAnalysis(Base):
    __tablename__ = "impact_analyses"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("IMP"))
    exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    impacted_entities: Mapped[list] = mapped_column(JSON, default=list)
    inventory_implications: Mapped[str] = mapped_column(Text, nullable=True)
    shortage_units: Mapped[int] = mapped_column(Integer, nullable=True)
    risk_assessment: Mapped[str] = mapped_column(String, nullable=False)
    key_assumptions: Mapped[list] = mapped_column(JSON, default=list)
    planner_attention_points: Mapped[list] = mapped_column(JSON, default=list)
    missing_information: Mapped[list] = mapped_column(JSON, default=list)
    llm_provider: Mapped[str] = mapped_column(String, nullable=True)
    llm_model: Mapped[str] = mapped_column(String, nullable=True)
    prompt_version: Mapped[str] = mapped_column(String, nullable=True)
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False)
    staleness_reason: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class RecoveryOption(Base):
    __tablename__ = "recovery_options"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("OPT"))
    exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    option_name: Mapped[str] = mapped_column(String, nullable=False)
    strategy_type: Mapped[str] = mapped_column(String, nullable=False)
    required_quantity: Mapped[int] = mapped_column(Integer, nullable=True)
    source_location: Mapped[str] = mapped_column(String, nullable=True)
    destination_location: Mapped[str] = mapped_column(String, nullable=True)
    alternative_supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=True)
    estimated_delivery_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    estimated_cost: Mapped[float] = mapped_column(Float, nullable=True)
    service_impact: Mapped[str] = mapped_column(Text, nullable=True)
    feasibility: Mapped[str] = mapped_column(String, nullable=False)
    assumptions: Mapped[list] = mapped_column(JSON, default=list)
    risks: Mapped[list] = mapped_column(JSON, default=list)
    calculation_reference: Mapped[dict] = mapped_column(JSON, default=dict)
    recommendation_explanation: Mapped[str] = mapped_column(Text, nullable=True)
    rank: Mapped[int] = mapped_column(Integer, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String, nullable=True)
    llm_model: Mapped[str] = mapped_column(String, nullable=True)
    prompt_version: Mapped[str] = mapped_column(String, nullable=True)
    is_stale: Mapped[bool] = mapped_column(Boolean, default=False)
    staleness_reason: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ApprovalRecord(Base):
    __tablename__ = "approval_records"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("APR"))
    exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    option_id: Mapped[str] = mapped_column(ForeignKey("recovery_options.id"), nullable=False)
    approver_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)
    decision: Mapped[str] = mapped_column(Enum(ApprovalDecision, native_enum=False), nullable=False)
    decision_summary: Mapped[str] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[str] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ExecutionRecord(Base):
    __tablename__ = "execution_records"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("EXE"))
    exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    option_id: Mapped[str] = mapped_column(ForeignKey("recovery_options.id"), nullable=False)
    status: Mapped[str] = mapped_column(Enum(ExceptionStatus, native_enum=False), nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("LOG"))
    exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String, nullable=False)
    execution_order: Mapped[int] = mapped_column(Integer, nullable=False)
    input_summary: Mapped[str] = mapped_column(Text, nullable=True)
    output_summary: Mapped[str] = mapped_column(Text, nullable=True)
    prompt_version: Mapped[str] = mapped_column(String, nullable=True)
    llm_provider: Mapped[str] = mapped_column(String, nullable=True)
    llm_model: Mapped[str] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(Enum(AgentExecutionStatus, native_enum=False), default=AgentExecutionStatus.WAITING)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    validation_result: Mapped[str] = mapped_column(String, nullable=True)
    error_details: Mapped[str] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("PRM"))
    agent_name: Mapped[str] = mapped_column(String, nullable=False)
    version: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AuditLogEntry(Base):
    __tablename__ = "audit_log_entries"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("EVT"))
    exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=True)
    actor: Mapped[str] = mapped_column(String, nullable=False)
    event_type: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    model_identifier: Mapped[str] = mapped_column(String, nullable=True)
    prompt_version: Mapped[str] = mapped_column(String, nullable=True)
    previous_status: Mapped[str] = mapped_column(String, nullable=True)
    new_status: Mapped[str] = mapped_column(String, nullable=True)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


# --- Wholesale ERP Models ---

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("CUS"))
    name: Mapped[str] = mapped_column(String, nullable=False)
    gstin: Mapped[str] = mapped_column(String, nullable=True)
    city: Mapped[str] = mapped_column(String, nullable=True)
    contact_email: Mapped[str] = mapped_column(String, nullable=True)
    phone: Mapped[str] = mapped_column(String, nullable=True)
    credit_limit: Mapped[float] = mapped_column(Float, default=500000.0)
    payment_terms_days: Mapped[int] = mapped_column(Integer, default=30)
    outstanding_balance: Mapped[float] = mapped_column(Float, default=0.0)
    segment: Mapped[str] = mapped_column(String, default="Regular")
    on_time_payment_prob: Mapped[float] = mapped_column(Float, default=0.80)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)


class SalesOrder(Base):
    __tablename__ = "sales_orders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("SO"))
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), nullable=False)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), nullable=True)
    status: Mapped[str] = mapped_column(String, default="Confirmed")
    payment_terms_days: Mapped[int] = mapped_column(Integer, default=30)
    subtotal: Mapped[float] = mapped_column(Float, default=0.0)
    gst_amount: Mapped[float] = mapped_column(Float, default=0.0)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    customer: Mapped["Customer"] = relationship()
    warehouse: Mapped["Warehouse"] = relationship()
    items: Mapped[list["SalesOrderItem"]] = relationship(back_populates="sales_order", cascade="all, delete-orphan")


class SalesOrderItem(Base):
    __tablename__ = "sales_order_items"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("SOI"))
    sales_order_id: Mapped[str] = mapped_column(ForeignKey("sales_orders.id"), nullable=False)
    material_id: Mapped[str] = mapped_column(ForeignKey("materials.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    discount_pct: Mapped[float] = mapped_column(Float, default=0.0)
    line_total: Mapped[float] = mapped_column(Float, nullable=False)

    sales_order: Mapped["SalesOrder"] = relationship(back_populates="items")
    material: Mapped["Material"] = relationship()


class SalesInvoice(Base):
    __tablename__ = "sales_invoices"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("INV-S"))
    sales_order_id: Mapped[str] = mapped_column(ForeignKey("sales_orders.id"), nullable=False)
    customer_id: Mapped[str] = mapped_column(ForeignKey("customers.id"), nullable=False)
    invoice_number: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    subtotal: Mapped[float] = mapped_column(Float, default=0.0)
    gst_amount: Mapped[float] = mapped_column(Float, default=0.0)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)
    paid_amount: Mapped[float] = mapped_column(Float, default=0.0)
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String, default="Unpaid")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    customer: Mapped["Customer"] = relationship()
    sales_order: Mapped["SalesOrder"] = relationship()


class GoodsReceiptNote(Base):
    __tablename__ = "goods_receipt_notes"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("GRN"))
    purchase_order_id: Mapped[str] = mapped_column(ForeignKey("purchase_orders.id"), nullable=False)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    received_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String, default="Received")
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    purchase_order: Mapped["PurchaseOrder"] = relationship()
    warehouse: Mapped["Warehouse"] = relationship()


class DeliveryOrder(Base):
    __tablename__ = "delivery_orders"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("DEL"))
    sales_order_id: Mapped[str] = mapped_column(ForeignKey("sales_orders.id"), nullable=False)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    vehicle_number: Mapped[str] = mapped_column(String, nullable=True)
    driver_name: Mapped[str] = mapped_column(String, nullable=True)
    route: Mapped[str] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="Packed")
    freight_cost: Mapped[float] = mapped_column(Float, default=0.0)
    pod_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    dispatched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    sales_order: Mapped["SalesOrder"] = relationship()
    warehouse: Mapped["Warehouse"] = relationship()


class StockTransfer(Base):
    __tablename__ = "stock_transfers"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("TRF"))
    material_id: Mapped[str] = mapped_column(ForeignKey("materials.id"), nullable=False)
    from_warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    to_warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String, default="Completed")
    reference_exception_id: Mapped[str] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)

    material: Mapped["Material"] = relationship()
    from_warehouse: Mapped["Warehouse"] = relationship(foreign_keys=[from_warehouse_id])
    to_warehouse: Mapped["Warehouse"] = relationship(foreign_keys=[to_warehouse_id])


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("LED"))
    entry_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    account_code: Mapped[str] = mapped_column(String, nullable=False)
    account_name: Mapped[str] = mapped_column(String, nullable=False)
    entry_type: Mapped[str] = mapped_column(String, nullable=False)  # Debit | Credit
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    reference_type: Mapped[str] = mapped_column(String, nullable=True)
    reference_id: Mapped[str] = mapped_column(String, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=False)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("NTF"))
    title: Mapped[str] = mapped_column(String, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String, default="Info")  # Info | Warning | Critical
    module: Mapped[str] = mapped_column(String, default="Inventory")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ExceptionLink(Base):
    __tablename__ = "exception_links"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("LNK"))
    parent_exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    child_exception_id: Mapped[str] = mapped_column(ForeignKey("exceptions.id"), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String, default="verified_causal")  # verified_causal | suspected_correlation
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class SupplierIncentive(Base):
    __tablename__ = "supplier_incentives"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("INC"))
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    material_id: Mapped[str] = mapped_column(ForeignKey("materials.id"), nullable=True)
    incentive_type: Mapped[str] = mapped_column(String, nullable=False)  # Rebate | PriceProtection | EarlyPay
    reward_pct: Mapped[float] = mapped_column(Float, default=0.0)
    min_qty: Mapped[int] = mapped_column(Integer, default=0)
    expiry_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    claimed: Mapped[bool] = mapped_column(Boolean, default=False)


class OutcomeTracking(Base):
    __tablename__ = "outcome_tracking"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: _id("OUT"))
    exception_id: Mapped[str] = mapped_column(String, nullable=True)
    entity_type: Mapped[str] = mapped_column(String, nullable=False)  # Customer | Supplier | SKU
    entity_id: Mapped[str] = mapped_column(String, nullable=False)
    metric_name: Mapped[str] = mapped_column(String, nullable=False)
    predicted_value: Mapped[float] = mapped_column(Float, nullable=False)
    actual_value: Mapped[float] = mapped_column(Float, nullable=False)
    variance: Mapped[float] = mapped_column(Float, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
