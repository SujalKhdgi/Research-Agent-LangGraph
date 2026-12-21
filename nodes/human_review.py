from langgraph.types import interrupt

from state import ResearchState


def human_review(state: ResearchState) -> dict:
    decision = interrupt(
        {
            "question": state["question"],
            "research_status": state.get("research_status"),
            "quality_score": state.get("improved_quality_score"),
            "final_report": state.get("final_report"),
            "message": "Approve report? Provide {'approved': True/False, 'feedback': '...'}",
        }
    )

    if decision.get("approved"):
        return {
            "approval_status": "approved",
            "human_feedback": decision.get("feedback", "Report approved by human reviewer."),
            "research_status": "completed",
        }

    return {
        "approval_status": "rejected",
        "human_feedback": decision.get("feedback", ""),
        "research_status": "needs_revision",
    }


def record_human_feedback(state: ResearchState) -> dict:
    return {
        "research_status": "feedback_recorded",
    }