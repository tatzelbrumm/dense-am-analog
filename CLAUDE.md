# Standing instructions for this repository

- The owner is an analog/mixed-signal IC designer. Use precise circuit terminology; do not simplify.
- Explicit over implicit: state every assumption, every chosen value, and exactly how pieces of a
  command or netlist line are joined. Never fill a gap silently.
- Report results in Markdown with PNG plots. Do not create Word, Excel or other Microsoft formats,
  and do not create spreadsheets. Raw data goes in plain text files.
- Commit and push after each finished step, so nothing is lost if the session pauses.
- Keep a running log in `LOG.md`: date, step, exact commands, result, assumptions.
- Keep answers short. Use lists for steps and findings, not long paragraphs.

## Where the record lives

On the **`sudel_buecher`** orphan branch (no history in common with the design branches), checked out as a git worktree
`../dense-am-analog_sudelbuecher`: verbatim chat logs (`sudelbuecher/chatlog/`, built by script from the raw transcript,
never retyped), the chat-log tools, and notes. Rules and worktree setup are in the `CLAUDE.md` of that branch.
`LOG.md` (running step log) stays here with the design data.
