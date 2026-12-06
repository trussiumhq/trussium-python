# Trussium Python SDK

The official Python SDK calls an existing Trussium runtime. It does not install
or host the runtime, Kubernetes, Helm, or `trussium-operator`.

## Install

Download the wheel asset from the desired [GitHub Release](https://github.com/trussiumhq/trussium-python/releases),
then install it with pip. The release version appears in the wheel filename:

```bash
python -m pip install ./trussium_sdk-<version>-py3-none-any.whl
```

## Usage

```python
from trussium_sdk import TrussiumClient

with TrussiumClient("http://127.0.0.1:9000") as client:
    response = client.complete(
        {"model": "llama3.1:8b", "messages": [{"role": "user", "content": "Say hello."}]},
        request_id="request-123",
    )
```

The client supports non-streaming chat completions, readiness, public
capability discovery, embeddings, moderation, image generation, transcription,
reranking, translation, batch jobs, video jobs, and controlled
application-declared tools.
It forwards a supplied request ID as `X-Request-ID` and returns `APIError` for
non-success runtime responses. It never installs the runtime or broadens tool
authority.

## Single-attempt chat

When the target runtime implements the explicit single-attempt chat contract,
`complete_once(payload, request_id=...)` makes one SDK POST to
`/v1/chat/completions/single-attempt`. Omit `stream` or set it to `False`.
The SDK does not follow redirects, retry, or fall back to the normal chat
endpoint. An unsupported route surfaces the runtime's existing `APIError`
(for example, HTTP 404). The runtime, not the SDK, enforces the provider-attempt
limit. If you supply a custom HTTP client, ensure that its transport and
authentication handlers do not replay requests. The request ID is a
correlation ID, not a replay guarantee; a lost response does not show whether
the runtime attempted the request.

## Bounded workflows

The SDK provides typed request and result contracts for the runtime's bounded
workflow endpoint:

```python
from trussium_sdk import TrussiumClient, WorkflowRequest

workflow: WorkflowRequest = {
    "steps": [
        {
            "id": "search",
            "invocation": {
                "name": "knowledge.search",
                "arguments": {"query": "How is the runtime configured?"},
            },
        }
    ],
    "deadline_seconds": 20,
}

with TrussiumClient("http://127.0.0.1:9000") as client:
    result = client.execute_workflow(workflow, request_id="audit-123")
```

This method calls `POST /v1/workflows/executions`; it does not install,
register, or discover tools. The runtime application must explicitly register
the requested tool and its argument schema. Workflow and tool admission limits,
authorization, deadlines, and cancellation are enforced by the runtime.

## Runnable self-hosted example

With a Trussium runtime running on port 9000, run the example from a source
checkout:

```bash
TRUSSIUM_URL=http://127.0.0.1:9000 \
TRUSSIUM_MODEL=llama3.1:8b \
TRUSSIUM_PROMPT="Say hello." \
uv run python examples/basic.py
```

The environment variables are optional. The example checks readiness and
capabilities before making one completion request. It calls an existing local,
private, or public runtime; it does not install or host Trussium.

## Development

```bash
uv sync --all-groups
uv run ruff check src tests
uv run ruff format --check .
uv run mypy src tests
uv run pytest
```

GitHub Actions runs these checks on pushes and pull requests. A weekly
security workflow audits the committed `uv.lock` dependency versions, and
CodeQL scans the Python source on pull requests and on a weekly schedule.

## Releases

Conventional Commits on `main` drive semantic versioning. Successful release
runs create a version commit, `v<version>` Git tag, GitHub Release, and attach
the built wheel and source archive. PyPI publishing is intentionally disabled;
the SDK can be installed from a GitHub release asset or source checkout until
a separate package-registry release is configured.
