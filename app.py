import random

import streamlit as st

from tools import assistant, planner, weather_tool
from tools.currency_tool import get_rates
from tools.flight_tool import distance_km
from tools.items_tool import packing_list
from tools.places_tool import countries, home_countries, location_types
from ui import map_view, style

PER_PAGE = 4
# Which place the map shows first for a country and type (otherwise the cheapest)
FEATURED = {("Pakistan", "mountains"): "Hunza", ("Pakistan", "nature"): "Hunza",
            ("Pakistan", "heritage"): "Lahore"}

st.set_page_config(page_title="Atlas AI", page_icon=style.ICON, layout="wide")
style.apply()
st.markdown(style.nav(), unsafe_allow_html=True)
hero_slot = st.empty()  # filled once we know which destination to show

rates_for = st.cache_data(ttl=3600)(get_rates)
forecast_for = st.cache_data(ttl=3600)(weather_tool.forecast)

homes = home_countries()
rates, live = rates_for()


def guess_home():
    """Pick a starting city from the browser's time zone, if Streamlit provides it."""
    zone = getattr(getattr(st, "context", None), "timezone", None) or ""
    zones = {"Asia/Kuala_Lumpur": "Malaysia", "Asia/Karachi": "Pakistan", "Asia/Tokyo": "Japan",
             "Asia/Shanghai": "China", "America/New_York": "USA", "America/Chicago": "USA",
             "America/Los_Angeles": "USA", "Europe/Amsterdam": "Netherlands",
             "Australia/Sydney": "Australia", "Australia/Melbourne": "Australia",
             "Australia/Perth": "Australia", "Pacific/Auckland": "New Zealand",
             "Europe/Oslo": "Norway", "Europe/Istanbul": "Turkey"}
    country = zones.get(zone, "Malaysia")
    cities = list(homes[country]["cities"])
    city = zone.split("/")[-1].replace("_", " ")
    return country, cities.index(city) if city in cities else 0


guessed_country, guessed_city = guess_home()

# Search panel. The top row updates the page straight away; the rest on "Find trips".
with st.container(key="search"):
    a, b, c, d, e = st.columns(5)
    home_country = a.selectbox("Travelling from", countries(),
                               index=countries().index(guessed_country))
    home_city = b.selectbox("City", list(homes[home_country]["cities"]),
                            index=guessed_city if home_country == guessed_country else 0,
                            key=f"city_{home_country}")
    codes = list(rates)
    currency = c.selectbox("Currency", codes,
                           index=codes.index(homes[home_country]["currency"]),
                           key=f"currency_{home_country}")
    rate = rates[currency]
    destination = d.selectbox("Going to", ["Anywhere"] + countries())
    kind = e.selectbox("Type of location", location_types(), format_func=str.title)

    with st.form("trip_form"):
        f, g, h, i, j = st.columns(5, vertical_alignment="bottom")
        default_budget = int(float(f"{6000 * rate:.2g}"))  # about RM6,000, rounded
        budget = f.number_input(f"Total budget ({currency})", min_value=0,
                                value=default_budget, step=max(default_budget // 20, 1),
                                key=f"budget_{currency}")
        days = g.number_input("Days", 1, 14, 5)
        travellers = h.number_input("Travellers", 1, 10, 1)
        go = i.form_submit_button("Find trips", type="primary",
                                  icon=":material/travel_explore:")
        surprise = j.form_submit_button("Surprise me", icon=":material/casino:")


def money(amount_rm):
    return f"{currency} {amount_rm * rate:,.0f}"


def km_away(option):
    home = homes[home_country]["cities"][home_city]
    return distance_km(home, (option["place"]["lat"], option["place"]["lon"]))


def select(city):
    st.session_state.selected = city


def turn(step):
    st.session_state.page += step


def show_details(o, kind):
    place, cost = o["place"], o["cost"]
    st.header(f"{place['city']}, {place['country']}", anchor="details")
    overview, money_tab, weather_tab, packing = st.tabs(
        ["Overview", "Budget", "Weather", "Packing"])
    weather = forecast_for(place["lat"], place["lon"])
    with overview:
        st.write(f"**Stay:** {o['hotel']['name']}, {money(o['hotel']['price_per_night_rm'])} a night")
        st.write(f"**Getting there:** {o['transport']['mode']} from {home_city}, "
                 f"{money(o['transport']['price_rm'])} one way (about {km_away(o):,.0f} km "
                 "in a straight line)")
        st.write("**Things to do**")
        for a in o["activities"]:
            st.write(f"- {a['name']} ({money(a['cost_rm'])})")
    with money_tab:
        items = [name for name in cost if name != "Total"]
        st.bar_chart({"Item": items, currency: [round(cost[i] * rate) for i in items]},
                     x="Item", y=currency, color="#0f766e")
        st.table({"Item": list(cost), currency: [f"{v * rate:,.0f}" for v in cost.values()]})
    with weather_tab:
        if weather:
            st.caption("Next 3 days from today, not your travel dates")
            st.dataframe(weather)
        else:
            st.info("Weather is unavailable right now.")
    with packing:
        rain = bool(weather) and any((d["rain_percent"] or 0) >= 50 for d in weather)
        cold = bool(weather) and any(d["min_c"] is not None and d["min_c"] < 10 for d in weather)
        for item in packing_list(kind, rain, o["international"], cold):
            st.checkbox(item, key=f"pack_{place['city']}_{item}")


budget_rm = budget / rate
options = planner.recommend(home_country, home_city, destination, kind,
                            budget_rm, days, travellers)

# Start again from the first page when the choice changes
view = (destination, kind)
if st.session_state.get("view") != view:
    st.session_state.view = view
    st.session_state.page = 0
    st.session_state.selected = None
    st.session_state.searched = False
if go or surprise:
    st.session_state.searched = True
    st.session_state.page = 0
    st.session_state.selected = None
if surprise and options:
    pool = [o for o in options if o["fits"]] or options[:3]
    st.session_state.selected = random.choice(pool)["place"]["city"]

selected, picked = None, False
with st.container(key="band_matches"):
    title, sort = st.columns([3, 2], vertical_alignment="bottom")
    title.header("Your matches" if st.session_state.searched else "Featured destinations",
                 anchor="matches")
    order = sort.radio("Sort by", ["Cheapest", "Nearest"], horizontal=True)
    if order == "Nearest":
        options.sort(key=lambda o: (not o["fits"], km_away(o)))

    if not options:
        st.info(f"No {kind} destinations listed for {destination} yet.")
    else:
        if not any(o["fits"] for o in options):
            st.warning("Nothing fits this budget. Showing what there is.")
        cities = [o["place"]["city"] for o in options]
        picked = st.session_state.get("selected") in cities
        if picked:
            chosen = st.session_state.selected
        else:
            featured = FEATURED.get((destination, kind))
            chosen = featured if featured in cities else cities[0]
        selected = options[cities.index(chosen)]
        if surprise:  # open the page that holds the surprise
            st.session_state.page = cities.index(chosen) // PER_PAGE

        pages = (len(options) - 1) // PER_PAGE + 1
        page = max(0, min(st.session_state.page, pages - 1))
        st.session_state.page = page
        shown = options[page * PER_PAGE:(page + 1) * PER_PAGE]
        nights = max(days - 1, 0)
        stay = f"{days} days / {nights} nights"
        for column, o in zip(st.columns(PER_PAGE), shown):
            city = o["place"]["city"]
            with column:
                st.markdown(style.card(
                    city, o["place"]["country"], stay, money(o["cost"]["Total"]),
                    o["fits"], o["transport"]["mode"],
                    city == chosen and (picked or destination != "Anywhere")),
                    unsafe_allow_html=True)
                st.button("Discover", key=f"pick_{city}", on_click=select, args=(city,))
        if pages > 1:
            _, count, back, forward = st.columns([6, 2, 1, 1], vertical_alignment="center")
            count.caption(f"Page {page + 1} of {pages}")
            back.button("", icon=":material/arrow_back:", key="back", disabled=page == 0,
                        on_click=turn, args=(-1,))
            forward.button("", icon=":material/arrow_forward:", key="forward",
                           disabled=page == pages - 1, on_click=turn, args=(1,))
    st.caption(f"Estimated total for {travellers} traveller(s), using made-up sample prices.")

# Headline photo: the destination you picked, or one from the chosen country
focused = bool(selected) and (picked or destination != "Anywhere")
photo, kicker, headline = "home", "Plan by budget", "Find your next view"
intro = ("Tell us where you start, what you can spend and what you like to see. "
         "We will show you where you could go.")
if focused:
    city = selected["place"]["city"]
    with_photo = [o["place"]["city"] for o in options if style.has_photo(o["place"]["city"])]
    country = selected["place"]["country"]
    if style.has_photo(city) or picked or not with_photo:
        photo = city
    else:
        photo = with_photo[0]
    if picked:
        kicker, headline = country, city
    else:
        kicker, headline = "Discover", f"{kind.title()} in {destination}"
    intro = (f"{city}, {country}: about {money(selected['cost']['Total'])} for {days} days, "
             "based on sample prices.")
hero_slot.markdown(style.hero(photo, kicker, headline, intro), unsafe_allow_html=True)

home_lat, home_lon = homes[home_country]["cities"][home_city]
home_pin = {"name": home_city, "lat": home_lat, "lon": home_lon, "info": f"Home: {home_city}"}
if options:
    with st.container(key="band_map"):
        st.header("Explore the map", anchor="map")
        st.caption("Drag to move and Ctrl + scroll to zoom. Click a marker for its price.")
        points = [{"name": o["place"]["city"], "lat": o["place"]["lat"],
                   "lon": o["place"]["lon"], "fits": o["fits"],
                   "info": f"{o['place']['city']}: {money(o['cost']['Total'])}, "
                           + ("within budget" if o["fits"] else "over budget")}
                  for o in options]
        focus = selected["place"]["city"] if focused else None
        map_view.show(points, home_pin, focus, kind)

    with st.container(key="band_details"):
        show_details(selected, kind)

# Floating "Ask Atlas" chat, fixed to the bottom right corner
st.session_state.setdefault("chat", [])
st.session_state.setdefault("chat_open", False)


def set_chat(is_open):
    st.session_state.chat_open = is_open


def send(question):
    st.session_state.pending = question


if not st.session_state.chat_open:
    with st.container(key="atlas_closed"):
        st.button("Ask Atlas", icon=":material/chat:", key="open_chat",
                  on_click=set_chat, args=(True,))
else:
    ai_ready = st.cache_data(ttl=15)(assistant.ollama_running)()
    context = {"home_city": home_city, "home_country": home_country, "currency": currency,
               "rate": rate, "budget": budget, "days": days, "travellers": travellers,
               "kind": kind, "destination": destination, "options": options,
               "selected": selected, "picked": focused, "forecast": forecast_for}
    with st.container(key="atlas_open"):
        title, close = st.columns([5, 1], vertical_alignment="center")
        title.markdown("**Ask Atlas**  \n" + ("Local AI is on" if ai_ready
                                              else "Answering from the travel notes"))
        close.button("", icon=":material/close:", key="close_chat", on_click=set_chat,
                     args=(False,))
        history = st.container(height=300, key="atlas_history")
        with st.form("ask_form", clear_on_submit=True, border=False):
            text = st.text_input("Your question", label_visibility="collapsed",
                                 placeholder="Ask about prices, weather or places")
            sent = st.form_submit_button("Send", icon=":material/send:")
        question = (text.strip() if sent else "") or st.session_state.pop("pending", "")
        if question:
            with history, st.spinner("Thinking..."):
                answer, how = assistant.reply(question, context, ai_ready)
            st.session_state.chat += [{"role": "user", "text": question},
                                      {"role": "assistant", "text": answer, "how": how}]
        with history:
            if not st.session_state.chat:
                st.caption("Try one of these:")
                for i, example in enumerate(assistant.suggestions(context)):
                    st.button(example, key=f"example_{i}", on_click=send, args=(example,))
            # Newest first in the page, flipped back by the stylesheet so it opens at the bottom
            for message in reversed(st.session_state.chat[-20:]):
                with st.chat_message(message["role"]):
                    st.markdown(message["text"])
                    if message.get("how"):
                        st.caption("Local AI" if message["how"] == "AI" else "Travel notes")

rates_note = ("Live exchange rates from "
              "<a href='https://www.exchangerate-api.com'>Exchange Rate API</a>."
              if live else "Exchange rates are rough backup values.")
st.markdown(style.footer(rates_note), unsafe_allow_html=True)
