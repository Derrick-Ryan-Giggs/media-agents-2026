"""Research tools backed by the existing Safaricom financial RAG system.

Both are stubs. Open decision: how the studio reaches the existing app.
Options: (a) a small HTTP endpoint on the Cloud Run service, called with RAG_APP_URL,
or (b) importing the retrieval and SQL code as a library. Option (a) keeps the two
systems separate and only moves small JSON payloads between clouds.
"""

from pydantic import BaseModel


class SqlResult(BaseModel):
    sql: str
    rows: list[dict]


class RagResult(BaseModel):
    question: str
    passages: list[str]
    sources: list[str]


def sql_query(sql: str) -> SqlResult:
    """Run a read-only query against the BigQuery mart tables."""
    raise NotImplementedError("Decide how to reach the existing SQL path")


def rag_query(question: str) -> RagResult:
    """Retrieve passages from the annual report PDFs."""
    raise NotImplementedError("Decide how to reach the existing RAG path")
