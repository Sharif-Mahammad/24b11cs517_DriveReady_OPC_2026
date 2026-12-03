import logging
import sys
import uuid
from langgraph.types import Command
from langgraph.errors import GraphRecursionError

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[
        logging.FileHandler("team.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
    force=True,
)

from team import graph

print("Type a customer message, or start with 'Owner:' for owner requests. 'quit' to stop.")

while True:
    msg = input("\n> ").strip()
    if msg.lower() == "quit":
        break
    if not msg:
        continue

    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 15}
    try:
        result = graph.invoke({"message": msg, "done": []}, config)
        if "__interrupt__" in result:
            o = result["__interrupt__"][0].value["order"]
            print(
                f"OWNER, approve? {o['name']} · {o['qty']} x {o['item']} · "
                f"{o['date']} · eggless={o['eggless']} · Rs {o['total']}"
            )
            result = graph.invoke(Command(resume=input("yes / no: ")), config)
        print("Bot:", result["reply"])
    except GraphRecursionError:
        print("Bot: Sorry, that took longer than expected. The owner will reply personally.")
    except Exception:
        logging.getLogger("team").exception("error")
        print("Bot: Sorry, something went wrong. Please try again.")