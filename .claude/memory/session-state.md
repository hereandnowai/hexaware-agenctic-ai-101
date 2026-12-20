# Session state — 2026-09-06

## Where we are
Working tree is clean apart from memory files: the only uncommitted changes are the
`## Project memory` block appended to `CLAUDE.md` and the untracked `.claude/memory/`
directory. HEAD is `1f6e1a8` ("commit 90"), which added the whole of
`day-23/simple-kv-cache-chatbot/` (README, `app.py`, `chatbot.py`, `requirements.txt`,
`.env.example`). Day 23 is therefore the newest lesson and the current front of the
curriculum — earlier notes that called day-22 the active focus were out of date.

## Last thing I was doing
Saving continuity notes. No code was written or run this session. Verified against git:
commit 90 = day-23, commit 89 = `day-22/hf_space_static/`, commit 88 = a one-line
`.env.example` tweak in `day-22/hf_space_ai_studio/`.

## Next steps
1. Decide whether day-23 needs any change; validate by running `ollama serve`, then
   `python day-23/simple-kv-cache-chatbot/app.py` from inside that folder.
2. If the user wants memory to travel with the repo, commit `.claude/memory/` and the
   `CLAUDE.md` import block — ask first (see gotchas.md).
3. Keep instructor assessment material inside `hexaware-assessment/`; never `git add -f` it.

## Open questions
- Should `.claude/memory/` be committed or gitignored? Asked, not yet answered.

## Don't redo
Nothing was tried and abandoned. Do not assume day-22 or day-23 has been runtime-tested —
no app was launched in this session or recorded as launched in a previous one.
