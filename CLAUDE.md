<!--
SPDX-FileCopyrightText: 2026 Christoph Maier
SPDX-License-Identifier: Apache-2.0
-->
# CLAUDE.md — `sudel_buecher` worktree of `dense-am-analog`

This is the `sudel_buecher` **orphan branch** of `tatzelbrumm/dense-am-analog`, checked out as a separate **git worktree**
next to the main checkout (see "Setup" below). It holds the record around the design work: chat logs and notes. Design data
(netlists, scripts, simulation output, `report/`, the running `LOG.md` required by the main branch's `CLAUDE.md`) stays on
the design branches. The branch shares the repository's object store with the main checkout but has no history in common
with it, so design data and exploration/documentation never mix. Same scheme as `tatzelbrumm/claude-cloud-config`,
branch `sudel_buecher` (commit `331a15f`), whose `CLAUDE.md` this file follows.

## What is filed where

- `sudelbuecher/chatlog/` — one verbatim chat log per session, `<date>_<topic>.md`, indexed in `sudelbuecher/chatlog/README.md`
  (one link and one sentence per log; also lists logs that are still pending). The scheme's pattern is
  `<date>_<model>_<topic>.md`; the model is left out here because the cloud harness forbids model identifiers in pushed files.
- `sudelbuecher/chatlog_tools/` — `build_chatlog.py`, `verify_chatlog.py`, `session_chatlog.sh`, `header.md`, copied unchanged
  from claude-cloud-config `sudel_buecher:sudelbuecher/chatlog_tools/` at `331a15f`.
- `sudelbuecher/notes/` — summaries, decisions and proposals. **Written by the assistant, not verbatim; never a chat log.**

## Chat-log rule

Never create or append to a `chatlog/*.md` file unless the user explicitly asks for one. When asked, it is **verbatim,
never paraphrased**, extracted by script from the session's raw transcript (`~/.claude/projects/<project>/<session-id>.jsonl`)
with `build_chatlog.py` and checked with `verify_chatlog.py` (usage in their docstrings; they print only counts). Tool calls
are the only thing elided, as `*[bracketed italic summaries]*`. The internal reasoning stays out. Copy the transcript aside
first: context compaction rewrites it. Never commit the raw transcript (it contains the reasoning).
If the session has no raw transcript, do not reconstruct a log; say so and list it under "Pending" in `chatlog/README.md`.

## Setup of the worktree (once per clone)

From the main checkout of `dense-am-analog`, with `<dir>` = `../dense-am-analog_sudelbuecher`:

- branch exists on the remote (the normal case): `git fetch origin sudel_buecher && git worktree add <dir> sudel_buecher`
- first creation (done 2026-12-16): `git worktree add --orphan -b sudel_buecher <dir>`, then `git push -u origin sudel_buecher`.

Commit here only from inside `<dir>`, and never put files of the design branches in it.
