import uvicorn

from librarian.config import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run(
        "librarian.main:app",
        app_dir="src",
        host="127.0.0.1",
        port=settings.port,
        reload=True,
    )


if __name__ == "__main__":
    main()