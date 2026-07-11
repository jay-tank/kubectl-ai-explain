# Providers

The tool doesn't care which LLM you use. Pick one with `--provider` (or the
`AI_EXPLAIN_PROVIDER` env var). You bring your own key, it's read from the environment at
runtime, and the tool never stores it.

The choices:

- `claude` (default) — needs `ANTHROPIC_API_KEY`, `pip install 'kubectl-ai-explain[claude]'`, defaults to `claude-opus-4-8`
- `openai` — needs `OPENAI_API_KEY`, `pip install 'kubectl-ai-explain[openai]'`, defaults to `gpt-4o-mini`
- `ollama` — local, no key, defaults to `llama3`
- `mock` — no key, no network, returns a canned response (handy for demos)

Override the model per run with `--model`, or globally with `AI_EXPLAIN_MODEL`.

## Claude (default)

```bash
export ANTHROPIC_API_KEY=sk-ant-...
kubectl ai-explain my-pod
# or pin a model:
kubectl ai-explain my-pod --model claude-haiku-4-5
```

Grab a key from the Anthropic console. If you use the `ant` CLI, `ant auth login` works
too, the SDK picks up the profile on its own.

## OpenAI

```bash
export OPENAI_API_KEY=sk-...
kubectl ai-explain my-pod --provider openai --model gpt-4o
```

## Ollama (local, no key, private)

This is the one I'd use on a sensitive cluster, since nothing leaves the machine:

```bash
ollama serve &
ollama pull llama3
kubectl ai-explain my-pod --provider ollama
```

Point at a non-local host with `OLLAMA_HOST=http://192.168.1.10:11434` if you need to.

## mock (no key, no network)

Returns a fixed, generic explanation. Good for seeing the output format or running in CI
without credentials:

```bash
kubectl ai-explain any-pod --provider mock
```

## How settings resolve

Model: `--model` wins, then `AI_EXPLAIN_MODEL`, then the provider default. Provider:
`--provider` wins, then `AI_EXPLAIN_PROVIDER`, then `claude`. You can drop defaults in a
`.env` (copy `.env.example`), which is git-ignored so you never commit a real key.

## A note on privacy

To explain a failure it sends the pod's status, events, and recent logs to the model.
Before that it redacts the common secret patterns (passwords, tokens, secrets, api keys,
AWS keys, bearer tokens). It's best-effort, not a guarantee, so on sensitive clusters I'd
lean on `--dry-run` to see exactly what would go out, use `--provider ollama` to keep it
all local, and trim the log volume with something like `--tail 10`.
