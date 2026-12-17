from pydantic import BaseModel, ConfigDict


class SearchResult(BaseModel):
    """Clean document representation exposed to the agent."""

    model_config = ConfigDict(extra="forbid")

    id: str
    body: str
    date: str
    file_name: str
    subject: str

    score: float | None = None
