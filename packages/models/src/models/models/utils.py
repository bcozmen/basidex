import requests


def get_model_name(model_url: str | None) -> str:
    """Retrieve the model name from the specified server."""
    response = requests.get(f"{model_url}/v1/models", timeout=20)
    response.raise_for_status()

    models = response.json().get("data", [])
    if not models:
        raise RuntimeError(f"No models found on the server at {model_url}.")

    return models[0]["id"]
