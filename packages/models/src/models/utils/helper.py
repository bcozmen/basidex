import requests


def get_model_name(model_url: str | None) -> str:
    """Retrieve a model identifier from an OpenAI-compatible models endpoint."""
    if not model_url:
        raise ValueError("model_url must be provided")

    base_url = model_url.rstrip("/")
    models_url = (
        f"{base_url}/models"
        if base_url.endswith("/v1")
        else f"{base_url}/v1/models"
    )
    response = requests.get(models_url, timeout=20)
    response.raise_for_status()

    payload = response.json()
    models = payload.get("data") or payload.get("models") or []
    if not models:
        raise RuntimeError(f"No models found at {models_url}.")

    first_model = models[0]
    model_name = next(
        (first_model[key] for key in ("id", "model", "name") if first_model.get(key)),
        None,
    )
    if model_name is None:
        raise RuntimeError(f"No model identifier found at {models_url}.")
    return model_name
