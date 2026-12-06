import json

import httpx
import pytest

from trussium_sdk import APIError, TrussiumClient

_SINGLE_ATTEMPT_PATH = "/v1/chat/completions/single-attempt"


@pytest.mark.parametrize("payload", [{"model": "fixture"}, {"model": "fixture", "stream": False}])
def test_complete_once_sends_only_the_explicit_path_with_request_id(
    payload: dict[str, object],
) -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        assert request.method == "POST"
        assert request.url.path == _SINGLE_ATTEMPT_PATH
        assert request.headers["X-Request-ID"] == "fixture-single-attempt"
        assert json.loads(request.content) == payload
        return httpx.Response(200, json={"id": "fixture-completion"})

    with httpx.Client(
        base_url="http://runtime.test", transport=httpx.MockTransport(handler)
    ) as transport_client:
        client = TrussiumClient(http_client=transport_client)
        assert client.complete_once(payload, request_id="fixture-single-attempt") == {
            "id": "fixture-completion"
        }

    assert len(requests) == 1


@pytest.mark.parametrize("status", [404, 405, 501, 307])
def test_complete_once_rejects_unsupported_or_redirected_route_without_fallback(
    status: int,
) -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        return httpx.Response(
            status,
            json=(
                {"detail": "Not Found"}
                if status == 404
                else {"detail": {"code": "single_attempt_not_supported"}}
            ),
            headers={"Location": "/v1/chat/completions"} if status == 307 else None,
        )

    with (
        httpx.Client(
            base_url="http://runtime.test",
            transport=httpx.MockTransport(handler),
            follow_redirects=True,
        ) as transport_client,
        pytest.raises(APIError) as error,
    ):
        TrussiumClient(http_client=transport_client).complete_once({"model": "fixture"})

    assert error.value.status_code == status
    assert error.value.code == (None if status == 404 else "single_attempt_not_supported")
    assert paths == [_SINGLE_ATTEMPT_PATH]


def test_complete_once_preserves_ambiguous_timeout_without_replay() -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.path)
        raise httpx.ReadTimeout("synthetic response timeout", request=request)

    with (
        httpx.Client(
            base_url="http://runtime.test", transport=httpx.MockTransport(handler)
        ) as transport_client,
        pytest.raises(RuntimeError, match="Trussium runtime request failed") as error,
    ):
        TrussiumClient(http_client=transport_client).complete_once({"model": "fixture"})

    assert isinstance(error.value.__cause__, httpx.ReadTimeout)
    assert paths == [_SINGLE_ATTEMPT_PATH]


@pytest.mark.parametrize("stream", [True, None, 0, "false"])
def test_complete_once_rejects_any_supplied_stream_value_other_than_false(stream: object) -> None:
    def unexpected(_: httpx.Request) -> httpx.Response:
        pytest.fail("Invalid stream flag must not dispatch")

    with (
        httpx.Client(
            base_url="http://runtime.test", transport=httpx.MockTransport(unexpected)
        ) as transport_client,
        pytest.raises(ValueError, match="non-streaming chat"),
    ):
        TrussiumClient(http_client=transport_client).complete_once({"stream": stream})
