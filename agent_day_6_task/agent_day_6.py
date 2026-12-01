# Day 6 - Workflows, Planning and LangGraph
# Sweet Crumbs Home Bakery
# Run in Google Colab, one CELL section at a time.
# This is a standalone Day 6 version: it recreates the Day 5 model/tools/FAQ
# needed by the tutorial, then builds the LangGraph router.

# CELL 1 - Install packages
!pip -q install -U langchain langchain-groq langgraph chromadb

# CELL 2 - Imports and Groq model
import os
from getpass import getpass
from typing import Literal
from typing_extensions import TypedDict

from google.colab import userdata
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent
from langgraph.graph import StateGraph, START, END
import chromadb

api_key = userdata.get("Groq")
if not api_key:
    api_key = getpass("Enter your Groq API key: ")
os.environ["Groq"] = api_key

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2)

# CELL 3 - Day 4 tools: price, opening hours and order logging
MENU = {
    "plum cake": 500,
    "chocolate cake": 650,
    "cupcake": 80,
}
ORDERS = []

@tool
def get_price(item: str) -> str:
    """Return the listed price for a Sweet Crumbs menu item."""
    key = item.strip().lower()
    if key not in MENU:
        return f"{item} is not in our current menu."
    return f"{item.title()} costs Rs {MENU[key]}."

@tool
def is_open(day: str = "") -> str:
    """Return Sweet Crumbs opening hours."""
    return "Monday to Saturday: 9 AM to 8 PM. Sunday: 10 AM to 6 PM."

@tool
def log_order(name: str, item: str, quantity: int, pickup_date: str) -> str:
    """Record an order after confirming name, item, quantity and pickup date."""
    if quantity <= 0:
        return "Quantity must be greater than zero."
    if item.strip().lower() not in MENU:
        return f"{item} is not in our menu."
    ORDERS.append({
        "name": name,
        "item": item,
        "quantity": quantity,
        "pickup_date": pickup_date,
    })
    return f"Order recorded: {quantity} {item}(s) for {name}, pickup {pickup_date}."

# CELL 4 - Day 5 FAQ knowledge base and search tool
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
    "pickup": "Pickup is during opening hours: Monday to Saturday 9 am to 8 pm, Sunday 10 am to 6 pm.",
}

chroma_client = chromadb.Client()
faq_collection = chroma_client.get_or_create_collection(name="sweet_crumbs_faq")
faq_collection.upsert(ids=list(FAQS.keys()), documents=list(FAQS.values()))

@tool
def search_faq(question: str) -> str:
    """Search bakery policies about delivery, payment, cancellation, photo cakes,
    notice, eggless cakes, allergens, storage, messages, candles, discounts and pickup."""
    results = faq_collection.query(query_texts=[question], n_results=3)
    documents = results.get("documents", [[]])[0]
    if not documents:
        return "No relevant policy was found. Check with the owner."
    return "\n".join(documents)

print("FAQ facts loaded:", faq_collection.count())

# CELL 5 - LangGraph state and structured intent classifier
class BakeryState(TypedDict):
    message: str
    intent: str
    reply: str

class Intent(BaseModel):
    intent: Literal["order", "faq", "other"] = Field(
        description=(
            "order = wants to buy or book cakes; "
            "faq = asks about prices, timings or bakery policies; "
            "other = greetings or anything unrelated to the bakery"
        )
    )

classifier = llm.with_structured_output(Intent)

# CELL 6 - Two focused agents
FAQ_PROMPT = """You answer questions for Sweet Crumbs Home Bakery.
Use get_price for prices, is_open for timings and search_faq for policies. Never guess.
If the answer is not found, say "I'll check with the owner." Under 50 words."""

ORDER_PROMPT = """You take cake orders for Sweet Crumbs Home Bakery.
Use get_price for totals. Before log_order, make sure you have name, item, quantity
and pickup date; ask for anything missing. After saving, read the order back.
Under 60 words."""

faq_agent = create_agent(
    model=llm,
    tools=[search_faq, get_price, is_open],
    system_prompt=FAQ_PROMPT,
)

order_agent = create_agent(
    model=llm,
    tools=[get_price, log_order],
    system_prompt=ORDER_PROMPT,
)

# CELL 7 - Nodes: classify, FAQ, order and other
def classify(state: BakeryState) -> dict:
    """Classify the incoming message as order, faq or other."""
    result = classifier.invoke(state["message"])
    return {"intent": result.intent}

def ask_agent(agent, message: str) -> str:
    result = agent.invoke({
        "messages": [{"role": "user", "content": message}]
    })
    return result["messages"][-1].content

def answer_faq(state: BakeryState) -> dict:
    return {"reply": ask_agent(faq_agent, state["message"])}

def take_order(state: BakeryState) -> dict:
    return {"reply": ask_agent(order_agent, state["message"])}

def other(state: BakeryState) -> dict:
    return {
        "reply": (
            "Hello from Sweet Crumbs! I can help with cakes, prices, "
            "orders and our policies."
        )
    }

# CELL 8 - Conditional routing and graph compilation
def route(state: BakeryState) -> str:
    """Choose the next node based on the classified intent."""
    return state["intent"]

builder = StateGraph(BakeryState)
builder.add_node("classify", classify)
builder.add_node("faq", answer_faq)
builder.add_node("order", take_order)
builder.add_node("other", other)

builder.add_edge(START, "classify")
builder.add_conditional_edges(
    "classify",
    route,
    {
        "order": "order",
        "faq": "faq",
        "other": "other",
    },
)
builder.add_edge("faq", END)
builder.add_edge("order", END)
builder.add_edge("other", END)

graph = builder.compile()
print("LangGraph workflow compiled successfully.")

# CELL 9 - Visualize the graph
from IPython.display import Image, display

try:
    display(Image(graph.get_graph().draw_mermaid_png()))
except Exception as error:
    print("Graph image could not be rendered in this runtime:", error)
    print(graph.get_graph().draw_mermaid())

# CELL 10 - Run the graph on sample messages
sample_messages = [
    "How much does a chocolate cake cost?",
    "I want to order 2 plum cakes for tomorrow. My name is Ravi.",
    "Hello!",
    "Do you deliver to my home?",
]

for message in sample_messages:
    print("\nCUSTOMER:", message)
    result = graph.invoke({
        "message": message,
        "intent": "",
        "reply": "",
    })
    print("CLASSIFIED INTENT:", result["intent"])
    print("AGENT REPLY:", result["reply"])

# CELL 11 - Test English and Telugu-English messages
test_messages = [
    "What are your opening hours on Sunday?",
    "I want to book 3 cupcakes for tomorrow. My name is Sravani.",
    "Hi, how are you?",
    "Photo cake ki entha mundhu cheppali?",
    "Naku 2 chocolate cakes order cheyyali.",
]

for message in test_messages:
    result = graph.invoke({
        "message": message,
        "intent": "",
        "reply": "",
    })
    print("\nMessage:", message)
    print("Intent:", result["intent"])
    print("Reply:", result["reply"])

# CELL 12 - Student's own workflow test
# Add at least five messages from your own business and inspect the intent and reply.
my_test_messages = [
    "Can I pay by UPI?",
    "Please order 4 cupcakes for 25 December. My name is Anu.",
    "Good morning!",
    "Do you have eggless cakes?",
    "I need a custom photo cake.",
]

for message in my_test_messages:
    result = graph.invoke({
        "message": message,
        "intent": "",
        "reply": "",
    })
    print("\nInput:", message)
    print("Route:", result["intent"])
    print("Output:", result["reply"])

# CELL 13 - Sign-off checklist
print("""
DAY 6 CHECKLIST
[ ] Workflow vs agent understood
[ ] Planning techniques reviewed: Chain-of-Thought, ReAct, Plan-and-Execute
[ ] Plain Python if/else router understood
[ ] BakeryState TypedDict created
[ ] Pydantic Intent classifier created
[ ] FAQ agent created with only FAQ tools
[ ] Order agent created with only order tools
[ ] classify, faq, order and other nodes created
[ ] START, conditional edges and END connected
[ ] Graph compiled and visualized
[ ] English and Telugu-English messages tested
[ ] Own workflow drawn and at least five messages tested

NOTE:
This Day 6 workflow uses two focused agents inside a controlled LangGraph router.
The tutorial's next sessions extend this design with approval and supervisor steps.
""")
