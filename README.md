# Agentic Coding Project Template 🛠️

> **What is this?** A drop-in foundation for AI-assisted coding projects. It bundles the markdown files agents read to understand your project, a set of Claude Code skills that automate common workflows, opinionated Docker dev stacks, and a few small scripts. Fork the relevant pieces into a new project, fill in the placeholders, and your coding agents arrive pre-briefed.

The repo has seven halves, each independently useful:

| Pillar                | What it is                                                    | When you want it                              |
| --------------------- | ------------------------------------------------------------- | --------------------------------------------- |
| 📋 **Prompt shelf**   | Source-of-truth markdown that humans and agents both read     | Always                                        |
| 🌐 **Global rules**   | Your cross-project rules, symlinked into each agent's config  | Always                                        |
| 🤖 **Claude skills**  | Reusable workflows the agent invokes on demand                | Always (if you use Claude Code)               |
| 🪝 **Agent hooks**    | Mechanical guardrails the harness enforces on every tool call | Always (Claude Code, and `pi` via an adapter) |
| 💬 **Slash commands** | User-triggered prompts you invoke with `/<name>`              | Always (if you use Claude Code)               |
| 🐳 **Docker stacks**  | Opinionated `docker-compose` setups per tech stack            | When your project ships a backend / DB        |
| 🪛 **Scripts**        | Standalone CLIs that operate on the project                   | As needed                                     |

---

## 📋 The prompt shelf

The contract between you, your project, and any agent working on it. Keep these tight and current — they're loaded into every coding session.

1. **`SPEC.md`** — **The "What."** Product requirements, user stories, milestones.
2. **`ARCHITECTURE.md`** — **The "Where."** Tech stack, directory structure, system flow.
3. **`AGENTS.md`** — **The "How."** Engineering standards, anti-patterns, git workflow. The single source of truth for technical rules.
4. **`KNOWLEDGE.md`** — **The "Vocabulary."** Domain glossary and shared understandings. Keeps the codebase, docs, and conversation using the same words for the same things.
5. **`MEMORY.md`** — **The "Journal."** Agent-maintained record of repo-scoped quirks, bugs, and patterns. Prevents repeating past mistakes. Version-controlled and vendor-neutral, so it reaches teammates and every agent — unlike an agent's own private memory store, which holds per-user preferences and stays out of the repo.

Work in flight is deliberately **not** on the shelf: plans live in the agent's planning mode, session handoffs in the `handoff` skill, and outstanding tasks in your issue tracker (GitHub Issues, Linear) — including work too big for one session, which the `wayfinder` skill charts there as a map of decision tickets. A committed markdown checklist drifts from reality the moment the approach changes, and every agent that reads it inherits the drift.

Two thin per-agent files (`CLAUDE.md`, `GEMINI.md`) point each tool at `AGENTS.md` so the rules stay in one place. `CLAUDE.md` opens with an `@AGENTS.md` import, because Claude Code reads `CLAUDE.md` and **not** `AGENTS.md` — without the import the rules never reach the context window. `pi` and Codex read `AGENTS.md` natively and need no pointer.

## 🤖 The Claude skill bundle

`claude/skills/` ships Claude Code skills that get symlinked into your shell's `~/.claude/skills/` directory. Each is a self-contained workflow the agent invokes automatically when it matches your request.

| Skill                                  | What it does                                                                                                                                                                                                                                                                  |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🧑‍⚖️ **`agent-code-reviewer`**           | Get a second-opinion review from a different model — Gemini, Codex, or anything on OpenRouter — via `cli/agent_code_reviewer.py`. Reviewer feedback only — never writes code.                                                                                                 |
| 🐝 **`agent-swarm-coordinator`**       | Run several ticket sessions on one repo in parallel: launch, watch, decide vs escalate, merge, clean up worktrees, keep spend and machine load in check. The project supplies its half in `docs/coordination/` from the skill's templates.                                    |
| 🌍 **`chrome-devtools-mcp`**           | Sets up a pinned Chrome for Testing build with the Chrome DevTools MCP server, then drives it, headless or headed: clicks, forms, screenshots, console errors, network requests, performance traces, Lighthouse audits.                                                       |
| 🎓 **`deep-discuss`**                  | The agent grills you on a plan or design until you've resolved every branch of the decision tree, stress-testing it against the project glossary (`KNOWLEDGE.md`) and recorded decisions (RFCs). Use before building; it ends with a one-line verdict on how to run the work. |
| 🤝 **`handoff`**                       | Compact the current conversation into a handoff doc another agent (or future-you) can pick up.                                                                                                                                                                                |
| 🏛️ **`improve-codebase-architecture`** | Finds shallow modules worth deepening, shows them as an HTML report with before/after diagrams, then runs `deep-discuss` on the one you pick. Never changes code. Explicit-invoke only.                                                                                       |
| 🎫 **`issue-writer`**                  | Drafts or rewrites a GitHub, Linear, or Jira issue in one short shape: problem, proposal, and acceptance criteria someone can check. Reads the tracker and extra criteria from the project's `AGENTS.md`, and opens the issue only after your yes.                            |
| 🌱 **`new-project-setup`**             | Walks fork-time decisions (project slug, ORM choice, ngrok, PG extensions, port collisions) and substitutes Docker placeholders in one batch.                                                                                                                                 |
| ⏱️ **`performance-audit`**             | Ranks the top 3 fixes per area — app, API, and database speed, infrastructure cost, token spend — from your telemetry and bills, each with its evidence, saving, and effort. Gets a second model's view and checks it. Never changes code.                                    |
| 🔄 **`project-template-sync`**         | Back-ports lessons from a downstream project into this template. Generalizes project-specific rules into reusable foundation.                                                                                                                                                 |
| 🚀 **`pull-request-creator`**          | Fixed PR title format, body template (incl. the machine-read **What to Watch** block for post-deploy monitoring), attribution conventions, and `pr-review-toolkit` follow-up.                                                                                                 |
| 📄 **`resume-audit`**                  | Scores a resume or CV out of 100 across eight dimensions, reads it as five different readers would, and ranks what to fix. Takes a job description if you have one. Diagnosis only — never rewrites your text.                                                                |
| ✏️ **`simple-english`**                | Writes or rewrites docs, error messages, and explanations in plain English a reader outside the field understands on one read. Strict mode follows the ASD-STE100 standard.                                                                                                   |
| 🧭 **`wayfinder`**                     | Charts work too big for one session as a map of decision tickets on GitHub Issues, then resolves them one per session until the way is clear. Explicit-invoke only — it opens issues.                                                                                         |

`pi` loads these same skills — point its `settings.json` at the directory with `"skills": ["~/.claude/skills"]`.

## 🌐 Global agent rules

There are **two kinds of `AGENTS.md`** in this repo, and the difference is scope:

|                 | Lives at                | Scope                                                             | Copied per project?                         |
| --------------- | ----------------------- | ----------------------------------------------------------------- | ------------------------------------------- |
| **Global**      | `global/AGENTS.md`      | Rules that follow _you_ into every repo you open, on this machine | **No** — one file, symlinked                |
| **Per-project** | `AGENTS.md` (repo root) | Engineering standards for _one_ codebase                          | **Yes** — copied and customized per project |

They stay separate because they have opposite lifetimes. The per-project file is _meant_ to fork — a downstream project's copy grows its own stack-specific rules. The global file must _never_ fork, or changing your communication style means editing it in every project you own.

`global/` holds the files that symlink into your agents' config directories. Anything harness-specific sits in a subdirectory mirroring that agent's config path, so `global/pi/agent/` lands at `~/.pi/agent/`:

```
global/
├── AGENTS.md                             -> ~/.claude/CLAUDE.md  AND  ~/.pi/agent/AGENTS.md
└── pi/agent/
    ├── APPEND_SYSTEM.md                  -> ~/.pi/agent/APPEND_SYSTEM.md
    ├── mcp.json                          -> ~/.pi/agent/mcp.json
    └── extensions/pretooluse-hooks.ts   -> ~/.pi/agent/extensions/pretooluse-hooks.ts
```

| File                                             | Holds                                                                                                                                                                                                                                                                  |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `global/AGENTS.md`                               | Harness-agnostic rules: communication style, branch + commit workflow, PR conventions, anti-patterns                                                                                                                                                                   |
| `global/pi/agent/APPEND_SYSTEM.md`               | `pi`-only: the GitHub MCP first, then which CLI to use per external service (`gh`, `neonctl`, `vercel`, `stripe`, `axiom`, `sentry`, `playwright cli`, Context7 over HTTP)                                                                                             |
| `global/pi/agent/mcp.json`                       | `pi`-only: MCP servers. Just `github`, under Claude's server name so `mcp__github__*` tool names match, `deferred` so the model can find the tools (`pi`'s default `codemode` hides them from it), and authenticated by `gh auth token` so no secret lands in the repo |
| `global/pi/agent/extensions/pretooluse-hooks.ts` | `pi`-only: runs the `hooks/` `PreToolUse` scripts on `pi` tool calls — see [Hooks](#-hooks)                                                                                                                                                                            |

```bash
ln -s ~/code/agentic_coding_project_template/global/AGENTS.md ~/.claude/CLAUDE.md
ln -s ~/code/agentic_coding_project_template/global/AGENTS.md ~/.pi/agent/AGENTS.md
ln -s ~/code/agentic_coding_project_template/global/pi/agent/APPEND_SYSTEM.md ~/.pi/agent/APPEND_SYSTEM.md
ln -s ~/code/agentic_coding_project_template/global/pi/agent/mcp.json ~/.pi/agent/mcp.json
```

Check the MCP wiring with `pi mcp list`. `cli/test_skill_mcp_servers.py` fails CI when a skill names an `mcp__<server>__` tool this `mcp.json` does not declare, or a hyphenated server (`pi` rewrites `-` to `_` in tool names, so Claude's name never resolves there) — a skill can't quietly depend on a server only Claude has.

**Why `pi` gets two rules files and Claude gets one.** The agents differ in which services they reach over MCP: Claude has a server for nearly every one, `pi` has only `github` — so `pi` needs CLI instructions for the rest that would be wrong for Claude. `pi` loads two global files from `~/.pi/agent/`: `AGENTS.md` (context file) and `APPEND_SYSTEM.md` (appended to the system prompt). That second slot is what makes the split possible — `pi` gets the shared rules through one symlink and its CLI tooling through the other, so neither file needs a copy of the other's content. Claude reads only `~/.claude/CLAUDE.md`, so it sees the shared rules and never the CLI mappings.

Every rule lives in exactly one file. Edit `global/AGENTS.md` and both agents pick it up; edit `global/pi/agent/APPEND_SYSTEM.md` and only `pi` does.

## 🪝 Hooks

`hooks/` ships shell scripts the Claude Code harness invokes on lifecycle events — a matching tool call (`PreToolUse`) or the agent finishing a turn (`Stop`). Unlike skills (which the agent chooses to invoke), hooks are **mechanical guardrails** — the harness runs them regardless of what the agent wants, so they're the right fix for failure modes behavioral rules can't reliably prevent.

| Hook                                          | Event                                                                                     | What it does                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| --------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🚧 **`enforce-worktree-boundary{,-bash}.sh`** | `PreToolUse` on `Edit\|Write\|MultiEdit\|NotebookEdit` + `Bash`                           | Blocks work that escapes the session's worktree. The edit-tool hook blocks any edit whose `file_path` resolves to a different git worktree (agent `rg`s from a parent dir, gets absolute paths into the wrong checkout, writes there); the `-bash` companion blocks a command that `cd`/`pushd`es into a different worktree (`cd /path/to/main && npx prettier --write web/…`, which would format the main checkout, not the worktree edits), or that writes to an absolute or `~/` path inside one (redirect, `sed -i`, `--write`, `git -C <path> commit`, a heredoc's `write_text`). Allows in-tree work, reads of other worktrees, anything outside a repo (`~/.claude/`, `/tmp/`), and `git -C <main checkout> pull --ff-only` when that checkout is clean and on `main`, so merged skills go live. Not caught: paths built at runtime. Bypass by unregistering the hook (Claude: `~/.claude/settings.json`; `pi`: `~/.pi/agent/extensions/`).                                                                              |
| 🧭 **`enforce-t3-backend.sh`**                | `PreToolUse` on `Bash\|CronCreate\|ListAgents`                                            | Inside a T3 Code thread (`$T3CODE_THREAD_ID` set), refuses the Supacode and cmux CLIs (and `supacode://` deeplinks), `CronCreate`, and `ListAgents`, and names the T3 tool to use instead. `SendMessage` stays allowed, because its input can't tell a subagent send from a cross-session one. Applies to every T3 thread, not only a coordinator's. Not caught: a CLI run through a variable, `bash -c`, or a script.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 🔏 **`require-review-before-merge.sh`**       | `PreToolUse` on `Bash\|mcp__github__merge_pull_request\|mcp__t3-code__pull_request_merge\|mcp__infinitary__app_command` | In repositories with the same owner as this one, stops a pull request that lacks a section of the `pull-request-creator` skill's Body template: at a merge of any size (a bot's pull request excepted), and at `infinitary-change-axi` prepare, open and merge-card (`pr-sections.py`). Also blocks a PR merge (`gh pr merge`, the GitHub and T3 merge tools) over 500 changed lines (markdown and lockfiles excluded) until it has two reviews: `pr-review-toolkit`, named in the PR body, and a second reviewer from `merge_gate_reviewers` in `cli/agent_reviewer.toml`. The second is proved by the review `agent_code_reviewer.py --pr` posts (heading `## [TAG] Code Review — <key>`, any commit), or a PR body line `Second review: <key>` for a review not posted to GitHub. The list is read from the PR's base branch, so a PR can't loosen its own gate; a repo without one falls back to this template's roster. Needs `gh`, `jq`, `rg`, and Python 3.11+.                                                                                                                                                                                                                                                                                                                                                       |
| 📓 **`knowledge-reconcile.sh`**               | `Stop`                                                                                    | Nudges the agent to reconcile `KNOWLEDGE.md` when the branch introduces a new domain **type** (`type`/`interface`/`enum`/Prisma `model`/Zod schema) whose name isn't in any `KNOWLEDGE*.md`. Keys off the branch diff, not the conversation, so a UI/bugfix session that adds no new type stays silent — and the nudge says to make no edits and no summary if the types turn out to be plumbing. Fires at most once per session; skipped when no glossary exists, when a `KNOWLEDGE*.md` was already edited this session, or when the glossary still carries the `knowledge-reconcile:skip` marker (delete it once you seed real terms). Points the agent at `commands/update-knowledge.md` (the same procedure `/update-knowledge` runs) — no duplicated instructions. Type-extraction regexes assume TS/Prisma; tune for other stacks. Loop-safe via `stop_hook_active` + a once-per-session marker. Design rationale + tuning ledger: [`docs/experiments/knowledge-reconcile.md`](docs/experiments/knowledge-reconcile.md). |

Install by symlinking the directory into your Claude config, then registering each hook in `~/.claude/settings.json`:

```bash
ln -s ~/code/agentic_coding_project_template/hooks ~/.claude/hooks
```

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit|NotebookEdit",
        "hooks": [
          { "type": "command", "command": "$HOME/.claude/hooks/enforce-worktree-boundary.sh" }
        ]
      },
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "command": "$HOME/.claude/hooks/enforce-worktree-boundary-bash.sh" }
        ]
      },
      {
        "matcher": "Bash|CronCreate|ListAgents",
        "hooks": [{ "type": "command", "command": "$HOME/.claude/hooks/enforce-t3-backend.sh" }]
      },
      {
        "matcher": "Bash|mcp__github__merge_pull_request|mcp__t3-code__pull_request_merge|mcp__infinitary__app_command",
        "hooks": [
          {
            "type": "command",
            "command": "$HOME/.claude/hooks/require-review-before-merge.sh",
            "timeout": 20
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [{ "type": "command", "command": "$HOME/.claude/hooks/knowledge-reconcile.sh" }]
      }
    ]
  }
}
```

### Same hooks, under `pi`

`pi` has no hooks config — it has a TypeScript extension API — so `global/pi/agent/extensions/pretooluse-hooks.ts` adapts rather than reimplements. It catches `pi`'s `tool_call` event for `write`, `edit`, and `bash`, hands the matching script the same Claude-shaped JSON on stdin, and turns exit 2 back into `pi`'s `{ block: true }`. The rule keeps one implementation; only the adapter differs, so a fix to a script lands in both agents at once.

```bash
ln -s ~/code/agentic_coding_project_template/global/pi/agent/extensions/pretooluse-hooks.ts ~/.pi/agent/extensions/pretooluse-hooks.ts
```

It resolves the scripts through `~/.claude/hooks/` — the symlink above — which is the same cross-harness borrowing `pi` already does for skills via `"skills": ["~/.claude/skills"]` in `~/.pi/agent/settings.json`. If a script is missing, the extension stays out of the way. Only `PreToolUse` is adapted; `knowledge-reconcile.sh` (a `Stop` hook) runs under Claude alone.

### Adding a hook

1. **Write the script** into `hooks/`. It reads the event JSON on stdin; for `PreToolUse`, exit 2 with an explanation on stderr to block, exit 0 to allow. Nothing to install — `~/.claude/hooks` already symlinks to this directory.
2. **Register it** in `~/.claude/settings.json` under its event, matching the JSON above.
3. **Add a row** to the hook table so the next reader knows it exists.
4. **For `pi`** (`PreToolUse` only): add the filename to `GUARDS` in `global/pi/agent/extensions/pretooluse-hooks.ts`, under each `pi` tool it should guard. Note the tool names differ from Claude's matchers — `pi` has `edit`, `write`, and `bash`, and its `edit` covers what Claude splits across `Edit`/`MultiEdit`. Scripts listed for a tool run in order until one blocks.

Test a `PreToolUse` script by piping it a payload directly — `echo '{"cwd":"'$PWD'","tool_input":{"command":"ls"}}' | hooks/your-hook.sh; echo $?` — which is exactly what both harnesses do to it.

The published [`@hsingjui/pi-hooks`](https://github.com/hsingjui/pi-hooks) package does the general version of this — the whole Claude hooks schema, every event. It's the right call if you want all your hooks ported; this repo keeps the ~80-line adapter instead because a package that intercepts every tool call runs with full system permissions, and a few guards don't need a dependency for that.

## 💬 The slash commands

`commands/` ships custom slash commands — markdown prompt files you invoke with `/<name>`. Unlike skills (which the agent auto-selects), these are user-triggered, and some double as the single source of truth that a hook points at.

| Command                    | What it does                                                                                                                                                                                                                                                                                   |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 📓 **`/update-knowledge`** | Reconciles `KNOWLEDGE.md` against the domain terms discussed this session — lists each term, marks it recorded/updated/missing, writes the gaps. Run it manually anytime; the `knowledge-reconcile.sh` Stop hook also points the agent at this same file, so the procedure lives in one place. |

Install by symlinking the directory (or per-command, to avoid clobbering your own):

```bash
ln -s ~/code/agentic_coding_project_template/commands ~/.claude/commands
```

## 🐳 The Docker stacks

`docker/` ships drop-in dev stacks. Each is a fork-and-customize starter, not a library.

- **`docker/nextjs/`** — Next.js + PostgreSQL 18 + pgvector + Prisma (default; Drizzle swap documented). Two-file compose split (long-lived infra + per-worktree app) sized for multi-agent worktree development.

Each stamp has its own README explaining placement, env vars, and profile activation. **Don't `cp -a` and edit by hand** — invoke the `new-project-setup` skill from your new project's directory.

## 🪛 The scripts

`cli/` holds standalone tools that operate on the project but live outside the app code.

| Script                       | Purpose                                                                                                                                                                                    |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **`agent_code_reviewer.py`** | Config-driven second-opinion reviewer; models live in `cli/agent_reviewer.toml`. Run `uv run cli/agent_code_reviewer.py --list` for the roster, or invoke the `agent-code-reviewer` skill. |
| **`worktree-add.sh`**        | Create a new git worktree wired up for the Docker stack — auto-assigns ports, writes per-worktree `.env.docker`, prints bring-up commands.                                                 |

The reviewer's models are declared in `cli/agent_reviewer.toml`, most reached through OpenRouter — so swapping in a different model is a three-line edit, not a code change. Before adding one, weigh it against what is already in the roster: OpenRouter's compare view puts price, context window, and throughput side by side, e.g. [gpt-6.1-sol vs grok-4.6 vs glm-5.3](https://openrouter.ai/compare/openai/gpt-6.1-sol/x-ai/grok-4.6/z-ai/glm-5.3). Prefer a reviewer from a different model family than whatever wrote the code — a second opinion is only worth its tokens if it brings a different prior.

See `cli/README.md` for script-authoring conventions.

## ⚙️ The tooling stubs

- **`.gitignore`** — covers `.env.docker`, `.env*.local`, `node_modules/`, framework build output. Prevents first-commit credential leaks.
- **`.prettierrc`** + **`tsconfig.json`** — baseline configs that work out of the box for the Next.js stamp's `web/` directory.
- **`.github/workflows/ci.yml`** — minimal CI: `prettier --check`, `tsc --noEmit`, test suite stub; plus `unittest` and `pyright` over `cli/`.

---

## 🧭 How to use this template

1. **Copy the prompt shelf** (`SPEC.md`, `ARCHITECTURE.md`, `AGENTS.md`, `KNOWLEDGE.md`, `MEMORY.md`) and the per-agent pointer files (`CLAUDE.md`, `GEMINI.md`) to your new project root.
2. **Copy the tooling stubs** (`.gitignore`, `.prettierrc`, `tsconfig.json`, `.github/`, `cli/`).
3. **Symlink the individual skills you want** into your Claude config (`~/.claude/skills/` likely already has your own — symlink per-skill instead of globbing so you don't clobber anything):
   ```bash
   ln -s ~/code/agentic_coding_project_template/claude/skills/handoff ~/.claude/skills/handoff
   ln -s ~/code/agentic_coding_project_template/claude/skills/new-project-setup ~/.claude/skills/new-project-setup
   # ...repeat for any others you find useful
   ```
4. **Symlink the global rules** into each agent's config — see [Global agent rules](#-global-agent-rules) for the commands.
5. **Edit `SPEC.md`** first — define the problem and requirements.
6. **Refine `ARCHITECTURE.md`** — lock in tech stack and folder structure.
7. **Update `AGENTS.md`** with project-specific standards and "Hard Refusal" anti-patterns.
8. **Seed `KNOWLEDGE.md`** with the domain terms your project relies on — or let a `deep-discuss` session populate it as decisions firm up. Delete the `knowledge-reconcile:skip` marker at the top once you've added real terms, so the `knowledge-reconcile.sh` Stop hook starts keeping the glossary current.
9. **Initialize `MEMORY.md`** (or let the agent do it) to start capturing project context.
10. **For Docker:** copy the relevant `docker/<stamp>/` contents to the project root and invoke the `new-project-setup` skill — do not edit Docker files by hand.

## 💭 The philosophy

**Documentation is code.** If an agent or a new developer cannot understand the project's intent and constraints by reading these files, the project is under-documented.

- **`AGENTS.md`** ensures the rules of engagement are explicit.
- **`KNOWLEDGE.md`** ensures everyone uses the same words for the same things.
- **`MEMORY.md`** ensures hard-earned context isn't lost between sessions — or siloed inside one agent's private memory.
- **The skill bundle** ensures repeatable workflows don't drift from session to session.

Use the "Good/Bad" examples within the template as a guide for your own documentation.
