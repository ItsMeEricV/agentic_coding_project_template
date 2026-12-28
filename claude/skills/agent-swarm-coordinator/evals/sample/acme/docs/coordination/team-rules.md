# Rules for every ticket session (Acme)

- Work only in your own worktree. Report to the coordinator: "PR opened", "merged", and anything about a shared resource.
- Keep `.handoffs/status/<n>.md` current. Ask rulings only the user can give in your own terminal.
- Run a test you wait on in the foreground.
- Validation screenshots go on a hidden ref in this repository, `refs/acme/attachments/pr-<n>`, embedded in the PR body by raw URL at that commit. No other repository, no image host. Say beside them that in a private repository only signed-in readers with access see the images, and that deleting the ref doesn't remove them until the host garbage-collects.
- Before you free the shared database, remove your branch's unmerged migrations from it.
