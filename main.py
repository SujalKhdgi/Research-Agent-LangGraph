import uuid
from langgraph.types import Command

from graph import build_research_graph


def main():
    app = build_research_graph()

    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    print(f"Starting research thread: {thread_id}")

    question = input("Enter your research question: ").strip()
    initial_state = {
        "question": question,
        "thread_id": thread_id,
        "search_iterations": 0,
        "research_status": "started",
        "is_sufficient": False,
        "has_limitations_warning": False,
    }

    # Initial run (will pause at human_review interrupt)
    result = app.invoke(initial_state, config=config)

    # Resume loop for human approval / feedback
    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        print("\n========== RESEARCH REPORT REVIEW ==========")
        print(f"Status: {payload.get('research_status')}")
        print(f"Quality Score: {payload.get('quality_score')}\n")
        print(payload.get("final_report", ""))

        approved = input("\nApprove this report? (yes/no): ").strip().lower() == "yes"
        feedback = ""
        if not approved:
            feedback = input("Enter improvement feedback: ").strip()

        result = app.invoke(
            Command(resume={"approved": approved, "feedback": feedback}),
            config=config,
        )

    print(f"\nWorkflow finished with status: {result.get('research_status')}")


if __name__ == "__main__":
    main()