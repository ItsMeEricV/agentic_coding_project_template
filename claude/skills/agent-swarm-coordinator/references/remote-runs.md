# Remote runs (CI, deploys)

Read this when a session asks for a CI or deploy run, when one failed, and for the auto-spend audit at takeover. Each run costs minutes, a wait, and often a human approval, so it is the last check and never the debugger.

## Before a run

Reproduce the failing step locally, in a container that matches the runner image, with the tool versions the workflow pins rather than the ones on your machine:

```bash
rg -n 'runs-on|image:|node-version|python-version|uses:' .github/workflows   # runner image and tool versions
docker run --rm -it -v "$PWD":/work -w /work <runner image> bash             # then run the failing step's exact commands
```

Dry-run every later step the change touches with the tool's own plan or dry-run mode, so a step the failed run never reached fails here instead.

## After a failed run

- **Inspect what it left, read-only, before any cleanup:** the machines, roles, and queues. Tell the user in plain terms what is running and why it matters before you propose to delete anything.
- **Fix forward.** List the later steps it never reached and what could fail there, and fix what you can find before asking again.
- **After the second failure of the same job, make retries cheap before a third.** Give the workflow an input that takes a previous run's id and skips stages already proven (`gh run download <run-id>` fetches its artifacts), or write a script that runs the step without CI.

## Audit what runs on its own

List every Git-connected integration (hosting builds, CI) and what one push triggers. Every `on:` of `push`, `pull_request`, or `schedule` is a standing cost, and can eat most of a CI budget unnoticed:

```bash
rg -n -A4 '^on:' .github/workflows
gh run list --limit 200 --json event,name | jq 'group_by(.event) | map({event: .[0].event, runs: length})'
```
