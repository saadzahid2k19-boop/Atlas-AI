# Atlas AI

**Navigate your budget.** Tell Atlas AI where you are travelling from, what you can spend and what kind of place you like. It shows destinations you can afford, with a hotel, transport, activities, a cost breakdown, the weather and a packing list, then lets you ask questions in a built-in chat.

![Atlas AI home page](screenshots/home.png)

| Map | Ask Atlas chat |
|---|---|
| ![Map showing a destination and the route from home](screenshots/map.png) | ![Ask Atlas chat window](screenshots/chat.png) |

> **Prices, fares and hotels are made-up sample estimates.** This is a learning project, not a booking tool.

## What it does

- Pick your home country and city, currency, a destination country (or "Anywhere"), a type of location, budget, days and travellers
- See matching destinations as photo cards, sorted by cheapest or nearest, with paging and a "Surprise me" button
- The headline photo and map change with your choice. Pick Pakistan and mountains and it shows Hunza
- Open a destination for its cost chart, 3-day weather and a packing checklist
- Ask Atlas, a floating chat in the bottom right corner, answers questions about prices, weather, packing and places. It knows your budget, home city, days and the destination you are looking at

Covers 10 countries and 42 destinations: Australia, China, Japan, Malaysia, Netherlands, New Zealand, Norway, Pakistan, Turkey and USA.

## How it works

1. **Planner** (`tools/planner.py`): for each matching destination it picks transport, the best-rated hotel that fits the budget, activities, and adds up the cost in ordinary Python. The AI never does the sums.
2. **Map** (`ui/map.html`): Leaflet on OpenStreetMap tiles. Pins are green within budget and red over, with a dashed line from your home city.
3. **Ask Atlas** (`tools/assistant.py`): answers price, weather and packing questions from the planner and weather data, and everything else from short travel notes in `docs/`. If [Ollama](https://ollama.com) is running on your computer, it uses a local AI model (`agent.py`) instead.
4. **Notes search** (`tools/rag_tool.py`): a small RAG search over `docs/`. It uses Ollama embeddings when available and keyword matching when not.

## How to run it

Needs Python 3.10 or newer. On Windows:

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python -m streamlit run app.py

The app needs an internet connection for the map, weather and exchange rates. No API keys are needed.

### Optional: local AI

Install [Ollama](https://ollama.com), then:

    ollama pull qwen3:8b
    ollama pull nomic-embed-text
    copy .env.example .env

When Ollama is running, the chat window says "Local AI is on". Without it, Ask Atlas still answers from the planner's numbers, the weather and the travel notes.

Ollama runs on your own computer, so a public copy of the app (for example on Streamlit Community Cloud) can only answer from the notes.

## Data sources

| What | Source | Notes |
|---|---|---|
| Destinations, hotels, fares, activity and daily costs | Written by hand | **Sample values, not real prices** |
| Travel notes (`docs/`) | Written by hand | Short and unverified |
| Weather | [Open-Meteo](https://open-meteo.com) | Next 3 days from today, not your travel dates |
| Exchange rates | [Exchange Rate API](https://www.exchangerate-api.com) | Rough backup values if it cannot be reached |
| Map | [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, [Leaflet](https://leafletjs.com) | Uses OpenStreetMap's own tile server, fine for a demo. A busy public site should use a tile provider ([policy](https://operations.osmfoundation.org/policies/tiles/)) |
| Photos | [Pexels](https://www.pexels.com/license/) | Not mine. Photographers are in `images/credits.json` (some names are blank because they were not in the file names) |

## Testing

- Ran the app on a Windows laptop and used it by hand
- Ran 693 page combinations (three home countries, every destination country, every location type, with and without "Find trips" and "Surprise me") against a stand-in for Streamlit, with no errors
- Checked headline photo, map focus, paging and "Discover" selection
- Checked the chat's price, weather, packing and notes answers, including a nonsense question
- Checked the map script with a stubbed Leaflet library. Real map tiles were checked by eye only

There are no automated unit tests yet.

## Limitations

- A small hand-written list of destinations
- Fares are estimated from straight-line distance, not real tickets or routes
- Visa rules are not checked
- Weather is the next 3 days, not for chosen travel dates
- Travel notes are short and unverified
- The local AI can still make mistakes, so always check numbers against the cost breakdown

## Project layout

    app.py            the web page
    agent.py          optional local AI agent (Ollama)
    ui/               page styling, logo and map
    images/           photos and credits
    data/             countries, places, sample hotels, fare estimates
    docs/             travel notes used for search
    tools/            planner, budget, weather, packing, search and chat answers

## How AI help was used

I came up with the idea, chose the layout and look, and reviewed and ran every version. The code was written with AI assistance (Claude), working from my instructions. I am learning Python and AI engineering, and this project is part of that.

## Credits

Idea and folder layout inspired by [WanderMind AI](https://github.com/Jiyabhaviksadaria/wandermind-ai-travel-agent-). Weather by Open-Meteo, rates by Exchange Rate API, map data by OpenStreetMap contributors, photos by the Pexels photographers listed in `images/credits.json`.

## License

MIT. The photos in `images/` are under the [Pexels license](https://www.pexels.com/license/) and are not covered by this license.
