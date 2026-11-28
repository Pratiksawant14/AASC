# Seeded data for the MVP

METRICS = {
    "total_suppliers": 42,
    "active_exceptions": 3,
    "inventory_health": 92.5,
}

ACTIVITY = [
    {
        "id": "ACT-001",
        "timestamp": "2026-09-24T09:00:00Z",
        "description": "Supplier delayed delivery for PO-5921",
        "type": "exception",
        "severity": "high"
    },
    {
        "id": "ACT-002",
        "timestamp": "2026-09-24T08:15:00Z",
        "description": "Inventory rebalanced at Munich Hub",
        "type": "resolution",
        "severity": "info"
    },
    {
        "id": "ACT-003",
        "timestamp": "2026-09-23T16:45:00Z",
        "description": "New supplier contract signed with TechComponents GmbH",
        "type": "update",
        "severity": "info"
    }
]

SUPPLIERS = [
    {
        "id": "SUP-101",
        "name": "Global Circuits Inc.",
        "region": "North America",
        "status": "Active",
        "lead_time_days": 14,
        "reliability_score": 98.2
    },
    {
        "id": "SUP-102",
        "name": "EuroPlastics GmbH",
        "region": "Europe",
        "status": "Active",
        "lead_time_days": 7,
        "reliability_score": 95.5
    },
    {
        "id": "SUP-103",
        "name": "Shenzhen Electronics",
        "region": "Asia",
        "status": "Warning",
        "lead_time_days": 21,
        "reliability_score": 82.0
    },
    {
        "id": "SUP-104",
        "name": "Apex Metals",
        "region": "North America",
        "status": "Active",
        "lead_time_days": 10,
        "reliability_score": 99.1
    }
]

INVENTORY = [
    {
        "id": "INV-1001",
        "product_id": "PRD-A12",
        "name": "Microcontroller Unit A12",
        "warehouse": "Frankfurt Central",
        "current_stock": 5400,
        "reorder_point": 1000,
        "status": "Healthy"
    },
    {
        "id": "INV-1002",
        "product_id": "PRD-B44",
        "name": "Industrial Casing B44",
        "warehouse": "Frankfurt Central",
        "current_stock": 120,
        "reorder_point": 500,
        "status": "Low Stock"
    },
    {
        "id": "INV-1003",
        "product_id": "PRD-A12",
        "name": "Microcontroller Unit A12",
        "warehouse": "Austin Hub",
        "current_stock": 2100,
        "reorder_point": 1000,
        "status": "Healthy"
    },
    {
        "id": "INV-1004",
        "product_id": "PRD-C99",
        "name": "Power Supply Module 500W",
        "warehouse": "Austin Hub",
        "current_stock": 45,
        "reorder_point": 100,
        "status": "Critical"
    }
]

PURCHASE_ORDERS = [
    {
        "id": "PO-5921",
        "supplier_id": "SUP-101",
        "supplier_name": "Global Circuits Inc.",
        "status": "Pending",
        "total_amount": 125000.00,
        "product_id": "PRD-A12",
        "quantity": 2500
    },
    {
        "id": "PO-5922",
        "supplier_id": "SUP-102",
        "supplier_name": "EuroPlastics GmbH",
        "status": "Shipped",
        "total_amount": 45000.00,
        "product_id": "PRD-B44",
        "quantity": 1000
    },
    {
        "id": "PO-5923",
        "supplier_id": "SUP-103",
        "supplier_name": "Shenzhen Electronics",
        "status": "Delayed",
        "total_amount": 89000.00,
        "product_id": "PRD-C99",
        "quantity": 500
    }
]

EXCEPTIONS = [
    {
        "id": "EXC-001",
        "title": "Delayed delivery of Microcontroller Units",
        "type": "Supplier Delay",
        "supplier_id": "SUP-101",
        "supplier_name": "Global Circuits Inc.",
        "purchase_order_id": "PO-5921",
        "status": "Open",
        "severity": "High",
        "priority": "P1",
        "delay_days": 14,
        "original_delivery_date": "2026-10-01",
        "revised_delivery_date": "2026-10-15",
        "reason": "Component shortage at tier-2 supplier",
        "description": "Supplier reported a 2-week delay due to missing sub-components.",
        "created_at": "2026-09-24T09:00:00Z",
        "updated_at": "2026-09-24T09:00:00Z"
    },
    {
        "id": "EXC-002",
        "title": "Customs clearance delay",
        "type": "Shipment Disruption",
        "supplier_id": "SUP-103",
        "supplier_name": "Shenzhen Electronics",
        "purchase_order_id": "PO-5923",
        "status": "Under Review",
        "severity": "Medium",
        "priority": "P2",
        "delay_days": 5,
        "original_delivery_date": "2026-09-28",
        "revised_delivery_date": "2026-10-03",
        "reason": "Documentation issue",
        "description": "Held at port due to missing compliance certificate.",
        "created_at": "2026-09-23T14:30:00Z",
        "updated_at": "2026-09-24T08:00:00Z"
    }
]

AUDIT_LOGS = [
    {
        "id": "EVT-1001",
        "exception_id": "EXC-001",
        "event_type": "exception_created",
        "title": "Exception Created",
        "description": "Supplier reported a 2-week delay due to missing sub-components.",
        "actor": "Supplier Portal",
        "timestamp": "2026-09-24T09:00:00Z",
        "previous_status": None,
        "new_status": "Open",
        "metadata": {}
    },
    {
        "id": "EVT-1002",
        "exception_id": "EXC-002",
        "event_type": "exception_created",
        "title": "Exception Created",
        "description": "Held at port due to missing compliance certificate.",
        "actor": "System Event",
        "timestamp": "2026-09-23T14:30:00Z",
        "previous_status": None,
        "new_status": "Under Review",
        "metadata": {}
    }
]
