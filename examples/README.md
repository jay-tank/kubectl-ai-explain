# Examples

## Try it with no cluster and no API key

The `mock` provider returns a canned explanation, so you can see the output
format without a cluster or credentials:

```bash
kubectl ai-explain any-pod --provider mock
```

## Reproduce a real CrashLoopBackOff locally (kind)

If you have Docker + [kind](https://kind.sigs.k8s.io/):

```bash
kind create cluster
kubectl run boom --image=busybox --restart=Never -- sh -c 'echo "DB_HOST missing"; exit 1'
# wait for it to start crash-looping
kubectl get pod boom -w

# diagnose it (mock = no key; or use --provider claude/ollama with a real model)
kubectl ai-explain boom --provider mock
```

Tear down:

```bash
kind delete cluster
```

## Example output

```
❌ Summary: The container is crashing on startup because it can't reach the database.
🔎 Likely cause (high confidence): DB_HOST is unset, so the app exits with code 1.

📋 Evidence:
  • Container state is CrashLoopBackOff, exit code 1, 7 restarts
  • Logs: "SQLSTATE[HY000] [2002] Connection refused"

🔧 Suggested fixes:
  $ kubectl set env deployment/checkout-api DB_HOST=mysql-service
  $ kubectl rollout status deployment/checkout-api
```

## JSON output

```bash
kubectl ai-explain boom --provider mock --json | jq .
```
