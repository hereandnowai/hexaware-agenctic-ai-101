"""
The screen. All the logic is in chatbot.py.
===========================================
Run it:     python app.py        (needs `ollama serve` running)
Deploy:     see README.md - a Space needs a hosted Ollama, it cannot run one.
"""

import gradio as gr

from chatbot import MODEL, ask, check_ollama, new_session, run_ab

PROBLEM = check_ollama()          # "" when everything is fine

HEADER = f"""# The KV cache, in a chat you can actually use
`{MODEL}` running on your own machine through Ollama.

**Watch one number: prefill** — the time the model spends *reading* the
conversation before it starts writing. That is where the KV cache does its work.
"""

EXPLAIN = """### What the switch does

A KV cache is matched by **prefix**. It can only be reused while the start of
the prompt is identical, character for character.

* **Reuse ON** — the prompt starts the same way every turn, so the model keeps
  the keys and values it already built and reads only your newest message.
* **Reuse OFF** — we paste a different random tag at the very front each turn.
  One changed character at the start throws away the entire cache, so the model
  re-reads the whole conversation.

That is the practical rule worth remembering, here and on every hosted provider
that sells prompt caching:

> **Put the stable part first. Put the part that changes last.**
"""

with gr.Blocks(title="KV cache chatbot", fill_height=True) as demo:
    gr.Markdown(HEADER)
    if PROBLEM:
        gr.Markdown(f"> ⚠️ **{PROBLEM}**")

    state = gr.State(new_session)     # per browser tab, so two people never share a conversation

    with gr.Row():
        with gr.Column(scale=3):
            chat = gr.Chatbot(height=380, label="Chat")
            box = gr.Textbox(placeholder="What is the return window?",
                             show_label=False, submit_btn=True)
            with gr.Row():
                cache_on = gr.Checkbox(value=True, label="Reuse the KV cache between turns")
                clear = gr.Button("New conversation", scale=0)
            gr.Examples(["Hello.",
                         "What is the return window?",
                         "Who pays the return postage?",
                         "How fast is the refund?",
                         "Remind me the return window again?"],
                        inputs=box, label="Send these in order, then watch prefill")

        with gr.Column(scale=2):
            gr.Markdown("### What that turn cost")
            report = gr.Markdown("_Send a message._")

    with gr.Accordion("Run the comparison for me (10 turns, about 20 seconds)", open=False):
        gr.Markdown("Replays the same five-turn conversation twice — once reusing "
                    "the cache, once dropping it — so you can read the two "
                    "prefill columns side by side.")
        ab_btn = gr.Button("Run the A/B", variant="primary")
        ab_out = gr.Markdown("_Not run yet._")

    gr.Markdown(EXPLAIN)

    def respond(message, history, state, cache_on):
        if not (message or "").strip():
            return history, "", gr.skip(), state
        reply, rep = ask(message, state, cache_on)
        history = (history or []) + [{"role": "user", "content": message},
                                     {"role": "assistant", "content": reply}]
        return history, "", rep, state

    def reset():
        return [], "", "_Send a message._", new_session()

    box.submit(respond, [box, chat, state, cache_on], [chat, box, report, state])
    clear.click(reset, None, [chat, box, report, state])
    ab_btn.click(lambda: run_ab(), None, ab_out)

if __name__ == "__main__":
    demo.launch()
