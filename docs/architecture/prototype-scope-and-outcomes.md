# Prototype Scope and Outcomes

## Frozen MVP Scope

The functional prototype is focused on **AI-Powered Supply Chain Exception Resolution and Dynamic Reallocation Engine**. It is not a complete ERP replacement. The primary scenario is resolving a **supplier delivery delay**.

The scope includes:
- **Supply-Chain Data**: Read-only views of suppliers, inventory, POs, etc.
- **Exception Management**: Registering and tracking supplier delays.
- **AI-Assisted Analysis**: Grounded impact analysis using LLMs and DB queries.
- **Recovery Strategies**: Sourcing alternatives, inventory reallocation, expediting.
- **Simulation**: Basic comparison of options based on cost, delay, and feasibility.
- **Human-in-the-Loop**: Mandatory planner approval for execution.
- **Governance**: Comprehensive audit logs of the entire process.

## Mid-Semester Expected Outcomes

The mid-semester prototype will demonstrate the foundation:
1. Application runs locally (Docker Compose).
2. Frontend, backend, and PostgreSQL are connected.
3. Basic login and role-based access work.
4. Seeded supply-chain data is available and viewable (Suppliers, Products, Warehouses, Inventory, POs).
5. A supplier-delay exception can be manually created.
6. The exception appears on an operational dashboard.
7. The system identifies affected records.
8. Initial AI-assisted impact analysis is generated and viewable.
9. Basic audit history is visible.
10. Core API and scenario tests exist.

## End-Semester Expected Outcomes

The final deliverable will demonstrate the complete workflow:
1. Complete supply-chain data model.
2. Grounded context retrieval and AI-generated recovery alternatives.
3. Cost, risk, delay, and service-level comparison (Simulation).
4. Dynamic inventory reallocation scenario.
5. Complete human approval workflow.
6. Controlled execution against simulated ERP data (state updates).
7. Error handling, RBAC, and full audit trails.
8. Complete end-to-end demonstration of the primary workflow.

## Project Limitations

- Uses simulated or seeded data; not a complete ERP replacement.
- Recommendations depend strictly on data quality.
- Does not guarantee mathematically optimal decisions (uses heuristics/LLM generation + validation).
- High-impact actions strictly require human approval (no fully autonomous operations).
- Advanced forecasting, optimization, and live external integrations are excluded from the initial MVP.

## Future Extensions

- Live Odoo or SAP integration.
- Real-time event streaming.
- Advanced demand forecasting and digital-twin simulation.
- Multi-agent collaboration and GraphRAG.
- Logistics disruption management and automated notifications.
