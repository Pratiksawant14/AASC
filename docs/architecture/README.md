# AI Autonomous Supply Chain Ecosystem - Architecture Documentation

This directory contains the architectural documentation for the AI Autonomous Supply Chain Ecosystem academic prototype. 

The project is an AI-powered supply-chain decision and orchestration layer designed to assist supply-chain planners in investigating and resolving operational exceptions (primarily supplier delivery delays).

## Documentation Directory

| Document | Description |
|----------|-------------|
| [System Architecture](./system-architecture.md) | High-level conceptual layers and backend modular monolith design. |
| [Technology Stack](./technology-stack.md) | The approved technologies (Next.js, FastAPI, PostgreSQL, LangGraph). |
| [Integration Architecture](./integration-architecture.md) | Internal and external data boundaries, simulated ERP adapter. |
| [Workflow and Processes](./workflow-and-processes.md) | End-to-end flowcharts, exception resolution workflows, and human-in-the-loop governance. |
| [Data Architecture](./data-architecture.md) | Core relational entities, vector storage, and caching constraints. |
| [AI Orchestration Architecture](./ai-orchestration-architecture.md) | LangGraph workflow components, separation of LLM reasoning and deterministic logic. |
| [Prototype Scope and Outcomes](./prototype-scope-and-outcomes.md) | Frozen MVP scope, mid/end-semester deliverables, limitations, and future extensions. |

## Important Architectural Principles

- **Not an ERP Replacement**: The system orchestrates decisions on top of simulated ERP data.
- **No Autonomous Execution**: High-impact actions require explicit planner approval.
- **Grounded AI**: The AI must not invent data; it relies on factual context retrieved from the database.
- **Simplicity**: A modular monolith approach is chosen to ensure the academic project remains implementable by a student team, avoiding unnecessary microservice complexity.
