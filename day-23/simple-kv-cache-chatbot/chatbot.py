"""
A chatbot that shows you its own KV cache working.
==================================================
Talks to a model running on YOUR machine through Ollama, and measures the one
number that reveals the KV cache: how long the model spends READING the
conversation before it starts writing a reply.

That reading step is called PREFILL. It is where the KV cache pays off.

  cache reused   the model already has the keys and values for everything you
                 said before, so it only reads the newest message. Prefill stays
                 flat no matter how long the conversation gets.

  cache dropped  the model must read the entire conversation again from the
                 first word. Prefill grows every single turn.

We can drop the cache on purpose because a KV cache is matched by PREFIX: it is
only reusable while the start of the prompt is byte-for-byte identical. Change
the first few characters and everything after them is thrown away. So "cache
off" here means "put a different random tag at the very front each turn".

That is not a trick — it is the single most important practical fact about
caching prompts, on Ollama and on every hosted provider that offers it:
    PUT THE STABLE PART FIRST. PUT THE PART THAT CHANGES LAST.
"""

import json                                          # the format Ollama speaks
import time                                          # measures wall-clock time as a cross-check
import urllib.request                                # sends the request; no extra library needed
import uuid                                          # makes the random tag that breaks the cache
import os                                            # lets us override the model without editing code

MODEL = os.getenv("OLLAMA_MODEL", "gemma4:e2b")      # any model you have pulled
OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434")

# A deliberately chunky system prompt. Real assistants carry policy text like
# this, and it is the part a KV cache saves you from re-reading every turn.
SYSTEM = (
    "You are Aurora Retail customer support. Aurora accepts returns on audio "
    "products within 21 days of delivery, and Aurora pays the return postage. "
    "Refunds reach the original payment method within 5 working days. "
    "Answer in one or two short sentences."
    + " Internal policy note." * int(os.getenv("SYSTEM_PAD", "800"))
)   # padding, so prefill is big enough to see. Raise SYSTEM_PAD for a bigger
    # gap on a projector: 200 -> ~850 tokens, 800 -> ~3.3k, 2000 -> ~8k.


def call_ollama(messages: list[dict], max_tokens: int = 60) -> dict:
    """Send one chat request and return the reply plus Ollama's own timings."""
    body = json.dumps({
        "model": MODEL,
        "messages": messages,
        "stream": False,                             # simplest possible: wait for the whole reply
        "think": False,                              # gemma4:e2b reasons by default and would spend the
                                                     # whole budget thinking, leaving the reply empty
        "options": {"temperature": 0, "num_predict": max_tokens},
    }).encode()
    request = urllib.request.Request(f"{OLLAMA}/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=600) as response:
        data = json.loads(response.read())
    text = data["message"]["content"].strip()            # the reply the user sees
    if not text:                                     # safety net: a thinking model used the whole budget
        text = "_(no reply: the token budget ran out before the answer started)_"
    return {
        "text": text,
        "prompt_tokens": data.get("prompt_eval_count", 0),      # how big the prompt was
        "prefill_s": data.get("prompt_eval_duration", 0) / 1e9,  # TIME SPENT READING IT  <-- the signal
        "gen_tokens": data.get("eval_count", 0),
        "gen_s": data.get("eval_duration", 0) / 1e9,             # time spent writing the reply
        "wall_s": time.perf_counter() - started,
    }


_SYS_TOKENS = None                                   # measured once, then remembered


def system_tokens() -> int:
    """How many tokens the system prompt alone costs, measured not guessed."""
    global _SYS_TOKENS
    if _SYS_TOKENS is None:
        blank = call_ollama([{"role": "user", "content": ""}], 1)["prompt_tokens"]
        full = call_ollama([{"role": "user", "content": SYSTEM}], 1)["prompt_tokens"]
        _SYS_TOKENS = max(full - blank, 0)            # the chat template overhead cancels out
    return _SYS_TOKENS


def new_session() -> dict:
    """Fresh conversation. One per browser tab."""
    return {"messages": [{"role": "system", "content": SYSTEM}], "turns": [], }


def ask(message: str, state: dict, cache_on: bool) -> tuple[str, str]:
    """Run one turn and report what it cost. Returns (reply, report markdown)."""
    system = SYSTEM if cache_on else f"[{uuid.uuid4().hex[:8]}] {SYSTEM}"
    # Everything except the system message is the real conversation so far.
    send = [{"role": "system", "content": system}] + state["messages"][1:] \
           + [{"role": "user", "content": message}]

    result = call_ollama(send)

    # Keep the real history (never the random tag) so the conversation continues.
    state["messages"] += [{"role": "user", "content": message},
                          {"role": "assistant", "content": result["text"]}]
    state["turns"].append({"prefill": result["prefill_s"],
                           "tokens": result["prompt_tokens"],
                           "out": result["gen_tokens"],
                           "cache_on": cache_on})

    label = "REUSED" if cache_on else "DROPPED (prefix changed on purpose)"

    # Split this session's turns by which mode they were run in, so the
    # student's own flick of the checkbox becomes the experiment. Comparing a
    # turn against turn 1 would be unreliable: if the same prefix was used a
    # moment ago, even turn 1 starts warm.
    reused = [t for t in state["turns"] if t["cache_on"]]
    dropped = [t for t in state["turns"] if not t["cache_on"]]

    sys_tok = system_tokens()                         # the constant every turn re-sends

    lines = [
        f"**Turn {len(state['turns'])}** · KV cache: **{label}**",
        "",
        "| | |",
        "|---|---:|",
        f"| conversation length | {result['prompt_tokens']:,} tokens |",
        f"| **prefill — reading the prompt** | **{result['prefill_s']:.2f}s** |",
        f"| generation — writing the reply | {result['gen_s']:.2f}s ({result['gen_tokens']} tokens) |",
        f"| total | {result['wall_s']:.2f}s |",
        "",
        "**Every turn so far**",
        "",
        "| turn | cache | input | conversation | output | prefill | billed so far |",
        "|---:|:---:|---:|---:|---:|---:|---:|",
    ]

    running = 0
    for n, t in enumerate(state["turns"], 1):         # the staircase, one step per turn
        running += t["tokens"]
        lines.append(f"| {n} | {'ON' if t['cache_on'] else 'OFF'} | {t['tokens']:,} | "
                     f"{t['tokens'] - sys_tok:,} | {t['out']} | {t['prefill']:.2f}s | "
                     f"{running:,} |")

    # What a hosted provider would bill at the cheap "cache read" rate versus the
    # full rate. Ollama has no bill, so this is the only place money can appear.
    prev = state["turns"][-2]["tokens"] if len(state["turns"]) > 1 else sys_tok
    cheap = prev if cache_on else 0                   # a changed prefix makes NOTHING reusable
    lines += [
        "",
        f"**On a paid API this turn would bill {cheap:,} tokens at the cheap cache-read rate "
        f"and {result['prompt_tokens'] - cheap:,} at the full rate.** The counter still says "
        f"{result['prompt_tokens']:,} either way — caching changes what a token COSTS, never "
        f"how many you send.",
        "",
        f"**conversation** is the input minus the {sys_tok:,}-token system prompt — the part "
        f"that actually grows. **billed so far** adds up every turn's input: "
        f"**{running:,} tokens** charged to say {sum(t['out'] for t in state['turns'])} tokens "
        f"back, and {sys_tok * len(state['turns']):,} of them are the same system prompt "
        f"re-sent {len(state['turns'])} times.",
    ]

    if reused and dropped:                            # the student has now run both
        avg_on = sum(t["prefill"] for t in reused) / len(reused)
        avg_off = sum(t["prefill"] for t in dropped) / len(dropped)
        lines += [
            "",
            f"Average prefill: **{avg_on:.2f}s** reused vs **{avg_off:.2f}s** dropped — "
            f"**{avg_off / max(avg_on, 1e-9):.1f}× faster** when the model is allowed to "
            f"keep what it already read. Keep chatting: the dropped column climbs as the "
            f"conversation grows, the reused column does not.",
        ]
    else:
        other = "untick" if cache_on else "tick"
        lines += [
            "",
            f"_Now **{other}** the checkbox and ask another question — the table gets a "
            f"row in the other mode and the prefill column tells the story._",
        ]

    report = "\n".join(lines)
    return result["text"], report


# ---------------------------------------------------------------------------
#  The automatic A/B — the same conversation, run both ways
# ---------------------------------------------------------------------------

SCRIPT = ["Hello.",
          "What is the return window?",
          "Who pays the return postage?",
          "How fast is the refund?",
          "Remind me the return window again?"]


def run_ab() -> str:
    """Replay the same five turns twice: cache reused, then cache dropped."""
    # Warm up first. The very first call to a model also pays to load it, and a
    # benchmark that includes load time measures the wrong thing.
    call_ollama([{"role": "system", "content": SYSTEM},
                 {"role": "user", "content": "hi"}], max_tokens=1)

    results = {}
    for cache_on in (True, False):
        state = new_session()
        for question in SCRIPT:
            ask(question, state, cache_on)
        results[cache_on] = state["turns"]

    rows = []
    for i in range(len(SCRIPT)):
        on, off = results[True][i], results[False][i]
        rows.append(f"| {i + 1} | {on['tokens']:,} | **{on['prefill']:.2f}s** | "
                    f"{off['prefill']:.2f}s | {off['prefill'] / max(on['prefill'], 1e-9):.1f}× |")

    on_all = [t["prefill"] for t in results[True]]
    off_all = [t["prefill"] for t in results[False]]
    on_total, off_total = sum(on_all), sum(off_all)
    grew_pct = (results[False][-1]["tokens"] / results[False][0]["tokens"] - 1) * 100

    # Describe what actually happened rather than what the demo hoped for. Over
    # five short turns the conversation barely grows, so the climb in the
    # dropped column is often smaller than the noise between runs.
    if off_all[-1] > off_all[0] * 1.05:
        drift = (f"and it **climbed** from {off_all[0]:.2f}s to {off_all[-1]:.2f}s as the "
                 f"conversation grew {grew_pct:.0f}%")
    else:
        drift = (f"and it stayed near {sum(off_all) / len(off_all):.2f}s — over five short "
                 f"turns the conversation only grows {grew_pct:.0f}%, which is too little "
                 f"to separate the climb from run-to-run noise. Keep chatting above to see it")

    return "\n".join([
        f"### The same 5-turn conversation, run twice on `{MODEL}`",
        "",
        "| turn | conversation | prefill · cache REUSED | prefill · cache DROPPED | saving |",
        "|---:|---:|---:|---:|---:|",
        *rows,
        f"| **total** | | **{on_total:.2f}s** | **{off_total:.2f}s** | "
        f"**{off_total / max(on_total, 1e-9):.1f}×** |",
        "",
        "Read the two prefill columns downwards, not across.",
        "",
        f"**Cache reused:** prefill stays flat between {min(on_all):.2f}s and "
        f"{max(on_all):.2f}s, however long the conversation gets, because the model "
        f"only ever reads your newest message.",
        "",
        f"**Cache dropped:** prefill is {off_total / on_total:.0f}× higher {drift}.",
        "",
        "The model, the machine and the questions are identical in both columns. "
        "The only difference is whether it was allowed to keep what it had "
        "already read.",
    ])


def check_ollama() -> str:
    """Friendly startup check, so a missing model is not a stack trace."""
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=5) as response:
            tags = json.loads(response.read())
    except Exception:
        return (f"Cannot reach Ollama at {OLLAMA}.\n\n"
                f"Start it with `ollama serve`, then reload this page.")
    names = [m["name"] for m in tags.get("models", [])]
    if MODEL not in names and f"{MODEL}:latest" not in names:
        return (f"Ollama is running but `{MODEL}` is not pulled.\n\n"
                f"Run `ollama pull {MODEL}`, or set OLLAMA_MODEL to one of: "
                + ", ".join(f"`{n}`" for n in names))
    return ""
