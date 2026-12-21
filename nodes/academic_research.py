import time
import arxiv
from langgraph.graph import END, START, StateGraph
from semanticscholar import SemanticScholar

from state import ResearchState

arxiv_client = arxiv.Client()
sch_client = SemanticScholar(retry=False)


def arxiv_search(state: ResearchState) -> dict:
    if "arxiv" not in state.get("selected_sources", []):
        return {"raw_documents": []}

    docs = []
    for question in state.get("sub_questions", []):
        search = arxiv.Search(
            query=question,
            max_results=5,
            sort_by=arxiv.SortCriterion.Relevance,
        )
        try:
            for paper in arxiv_client.results(search):
                docs.append(
                    {
                        "question": question,
                        "title": paper.title,
                        "url": paper.entry_id,
                        "content": paper.summary,
                        "published": str(paper.published.date()),
                        "authors": [a.name for a in paper.authors],
                        "source": "arxiv",
                    }
                )
        except Exception as e:
            print(f"arXiv search skipped for '{question}': {e}")

    return {"raw_documents": docs}


def semantic_scholar_search(state: ResearchState) -> dict:
    if "semantic_scholar" not in state.get("selected_sources", []):
        return {"raw_documents": []}

    docs = []
    for question in state.get("sub_questions", [])[:2]:
        try:
            results = sch_client.search_paper(
                question,
                limit=3,
                fields=["title", "abstract", "url", "year", "authors", "citationCount"],
            )
            for paper in results.items:
                docs.append(
                    {
                        "question": question,
                        "title": paper.title,
                        "url": paper.url,
                        "content": paper.abstract or "",
                        "published": paper.year,
                        "authors": [a.name for a in (paper.authors or [])],
                        "citation_count": paper.citationCount,
                        "source": "semantic_scholar",
                    }
                )
        except Exception as e:
            print(f"Semantic Scholar skipped for '{question}': {e}")
        time.sleep(2)

    return {"raw_documents": docs}


def build_academic_subgraph():
    sg = StateGraph(ResearchState)
    sg.add_node("arxiv_search", arxiv_search)
    sg.add_node("semantic_scholar_search", semantic_scholar_search)

    sg.add_edge(START, "arxiv_search")
    sg.add_edge(START, "semantic_scholar_search")
    sg.add_edge("arxiv_search", END)
    sg.add_edge("semantic_scholar_search", END)
    return sg.compile()