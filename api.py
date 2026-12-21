import uuid
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from langgraph.types import Command
from pydantic import BaseModel

from graph import build_research_graph

app = FastAPI(title="Research Agent API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

graph = build_research_graph()


class StartRequest(BaseModel):
    question: str
    thread_id: str | None = None


class ResumeRequest(BaseModel):
    thread_id: str
    approved: bool
    feedback: str = ""


def _format_response(thread_id: str, result: dict) -> dict:
    interrupts = result.get("__interrupt__")
    if interrupts:
        return {
            "thread_id": thread_id,
            "status": "awaiting_human_review",
            "interrupt": interrupts[0].value,
        }
    return {
        "thread_id": thread_id,
        "status": result.get("research_status", "completed"),
        "final_report": result.get("final_report"),
        "quality_score": result.get("improved_quality_score"),
        "approval_status": result.get("approval_status"),
    }


@app.post("/research/start")
def start_research(req: StartRequest):
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "question": req.question,
        "thread_id": thread_id,
        "search_iterations": 0,
        "research_status": "started",
        "is_sufficient": False,
        "has_limitations_warning": False,
    }
    result = graph.invoke(initial_state, config=config)
    return _format_response(thread_id, result)


@app.post("/research/resume")
def resume_research(req: ResumeRequest):
    config = {"configurable": {"thread_id": req.thread_id}}
    result = graph.invoke(
        Command(resume={"approved": req.approved, "feedback": req.feedback}),
        config=config,
    )
    return _format_response(req.thread_id, result)


@app.get("/research/{thread_id}")
def get_thread_state(thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)
    if not snapshot.values:
        raise HTTPException(status_code=404, detail="Thread not found")

    if snapshot.interrupts:
        return {
            "thread_id": thread_id,
            "status": "awaiting_human_review",
            "interrupt": snapshot.interrupts[0].value,
        }
    return {
        "thread_id": thread_id,
        "status": snapshot.values.get("research_status"),
        "final_report": snapshot.values.get("final_report"),
        "approval_status": snapshot.values.get("approval_status"),
    }