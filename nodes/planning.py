from config import llm
from prompts import PLANNER_PROMPT, RETRY_PROMPT, ROUTER_PROMPT
from state import ResearchState

AVAILABLE_SOURCES = {"web", "arxiv", "semantic_scholar"}


def research_planner(state: ResearchState) -> dict:
    prompt = PLANNER_PROMPT.format(question=state["question"])
    response = llm.invoke(prompt)

    sub_questions = [
        line.strip().lstrip("0123456789.-) ")
        for line in response.content.split("\n")
        if line.strip()
    ]

    return {
        "sub_questions": sub_questions,
        "search_iterations": state.get("search_iterations", 0) + 1,
        "research_status": "planned",
    }


def research_router(state: ResearchState) -> dict:
    prompt = ROUTER_PROMPT.format(question=state["question"])
    response = llm.invoke(prompt)

    selected_sources = [
        s.strip().lower()
        for s in response.content.split(",")
        if s.strip().lower() in AVAILABLE_SOURCES
    ]

    if not selected_sources:
        selected_sources = ["web", "arxiv"]

    return {
        "selected_sources": selected_sources,
        "research_status": "sources_selected",
    }


def research_retry_planner(state: ResearchState) -> dict:
    prompt = RETRY_PROMPT.format(
        question=state["question"],
        missing_information=", ".join(state.get("missing_information", [])),
        sub_questions=", ".join(state.get("sub_questions", [])),
    )
    response = llm.invoke(prompt)

    new_questions = [
        line.strip().lstrip("0123456789.-) ")
        for line in response.content.split("\n")
        if line.strip()
    ]

    return {
        "sub_questions": new_questions,
        "search_iterations": state.get("search_iterations", 0) + 1,
        "research_status": "retry_planned",
    }