from typing import TypedDict, List, Dict, Any

class AuditState(TypedDict):
    drug_name: str
    promotional_text: str
    extracted_claims: List[str]
    retrieved_label: Dict[str, Any]
    audit_findings: List[Dict[str, Any]]
    overall_status: str
    requires_human_review: bool
    audit_trace: List[str]
