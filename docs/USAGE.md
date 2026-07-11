# Using kubectl-ai-explain

The idea is simple: point it at a failing pod and it does the annoying part for you. It
pulls the pod's status, events, and recent logs, sends a distilled (secret-redacted)
summary to an LLM, and prints back a likely root cause plus fixes to try.

## Running it

I use it as a kubectl plugin, which just reads naturally:

```bash
kubectl ai-explain <pod>
```

The direct form works too if you prefer:

```bash
kubectl-ai-explain <pod>
```

## The options I actually use

The only required thing is the pod name. Beyond that, the ones I reach for most:

- `-n, --namespace` — which namespace the pod is in (defaults to `default`)
- `--container` — narrow log collection to one container when a pod has several
- `--tail` — how many log lines to grab per container (default 50)
- `--provider` — `claude` (default), `openai`, `ollama`, or `mock`
- `--dry-run` — show me exactly what would be sent, without calling the LLM
- `--json` — machine-readable output for piping
- `--model`, `--context`, `--no-color`, `--version` are there when you need them

## A few real examples

Diagnose a crash-looping pod in prod:

```bash
kubectl ai-explain checkout-api-6b9c7d -n prod
```

Keep everything local and private with Ollama (no API key):

```bash
kubectl ai-explain my-pod --provider ollama --model llama3
```

Before it sends anything, I like to eyeball what's going out. `--dry-run` prints the
redacted prompt and stops, no LLM call:

```bash
kubectl ai-explain my-pod --dry-run
```

Want to see the output format with no cluster and no key at all? Use the mock provider:

```bash
kubectl ai-explain any-pod --provider mock
```

And if you're scripting on top of it, `--json` pipes cleanly:

```bash
kubectl ai-explain my-pod --json | jq '.suggested_fixes[]'
```

## What the JSON looks like

```json
{
  "summary": "…",
  "likely_cause": "…",
  "evidence": ["…", "…"],
  "suggested_fixes": ["kubectl …", "…"],
  "confidence": "high | medium | low"
}
```

## Exit codes

- `0` worked (also what you get from `--dry-run`)
- `1` the LLM provider failed (auth, network, or gave back something unparseable)
- `2` couldn't gather data (kubectl missing, or pod/namespace not found)

## When something's off

- `kubectl not found` — install kubectl and make sure it's on your PATH.
- `pod "x" not found` — double-check the name and the `-n <namespace>`.
- `authentication failed` — set your provider's API key (see PROVIDERS.md).
- `Could not reach Ollama` — start it with `ollama serve` and pull a model.
- Model didn't return JSON — retry or switch models. If it keeps happening, open an
  issue with the `--dry-run` output (secrets are already redacted in it).
