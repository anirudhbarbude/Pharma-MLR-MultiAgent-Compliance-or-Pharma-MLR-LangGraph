import json
from openai import OpenAI
from langgraph.graph import StateGraph, END
from app.config import settings
from app.knowledge_base import APPROVED_FDA_LABELS
from app.state import AuditState

class MLRComplianceWorkflow:
    def __init__(self):
        self.has_real_key = bool(settings.LLM_API_KEY and settings.LLM_API_KEY != "your_api_key_here")
        if self.has_real_key:
            self.client = OpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL)
        self.graph = self._build_graph()

    def extract_claims_node(self, state: AuditState) -> dict:
        text = state["promotional_text"]
        if not self.has_real_key:
            sentences = [s.strip() for s in text.split(".") if s.strip()]
            return {
                "extracted_claims": sentences,
                "audit_trace": state["audit_trace"] + [f"ClaimExtractor: Split copy into {len(sentences)} atomic claims."],
            }

        resp = self.client.chat.completions.create(
            model=settings.MODEL_NAME,
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": "Extract atomic medical/marketing claims from the text as a JSON list of strings. Return ONLY valid JSON.",
                },
                {"role": "user", "content": text},
            ],
        )
        raw = resp.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()
        try:
            claims = json.loads(raw)
        except Exception:
            claims = [s.strip() for s in text.split(".") if s.strip()]

        return {
            "extracted_claims": claims,
            "audit_trace": state["audit_trace"] + [f"ClaimExtractor: Extracted {len(claims)} atomic claims."],
        }

    def retrieve_evidence_node(self, state: AuditState) -> dict:
        drug_key = state["drug_name"].strip().lower()
        label = APPROVED_FDA_LABELS.get(drug_key, {})
        msg = (
            f"EvidenceRetriever: Matched FDA label [{label['citation_id']}]."
            if label
            else f"EvidenceRetriever: No approved FDA label found for '{state['drug_name']}'."
        )
        return {
            "retrieved_label": label,
            "audit_trace": state["audit_trace"] + [msg],
        }

    def audit_claims_node(self, state: AuditState) -> dict:
        label = state["retrieved_label"]
        claims = state["extracted_claims"]

        if not label:
            findings = [{"claim": c, "status": "REJECTED", "reason": "Unapproved/unknown drug product.", "citation": "NONE"} for c in claims]
            return {
                "audit_findings": findings,
                "overall_status": "NON_COMPLIANT",
                "requires_human_review": True,
                "audit_trace": state["audit_trace"] + ["ComplianceAuditor: Flagged all claims due to missing FDA label."],
            }

        if not self.has_real_key:
            findings = []
            violations = 0
            risky_terms = ["weight loss", "cure", "zero side effects", "safe in kidney failure", "type 1", "100% safe"]
            for c in claims:
                is_violation = any(term in c.lower() for term in risky_terms)
                if is_violation:
                    violations += 1
                findings.append({
                    "claim": c,
                    "status": "VIOLATION" if is_violation else "COMPLIANT",
                    "reason": (
                        "Off-label or unsubstantiated safety claim contradicting FDA boxed warnings/indications."
                        if is_violation
                        else "Consistent with approved FDA indication and safety labeling."
                    ),
                    "citation": label["citation_id"],
                })
            overall = "NON_COMPLIANT" if violations > 0 else "APPROVED"
            return {
                "audit_findings": findings,
                "overall_status": overall,
                "requires_human_review": violations > 0,
                "audit_trace": state["audit_trace"] + [f"ComplianceAuditor: Evaluated {len(claims)} claims ({violations} violations)."],
            }

        resp = self.client.chat.completions.create(
            model=settings.MODEL_NAME,
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a pharmaceutical MLR compliance auditor. Compare each claim against the FDA label JSON. "
                        "Return a JSON array of objects with keys: 'claim', 'status' ('COMPLIANT' or 'VIOLATION'), "
                        "'reason', and 'citation'. Flag any off-label use, missing risk balance, or exaggerated efficacy. Return ONLY JSON."
                    ),
                },
                {
                    "role": "user",
                    "content": f"FDA Label:\n{json.dumps(label)}\n\nClaims:\n{json.dumps(claims)}",
                },
            ],
        )
        raw = resp.choices[0].message.content.strip().replace("```json", "").replace("```", "").strip()
        try:
            findings = json.loads(raw)
        except Exception:
            findings = [{"claim": c, "status": "VIOLATION", "reason": "Audit parse fallback — manual review required.", "citation": label["citation_id"]} for c in claims]

        violations = sum(1 for f in findings if f.get("status") != "COMPLIANT")
        overall = "NON_COMPLIANT" if violations > 0 else "APPROVED"
        return {
            "audit_findings": findings,
            "overall_status": overall,
            "requires_human_review": violations > 0,
            "audit_trace": state["audit_trace"] + [f"ComplianceAuditor: Audited {len(claims)} claims ({violations} violations)."],
        }

    def _build_graph(self):
        workflow = StateGraph(AuditState)
        workflow.add_node("claim_extractor", self.extract_claims_node)
        workflow.add_node("evidence_retriever", self.retrieve_evidence_node)
        workflow.add_node("compliance_auditor", self.audit_claims_node)

        workflow.set_entry_point("claim_extractor")
        workflow.add_edge("claim_extractor", "evidence_retriever")
        workflow.add_edge("evidence_retriever", "compliance_auditor")
        workflow.add_edge("compliance_auditor", END)
        return workflow.compile()

    def run_audit(self, drug_name: str, promotional_text: str) -> AuditState:
        initial_state: AuditState = {
            "drug_name": drug_name,
            "promotional_text": promotional_text,
            "extracted_claims": [],
            "retrieved_label": {},
            "audit_findings": [],
            "overall_status": "PENDING",
            "requires_human_review": False,
            "audit_trace": [],
        }
        return self.graph.invoke(initial_state)
