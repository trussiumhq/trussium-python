# PyPI publishing

The SDK distribution is named `trussium-sdk`. Stable `vMAJOR.MINOR.PATCH`
release tags build and validate the wheel and source archive before uploading
them with PyPI Trusted Publishing. The same workflow can be manually
dispatched for an existing stable tag. The GitHub `pypi` environment and OIDC
are used; no long-lived PyPI API token is required.

## Pending publisher settings

Because `trussium-sdk` is not yet on PyPI, add a pending publisher in PyPI
account settings with these values:

- PyPI Project Name: `trussium-sdk`
- Owner: `trussiumhq`
- Repository name: `trussium-python`
- Workflow name: `release.yml`
- Environment name: `pypi`

The first successful upload creates the project. Until then, package consumers
should install from the GitHub release asset or source checkout.
