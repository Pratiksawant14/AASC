"""Seeds the aasc database with clearly-labeled SAMPLE Electronics Wholesale ERP data.

This is not live ERP data. Every domain row created here has is_sample_data=True.
Run with:
  python -m db.seed           # seeds only if empty
  python -m db.seed --reset   # clears domain tables and reseeds Electronics Wholesale ERP data
"""
import sys
from datetime import datetime, timedelta, UTC
from security import hash_password

from db.session import SessionLocal
from db.models import (
    User, Supplier, Material, Warehouse, Inventory, PurchaseOrder,
    Exception_, AuditLogEntry, ExceptionStatus, ImpactAnalysis, RecoveryOption,
    ApprovalRecord, ExecutionRecord, AgentExecutionLog,
    Customer, SalesOrder, SalesOrderItem, SalesInvoice,
    GoodsReceiptNote, DeliveryOrder, StockTransfer, LedgerEntry, Notification,
)


def clear_domain_data(db):
    for model in [
        AuditLogEntry, AgentExecutionLog, ExecutionRecord, ApprovalRecord,
        RecoveryOption, ImpactAnalysis, Exception_,
        DeliveryOrder, SalesInvoice, SalesOrderItem, SalesOrder,
        GoodsReceiptNote, StockTransfer, LedgerEntry, Notification,
        PurchaseOrder, Inventory, Warehouse, Material, Supplier, Customer,
    ]:
        db.query(model).delete()
    db.commit()


def run(reset: bool = False):
    db = SessionLocal()
    try:
        if reset:
            clear_domain_data(db)
        elif db.query(Supplier).first():
            print("Database already seeded (suppliers exist). Use --reset to reseed.")
            return

        # Ensure standard demo users exist
        if not db.query(User).filter(User.email == "planner@aasc.com").first():
            db.add(User(email="planner@aasc.com", name="Sarah Chen", role="Supply Chain Planner",
                        password_hash=hash_password("password"), gender="female"))
        if not db.query(User).filter(User.email == "manager@aasc.com").first():
            db.add(User(email="manager@aasc.com", name="Marcus Johnson", role="Supply Chain Manager",
                        password_hash=hash_password("password"), gender="male"))
        db.flush()

        # 1. Suppliers (Electronics OEMs & Authorized Distributors)
        suppliers = [
            Supplier(id="SUP-101", name="Samsung India Electronics", region="Noida, NCR",
                     contact_email="b2b-orders@samsungindia.example.com", payment_terms_days=30,
                     outstanding_payable=1470000.0, status="Active", lead_time_days=10,
                     reliability_score=96.5, is_sample_data=True),
            Supplier(id="SUP-102", name="LG Electronics India", region="Pune, MH",
                     contact_email="wholesale@lgindia.example.com", payment_terms_days=30,
                     outstanding_payable=915000.0, status="Active", lead_time_days=8,
                     reliability_score=97.8, is_sample_data=True),
            Supplier(id="SUP-103", name="Dell Technologies Distribution", region="Chennai, TN",
                     contact_email="channel@dellindia.example.com", payment_terms_days=45,
                     outstanding_payable=1380000.0, status="Warning", lead_time_days=14,
                     reliability_score=84.2, is_sample_data=True),
            Supplier(id="SUP-104", name="Daikin Airconditioning India", region="Neemrana, RJ",
                     contact_email="dispatch@daikinindia.example.com", payment_terms_days=30,
                     outstanding_payable=525000.0, status="Active", lead_time_days=9,
                     reliability_score=95.0, is_sample_data=True),
            Supplier(id="SUP-105", name="Redington Electro-Distributors", region="Mumbai, MH",
                     contact_email="priority@redington.example.com", payment_terms_days=15,
                     outstanding_payable=0.0, status="Active", lead_time_days=3,
                     reliability_score=98.4, is_sample_data=True),
        ]
        db.add_all(suppliers)

        # 2. Electronics Product Catalogue (SKUs)
        materials = [
            Material(id="SKU-TV-55", sku="SKU-TV-55", name='Samsung 55" 4K QLED Smart TV',
                     category="Televisions", brand="Samsung", unit="unit",
                     unit_cost=49000.0, wholesale_price=58000.0, gst_rate=28.0,
                     is_dead_stock=False, is_sample_data=True),
            Material(id="SKU-REF-340", sku="SKU-REF-340", name="LG 340L Frost-Free Refrigerator",
                     category="Refrigerators", brand="LG", unit="unit",
                     unit_cost=30500.0, wholesale_price=36500.0, gst_rate=18.0,
                     is_dead_stock=False, is_sample_data=True),
            Material(id="SKU-LAP-15", sku="SKU-LAP-15", name="Dell Inspiron 15 Core i5 Laptop",
                     category="Laptops", brand="Dell", unit="unit",
                     unit_cost=46000.0, wholesale_price=54000.0, gst_rate=18.0,
                     is_dead_stock=False, is_sample_data=True),
            Material(id="SKU-AC-15T", sku="SKU-AC-15T", name="Daikin 1.5 Ton 5-Star Inverter AC",
                     category="Air Conditioners", brand="Daikin", unit="unit",
                     unit_cost=35000.0, wholesale_price=42000.0, gst_rate=28.0,
                     is_dead_stock=False, is_sample_data=True),
            Material(id="SKU-WM-75", sku="SKU-WM-75", name="LG 7.5kg Front-Load Washing Machine",
                     category="Appliances", brand="LG", unit="unit",
                     unit_cost=28500.0, wholesale_price=34000.0, gst_rate=18.0,
                     is_dead_stock=False, is_sample_data=True),
            Material(id="SKU-SP-5G", sku="SKU-SP-5G", name="Samsung Galaxy A55 5G (256GB)",
                     category="Smartphones", brand="Samsung", unit="unit",
                     unit_cost=31000.0, wholesale_price=36000.0, gst_rate=18.0,
                     is_dead_stock=True, is_sample_data=True),
        ]
        db.add_all(materials)

        # 3. Warehouses
        warehouses = [
            Warehouse(id="WH-MUM", name="Mumbai Central Hub", location="Bhiwandi, Maharashtra", is_sample_data=True),
            Warehouse(id="WH-DEL", name="Delhi NCR Depot", location="Gurugram, Haryana", is_sample_data=True),
            Warehouse(id="WH-BLR", name="Bangalore South Hub", location="Peenya, Karnataka", is_sample_data=True),
        ]
        db.add_all(warehouses)
        db.flush()

        # 4. Multi-Warehouse Inventory (with rack/bin, batch, reserved, incoming)
        inventory = [
            # TVs: Low in Mumbai (demand hub), Healthy surplus in Delhi!
            Inventory(id="INV-1001", material_id="SKU-TV-55", warehouse_id="WH-MUM",
                      current_stock=12, reserved_stock=8, incoming_stock=40, reorder_point=25,
                      rack_bin="A1-R04", batch_number="B26-TV-01", is_sample_data=True),
            Inventory(id="INV-1002", material_id="SKU-TV-55", warehouse_id="WH-DEL",
                      current_stock=55, reserved_stock=5, incoming_stock=0, reorder_point=20,
                      rack_bin="D2-R11", batch_number="B26-TV-02", is_sample_data=True),
            Inventory(id="INV-1003", material_id="SKU-TV-55", warehouse_id="WH-BLR",
                      current_stock=28, reserved_stock=4, incoming_stock=0, reorder_point=15,
                      rack_bin="B1-R02", batch_number="B26-TV-03", is_sample_data=True),
            # Refrigerators
            Inventory(id="INV-1004", material_id="SKU-REF-340", warehouse_id="WH-MUM",
                      current_stock=35, reserved_stock=10, incoming_stock=0, reorder_point=20,
                      rack_bin="A3-R01", batch_number="B26-RF-01", is_sample_data=True),
            Inventory(id="INV-1005", material_id="SKU-REF-340", warehouse_id="WH-BLR",
                      current_stock=14, reserved_stock=6, incoming_stock=30, reorder_point=20,
                      rack_bin="B3-R07", batch_number="B26-RF-02", is_sample_data=True),
            # Laptops: Critical in Delhi, Surplus in Bangalore
            Inventory(id="INV-1006", material_id="SKU-LAP-15", warehouse_id="WH-DEL",
                      current_stock=8, reserved_stock=6, incoming_stock=30, reorder_point=20,
                      rack_bin="D1-R03", batch_number="B26-LP-01", is_sample_data=True),
            Inventory(id="INV-1007", material_id="SKU-LAP-15", warehouse_id="WH-BLR",
                      current_stock=48, reserved_stock=8, incoming_stock=0, reorder_point=15,
                      rack_bin="B2-R05", batch_number="B26-LP-02", is_sample_data=True),
            # ACs & Washing Machines & Smartphones (Overstock/Dead stock sample)
            Inventory(id="INV-1008", material_id="SKU-AC-15T", warehouse_id="WH-MUM",
                      current_stock=42, reserved_stock=12, incoming_stock=15, reorder_point=20,
                      rack_bin="A4-R02", batch_number="B26-AC-01", is_sample_data=True),
            Inventory(id="INV-1009", material_id="SKU-WM-75", warehouse_id="WH-DEL",
                      current_stock=26, reserved_stock=4, incoming_stock=0, reorder_point=15,
                      rack_bin="D4-R08", batch_number="B26-WM-01", is_sample_data=True),
            Inventory(id="INV-1010", material_id="SKU-SP-5G", warehouse_id="WH-MUM",
                      current_stock=95, reserved_stock=0, incoming_stock=0, reorder_point=20,
                      rack_bin="A5-R09", batch_number="B25-SP-09", is_sample_data=True),
        ]
        db.add_all(inventory)

        # 5. Purchase Orders (including historical alternative supplier PO for Redington!)
        pos = [
            PurchaseOrder(id="PO-5921", supplier_id="SUP-101", material_id="SKU-TV-55",
                          status="Delayed", total_amount=1960000.0, quantity=40,
                          expected_delivery_date=datetime.now(UTC) + timedelta(days=10), is_sample_data=True),
            PurchaseOrder(id="PO-5922", supplier_id="SUP-102", material_id="SKU-REF-340",
                          status="Pending", total_amount=915000.0, quantity=30,
                          expected_delivery_date=datetime.now(UTC) + timedelta(days=4), is_sample_data=True),
            PurchaseOrder(id="PO-5923", supplier_id="SUP-103", material_id="SKU-LAP-15",
                          status="Delayed", total_amount=1380000.0, quantity=30,
                          expected_delivery_date=datetime.now(UTC) + timedelta(days=6), is_sample_data=True),
            PurchaseOrder(id="PO-5924", supplier_id="SUP-104", material_id="SKU-AC-15T",
                          status="Received", total_amount=525000.0, quantity=15,
                          expected_delivery_date=datetime.now(UTC) - timedelta(days=2), is_sample_data=True),
            # Historical backup supplier POs so Alternative Approved Supplier strategy has real pricing!
            PurchaseOrder(id="PO-5801", supplier_id="SUP-105", material_id="SKU-TV-55",
                          status="Received", total_amount=1040000.0, quantity=20,
                          expected_delivery_date=datetime.now(UTC) - timedelta(days=30), is_sample_data=True),
            PurchaseOrder(id="PO-5802", supplier_id="SUP-105", material_id="SKU-LAP-15",
                          status="Received", total_amount=970000.0, quantity=20,
                          expected_delivery_date=datetime.now(UTC) - timedelta(days=25), is_sample_data=True),
        ]
        db.add_all(pos)
        db.flush()

        # 6. Retailer Customers (CRM)
        customers = [
            Customer(id="CUS-201", name="Reliance Digital Franchise — West", gstin="27AABCR1234F1Z5",
                     city="Mumbai", contact_email="procurement@reliancedigital-w.example.com", phone="+91-9820112233",
                     credit_limit=2500000.0, payment_terms_days=30, outstanding_balance=684400.0,
                     segment="High-Value", is_sample_data=True),
            Customer(id="CUS-202", name="Croma Retail Partner — NCR", gstin="07AAACC5678G1Z2",
                     city="Gurugram", contact_email="orders@cromancr.example.com", phone="+91-9811223344",
                     credit_limit=1800000.0, payment_terms_days=30, outstanding_balance=430700.0,
                     segment="High-Value", is_sample_data=True),
            Customer(id="CUS-203", name="Vijay Sales Hub — Pune", gstin="27AABCV9012H1Z9",
                     city="Pune", contact_email="buying@vijaysales-pune.example.com", phone="+91-9822334455",
                     credit_limit=1000000.0, payment_terms_days=15, outstanding_balance=125000.0,
                     segment="Regular", is_sample_data=True),
            Customer(id="CUS-204", name="Metro Electronics Mart", gstin="29AABCM3456J1Z1",
                     city="Bangalore", contact_email="accounts@metroelec.example.com", phone="+91-9845001122",
                     credit_limit=600000.0, payment_terms_days=45, outstanding_balance=510000.0,
                     segment="Risky", is_sample_data=True),
        ]
        db.add_all(customers)
        db.flush()

        # 7. Sales Orders, Items, Invoices, Logistics Delivery Orders, GRNs
        so1 = SalesOrder(id="SO-9001", customer_id="CUS-201", warehouse_id="WH-MUM",
                         status="Dispatched", payment_terms_days=30,
                         subtotal=580000.0, gst_amount=162400.0, total_amount=742400.0,
                         created_at=datetime.now(UTC) - timedelta(days=4), is_sample_data=True)
        so2 = SalesOrder(id="SO-9002", customer_id="CUS-202", warehouse_id="WH-DEL",
                         status="Confirmed", payment_terms_days=30,
                         subtotal=365000.0, gst_amount=65700.0, total_amount=430700.0,
                         created_at=datetime.now(UTC) - timedelta(days=2), is_sample_data=True)
        so3 = SalesOrder(id="SO-9003", customer_id="CUS-203", warehouse_id="WH-MUM",
                         status="Delivered", payment_terms_days=15,
                         subtotal=420000.0, gst_amount=117600.0, total_amount=537600.0,
                         created_at=datetime.now(UTC) - timedelta(days=10), is_sample_data=True)
        db.add_all([so1, so2, so3])
        db.flush()

        db.add_all([
            SalesOrderItem(id="SOI-1", sales_order_id="SO-9001", material_id="SKU-TV-55",
                           quantity=10, unit_price=58000.0, discount_pct=0.0, line_total=580000.0),
            SalesOrderItem(id="SOI-2", sales_order_id="SO-9002", material_id="SKU-REF-340",
                           quantity=10, unit_price=36500.0, discount_pct=0.0, line_total=365000.0),
            SalesOrderItem(id="SOI-3", sales_order_id="SO-9003", material_id="SKU-AC-15T",
                           quantity=10, unit_price=42000.0, discount_pct=0.0, line_total=420000.0),
        ])

        db.add_all([
            SalesInvoice(id="INV-S-9001", sales_order_id="SO-9001", customer_id="CUS-201",
                         invoice_number="GST/26-27/001", subtotal=580000.0, gst_amount=162400.0,
                         total_amount=742400.0, paid_amount=58000.0,
                         due_date=datetime.now(UTC) + timedelta(days=26), status="Partial", is_sample_data=True),
            SalesInvoice(id="INV-S-9002", sales_order_id="SO-9002", customer_id="CUS-202",
                         invoice_number="GST/26-27/002", subtotal=365000.0, gst_amount=65700.0,
                         total_amount=430700.0, paid_amount=0.0,
                         due_date=datetime.now(UTC) + timedelta(days=28), status="Unpaid", is_sample_data=True),
            SalesInvoice(id="INV-S-9003", sales_order_id="SO-9003", customer_id="CUS-203",
                         invoice_number="GST/26-27/003", subtotal=420000.0, gst_amount=117600.0,
                         total_amount=537600.0, paid_amount=537600.0,
                         due_date=datetime.now(UTC) + timedelta(days=5), status="Paid", is_sample_data=True),
        ])

        db.add_all([
            DeliveryOrder(id="DEL-301", sales_order_id="SO-9001", warehouse_id="WH-MUM",
                          vehicle_number="MH-04-DK-8821", driver_name="Ramesh Patil",
                          route="Bhiwandi Hub → Mumbai South", status="In Transit",
                          freight_cost=6500.0, pod_confirmed=False,
                          dispatched_at=datetime.now(UTC) - timedelta(days=1), is_sample_data=True),
            DeliveryOrder(id="DEL-302", sales_order_id="SO-9002", warehouse_id="WH-DEL",
                          vehicle_number="HR-26-AB-4410", driver_name="Vikram Singh",
                          route="Gurugram Depot → South Delhi", status="Packed",
                          freight_cost=4200.0, pod_confirmed=False, is_sample_data=True),
            DeliveryOrder(id="DEL-303", sales_order_id="SO-9003", warehouse_id="WH-MUM",
                          vehicle_number="MH-12-PQ-1190", driver_name="Suresh Nair",
                          route="Bhiwandi Hub → Pune City", status="Delivered",
                          freight_cost=8900.0, pod_confirmed=True,
                          dispatched_at=datetime.now(UTC) - timedelta(days=9), is_sample_data=True),
        ])

        db.add(GoodsReceiptNote(id="GRN-401", purchase_order_id="PO-5924", warehouse_id="WH-MUM",
                                received_qty=15, status="Received",
                                received_at=datetime.now(UTC) - timedelta(days=2), is_sample_data=True))

        # 8. Accounting General Ledger Entries
        db.add_all([
            LedgerEntry(id="LED-001", account_code="1010", account_name="HDFC Operating Bank",
                        entry_type="Debit", amount=2450000.0, reference_type="Opening", reference_id="OPEN-01",
                        description="Opening working capital balance", is_sample_data=True),
            LedgerEntry(id="LED-002", account_code="1200", account_name="Accounts Receivable",
                        entry_type="Debit", amount=742400.0, reference_type="SalesInvoice", reference_id="INV-S-9001",
                        description="Credit sale to Reliance Digital Franchise — West", is_sample_data=True),
            LedgerEntry(id="LED-003", account_code="4000", account_name="Wholesale Sales Revenue",
                        entry_type="Credit", amount=580000.0, reference_type="SalesInvoice", reference_id="INV-S-9001",
                        description="55-inch QLED TV wholesale revenue", is_sample_data=True),
            LedgerEntry(id="LED-004", account_code="2100", account_name="Output GST Payable",
                        entry_type="Credit", amount=162400.0, reference_type="SalesInvoice", reference_id="INV-S-9001",
                        description="28% GST on INV-S-9001", is_sample_data=True),
            LedgerEntry(id="LED-005", account_code="2000", account_name="Accounts Payable",
                        entry_type="Credit", amount=525000.0, reference_type="PurchaseOrder", reference_id="PO-5924",
                        description="Daikin Inverter AC procurement liability", is_sample_data=True),
            LedgerEntry(id="LED-006", account_code="5200", account_name="Warehouse & Logistics Expense",
                        entry_type="Debit", amount=19600.0, reference_type="Logistics", reference_id="FREIGHT-M1",
                        description="Inter-city dispatch freight charges", is_sample_data=True),
        ])

        # 9. Workspace Notifications
        db.add_all([
            Notification(id="NTF-001", title="Low Stock Alert: Samsung 55\" QLED TV",
                         message="WH-MUM available stock (4 unreserved) is below reorder point (25).",
                         severity="Critical", module="Inventory", is_read=False),
            Notification(id="NTF-002", title="Inbound Shipment Delayed: PO-5921",
                         message="Samsung India Electronics reported a 10-day delay on 40x QLED TVs.",
                         severity="Warning", module="Exceptions & Risks", is_read=False),
            Notification(id="NTF-003", title="High Credit Utilization: Metro Electronics Mart",
                         message="Outstanding balance ₹5,10,000 is at 85% of ₹6,00,000 credit limit.",
                         severity="Warning", module="Finance", is_read=False),
        ])

        # 10. Electronics Exceptions for AI Orchestration
        exceptions = [
            Exception_(id="EXC-001", title='Delayed shipment of Samsung 55" QLED Smart TVs', type="Supplier Delay",
                       supplier_id="SUP-101", purchase_order_id="PO-5921", status=ExceptionStatus.DRAFT,
                       severity="High", priority="P1", delay_days=10,
                       original_delivery_date=datetime.now(UTC) - timedelta(days=1),
                       revised_delivery_date=datetime.now(UTC) + timedelta(days=9),
                       reason="Panel display allocation bottleneck at Noida factory",
                       description="Samsung India notified a 10-day delay on 40 QLED TVs destined for Mumbai Central Hub while festive retailer orders are open.",
                       is_sample_data=True),
            Exception_(id="EXC-002", title="Dell Inspiron 15 Laptop inbound customs & transit hold", type="Shipment Disruption",
                       supplier_id="SUP-103", purchase_order_id="PO-5923", status=ExceptionStatus.DRAFT,
                       severity="High", priority="P1", delay_days=6,
                       original_delivery_date=datetime.now(UTC) - timedelta(days=1),
                       revised_delivery_date=datetime.now(UTC) + timedelta(days=5),
                       reason="Port clearance and BIS compliance documentation check",
                       description="30 Dell Inspiron 15 laptops delayed in Chennai transit; Delhi NCR Depot is down to 8 units.",
                       is_sample_data=True),
        ]
        db.add_all(exceptions)
        db.flush()

        db.add_all([
            AuditLogEntry(exception_id="EXC-001", actor="Procurement System", event_type="exception_created",
                          title="Exception Registered",
                          description="Samsung India reported a 10-day delay on PO-5921 (40 units Samsung 55\" QLED TV).",
                          new_status=ExceptionStatus.DRAFT.value),
            AuditLogEntry(exception_id="EXC-002", actor="Logistics Monitor", event_type="exception_created",
                          title="Exception Registered",
                          description="Dell Technologies Distribution reported a 6-day transit hold on PO-5923 (30 units Dell Inspiron 15).",
                          new_status=ExceptionStatus.DRAFT.value),
        ])

        db.commit()
        print("Seeded Electronics Wholesale ERP data successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    run(reset="--reset" in sys.argv)
