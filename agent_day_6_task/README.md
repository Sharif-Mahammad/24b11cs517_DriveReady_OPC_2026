# Sweet Crumbs Bakery LangGraph Workflow

This project is a Google Colab tutorial implementation of an AI-powered assistant for **Sweet Crumbs Home Bakery**. It uses LangGraph to classify customer messages and route them to a FAQ agent, an order-taking agent, or a general response.

The script recreates the relevant tools and FAQ knowledge from earlier tutorial days and demonstrates a complete intent-routing workflow.

## Features

- Classifies customer messages into:
  - `order` - Cake buying or booking requests
  - `faq` - Prices, timings, and bakery policy questions
  - `other` - Greetings or unrelated messages
- Answers FAQ questions using:
  - Bakery menu prices
  - Opening hours
  - Chroma vector search over bakery policies
- Takes and records cake orders with:
  - Customer name
  - Cake item
  - Quantity
  - Pickup date
- Demonstrates English and Telugu-English customer messages
- Displays the compiled LangGraph workflow
- Includes sample tests and a Day 6 completion checklist

## Bakery Menu

| Item | Price |
|---|---:|
| Plum cake | Rs 500 |
| Chocolate cake | Rs 650 |
| Cupcake | Rs 80 |

The FAQ knowledge base includes delivery, payment, cancellation, photo cakes, notice periods, eggless options, allergens, storage, cake messages, candles, discounts, and pickup policies.

## Technologies Used

- Python
- LangChain
- LangGraph
- Groq
- Pydantic
- ChromaDB
- Google Colab

## How to Run in Google Colab

1. Open Google Colab.
2. Upload or open `agent_day_6.py`.
3. Run the cells in order, from **CELL 1** through **CELL 13**.
4. Add a Groq API key named `Groq` in Colab's **Secrets** section, or enter it when prompted.
5. Check the graph image and test the sample customer messages.

## Dependencies

The script installs these packages:

```bash
pip install -U langchain langchain-groq langgraph chromadb
```

## Environment Setup

For Google Colab, store the key in Secrets:

```text
Name: Groq
Value: your Groq API key
```

The script also allows manual entry with `getpass()` if the secret is unavailable.

## Workflow

The LangGraph workflow has the following structure:

```text
START
  |
  v
Classify Intent
  |
  +--> FAQ Agent ----> END
  |
  +--> Order Agent --> END
  |
  +--> Other --> END
```

The Pydantic `Intent` model restricts classification to `order`, `faq`, or `other`. The conditional router sends the message to the matching LangGraph node.

## Main Components

### Tools

- `get_price(item)` - Returns the price of a menu item
- `is_open(day)` - Returns bakery opening hours
- `log_order(name, item, quantity, pickup_date)` - Records an order
- `search_faq(question)` - Searches bakery policy documents

### Agents

- `faq_agent` - Handles prices, timings, and policy questions
- `order_agent` - Collects and confirms order details

### State

`BakeryState` stores:

- `message` - The customer's input
- `intent` - The classified route
- `reply` - The generated response

## Example

```text
CUSTOMER: How much does a chocolate cake cost?
CLASSIFIED INTENT: faq
AGENT REPLY: Chocolate cake costs Rs 650.

CUSTOMER: I want to order 2 plum cakes for tomorrow. My name is Ravi.
CLASSIFIED INTENT: order
AGENT REPLY: Order recorded: 2 plum cakes for Ravi, pickup tomorrow.
```

## Testing

The script includes three test sections:

- Sample workflow messages
- English and Telugu-English messages
- A student's custom five-message workflow test

Example custom tests include UPI payments, cupcake orders, greetings, eggless cakes, and photo-cake inquiries.

## Important Notes

- This tutorial stores orders only in the `ORDERS` list in memory.
- ChromaDB uses a local collection created during the current runtime.
- Restarting the runtime clears recorded orders and the in-memory FAQ collection.
- The order agent requests missing name, item, quantity, and pickup-date details before logging an order.
- The FAQ agent is instructed not to guess missing information.

## Repository Structure

```text
.
|-- agent_day_6.py
`-- README.md
```
