# Integration Architecture

## Overview

The integration architecture defines how the AI Autonomous Supply Chain Ecosystem communicates with external systems containing foundational supply chain data.

## Initial Prototype Integrations (Implemented Now / Planned for MVP)

1. **Simulated ERP Adapter**: 
   - **Purpose**: Acts as a stand-in for a real ERP system to provide necessary supply chain data (Inventory, POs, Suppliers) for the academic prototype.
   - **Data Exchanged**: Read operations for core data; Write operations for approved execution actions (e.g., PO modifications).
   - **Direction**: Bi-directional (Read/Write).
   - **Status**: Planned for the initial MVP.

2. **Seeded Supply-Chain Dataset**:
   - **Purpose**: Provides the initial state of the simulated ERP.
   - **Status**: Planned for the initial MVP.

3. **Internal REST APIs**:
   - **Purpose**: Communication between the Next.js frontend and FastAPI backend.

4. **LLM Provider API**:
   - **Purpose**: External calls to the selected LLM provider for reasoning, impact analysis, and option generation.
   - **Direction**: Outbound requests with context, inbound structured responses.

## Possible Future Integrations (Not in Initial MVP)

- **Odoo ERP / SAP**: Live integration replacing the Simulated ERP adapter.
- **Warehouse Management Systems (WMS)**: Live inventory updates.
- **Transportation Management Systems (TMS) / External Shipment Tracking**: Live tracking of shipments.
- **Supplier Data Sources / Procurement Systems**: Real-time supplier capacity and status.
- **Notification Services**: Email or SMS alerts for exceptions or approvals.

## Integration Data Flow Diagram

```mermaid
flowchart TD
    subgraph Frontend
        UI["Next.js Frontend"]
    end
    
    subgraph Backend
        API["FastAPI Backend"]
        AI["AI Services (LangGraph)"]
        DB[(PostgreSQL + pgvector)]
        Adapter["Integration Adapter"]
    end
    
    subgraph External
        LLM["LLM Provider API"]
    end
    
    subgraph EnterpriseData
        SimERP["Simulated ERP (MVP)"]
        Odoo["Odoo / SAP (Future)"]
    end
    
    UI <-->|REST API| API
    API <--> DB
    API <--> AI
    AI <-->|API Calls| LLM
    
    API <--> Adapter
    Adapter <-->|Local API/DB| SimERP
    Adapter -.->|Future API| Odoo
```
