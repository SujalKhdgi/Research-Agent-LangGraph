import json
from langgraph.graph import END, START, StateGraph

from config import llm
from prompts import IMPROVEMENT_PROMPT, QUALITY_PROMPT, REPORT_PROMPT
from state import ResearchState
from utils import parse_json_response


def generate_research_report(state: ResearchState) -> dict:
    supported = [
        c for c in state.get("verified_claims", []) if c["verification"] == "SUPPORTED"
    ]
    claims_text = "\n\n".join(
        f"Claim: {c['claim']}\nSource: {c['title']}\nURL: {c['url']}" for c in supported
    )

    limitations_note = (
        "NOTE: The research retry limit was reached before meeting all evidence thresholds. "
        "Explicitly highlight evidence limitations and gaps."
        if state.get("has_limitations_warning")
        else ""
    )

    prompt = REPORT_PROMPT.format(
        question=state["question"],
        limitations_note=limitations_note,
        claims=claims_text,
    )
    response = llm.invoke(prompt)

    return {
        "draft_report": response.content,
        "final_report": response.content,
        "research_status": "report_generated",
    }


def evaluate_report_quality(state: ResearchState) -> dict:
    prompt = QUALITY_PROMPT.format(
        question=state["question"],
        report=state["final_report"],
    )
    response = llm.invoke(prompt)
    quality = parse_json_response(response.content, default={"overall_score": 0})
    return {
        "quality_feedback": quality,
        "initial_quality_score": quality.get("overall_score", 0),
        "research_status": "report_evaluated",
    }


def improve_research_report(state: ResearchState) -> dict:
    prompt = IMPROVEMENT_PROMPT.format(
        question=state["question"],
        report=state["final_report"],
        feedback=json.dumps(state.get("quality_feedback", {}), indent=2),
    )
    response = llm.invoke(prompt)
    return {
        "final_report": response.content,
        "research_status": "report_improved",
    }


def re_evaluate_report_quality(state: ResearchState) -> dict:
    prompt = QUALITY_PROMPT.format(
        question=state["question"],
        report=state["final_report"],
    )
    response = llm.invoke(prompt)
    quality = parse_json_response(response.content, default={"overall_score": 0})
    return {
        "quality_feedback": quality,
        "improved_quality_score": quality.get("overall_score", 0),
        "research_status": "report_re_evaluated",
    }


def build_report_subgraph():
    sg = StateGraph(ResearchState)
    sg.add_node("evaluate_quality", evaluate_report_quality)
    sg.add_node("improve_report", improve_research_report)
    sg.add_node("re_evaluate_quality", re_evaluate_report_quality)

    sg.add_edge(START, "evaluate_quality")
    sg.add_edge("evaluate_quality", "improve_report")
    sg.add_edge("improve_report", "re_evaluate_quality")
    sg.add_edge("re_evaluate_quality", END)
    return sg.compile()