import json
import logging
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from tools import llm
from agents import sales, marketing, owner_approval, operations, decline

log = logging.getLogger("team")


# ---------------- SHARED CONTRACT (TYPEDDICT) ----------------
class TeamState(TypedDict, total=False):
    message: str    # Written by: app.py | Read by: supervisor, sales, marketing
    reply: str      # Written by: sales, marketing, operations, decline | Read by: app.py
    order: dict     # Written by: sales | Read by: supervisor, owner_approval, operations
    approved: bool  # Written by: owner_approval | Read by: supervisor, after_approval
    invoice: str    # Written by: operations | Read by: app.py / audit logs
    post: str       # Written by: marketing | Read by: app.py / owner
    done: list      # Written by: sales, marketing, operations, decline | Read by: supervisor
    next: str       # Written by: supervisor | Read by: route


class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"]
    reason: str = Field(description="One short reason")


SUPERVISOR_PROMPT = """You manage the Sweet Crumbs team. Choose who works next.
- marketing: the OWNER asks for a post, offer or promotion text (messages starting "Owner:").
- sales: a CUSTOMER asks a question or wants to order.
- operations: a complete order exists (has_order is true) and hasn't been processed.
- FINISH: the request has been fully handled.
Each worker acts at most once per request."""

decider = llm.with_structured_output(Decision)


# ---------------- SUPERVISOR ----------------
def supervisor(state: TeamState) -> dict:
    done = state.get("done", [])

    # Deterministic code rules first
    if "approved" in state:
        nxt, why = "FINISH", "order handled"
    elif "marketing" in done:
        nxt, why = "FINISH", "post drafted"
    elif "sales" in done and not state.get("order"):
        nxt, why = "FINISH", "customer answered"
    elif state["message"].strip().lower().startswith("owner:") and "marketing" not in done:
        nxt, why = "marketing", "owner requested post"
    elif "order" in state and "operations" not in done and "decline" not in done:
        nxt, why = "operations", "complete order ready for owner approval"
    else:
        summary = {"message": state["message"], "done": done, "has_order": "order" in state}
        d = decider.invoke([("system", SUPERVISOR_PROMPT), ("human", json.dumps(summary))])
        nxt, why = d.next, d.reason

    log.info("supervisor -> %s (%s)", nxt, why)
    return {"next": nxt}


def route(state: TeamState) -> str:
    return state["next"]


def after_approval(state: TeamState) -> str:
    return "operations" if state["approved"] else "decline"


# ---------------- GRAPH ASSEMBLY ----------------
builder = StateGraph(TeamState)

for name, fn in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("owner_approval", owner_approval),
    ("operations", operations),
    ("decline", decline),
]:
    builder.add_node(name, fn)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "sales": "sales",
        "marketing": "marketing",
        "operations": "owner_approval",  # operations ALWAYS goes through the owner
        "FINISH": END,
    },
)

builder.add_conditional_edges(
    "owner_approval",
    after_approval,
    {
        "operations": "operations",
        "decline": "decline",
    },
)

for name in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(name, "supervisor")

graph = builder.compile(checkpointer=InMemorySaver())