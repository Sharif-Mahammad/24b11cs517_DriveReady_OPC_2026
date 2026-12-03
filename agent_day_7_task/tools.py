import csv
import os
from dotenv import load_dotenv, find_dotenv
from langchain_groq import ChatGroq

# Reads GROQ_API_KEY from your .env file
load_dotenv(find_dotenv(), override=True)

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2,
    max_retries=3
)

MENU = {
    "plum cake": 500,
    "chocolate cake": 650,
    "cupcake": 80
}

DATA_CSV = "data/orders.csv"
ORDER_FIELDS = ["name", "item", "qty", "date", "eggless", "total"]


def save_order(order: dict, path: str = DATA_CSV) -> None:
    """Append one approved order to the orders CSV file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    is_new = not os.path.exists(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ORDER_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({field: order.get(field, "") for field in ORDER_FIELDS})