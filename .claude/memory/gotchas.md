# Gotchas

## 2026-09-06 — day-23 will not run without a local Ollama
Symptom: `day-23/simple-kv-cache-chatbot/app.py` starts but every turn errors, or the header
shows a problem banner. Cause: `chatbot.py` posts to `http://localhost:11434` and needs
`ollama serve` running with the model pulled (`gemma4:e2b` by default). Fix: start Ollama and
pull the model, or override `OLLAMA_MODEL` / `OLLAMA_URL`. A Hugging Face Space cannot host
Ollama itself — deploying this lesson requires an external Ollama endpoint.

## 2026-09-06 — Space `python_version` diverges from the repo's
`day-23/.../README.md` front matter pins `python_version: "3.12"` while the repo targets
Python >= 3.14. That is intentional (it is what the Space runtime offers), so do not "fix" it
to match `pyproject.toml`. Run the lesson locally with the repo's interpreter; the pin only
affects Hugging Face.

## 2026-09-06 — `.claude/memory/` is untracked
`CLAUDE.md` describes the memory files as checked in, but `git status` shows `.claude/memory/`
as untracked and the `## Project memory` import block in `CLAUDE.md` as an uncommitted change.
Until the user commits them, a clone of this repo starts with no memory.
