# Workflow and Processes

## 1. Overall System Flow

```mermaid
flowchart LR
    User([User]) -->|Request/Action| UI[Frontend]
    UI -->|REST Call| API[Backend API]
    API --> DS[Domain Services]
    DS --> AI[AI Orchestration]
    DS --> DB[(Database / Integration)]
    AI --> DB
    AI --> DS
    DS --> API
    API --> UI
    UI --> User
```

## 2. Supplier Delay Exception Flow (Primary End-to-End Workflow)

1. **Detection**: A supplier delay is received or manually registered.
2. **Registration**: The system creates an exception.
3. **Classification**: The exception is classified and assigned severity/priority.
4. **Identification**: The system identifies directly affected purchase orders.
5. **Context Retrieval**: The system retrieves related inventory, warehouse, production, and demand data.
6. **Impact Analysis**: AI analyzes the operational impact.
7. **Option Generation**: The system identifies feasible recovery alternatives.
8. **Recommendation**: AI generates explanations and recommendations.
9. **Simulation**: Simulation evaluates the alternatives (Cost, service, delay, risk).
10. **Human Review**: The planner compares options.
11. **Decision**: The planner approves, rejects, or requests another option.
12. **Execution**: The approved action is sent to the execution layer.
13. **State Update**: The simulated ERP data is updated.
14. **Audit**: An audit log is created.
15. **Resolution**: The exception status changes to resolved, partially resolved, or escalated.

```mermaid
flowchart TD
    Start([Delay Detected]) --> Register[Create Exception]
    Register --> Retrieve[Identify Affected POs & Retrieve Context]
    Retrieve --> Analyze[AI Analyzes Impact]
    Analyze --> Generate[Generate Recovery Options]
    Generate --> Simulate[Simulate & Evaluate Options]
    Simulate --> Review[Planner Reviews Options]
    
    Review --> Decision{Decision}
    Decision -->|Approve| Execute[Controlled Execution]
    Decision -->|Reject| RejectRoute[End/Escalate]
    Decision -->|Request New| Generate
    
    Execute --> Update[Update ERP/Data State]
    Update --> Audit[Create Audit Log]
    Audit --> Resolve([Exception Resolved])
```

## 3. AI Decision Workflow

```mermaid
flowchart TD
    Exception[Exception Trigger] --> Retrieve[Retrieve Context]
    Retrieve --> Validate[Validate Data]
    Validate --> Analyze[Analyze Impact]
    Analyze --> Options[Generate Options]
    Options --> Simulate[Simulate Options]
    Simulate --> Compare[Compare Options]
    Compare --> HumanGate{Human Approval Gate}
    HumanGate -->|Approve| Execute[Execute Action]
    HumanGate -->|Reject/Modify| Abort[Reject / Re-evaluate]
```

## 4. Human-in-the-Loop Governance

High-impact actions cannot bypass planner or manager approval.

```mermaid
flowchart TD
    AI[AI Recommends Action] --> Check{Is High Impact?}
    Check -->|Yes| Gate[Requires Approval]
    Check -->|No| Gate
    
    Gate --> Planner[Planner Review]
    Planner --> PlannerDecision{Approve?}
    PlannerDecision -->|Yes| Exec[Execute]
    PlannerDecision -->|No| Reject[Reject]
```
