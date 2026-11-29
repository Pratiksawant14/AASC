"""Seeds the aasc database with clearly-labeled SAMPLE data for local development/demo.

This is not live ERP data. Every row created here has is_sample_data=True.
Run with: python -m db.seed
"""
from datetime import datetime, timedelta, UTC
from security import hash_password

from db.session import SessionLocal
from db.models import (
    User, Supplier, Material, Warehouse, Inventory, PurchaseOrder,
    Exception_, AuditLogEntry, ExceptionStatus,
)


def run():
    db = SessionLocal()
    try:
        if db.query(Supplier).first():
            print("Database already seeded (suppliers exist). Skipping.")
            return

        users = [
            User(email="planner@aasc.com", name="Sarah Chen", role="Supply Chain Planner",
                 password_hash=hash_password("password"), gender="female"),
            User(email="manager@aasc.com", name="Marcus Johnson", role="Supply Chain Manager",
                 password_hash=hash_password("password"), gender="male"),
        ]
        db.add_all(users)

        suppliers = [
            Supplier(id="SUP-101", name="Global Circuits Inc.", region="North America",
                      status="Active", lead_time_days=14, reliability_score=98.2, is_sample_data=True),
            Supplier(id="SUP-102", name="EuroPlastics GmbH", region="Europe",
                      status="Active", lead_time_days=7, reliability_score=95.5, is_sample_data=True),
            Supplier(id="SUP-103", name="Shenzhen Electronics", region="Asia",
                      status="Warning", lead_time_days=21, reliability_score=82.0, is_sample_data=True),
            Supplier(id="SUP-104", name="Apex Metals", region="North America",
                      status="Active", lead_time_days=10, reliability_score=99.1, is_sample_data=True),
        ]
        db.add_all(suppliers)

        materials = [
            Material(id="PRD-A12", sku="PRD-A12", name="Microcontroller Unit A12", unit="pcs", is_sample_data=True),
            Material(id="PRD-B44", sku="PRD-B44", name="Industrial Casing B44", unit="pcs", is_sample_data=True),
            Material(id="PRD-C99", sku="PRD-C99", name="Power Supply Module 500W", unit="pcs", is_sample_data=True),
        ]
        db.add_all(materials)

        warehouses = [
            Warehouse(id="WH-FRA", name="Frankfurt Central", location="Frankfurt, DE", is_sample_data=True),
            Warehouse(id="WH-AUS", name="Austin Hub", location="Austin, US", is_sample_data=True),
        ]
        db.add_all(warehouses)

        db.flush()

        inventory = [
            Inventory(id="INV-1001", material_id="PRD-A12", warehouse_id="WH-FRA",
                       current_stock=5400, reorder_point=1000, is_sample_data=True),
            Inventory(id="INV-1002", material_id="PRD-B44", warehouse_id="WH-FRA",
                       current_stock=120, reorder_point=500, is_sample_data=True),
            Inventory(id="INV-1003", material_id="PRD-A12", warehouse_id="WH-AUS",
                       current_stock=2100, reorder_point=1000, is_sample_data=True),
            Inventory(id="INV-1004", material_id="PRD-C99", warehouse_id="WH-AUS",
                       current_stock=45, reorder_point=100, is_sample_data=True),
        ]
        db.add_all(inventory)

        pos = [
            PurchaseOrder(id="PO-5921", supplier_id="SUP-101", material_id="PRD-A12",
                           status="Pending", total_amount=125000.00, quantity=2500,
                           expected_delivery_date=datetime.now(UTC) + timedelta(days=7), is_sample_data=True),
            PurchaseOrder(id="PO-5922", supplier_id="SUP-102", material_id="PRD-B44",
                           status="Shipped", total_amount=45000.00, quantity=1000,
                           expected_delivery_date=datetime.now(UTC) + timedelta(days=3), is_sample_data=True),
            PurchaseOrder(id="PO-5923", supplier_id="SUP-103", material_id="PRD-C99",
                           status="Delayed", total_amount=89000.00, quantity=500,
                           expected_delivery_date=datetime.now(UTC) + timedelta(days=5), is_sample_data=True),
        ]
        db.add_all(pos)
        db.flush()

        exceptions = [
            Exception_(id="EXC-001", title="Delayed delivery of Microcontroller Units", type="Supplier Delay",
                       supplier_id="SUP-101", purchase_order_id="PO-5921", status=ExceptionStatus.DRAFT,
                       severity="High", priority="P1", delay_days=14,
                       original_delivery_date=datetime.now(UTC) - timedelta(days=2),
                       revised_delivery_date=datetime.now(UTC) + timedelta(days=12),
                       reason="Component shortage at tier-2 supplier",
                       description="Supplier reported a 2-week delay due to missing sub-components.",
                       is_sample_data=True),
            Exception_(id="EXC-002", title="Customs clearance delay", type="Shipment Disruption",
                       supplier_id="SUP-103", purchase_order_id="PO-5923", status=ExceptionStatus.PENDING_APPROVAL,
                       severity="Medium", priority="P2", delay_days=5,
                       original_delivery_date=datetime.now(UTC) - timedelta(days=1),
                       revised_delivery_date=datetime.now(UTC) + timedelta(days=4),
                       reason="Documentation issue",
                       description="Held at port due to missing compliance certificate.",
                       is_sample_data=True),
        ]
        db.add_all(exceptions)
        db.flush()

        db.add_all([
            AuditLogEntry(exception_id="EXC-001", actor="Supplier Portal", event_type="exception_created",
                          title="Exception Created",
                          description="Supplier reported a 2-week delay due to missing sub-components.",
                          new_status=ExceptionStatus.DRAFT.value),
            AuditLogEntry(exception_id="EXC-002", actor="System Event", event_type="exception_created",
                          title="Exception Created",
                          description="Held at port due to missing compliance certificate.",
                          new_status=ExceptionStatus.PENDING_APPROVAL.value),
        ])

        db.commit()
        print("Seeded sample data: 2 users, 4 suppliers, 3 materials, 2 warehouses, 4 inventory rows, "
              "3 purchase orders, 2 exceptions, 2 audit entries.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
