# Technology Stack

## Frontend
- **Framework**: Next.js (React)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **UI Components**: shadcn/ui (where useful)
- **Data Fetching**: TanStack Query (where useful)

## Backend
- **Language**: Python
- **Framework**: FastAPI
- **Validation**: Pydantic
- **ORM**: SQLAlchemy
- **Migrations**: Alembic

## Database
- **Primary Database**: PostgreSQL
- **Vector Search**: pgvector (for embeddings and context retrieval)

## AI Layer
- **Orchestration**: LangGraph (for AI workflow and agent orchestration)
- **Utilities**: LangChain (only where genuinely useful)
- **LLM**: One selected LLM provider/API (e.g., OpenAI, Anthropic, or Google via API)
- **Key Patterns**: Structured outputs, prompt templates, human approval checkpoints

## Supporting Services
- **Cache / Background**: Redis (only where caching or background task support is strictly required)
- **Environment**: Docker Compose (for local development)

## Security
- **Authentication**: JWT-based authentication
- **Authorization**: Role-based access control (Admin, Supply Chain Planner, Manager/Approver, Viewer)

## Integration
- **Initial MVP**: Simulated ERP/data adapter (seeded datasets and internal logic)
- **Future-proofing**: Designed to support Odoo or similar ERPs in the future

## Testing
- **Backend**: Pytest
- **Frontend**: Standard frontend testing frameworks (where appropriate)
- **Other**: API testing, scenario-based manual testing

## Excluded Technologies
The following technologies will **not** be introduced at this stage unless there is a clear, documented, and approved requirement:
- Kubernetes
- Kafka
- Neo4j
- Pinecone
- Temporal
- Microservices architecture
- Additional programming languages
- Multiple LLM providers simultaneously
- Complex cloud infrastructure
