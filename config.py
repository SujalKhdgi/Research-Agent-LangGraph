import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
DB_PATH = os.getenv("CHECKPOINT_DB_PATH", "research_agent.sqlite")
MAX_SEARCH_ITERATIONS = 2

llm = ChatOllama(
    model=OLLAMA_MODEL,
    temperature=0,
    max_retries=2,
    streaming=True,
)