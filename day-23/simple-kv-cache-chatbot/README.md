---
title: KV Cache Chatbot
emoji: 🧠
colorFrom: indigo
colorTo: gray
sdk: gradio
sdk_version: 6.18.0
python_version: "3.12"
app_file: app.py
pinned: false
short_description: Watch a chatbot reuse its KV cache, turn by turn
---

# The KV cache, in a chat you can actually use

A chatbot running on **your own machine** through Ollama, with a switch that
turns the KV cache on and off between turns — so students can measure the
difference themselves instead of being told about it.

```
chatbot.py    talks to Ollama, measures prefill, runs the A/B
app.py        the Gradio screen
```

Two files, one dependency (`gradio`). Everything else is the Python standard
library.

## Run it

```bash
ollama serve                 # in one terminal, if it is not already running
ollama pull gemma4:e2b       # once

cd day-22a/simple-kv-cache-chatbot
uv run python app.py
```

Opens at `http://127.0.0.1:7860`. Use another model with
`OLLAMA_MODEL=qwen3.8 uv run python app.py`.

---

# What it teaches

## The one number: prefill

Every reply happens in two stages:

| stage | what the model is doing | grows with |
|---|---|---|
| **prefill** | *reading* the conversation | how long the conversation is |
| generation | *writing* the reply | how long the reply is |

**Prefill is where the KV cache lives.** When the model reads your conversation
it computes a key and a value for every token. If it can keep them, the next
turn only has to read your newest message. If it cannot, it reads everything
again from the first word.

So: watch prefill, and ignore everything else.

## Why the switch works

A KV cache is matched by **prefix**. It is reusable only while the start of the
prompt is byte-for-byte identical.

- **Reuse ON** — the prompt starts identically every turn, so the cache holds.
- **Reuse OFF** — the app pastes a different random tag at the very front. One
  changed character at position zero invalidates the entire cache.

That is not a hack to fake a demo. It is the most important practical fact about
prompt caching, here and on every hosted provider that sells it:

> **Put the stable part first. Put the part that changes last.**

Put a timestamp or a user id at the top of your system prompt and you have
turned your cache off for every user, permanently, without any error appearing.

## Measured on this machine

`gemma4:e2b`, same five questions, same order, run twice:

| turn | conversation | prefill · cache REUSED | prefill · cache DROPPED | saving |
|---:|---:|---:|---:|---:|
| 1 | 3,264 | **0.03s** | 2.74s | 95.3× |
| 2 | 3,315 | **0.06s** | 2.93s | 45.4× |
| 3 | 3,353 | **0.06s** | 2.66s | 43.0× |
| 4 | 3,379 | **0.07s** | 2.69s | 38.2× |
| 5 | 3,413 | **0.06s** | 2.74s | 43.2× |
| **total** | | **0.29s** | **13.76s** | **47.6×** |

The reused column is **flat**. The conversation gets longer every turn and the
reading time does not move, because the model is not re-reading it.

Your numbers will differ. The app prints whatever it measures, and if the
dropped column does not visibly climb over five short turns it says so rather
than claiming otherwise.

## The saving is not a fixed multiple — it grows with the prompt

Same machine, same model, one question, measured at four prompt sizes:

| prompt size | cold · cache dropped | warm · cache reused | saving |
|---:|---:|---:|---:|
| 857 tokens | 0.60s | 0.11s | 5× |
| 3,258 tokens | 2.68s | 0.04s | **71×** |
| 8,059 tokens | 7.39s | 0.04s | **183×** |
| 16,058 tokens | 16.91s | 0.04s | **385×** |

Cold prefill climbs faster than linearly — 18× the prompt costs 28× the time.
Warm prefill is 0.04s at **every** size. That flat line is what the cache buys,
and at 16k tokens — an ordinary size once you have retrieved documents, tool
definitions and a long history — the choice is 17 seconds of blank screen per
turn, or none.

## Two dials, two lessons

`SYSTEM_PAD` sets how many times the filler sentence is repeated in the system
prompt. The two teaching points pull in opposite directions, so pick one:

```bash
SYSTEM_PAD=200  uv run python app.py   # ~850 tokens: the conversation visibly GROWS
SYSTEM_PAD=800  uv run python app.py   # ~3.3k tokens: the CACHE SAVING is dramatic (default)
SYSTEM_PAD=2000 uv run python app.py   # ~8k tokens: 7s of dead air with the cache off
```

A big constant makes the cache gap enormous and buries the conversation's
growth under it; a small one does the reverse. The default is 800 because the
cache is what the app is named after.

---

# The 20-minute lesson

**1 · Send the five examples with the box ticked** (2 min)
Read only the **prefill** row. Turn 1 is slow-ish. Every turn after it is near
zero — even though the conversation is getting longer.

Ask: *"The conversation is growing. Why isn't the reading time growing?"*

**2 · Untick the box. Send two more.** (3 min)
Prefill jumps back up and stays up. The per-turn table now has rows in both
modes and the ratio underneath it — on this machine, about **45× faster** with
the cache at the default `SYSTEM_PAD`. Two other columns are worth pointing at
while you are there: `input` climbs every turn and never falls, and `billed so
far` is the sum of all of them — roughly 17,000 tokens charged to produce about
100 tokens of answer.

Ask: *"I didn't change the model or the questions. What did I change?"*

**3 · Explain the prefix rule** (5 min)
The switch adds a random tag at the *front*. One character at position zero
throws away the whole cache. Draw it: the cache is a stack of notes, one per
token, in order. Change token 1 and every note after it is about a different
sentence.

**4 · Press "Run the A/B"** (3 min)
Ten turns, ~20 seconds, both columns side by side. This is the slide.

**5 · The production lesson** (5 min)
Ask where a real team would accidentally break this. Answers you want:
- a timestamp at the top of the system prompt
- the user's name injected before the policy text
- shuffling retrieved documents into a different order each turn

All three look harmless, none of them error, and all three cost you the cache.

**6 · The one correction** (2 min)
> **The KV cache is not why the bot remembers your name.** It remembers because
> the whole conversation is sent again each turn. The cache only stops it from
> having to *re-read* what it was sent. Memory and speed are different problems.

---

# Deploying

This app needs an Ollama server. A standard Gradio Space does not have one, so:

- **Recommended for teaching:** run it locally. That is what it is for, and the
  cache behaviour is real on the student's own hardware.
- **On a Space:** use a **Docker** Space that installs Ollama alongside the app,
  and pick a small model (`qwen2.5:0.5b`, `gemma3:270m`) — `gemma4:e2b` is 7.2 GB
  and will be painful on free CPU hardware. *Not verified here.*
- **Or** point the app at an Ollama you already host:
  `OLLAMA_URL=https://your-ollama-host uv run python app.py`

The front matter above is set up for the Gradio SDK so the file is ready if you
take the Docker route; `short_description` is capped at 60 characters by the Hub.

## Honest notes

- **A reasoning model can return an empty reply.** `gemma4:e2b` thinks by
  default, and `num_predict: 60` was being spent entirely in the `thinking`
  channel — `message.content` came back as `''` and the chat bubble rendered
  blank while the timings looked perfectly normal. `call_ollama()` now sends
  `"think": False`. Check this after changing `OLLAMA_MODEL`.
- **`prompt_eval_count` does not drop when the cache is used.** Ollama still
  reports the full prompt size. Only the *time* reveals the cache. Students will
  notice this — it is worth pointing at before they do.
- **The first call after starting Ollama also loads the model.** The A/B button
  sends a throwaway request first so that load time is not counted as prefill.
- **A new conversation can start warm.** If the same system prompt was used a
  moment ago, even turn 1 is fast. That is realistic, not a bug — which is why
  the panel compares your ticked turns against your unticked ones rather than
  against turn 1.
