# Data Architecture

## Relational Entities (PostgreSQL)

The primary data store is a PostgreSQL database. Initial entities include:

### Core Identity and Auth
- **User**: System users (Planners, Managers).
- **Role**: RBAC definitions.

### Supply Chain Foundation
- **Supplier**: Details of material providers.
- **Product**: Finished goods or materials.
- **Warehouse**: Storage locations.
- **Inventory**: Current stock levels per product/warehouse.

### Operations and Logistics
- **PurchaseOrder**: Orders placed with suppliers.
- **PurchaseOrderLine**: Specific items in a PO.
- **DemandCommitment**: Customer orders/commitments.
- **ProductionRequirement**: Manufacturing schedules relying on inventory.
- **Shipment**: Tracking physical movement.

### Exception and Orchestration
- **Exception**: Record of a disruption (e.g., supplier delay).
- **ExceptionImpact**: Traced blast radius of the exception.
- **RecoveryOption**: AI-generated or manual alternatives to resolve the exception.
- **SimulationRun**: Results of what-if evaluations for recovery options.
- **Approval**: Record of human authorization for an action.
- **ExecutionAction**: Step-by-step actions taken on the ERP data.
- **AuditLog**: Immutable history of system and user actions.

## Vector Embeddings (pgvector)

Used for semantic search and retrieval of unstructured or semi-structured supply chain knowledge.
- **KnowledgeDocument / KnowledgeItem**: Textual policies, historical resolution notes, or supplier contract terms stored alongside their vector embeddings.

## Caching (Redis)

Redis is excluded by default but may be introduced **only** if required for:
- Background task queues (e.g., Celery/RQ, if needed).
- Ephemeral caching of expensive simulation results.
