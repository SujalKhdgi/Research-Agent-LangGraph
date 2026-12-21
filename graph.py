import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from config import DB_PATH, MAX_SEARCH_ITERATIONS
from nodes.academic_research import build_academic_subgraph
from nodes.human_review import human_review, record_human_feedback
from nodes.planning import research_planner, research_retry_planner, research_router
from nodes.reporting import build_report_subgraph, generate_research_report
from nodes.synthesis import (
    extract_evidence,
    mark_limitations,
    merge_and_deduplicate,
    research_evaluator,
    verify_evidence,
)
from nodes.web_research import build_web_subgraph
from state import ResearchState

web_subgraph_app = build_web_subgraph()
academic_subgraph_app = build_academic_subgraph()


def run_web_subgraph(state: ResearchState) -> dict:
    output = web_subgraph_app.invoke(state)
    return {
        "web_search_results": output.get("web_search_results", []),
        "raw_documents": output.get("raw_documents", []),
    }


def run_academic_subgraph(state: ResearchState) -> dict:
    output = academic_subgraph_app.invoke(state)
    return {
        "raw_documents": output.get("raw_documents", []),
    }


def route_to_sources(state: ResearchState) -> list[str]:
    selected = state.get("selected_sources", [])
    targets = []
    if "web" in selected:
        targets.append("web_subgraph")
    if "arxiv" in selected or "semantic_scholar" in selected:
        targets.append("academic_subgraph")
    return targets or ["web_subgraph"]


def research_decision(state: ResearchState) -> str:
    if state.get("is_sufficient"):
        return "generate_report"
    if state.get("search_iterations", 0) < MAX_SEARCH_ITERATIONS:
        return "retry_planner"
    return "mark_limitations"


def approval_decision(state: ResearchState) -> str:
    if state.get("approval_status") == "approved":
        return END
    return "record_feedback"


def build_research_graph(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    workflow = StateGraph(ResearchState)

    # Nodes & Subgraphs
    workflow.add_node("planner", research_planner)
    workflow.add_node("router", research_router)
    # workflow.add_node("web_subgraph", build_web_subgraph())
    # workflow.add_node("academic_subgraph", build_academic_subgraph())
    workflow.add_node("merge_dedup", merge_and_deduplicate)
    workflow.add_node("extract_evidence", extract_evidence)
    workflow.add_node("verify_evidence", verify_evidence)
    workflow.add_node("evaluate_research", research_evaluator)
    workflow.add_node("retry_planner", research_retry_planner)
    workflow.add_node("mark_limitations", mark_limitations)
    workflow.add_node("generate_report", generate_research_report)
    workflow.add_node("report_subgraph", build_report_subgraph())
    workflow.add_node("human_review", human_review)
    workflow.add_node("record_feedback", record_human_feedback)
    workflow.add_node("web_subgraph", run_web_subgraph)
    workflow.add_node("academic_subgraph", run_academic_subgraph)

    # Edges
    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "router")

    # Parallel fan-out to selected source subgraphs
    workflow.add_conditional_edges(
        "router",
        route_to_sources,
        ["web_subgraph", "academic_subgraph"],
    )

    workflow.add_edge("web_subgraph", "merge_dedup")
    workflow.add_edge("academic_subgraph", "merge_dedup")
    workflow.add_edge("merge_dedup", "extract_evidence")
    workflow.add_edge("extract_evidence", "verify_evidence")
    workflow.add_edge("verify_evidence", "evaluate_research")

    workflow.add_conditional_edges(
        "evaluate_research",
        research_decision,
        {
            "generate_report": "generate_report",
            "retry_planner": "retry_planner",
            "mark_limitations": "mark_limitations",
        },
    )

    workflow.add_edge("retry_planner", "router")
    workflow.add_edge("mark_limitations", "generate_report")
    workflow.add_edge("generate_report", "report_subgraph")
    workflow.add_edge("report_subgraph", "human_review")

    workflow.add_conditional_edges(
        "human_review",
        approval_decision,
        {
            END: END,
            "record_feedback": "record_feedback",
        },
    )
    workflow.add_edge("record_feedback", "human_review")

    return workflow.compile(checkpointer=checkpointer)