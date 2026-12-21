from config import llm
from prompts import EVIDENCE_PROMPT, VERIFICATION_PROMPT
from state import ResearchState
from utils import deduplicate_by_url, parse_json_response


def merge_and_deduplicate(state: ResearchState) -> dict:
    unique_docs = deduplicate_by_url(state.get("raw_documents", []))
    return {
        "documents": unique_docs,
        "research_status": "deduplicated",
    }


def extract_evidence(state: ResearchState) -> dict:
    new_evidence = []
    # Process up to 5 documents per pass to keep local Ollama latency reasonable
    for doc in state.get("documents", [])[:5]:
        prompt = EVIDENCE_PROMPT.format(
            question=doc.get("question", state["question"]),
            title=doc.get("title", ""),
            content=doc.get("content", "")[:10000],
        )
        response = llm.invoke(prompt)
        parsed = parse_json_response(response.content, default={"claims": []})

        for claim in parsed.get("claims", []):
            new_evidence.append(
                {
                    "claim": claim,
                    "title": doc.get("title", ""),
                    "url": doc.get("url", ""),
                    "source": doc.get("source", ""),
                    "question": doc.get("question", ""),
                }
            )

    return {
        "evidence": new_evidence,
        "research_status": "evidence_extracted",
    }


def verify_evidence(state: ResearchState) -> dict:
    docs_by_url = {doc["url"]: doc for doc in state.get("documents", []) if doc.get("url")}
    existing_claims = {item["claim"] for item in state.get("verified_claims", [])}
    newly_verified = []

    for item in state.get("evidence", []):
        if item["claim"] in existing_claims:
            continue
        doc = docs_by_url.get(item.get("url"))
        if not doc:
            continue

        prompt = VERIFICATION_PROMPT.format(
            claim=item["claim"],
            content=doc.get("content", "")[:10000],
        )
        response = llm.invoke(prompt)
        verdict = response.content.strip().upper()
        if verdict not in {"SUPPORTED", "NOT_SUPPORTED", "UNCLEAR"}:
            verdict = "UNCLEAR"

        newly_verified.append({**item, "verification": verdict})

    return {
        "verified_claims": newly_verified,
        "research_status": "verification_completed",
    }


def research_evaluator(state: ResearchState) -> dict:
    verified = state.get("verified_claims", [])
    supported = [c for c in verified if c["verification"] == "SUPPORTED"]
    sources = {c["url"] for c in supported if c.get("url")}

    is_sufficient = len(supported) >= 5 and len(sources) >= 2
    return {
        "is_sufficient": is_sufficient,
        "missing_information": (
            [] if is_sufficient else ["More independently sourced supporting evidence is required."]
        ),
        "research_status": "research_sufficient" if is_sufficient else "research_insufficient",
    }


def mark_limitations(state: ResearchState) -> dict:
    return {
        "has_limitations_warning": True,
        "research_status": "report_with_limitations",
    }