# Architecture

This repository is a chronological training curriculum, not one application. Each `day-N/`
directory is an independent lesson artifact; root `main.py` is a throwaway stub. The
progression runs from Python/async fundamentals through transformer internals, fine-tuning,
hosted chatbots, RAG, Semantic Kernel, AutoGen, Microsoft Agent Framework, observability, and
finally deployment/inference-mechanics examples in `day-22/` and `day-23/`.

Lessons from day 20 onward are shaped as **deployable Hugging Face Spaces**: a folder with a
YAML-front-matter `README.md` (the Space card), `app.py`, `requirements.txt`, and `.env.example`.
That front matter (`sdk`, `sdk_version`, `python_version`, `app_file`) is the deployment
contract — it is not decoration, and it can pin a different Python than the repo's 3.14.

Two files always split the same way in these lessons: `chatbot.py` owns the model client,
tools, measurement, and session accounting; `app.py` owns only the Gradio screen and imports
from it. `app.py` is the entry point.

- `day-22/hf_space_ai_studio/` — Agent Framework agent over an OpenAI-compatible Google
  endpoint (`GOOGLE_MODEL` / `GOOGLE_API_KEY` / `GOOGLE_BASE_URL`), a Meridian Bank balance
  tool, Langfuse tracing in `chatbot_gemini.py:1-112`; `app.py` adds the token meter,
  middleware-based per-call metering, and the optional `spaces.GPU` ZeroGPU startup probe.
- `day-22/hf_space_static/` — a single `index.html`, the static-Space counterpart.
- `day-23/simple-kv-cache-chatbot/` — the newest lesson. Talks to a **local Ollama** over plain
  `urllib`, deliberately with no SDK, because the measured signal is Ollama's own
  `prompt_eval_duration` (prefill time) and wrapper libraries discard that field. The A/B
  switch breaks the cache by prepending a random `uuid` tag, demonstrating that KV caches match
  by *prefix*. Its only dependency is `gradio`.

Environment: `uv`, Python >= 3.14, no shared package, no test suite. Lessons are checked by
running the script or app. Azure/OpenAI lessons follow the client style of their surrounding
day rather than a repo-wide convention.
