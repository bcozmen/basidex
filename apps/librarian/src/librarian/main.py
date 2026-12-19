import json
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

from librarian.schemas import AskRequest
from librarian.services.librarian import Librarian
from librarian.services.errors import is_token_limit_error
from librarian.config import Settings



logger = logging.getLogger(__name__)
settings = Settings()
librarian = Librarian(settings)


app = FastAPI(
    title="Librarian API",
    description="Basidex Librarian API",
    version="1.0.0",
)



@app.post("/ask")
def ask(request: AskRequest):

    def generate():
        try:
            history = [message.model_dump() for message in request.history]
            for event in librarian.ask(request.question, history=history):
                event["context_window_tokens"] = settings.llm_context_window_tokens
                event_type = event.get("event_type", "message")
                data = json.dumps(event, ensure_ascii=False, default=str)
                yield f"event: {event_type}\ndata: {data}\n\n"
        except Exception as error:
            logger.exception("Error streaming Librarian response")
            token_limit_reached = is_token_limit_error(error)
            data = json.dumps(
                {
                    "error": "token_limit_reached" if token_limit_reached else "stream_failed",
                    "message": (
                        f"This conversation exceeded the model's {settings.llm_context_window_tokens:,}-token context window. Start a new chat or remove earlier messages, then try again."
                        if token_limit_reached
                        else "Librarian could not complete the response. Please try again."
                    ),
                    "error_type": type(error).__name__,
                }
            )
            yield f"event: error\ndata: {data}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
