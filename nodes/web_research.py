import requests
from langchain_tavily import TavilySearch
from langgraph.graph import END, START, StateGraph

from state import ResearchState

web_search_tool = TavilySearch(max_results=5, topic="general")


def _extract_with_jina(url: str) -> str:
    try:
        response = requests.get(
            f"https://r.jina.ai/{url}",
            timeout=60,
            headers={"Accept": "text/plain"},
        )
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        print(f"Jina extraction failed for {url}: {e}")
        return ""


def tavily_web_search(state: ResearchState) -> dict:
    all_results = []
    for question in state.get("sub_questions", []):
        results = web_search_tool.invoke({"query": question})
        for result in results.get("results", []):
            all_results.append(
                {
                    "question": question,
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "score": result.get("score"),
                    "source": "web",
                }
            )
    return {
        "web_search_results": all_results,
        "research_status": "web_search_completed",
    }


def jina_reader(state: ResearchState) -> dict:
    web_docs = []
    for result in state.get("web_search_results", []):
        url = result.get("url", "")
        content = _extract_with_jina(url) or result.get("content", "")
        web_docs.append(
            {
                "question": result.get("question", ""),
                "title": result.get("title", ""),
                "url": url,
                "content": content,
                "source": "web",
            }
        )
    return {
        "raw_documents": web_docs,
        "research_status": "web_docs_extracted",
    }


def build_web_subgraph():
    sg = StateGraph(ResearchState)
    sg.add_node("tavily_search", tavily_web_search)
    sg.add_node("jina_reader", jina_reader)

    sg.add_edge(START, "tavily_search")
    sg.add_edge("tavily_search", "jina_reader")
    sg.add_edge("jina_reader", END)
    return sg.compile()