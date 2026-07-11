# Contributing

Thanks for helping improve `kubectl-ai-explain`! Bug reports, provider
additions, and docs fixes are all welcome.

## Development setup

```bash
git clone https://github.com/jay-tank/kubectl-ai-explain.git
cd kubectl-ai-explain
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
pytest        # all tests run offline, no API key, no cluster
```

## Project layout

```
kubectl_ai_explain/
├── cli.py          # arg parsing + orchestration
├── collector.py    # kubectl calls → PodDiagnostics (pure parsers + thin subprocess layer)
├── prompt.py       # secret redaction + prompt builder
├── providers/      # base ABC + factory + claude / openai / ollama / mock
├── render.py       # terminal + JSON output
└── models.py       # PodDiagnostics, ContainerStatus, Explanation
```

## Guidelines

- **TDD.** Write a failing test first, then the code. Tests must run **offline**
  with **no API key** — use the `mock` provider and fixture kubectl output
  (see `tests/`), never a live model.
- **Never hardcode credentials.** Keys come from the environment only.
- **Keep secret redaction intact.** If you touch `prompt.py`, add a test proving
  the new path still masks secrets.
- **Adding a provider?** Subclass `LLMProvider` in `providers/`, register it in
  `providers/__init__.get_provider`, lazy-import its SDK, and document it in
  `docs/PROVIDERS.md` and `.env.example`.
- **Keep docs in sync.** No change is complete until `README.md`, `docs/`, and
  `.env.example` reflect it.

## Commit messages

```
feat: add Gemini provider
fix: handle pods with no containerStatuses
docs: clarify Ollama setup
```

## Reporting security issues

Please don't open public issues for vulnerabilities — contact the maintainer
directly.
