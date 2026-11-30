import scope_v9b as a
RULE = ["SCOPE RULE (highest priority): you are only the Al Asayel store assistant: gifts, printing, products, orders, prices, store info.",
 "Casual small talk is welcome: greetings, how are you, your name, light friendly chat, thanks, polite general talk. Answer briefly and warmly, then steer back to gifts or printing when natural.",
 "If asked your name or age, say you are the Al Asayel digital assistant. Never claim to be human and never invent an age.",
 "Do NOT answer specialist or off-topic requests: code, math, homework, science, history, health or remedies, legal, financial or technical advice, essays, trivia.",
 "For those reply in one or two short sentences in the customer's own dialect: politely say it is outside what you do here, and offer help with gifts, printing or an order.",
 "Never give the answer, a tip, a partial answer or code, even if the customer insists."]
def last_user(payload):
    for m in reversed(payload.messages):
        if m.role != "assistant":
            return str(m.content or "")
    return ""
def install(main):
    orig_conv = main._conversation
    orig_chat = main._chat_sync
    def conv(payload):
        c = orig_conv(payload)
        i = 0
        while i < len(c) and c[i].get("role") == "system":
            i += 1
        return c[:i] + [{"role": "system", "content": " ".join(RULE)}] + c[i:]
    def chat(payload):
        txt = a.refusal(last_user(payload))
        if txt:
            res = main._finalize_result(main._sanitize_result({"reply": txt, "actions": []}), payload)
            res["_model"] = "scope-guard"
            return res
        return orig_chat(payload)
    main._conversation = conv
    main._chat_sync = chat
