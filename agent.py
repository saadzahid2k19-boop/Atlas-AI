"""Optional AI agent that runs on your own computer with Ollama (no API key)."""
import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_ollama import ChatOllama

from tools import planner, rag_tool, weather_tool
from tools.common import load
from tools.currency_tool import get_rates

load_dotenv()

@tool
def plan_trip(home_country: str, home_city: str, destination: str, location_type: str,
              budget: float, currency: str, days: int, travellers: int) -> list:
    """Trip options and costs. destination is a country or "Anywhere". currency is a code
    such as MYR or PKR. location_type is e.g. beach, mountains, heritage."""
    rates, _ = get_rates()
    rate = rates[currency.upper()]
    options = planner.recommend(home_country, home_city, destination, location_type.lower(),
                                budget / rate, days, travellers)[:5]
    return [{"city": o["place"]["city"], "country": o["place"]["country"],
             "within_budget": o["fits"], "transport": o["transport"]["mode"],
             "hotel": o["hotel"]["name"], "activities": [a["name"] for a in o["activities"]],
             "cost_in_" + currency: {k: round(v * rate) for k, v in o["cost"].items()}}
            for o in options]

@tool
def get_weather(city: str) -> list:
    """Weather forecast for a destination returned by plan_trip."""
    for p in load("places.json"):
        if p["city"] == city:
            return weather_tool.forecast(p["lat"], p["lon"]) or ["Weather unavailable"]
    return ["Unknown city"]

@tool
def search_notes(question: str) -> list:
    """Search the travel notes. Use it for advice about a destination."""
    return rag_tool.search(question)

PROMPT = """You are a travel assistant. Use the tools for every price, place and fact.
Never invent or recalculate numbers. Say that prices are sample estimates.
Name the note file you used. If the tools have no answer, say so."""

def ask(question):
    model = ChatOllama(model=os.getenv("OLLAMA_MODEL", "qwen3:8b"), temperature=0)
    agent = create_agent(model, tools=[plan_trip, get_weather, search_notes], system_prompt=PROMPT)
    result = agent.invoke({"messages": [{"role": "user", "content": question}]})
    return result["messages"][-1].content

if __name__ == "__main__":
    print(ask(input("Ask about your trip: ")))
