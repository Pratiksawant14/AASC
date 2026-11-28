# AI Orchestration Architecture

## Overview

The AI layer relies on **LangGraph** to orchestrate workflows. It strictly separates LLM-based reasoning from deterministic business logic, validations, and database queries. The AI does not invent factual data (quantities, dates, capacities); all recommendations are grounded in retrieved context.

## AI Workflow Components

1. **Exception Understanding Component**: Parses the raw exception data (e.g., text from an email or a manual entry) into structured parameters.
2. **Context Retrieval Component**: Uses pgvector and SQL queries to fetch affected POs, inventory, and demand.
3. **Impact Analysis Component**: LLM synthesizes the retrieved data to explain the business impact in human-readable terms.
4. **Recovery Strategy Component**: Generates logically possible recovery strategies based on predefined playbooks and available data (e.g., "Expedite shipment X", "Reallocate from Warehouse Y").
5. **Simulation Evaluation Component**: A deterministic engine (non-LLM) that calculates cost, delay, and constraint violations for the proposed strategies.
6. **Explanation and Recommendation Component**: LLM formats the simulation results into clear recommendations for the planner.
7. **Human Approval Gate**: Suspends the workflow until the planner approves.
8. **Execution Coordinator**: Translates the approved strategy into deterministic API calls to update the ERP/Database.

## LangGraph Orchestration

LangGraph is used to manage the state of the exception resolution process, moving between nodes (Retrieval -> Analysis -> Generation -> Simulation -> Approval). The state graph ensures that human-in-the-loop checkpoints are respected and state is maintained across steps.
