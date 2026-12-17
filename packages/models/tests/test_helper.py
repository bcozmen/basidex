from unittest.mock import Mock

import pytest

from models.utils import helper


@pytest.mark.parametrize(
    ("base_url", "payload", "expected_url", "expected_name"),
    [
        (
            "http://models.test",
            {"data": [{"id": "openai-style-model"}]},
            "http://models.test/v1/models",
            "openai-style-model",
        ),
        (
            "http://models.test/v1/",
            {"models": [{"name": "llama-server-model", "model": "model-id"}]},
            "http://models.test/v1/models",
            "model-id",
        ),
        (
            "http://models.test/v1",
            {"models": [{"name": "fallback-name"}]},
            "http://models.test/v1/models",
            "fallback-name",
        ),
    ],
)
def test_get_model_name_handles_openai_and_llama_server_responses(
    monkeypatch: pytest.MonkeyPatch,
    base_url: str,
    payload: dict,
    expected_url: str,
    expected_name: str,
) -> None:
    response = Mock()
    response.json.return_value = payload
    monkeypatch.setattr(helper.requests, "get", Mock(return_value=response))

    assert helper.get_model_name(base_url) == expected_name
    helper.requests.get.assert_called_once_with(expected_url, timeout=20)
    response.raise_for_status.assert_called_once_with()


def test_get_model_name_rejects_empty_response(monkeypatch: pytest.MonkeyPatch) -> None:
    response = Mock()
    response.json.return_value = {"models": []}
    monkeypatch.setattr(helper.requests, "get", Mock(return_value=response))

    with pytest.raises(RuntimeError, match="No models found"):
        helper.get_model_name("http://models.test/v1")


def test_get_model_name_rejects_missing_identifier(monkeypatch: pytest.MonkeyPatch) -> None:
    response = Mock()
    response.json.return_value = {"models": [{"description": "no ID"}]}
    monkeypatch.setattr(helper.requests, "get", Mock(return_value=response))

    with pytest.raises(RuntimeError, match="No model identifier"):
        helper.get_model_name("http://models.test/v1")


def test_get_model_name_requires_url() -> None:
    with pytest.raises(ValueError, match="model_url must be provided"):
        helper.get_model_name(None)
