import time
from fastapi import FastAPI
from pydantic import BaseModel
from app.graph import MLRComplianceWorkflow

app = FastAPI(
    title="Pharma-MLR-LangGraph: Multi-Agent Regulatory Auditor",
    description="LangGraph multi-agent workflow (Extractor -> Retriever -> Auditor) for GxP promotional claim verification.",
    version="1.0.0",
)

workflow = MLRComplianceWorkflow()

class AuditRequest(BaseModel):
    drug_name: str
    promotional_text: str

@app.get("/health")
def health():
    return {"status": "healthy", "agents": ["claim_extractor", "evidence_retriever", "compliance_auditor"]}

@app.get("/graph-mermaid")
def get_mermaid_diagram():
    return {"mermaid": workflow.graph.get_graph().draw_mermaid()}

@app.post("/audit")
def audit_promotional_copy(req: AuditRequest):
    start = time.perf_counter()
    result = workflow.run_audit(req.drug_name, req.promotional_text)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return {
        "drug_name": result["drug_name"],
        "overall_status": result["overall_status"],
        "requires_human_review": result["requires_human_review"],
        "findings": result["audit_findings"],
        "agent_execution_trace": result["audit_trace"],
        "latency_ms": latency_ms,
    }
