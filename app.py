import uuid
import streamlit as st
from langgraph.types import Command

from graph import build_research_graph

st.set_page_config(page_title="Research Agent", layout="wide")


@st.cache_resource
def get_graph():
    return build_research_graph()


graph = get_graph()

st.title("Autonomous Research Agent")

# Session state for tracking the active thread
if "thread_id" not in st.session_state:
    st.session_state.thread_id = None
if "result" not in st.session_state:
    st.session_state.result = None

with st.sidebar:
    st.header("Thread Control")
    resume_id = st.text_input("Resume existing thread ID (optional)")
    if st.button("Load Thread") and resume_id.strip():
        config = {"configurable": {"thread_id": resume_id.strip()}}
        snapshot = graph.get_state(config)
        if snapshot.values:
            st.session_state.thread_id = resume_id.strip()
            st.session_state.result = snapshot.values
            if snapshot.interrupts:
                st.session_state.result["__interrupt__"] = snapshot.interrupts
            st.success(f"Loaded thread {resume_id.strip()}")
        else:
            st.error("No saved state found for that thread ID.")

# 1. Start a new research query
question = st.text_area(
    "Research Question",
    placeholder="e.g., How is generative AI transforming healthcare?",
)

if st.button("Run Research", type="primary") and question.strip():
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "question": question.strip(),
        "thread_id": thread_id,
        "search_iterations": 0,
        "research_status": "started",
        "is_sufficient": False,
        "has_limitations_warning": False,
    }

    with st.spinner("Running research pipeline (this can take a couple of minutes)..."):
        result = graph.invoke(initial_state, config=config)

    st.session_state.thread_id = thread_id
    st.session_state.result = result

# 2. Display current status / report / human review controls
if st.session_state.thread_id and st.session_state.result is not None:
    st.caption(f"Active Thread ID: `{st.session_state.thread_id}`")
    res = st.session_state.result

    if "__interrupt__" in res and res["__interrupt__"]:
        payload = res["__interrupt__"][0].value
        st.warning("Human Review Required")

        col1, col2 = st.columns(2)
        col1.metric("Status", payload.get("research_status", "pending"))
        col2.metric("Quality Score", payload.get("quality_score", "N/A"))

        st.markdown("### Generated Report")
        st.markdown(payload.get("final_report", ""))

        st.divider()
        feedback = st.text_area("Feedback (if rejecting)")
        c1, c2 = st.columns(2)

        if c1.button("Approve Report", type="primary"):
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            with st.spinner("Finalizing..."):
                updated = graph.invoke(
                    Command(resume={"approved": True, "feedback": feedback or "Approved."}),
                    config=config,
                )
            st.session_state.result = updated
            st.rerun()

        if c2.button("Request Revision"):
            config = {"configurable": {"thread_id": st.session_state.thread_id}}
            with st.spinner("Recording feedback..."):
                updated = graph.invoke(
                    Command(resume={"approved": False, "feedback": feedback}),
                    config=config,
                )
            st.session_state.result = updated
            st.rerun()

    else:
        st.success(f"Workflow status: {res.get('research_status', 'completed')}")
        if res.get("final_report"):
            st.markdown("### Final Report")
            st.markdown(res["final_report"])