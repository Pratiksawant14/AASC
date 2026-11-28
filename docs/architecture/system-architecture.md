# System Architecture

## Overview

The AI Autonomous Supply Chain Ecosystem is designed as an AI-powered supply-chain decision and orchestration layer. It works over simulated or integrated enterprise supply-chain data to assist supply-chain planners in investigating and resolving operational exceptions.

The primary architectural approach for the backend is a **Modular Monolith**. This is chosen over microservices to maintain simplicity and practical feasibility for a student-developed academic prototype, while still enforcing clear domain boundaries that could later be split if necessary.

## High-Level Architecture Layers

The architecture consists of the following conceptual layers:

1. **Presentation Layer**: Next.js frontend interacting with users (Supply Chain Planners, Managers).
2. **API/Application Layer**: FastAPI endpoints defining the contract with the frontend.
3. **Domain and Business-Service Layer**: Core business logic (Suppliers, Inventory, Exceptions).
4. **AI Orchestration Layer**: Manages AI workflows using LangGraph.
5. **Knowledge and Retrieval Layer**: Manages vector search and context extraction.
6. **Simulation and Evaluation Layer**: Evaluates proposed recovery strategies against constraints.
7. **Integration Layer**: Adapters for simulated ERP or future integrations (Odoo).
8. **Data Persistence Layer**: Relational data (PostgreSQL) and embeddings (pgvector).
9. **Security, Governance, and Audit Layer**: JWT Auth, RBAC, and Audit logging mechanisms.

## Conceptual Architecture Diagram

```mermaid
flowchart TD
    User["User / Supply Chain Planner"]
    
    subgraph Frontend
        NextJS["Next.js Frontend"]
    end
    
    subgraph Backend [FastAPI Backend - Modular Monolith]
        API["API Layer"]
        
        subgraph DomainServices [Domain Services]
            CoreDomain["Core Services (Suppliers, Inventory)"]
            ExceptionService["Exception Services"]
            AuthService["Auth/RBAC Services"]
        end
        
        subgraph AIOrchestration [AI Orchestration (LangGraph)]
            Context["Context Retrieval"]
            Impact["Impact Analysis"]
            Recovery["Recovery Strategy"]
        end
        
        Simulation["Simulation & Evaluation"]
        Approval["Human Approval Gate"]
        Execution["Controlled Execution & Audit"]
    end
    
    subgraph DataPersistence [Data Persistence]
        Postgres["PostgreSQL + pgvector"]
    end
    
    subgraph Integration [Integration Layer]
        Adapter["ERP/Data Integration Adapter"]
        SimulatedERP["Simulated ERP or Odoo"]
    end
    
    User -->|Interacts with| NextJS
    NextJS -->|REST API| API
    API --> CoreDomain
    API --> ExceptionService
    API --> AuthService
    
    ExceptionService --> AIOrchestration
    Context --> Postgres
    Impact --> Simulation
    Recovery --> Simulation
    
    Simulation --> Approval
    Approval --> Execution
    Execution --> Adapter
    Adapter --> SimulatedERP
    
    Execution -->|Log| Postgres
    CoreDomain --> Postgres
```

## Backend Modular Structure

The backend will be structured into distinct modules:

- **Authentication and users**: Identity and RBAC.
- **Supply Chain Core**: Suppliers, Products, Materials, Warehouses, Inventory.
- **Orders and Demand**: Purchase orders, Demand commitments, Production requirements, Shipments.
- **Exceptions**: Exception tracking and history.
- **AI & Orchestration**: AI analysis, LangGraph workflows.
- **Simulation**: What-if evaluations.
- **Governance**: Approvals, Execution coordination, Audit logs.
- **Integrations**: ERP adapters.

**Why Modular Monolith?**
A modular monolith simplifies deployment (single service), reduces network overhead, and avoids the distributed data management complexities of microservices, making it ideal for an academic MVP.
