import uuid
from langgraph.types import Command
from graph import graph


def run():
    print("=" * 55)
    print("         Sweet Crumbs Bakery - Order System")
    print("=" * 55)
    print("Type 'quit' to exit.\n")

    while True:
        msg = input("Customer (or 'quit'): ").strip()
        if msg.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        config = {"configurable": {"thread_id": str(uuid.uuid4())}}

        try:
            result = graph.invoke({"message": msg}, config)

            if "__interrupt__" in result:
                order = result["__interrupt__"][0].value["order"]
                print(
                    f"\nOWNER, approve? {order['name']} · {order['qty']} x {order['item']} · "
                    f"{order['date']} · eggless={order['eggless']} · Rs {order['total']}"
                )

                while True:
                    answer = input("yes / no: ").strip().lower()
                    if answer in ("yes", "y", "no", "n"):
                        break
                    print("Please enter yes or no.")

                result = graph.invoke(Command(resume=answer), config)

            print("Bot:", result["reply"], "\n")

        except Exception as e:
            print("Bot: Sorry, I couldn't read that order. Please send name, item, quantity and date.")
            print("   (error:", e, ")\n")


if __name__ == "__main__":
    run()