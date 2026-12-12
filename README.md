# Pharma-MLR-LangGraph: Multi-Agent Regulatory Compliance Workflow

A stateful **LangGraph** multi-agent microservice + Streamlit audit console that automates Medical, Legal, and Regulatory (MLR) promotional claim auditing for pharmaceutical marketing content against approved FDA label evidence.

## Multi-Agent Workflow (`LangGraph StateGraph`)

    [Input Marketing Copy]
             │
             ▼
    ┌─────────────────────┐
    │  1. ClaimExtractor  │  Parses raw promotional text into atomic medical claims
    └─────────┬───────────┘
              │
              ▼
    ┌─────────────────────┐
    │ 2. EvidenceRetriever│  Matches each claim to approved FDA label sections
    └─────────┬───────────┘
              │
              ▼
    ┌─────────────────────┐
    │ 3. ComplianceAuditor│  Flags off-label, exaggerated, or unverified claims (GxP audit trail)
    └─────────┬───────────┘
              │
              ▼
    [Structured Audit Report + Source Citations + Human-in-the-Loop Flag]

## Quickstart

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    pytest -v
    python demo_audit.py
    python -m streamlit run streamlit_app.py
