import logging
from langchain.agents import create_agent
from langgraph.types import interrupt

from tools import (
    llm,
    MENU,
    get_price,
    is_open,
    search_faq,
    capture_order,
    save_order
)

log = logging.getLogger("team")


# ---------------- SALES & SUPPORT AGENT ----------------
SALES_PROMPT = """You are Sales & Support for Sweet Crumbs Home Bakery.
Use get_price, is_open and search_faq; never guess business facts.

ORDER HANDLING:
Required details: customer name, menu item (plum cake, chocolate cake, cupcake), quantity, pickup date, and eggless (true/false).
- If any detail is missing, ask the customer for what is missing; do not guess.
- Once ALL five details are given, call capture_order, tell them the total, and state that the owner will confirm it.
- Never say an order is confirmed before owner approval.
Keep responses under 60 words."""

sales_agent = create_agent(
    model=llm,
    tools=[get_price, is_open, search_faq, capture_order],
    system_prompt=SALES_PROMPT
)


def sales(state: dict) -> dict:
    result = sales_agent.invoke({
        "messages": [{"role": "user", "content": state["message"]}]
    })
    messages = result["messages"]
    reply = messages[-1].content

    update = {
        "reply": reply,
        "done": state.get("done", []) + ["sales"]
    }

    for message in messages:
        if not hasattr(message, "tool_calls"):
            continue
        for call in message.tool_calls:
            if call["name"] == "capture_order":
                args = call["args"]
                order = {
                    "name": args["name"],
                    "item": args["item"],
                    "qty": args["qty"],
                    "date": args["date"],
                    "eggless": args["eggless"],
                    "total": MENU[args["item"]] * args["qty"]
                }
                update["order"] = order
                log.info("sales: order=%s", order)

    return update


# ---------------- MARKETING AGENT ----------------
def marketing(state: dict) -> dict:
    post = llm.invoke([
        (
            "system",
            "You write short, warm Instagram posts for Sweet Crumbs Home Bakery. "
            "Under 40 words. Never invent prices or offers the owner didn't give."
        ),
        ("human", state["message"])
    ]).content

    log.info("marketing: draft post written")
    return {
        "post": post,
        "reply": "Draft post for you to review:\n" + post,
        "done": state.get("done", []) + ["marketing"]
    }


# ---------------- OWNER APPROVAL ----------------
def owner_approval(state: dict) -> dict:
    decision = interrupt({
        "question": "Approve this order?",
        "order": state["order"]
    })
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("owner_approval: approved=%s", approved)
    return {"approved": approved}


# ---------------- OPERATIONS AGENT ----------------
def operations(state: dict) -> dict:
    o = state["order"]
    save_order(o)
    invoice = (
        f"INVOICE · Sweet Crumbs Home Bakery\n"
        f"{o['name']} · {o['qty']} x {o['item']}"
        f"{' (eggless)' if o['eggless'] else ''} · pickup {o['date']}\n"
        f"Total: Rs {o['total']}"
    )
    log.info("operations: saved and invoiced Rs %s", o["total"])
    return {
        "invoice": invoice,
        "reply": f"Confirmed, {o['name']}!\n{invoice}",
        "done": state.get("done", []) + ["operations"]
    }


# ---------------- DECLINE ----------------
def decline(state: dict) -> dict:
    log.info("decline: owner said no")
    return {
        "reply": "Sorry, we can't confirm this order right now. The owner will contact you shortly.",
        "done": state.get("done", []) + ["decline"]
    }
    