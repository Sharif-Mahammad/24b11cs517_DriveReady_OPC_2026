import csv
import json
import os
from typing import Literal
import chromadb
from dotenv import load_dotenv, find_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool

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


# ---------------- ORDER STORAGE ----------------
def save_order(order: dict, path: str = DATA_CSV) -> None:
    """Append one approved order to the orders CSV file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    is_new = not os.path.exists(path)

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=ORDER_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({field: order.get(field, "") for field in ORDER_FIELDS})


# ---------------- BUSINESS INFORMATION ----------------
HOURS = {
    "monday": "9 am to 8 pm",
    "tuesday": "9 am to 8 pm",
    "wednesday": "9 am to 8 pm",
    "thursday": "9 am to 8 pm",
    "friday": "9 am to 8 pm",
    "saturday": "9 am to 8 pm",
    "sunday": "10 am to 6 pm"
}

FAQS = {
    "delivery": "We deliver within 5 km of the bakery. Delivery is Rs 50, free for orders above Rs 1,000.",
    "payment": "We accept UPI and cash. Orders above Rs 1,000 need a 50% advance by UPI.",
    "cancellation": "Cancellation is free up to 12 hours before pickup. After that, the advance is not refunded.",
    "photo_cake": "Photo cakes and custom designs need 48 hours' notice.",
    "notice": "Regular orders need 24 hours' notice.",
    "eggless": "All our cakes have eggless versions at the same price.",
    "allergens": "Plum cake contains nuts and dried fruit. Cupcakes and chocolate cake are nut-free.",
    "storage": "Keep cakes in the fridge and eat them within 3 days.",
    "message": "A message on the cake is free, up to 20 letters.",
    "candles": "Candles are free with every cake.",
    "discounts": "Bulk-order discounts need the owner's approval.",
    "pickup": "Pickup is during opening hours: Monday to Saturday 9 am to 8 pm, Sunday 10 am to 6 pm."
}


# ---------------- CHROMADB FAQ ----------------
client = chromadb.PersistentClient(path="data/chroma")
faq = client.get_or_create_collection(name="sweet_crumbs_faq")
faq.upsert(
    ids=list(FAQS.keys()),
    documents=list(FAQS.values())
)


# ---------------- TOOLS ----------------
@tool
def get_price(item: str, qty: int = 1) -> str:
    """Get the total price for a menu item and quantity."""
    price = MENU.get(item.lower().strip())
    if price is None:
        return f"'{item}' is not on the menu. We have: {', '.join(MENU)}."
    return f"{qty} x {item} = Rs {price * qty}"


@tool
def is_open(day: str) -> str:
    """Check the bakery's opening hours for a particular weekday."""
    hours = HOURS.get(day.lower().strip())
    if not hours:
        return f"'{day}' is not a day of the week."
    return f"Open {hours} on {day}."


@tool
def search_faq(question: str) -> str:
    """Search bakery policies and FAQs."""
    results = faq.query(query_texts=[question], n_results=3)
    return "\n".join(results["documents"][0])


@tool
def capture_order(
    name: str,
    item: Literal["plum cake", "chocolate cake", "cupcake"],
    qty: int,
    date: str,
    eggless: bool
) -> str:
    """
    Capture a complete customer order once name, item, qty, pickup date, and eggless preference are all known.
    Does not save the order to disk.
    """
    if qty < 1:
        return "Quantity must be at least 1."

    order = {
        "name": name,
        "item": item,
        "qty": qty,
        "date": date,
        "eggless": eggless,
        "total": MENU[item] * qty
    }
    return json.dumps(order)