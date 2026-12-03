import csv
import os
import uuid
from langgraph.types import Command
from graph import graph

DATA_CSV = "data/orders.csv"


def row_count() -> int:
    """Count how many order rows exist in data/orders.csv."""
    if not os.path.exists(DATA_CSV):
        return 0
    with open(DATA_CSV, encoding="utf-8") as f:
        return sum(1 for _ in csv.DictReader(f))


def invoke_with_approval(message: str, owner_answer: str) -> dict:
    """Simulate a customer message followed by an owner yes/no decision."""
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = graph.invoke({"message": message}, config)

    if "__interrupt__" in result:
        order = result["__interrupt__"][0].value["order"]
        print(
            f"  [INTERRUPT] OWNER, approve? {order['name']} · {order['qty']} x {order['item']} · "
            f"{order['date']} · eggless={order['eggless']} · Rs {order['total']}"
        )
        print(f"  Owner decision: {owner_answer}")
        result = graph.invoke(Command(resume=owner_answer), config)

    return result


if __name__ == "__main__":
    print("Initial CSV rows:", row_count())

    # Test 1: Approve order (CSV row count must increase by 1)
    print("\n--- Test 1: Valid order + YES ---")
    res1 = invoke_with_approval("I'm Ravi, 2 eggless plum cakes for 24 Dec", "yes")
    print("  Bot:", res1["reply"])
    print("  CSV rows now:", row_count())

    # Test 2: Decline order (CSV row count must stay the same)
    print("\n--- Test 2: Valid order + NO ---")
    res2 = invoke_with_approval("Hi, I am Priya, 1 chocolate cake for tomorrow", "no")
    print("  Bot:", res2["reply"])
    print("  CSV rows now:", row_count())

    # Test 3: Invalid menu item (Pydantic should reject before interrupt)
    print("\n--- Test 3: Invalid item (donuts) ---")
    try:
        invoke_with_approval("3 donuts for Friday", "yes")
    except Exception as e:
        print("  Blocked before owner approval as expected:", type(e).__name__)