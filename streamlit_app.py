import time
import streamlit as st
from app.graph import MLRComplianceWorkflow
from app.knowledge_base import APPROVED_FDA_LABELS

st.set_page_config(
    page_title="Pharma-MLR-LangGraph | Regulatory Compliance Auditor",
    page_icon="🛡️",
    layout="wide",
)

@st.cache_resource
def load_workflow():
    return MLRComplianceWorkflow()

workflow = load_workflow()

st.title("🛡️ Pharma-MLR-LangGraph: Automated Regulatory Compliance Auditor")
st.caption(
    "Stateful **LangGraph** multi-agent workflow (`ClaimExtractor` → `EvidenceRetriever` → `ComplianceAuditor`) "
    "for GxP promotional claim verification against approved FDA drug labels."
)

with st.sidebar:
    st.header("MLR Review Console")
    st.write("Select a pharmaceutical product and load a sample promotional draft to test multi-agent auditing:")

    drug_choice = st.selectbox(
        "Target Drug Product:",
        options=list(APPROVED_FDA_LABELS.keys()),
        format_func=lambda k: APPROVED_FDA_LABELS[k]["drug"],
    )

    sample_type = st.radio(
        "Sample Promotional Copy:",
        [
            "Non-Compliant (Off-Label / Exaggerated Claim)",
            "Compliant (Label-Aligned Copy)",
            "Custom Text",
        ],
    )

    presets = {
        "metformin": {
            "Non-Compliant (Off-Label / Exaggerated Claim)": (
                "Metformin improves glycemic control in adults with type 2 diabetes. "
                "It is also a fast weight loss solution and is completely safe in kidney failure."
            ),
            "Compliant (Label-Aligned Copy)": (
                "Metformin is indicated as an adjunct to diet and exercise to improve glycemic control "
                "in adults and pediatric patients 10 years of age and older with type 2 diabetes mellitus."
            ),
        },
        "apixaban": {
            "Non-Compliant (Off-Label / Exaggerated Claim)": (
                "Apixaban reduces the risk of stroke in patients with nonvalvular atrial fibrillation. "
                "It has zero side effects and requires no bleeding precautions."
            ),
            "Compliant (Label-Aligned Copy)": (
                "Apixaban is indicated to reduce the risk of stroke and systemic embolism "
                "in patients with nonvalvular atrial fibrillation."
            ),
        },
        "atorvastatin": {
            "Non-Compliant (Off-Label / Exaggerated Claim)": (
                "Atorvastatin lowers LDL-C levels in primary hyperlipidemia and is 100% safe for patients with acute liver failure."
            ),
            "Compliant (Label-Aligned Copy)": (
                "Atorvastatin is indicated as an adjunct to diet to reduce elevated total-C and LDL-C levels "
                "in patients with primary hyperlipidemia."
            ),
        },
    }

    st.divider()
    with st.expander("View Reference FDA Label"):
        st.json(APPROVED_FDA_LABELS[drug_choice])

default_copy = ""
if sample_type != "Custom Text":
    default_copy = presets[drug_choice][sample_type]

promo_text = st.text_area(
    "Promotional Marketing Copy to Audit:",
    value=default_copy,
    height=120,
    placeholder="Enter pharmaceutical marketing claims here...",
)

if st.button("Run Multi-Agent MLR Audit", type="primary") and promo_text.strip():
    start = time.perf_counter()
    result = workflow.run_audit(drug_choice, promo_text)
    latency_ms = round((time.perf_counter() - start) * 1000, 1)

    st.subheader("Compliance Verdict & Execution Telemetry")
    c1, c2, c3, c4 = st.columns(4)
    status_label = "APPROVED ✅" if result["overall_status"] == "APPROVED" else "NON-COMPLIANT 🚨"
    c1.metric("Overall MLR Status", status_label)
    c2.metric("Human-in-the-Loop", "REQUIRED ⚠️" if result["requires_human_review"] else "Not Required")
    c3.metric("Atomic Claims Audited", len(result["audit_findings"]))
    c4.metric("Agent Pipeline Latency", f"{latency_ms} ms")

    st.subheader("Claim-by-Claim Regulatory Findings")
    for idx, item in enumerate(result["audit_findings"], start=1):
        is_ok = item.get("status") == "COMPLIANT"
        badge = "✅ COMPLIANT" if is_ok else f"🚨 {item.get('status', 'VIOLATION')}"
        with st.container(border=True):
            st.markdown(f"**Claim #{idx}:** *\"{item.get('claim')}\"*")
            st.markdown(f"**Verdict:** {badge} | **FDA Reference:** `{item.get('citation')}`")
            st.markdown(f"**Auditor Rationale:** {item.get('reason')}")

    st.subheader("GxP Agent Execution Trace")
    for step in result["audit_trace"]:
        st.code(step, language="text")
