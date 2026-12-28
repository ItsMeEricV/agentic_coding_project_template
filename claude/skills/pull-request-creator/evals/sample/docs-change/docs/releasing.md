# Releasing

1. Merge to `main`. The host builds and deploys it.
2. Watch `#shop-deploys` for an hour.
3. If an alert fires, roll back first: open the host's deployments page and promote the last good one. Then look for the cause.
