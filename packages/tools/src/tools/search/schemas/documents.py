from pydantic import BaseModel, ConfigDict


class InternalDocument(BaseModel):
    """Document used internally by the retrieval pipeline."""

    model_config = ConfigDict(extra="allow")

    id: str
    body: str
    date: str
    file_name: str
    subject: str
    raw_text: str

    # Internal retrieval information
    embedding: list[float] | None = None
    score: float | None = None
