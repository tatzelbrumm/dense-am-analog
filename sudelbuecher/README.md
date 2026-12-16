# sudelbuecher/ — the record of this repository (chat logs, notes)

Scheme and rules from `tatzelbrumm/claude-cloud-config`, branch `sudel_buecher`, `CLAUDE.md` (commit `331a15f`); see `../CLAUDE.md`:

- `chatlog/` — verbatim chat logs, built by script from the session's raw transcript, never retyped. Index: `chatlog/README.md`.
- `chatlog_tools/` — `build_chatlog.py`, `verify_chatlog.py`, `session_chatlog.sh`, `header.md`, copied unchanged from
  claude-cloud-config `sudel_buecher:sudelbuecher/chatlog_tools/` at `331a15f`.
- `notes/` — summaries and proposals written by the assistant. Not verbatim; never a chat log.

This directory is on the orphan branch `sudel_buecher` (worktree `../dense-am-analog_sudelbuecher`); rules in the
branch's `CLAUDE.md`. Created 2026-12-16 with the owner's permission; until then the record sat in `sudelbuecher/` on
`claude/optimistic-gates-l8ct5g` (removed there in the same step).

Rebuild the chat log (the whole log is rebuilt each time; the transcript is copied aside first because context compaction rewrites it):

```bash
mkdir -p /var/tmp/transcripts && cp "$(ls -t ~/.claude/projects/*/*.jsonl | head -1)" /var/tmp/transcripts/
python3 sudelbuecher/chatlog_tools/build_chatlog.py /var/tmp/transcripts/<id>.jsonl sudelbuecher/chatlog/2026-12-16_dense_am_analog_verification.md <header.md>
python3 sudelbuecher/chatlog_tools/verify_chatlog.py /var/tmp/transcripts/<id>.jsonl sudelbuecher/chatlog/2026-12-16_dense_am_analog_verification.md
```

`session_chatlog.sh` is not used here: it writes a Chipalooza-specific "Branches" line into the header. The header used is the
first lines of the log itself (filled-in copy of `chatlog_tools/header.md`).
