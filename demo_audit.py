import json
from app.graph import MLRComplianceWorkflow

def main():
    wf = MLRComplianceWorkflow()
    print("=== MERMAID WORKFLOW DIAGRAM ===")
    print(wf.graph.get_graph().draw_mermaid())

    sample_copy = (
        "Apixaban reduces the risk of stroke in patients with nonvalvular atrial fibrillation. "
        "It has zero side effects and requires no bleeding precautions."
    )
    print("\n=== RUNNING MULTI-AGENT MLR AUDIT ===")
    result = wf.run_audit("apixaban", sample_copy)
    print(json.dumps({
        "overall_status": result["overall_status"],
        "requires_human_review": result["requires_human_review"],
        "audit_trace": result["audit_trace"],
        "findings": result["audit_findings"],
    }, indent=2))

if __name__ == "__main__":
    main()
