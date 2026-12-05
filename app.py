import os
import random
import time
from datetime import datetime
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="Oakhaven AI | Village Simulator", page_icon="🏡", layout="wide")

# ---------- Theme ----------
st.markdown("""
<style>
:root { color-scheme: dark; }
.stApp { background: #09121d; color: #e6edf5; }
.block-container { padding-top: 1.4rem; max-width: 1450px; }
[data-testid="stMetric"] { background:#111f2d; border:1px solid #26394a; padding:16px; border-radius:16px; }
.panel { background:#111f2d; border:1px solid #26394a; border-radius:18px; padding:18px; margin:8px 0; }
.small-muted { color:#9aabba; font-size:0.9rem; }
.agent-name { color:#72d9be; font-weight:700; }
div.stButton > button { border-radius:10px; }
</style>
""", unsafe_allow_html=True)

ROLES = ["Farmer", "Forester", "Cook", "Blacksmith", "Merchant", "Doctor", "Builder"]
NAMES = ["Tara", "Silas", "Elias", "Mira", "Rowan", "Nora", "Alden", "Ivy", "Theo", "Lena"]

def make_agents():
    random.seed(21)
    agents = []
    for i, name in enumerate(NAMES):
        role = ROLES[i % len(ROLES)]
        agents.append({
            "id": i + 1, "name": name, "role": role,
            "location": "Market Bazaar" if role == "Merchant" else ("Workshop" if role == "Blacksmith" else "Village"),
            "wallet": random.randint(12, 45), "mood": random.randint(58, 88),
            "productivity": random.randint(75, 115), "health": random.randint(70, 100),
            "food": random.randint(1, 5), "wood": random.randint(0, 4),
            "meals": random.randint(0, 3), "tools": random.randint(0, 2),
            "need": "Social connection" if i % 3 == 0 else "Food",
            "status": "Active"
        })
    return agents

def initialize():
    if "agents" not in st.session_state:
        st.session_state.agents = make_agents()
        st.session_state.tick = 0
        st.session_state.logs = [
            {"time":"08:00", "place":"Market Bazaar", "speaker":"Silas (Merchant)",
             "message":"Good morning, everyone. The market is open!"},
            {"time":"08:02", "place":"Village Square", "speaker":"Tara (Cook)",
             "message":"I have fresh meals ready for anyone who needs food."}
        ]
        st.session_state.paused = True
        st.session_state.speed = 1
        st.session_state.tax_pool = 100
        st.session_state.events = []
        st.session_state.last_step = time.time()

def village_time():
    minutes = (8 * 60 + st.session_state.tick * 10) % (24 * 60)
    return f"{minutes//60:02d}:{minutes%60:02d}"

def add_log(place, speaker, message):
    st.session_state.logs.append({
        "time": village_time(), "place": place, "speaker": speaker, "message": message
    })
    st.session_state.logs = st.session_state.logs[-100:]

def step_simulation():
    agents = st.session_state.agents
    st.session_state.tick += 1
    for a in agents:
        # Needs and wellbeing change gradually as the simulated day progresses.
        a["health"] = max(25, min(100, a["health"] + random.choice([-1, 0, 0, 1])))
        a["mood"] = max(10, min(100, a["mood"] + random.choice([-3, -1, 0, 1, 2])))
        a["productivity"] = max(40, min(140, a["productivity"] + random.randint(-3, 4)))
        if a["role"] == "Farmer":
            a["food"] += random.randint(0, 2)
            add_log("Farm", f'{a["name"]} (Farmer)', "Harvested fresh food for the village.")
        elif a["role"] == "Forester":
            a["wood"] += random.randint(0, 2)
        elif a["role"] == "Cook" and a["food"] > 0:
            a["food"] -= 1
            a["meals"] += 1
        elif a["role"] == "Blacksmith" and a["wood"] > 0:
            a["wood"] -= 1
            a["tools"] += 1
        if a["wallet"] > 5 and random.random() < .35:
            a["wallet"] -= 1
            a["mood"] = min(100, a["mood"] + 2)
    if random.random() < .65:
        a, b = random.sample(agents, 2)
        messages = [
            (f"Hi {b['name']}, how is work going today?", "Work is going well. The village is busy!"),
            ("Do you have anything to trade?", "Let's meet at the market and discuss a fair exchange."),
            ("The weather is pleasant today.", "Agreed. It is a good day to get things done.")
        ]
        m1, m2 = random.choice(messages)
        add_log("Village Square", f"{a['name']} ({a['role']})", m1)
        add_log("Village Square", f"{b['name']} ({b['role']})", m2)
        a["mood"] = min(100, a["mood"] + 1)
        b["mood"] = min(100, b["mood"] + 1)
    st.session_state.tax_pool += random.choice([0, 0, 1, 2])

def local_village_answer(prompt, agents, avg_mood, economy, critical):
    """Transparent local assistant; uses current simulation data, no external API."""
    q = prompt.lower()
    if any(word in q for word in ["economy", "money", "wallet", "token", "trade"]):
        return f"Village economy: {economy} tokens are held by {len(agents)} residents. The public tax pool contains {st.session_state.tax_pool} tokens. The current simulation tracks wallets and public funds locally."
    if any(word in q for word in ["health", "sick", "critical", "food", "need"]):
        at_risk = [a["name"] for a in agents if a["health"] < 40 or a["food"] == 0]
        names = ", ".join(at_risk) if at_risk else "No residents currently meet the critical-needs threshold."
        return f"There are {critical} residents with a critical health or food indicator. Residents to review: {names}. Check their profiles for current health and inventory values."
    if any(word in q for word in ["mood", "happy", "emotion", "wellbeing", "well-being"]):
        lowest = sorted(agents, key=lambda a: a["mood"])[:3]
        summary = ", ".join(f"{a['name']} ({a['mood']}%)" for a in lowest)
        return f"Average village mood is {avg_mood}%. The three lowest current mood scores are: {summary}. Social interactions can improve mood in this simulation."
    if any(word in q for word in ["agent", "resident", "people", "population"]):
        roles = ", ".join(f"{role}: {sum(1 for a in agents if a['role'] == role)}" for role in ROLES)
        return f"Oakhaven currently has {len(agents)} simulated residents. Role distribution — {roles}. Their behaviour is driven by transparent local Python rules, not external language-model agents."
    return f"Oakhaven local assistant report: {len(agents)} residents, average mood {avg_mood}%, total resident wallet balance {economy} tokens, and {critical} critical-needs indicators. Ask about the economy, resident health, mood, agents or population for a focused report."

def generate_chatbot_reply(prompt, agents, avg_mood, economy, critical):
    """Generate a conversational answer using the configured chat service.

    The provider is kept out of the app interface. If no key is configured,
    the built-in village-data assistant remains available as a fallback.
    """
    api_key = os.getenv("CHAT_API_KEY", "")
    try:
        api_key = st.secrets.get("CHAT_API_KEY", api_key)
    except Exception:
        pass
    if not api_key:
        return local_village_answer(prompt, agents, avg_mood, economy, critical), "fallback"

    village_context = {
        "residents": agents,
        "average_mood": avg_mood,
        "total_wallet_tokens": economy,
        "public_tax_pool": st.session_state.tax_pool,
        "critical_needs_count": critical,
    }
    system_prompt = (
        "You are Oakhaven's helpful village assistant. Answer naturally and clearly. "
        "Use the supplied village simulation data when relevant. Do not invent live "
        "village facts; if the data does not contain an answer, say so. Keep answers "
        "helpful and concise. Village data: " + str(village_context)
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    response = requests.post(
        url,
        params={"key": api_key},
        json={"system_instruction": {"parts": [{"text": system_prompt}]},
              "contents": [{"role": "user", "parts": [{"text": prompt}]}],
              "generationConfig": {"temperature": 0.6, "maxOutputTokens": 700}},
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    answer = payload["candidates"][0]["content"]["parts"][0]["text"].strip()
    return answer, "online"

initialize()

# Sidebar
with st.sidebar:
    st.markdown("## 🏡 OAKHAVEN AI")
    st.caption("Autonomous Village Research Simulator")
    page = st.radio("NAVIGATION", [
        "Environment Dashboard", "Village Digital Twin", "AI Agent Intelligence",
        "Live Chat & Communication", "Village Economy", "AI Prediction System",
        "Resident Wellbeing", "Research & Analytics", "Agent Profile Review", "Village Intelligence"
    ])
    st.divider()
    st.markdown("### Simulation controls")
    st.session_state.speed = st.select_slider("Simulation speed", options=[1, 2, 5], value=st.session_state.speed, format_func=lambda x: f"{x}×")
    c1, c2 = st.columns(2)
    if c1.button("▶ Run", use_container_width=True):
        st.session_state.paused = False
    if c2.button("Ⅱ Pause", use_container_width=True):
        st.session_state.paused = True
    if st.button("Advance 1 step", use_container_width=True):
        step_simulation()
    if st.button("Reset simulation", use_container_width=True):
        for key in ["agents","tick","logs","paused","speed","tax_pool","events"]:
            st.session_state.pop(key, None)
        initialize()
        st.rerun()
    st.divider()
    st.caption("Local simulation engine: active · No external AI API required")

# Auto advance only when Run is selected. Reruns are driven by the refresh button.
if not st.session_state.paused:
    for _ in range(st.session_state.speed):
        step_simulation()
    time.sleep(0.15)
    st.rerun()

agents = st.session_state.agents
avg_mood = round(sum(a["mood"] for a in agents) / len(agents))
economy = sum(a["wallet"] for a in agents)
critical = sum(1 for a in agents if a["health"] < 40 or a["food"] == 0)
st.markdown("# 🏡 OAKHAVEN AI")
st.caption("AUTONOMOUS VILLAGE INTELLIGENCE  •  Rule-based multi-agent environment •  Local simulation")
st.markdown("---")

if page == "Environment Dashboard":
    st.markdown("## Holistic Emotion Simulation")
    st.write("Residents respond to economic activity, physical needs and social interactions. The metrics below update as the simulation advances.")
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Village Mood", f"{avg_mood}%", "Average resident mood")
    m2.metric("Total Economy", f"{economy} 🪙", "Tokens in circulation")
    m3.metric("Tax Pool", f"{st.session_state.tax_pool} 🏛️", "Public service funds")
    m4.metric("Critical Needs", critical, "Residents needing attention")
    st.markdown("### Spatial Map & Resident Status")
    st.caption(f"Village time: {village_time()}  |  Simulation step: {st.session_state.tick}  |  Weather: Sunny ☀️")
    cols = st.columns(5)
    places = ["Farm", "Forest", "Market Bazaar", "Workshop", "Village Square"]
    for i, a in enumerate(agents):
        with cols[i % 5]:
            st.markdown(f"""<div class="panel"><span class="agent-name">{a['name']}</span><br>
            <span class="small-muted">{a['role']}</span><br><br>
            📍 {a['location']}<br>😊 Mood: {a['mood']}<br>❤️ Health: {a['health']}</div>""", unsafe_allow_html=True)
    st.markdown("### Village indicators")
    df = pd.DataFrame([{"Resident":a["name"],"Mood":a["mood"],"Health":a["health"],"Productivity":a["productivity"]} for a in agents])
    st.bar_chart(df.set_index("Resident")[["Mood","Health"]])
    st.markdown("### Recent village events")
    for item in st.session_state.logs[-5:][::-1]:
        st.markdown(f"- **{item['time']} · {item['speaker']}** — {item['message']}")

elif page == "Live Chat & Communication":
    st.markdown("## 💬 Village AI Chat Assistant")
    st.write("Ask questions about Oakhaven, its residents, economy, wellbeing and simulation. The assistant can also answer general questions.")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Message the village assistant...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        with st.chat_message("assistant"):
            try:
                answer, answer_mode = generate_chatbot_reply(prompt, agents, avg_mood, economy, critical)
                if answer_mode == "fallback":
                    st.caption("Using village data assistant")
            except requests.RequestException:
                answer = "I couldn't connect to the chat service right now. Please check the app configuration and try again."
            except (KeyError, IndexError, TypeError, ValueError):
                answer = "I received an unexpected response. Please try asking your question again."
            st.markdown(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        add_log("Village Assistant", "Oakhaven Assistant", answer)

elif page == "Agent Profile Review":
    st.markdown("## 👤 Agent Profile Review")
    st.write("Directory of all active simulation agents, their traits, starting conditions and current status.")
    selected = st.selectbox("Choose a resident", [a["name"] for a in agents])
    a = next(x for x in agents if x["name"] == selected)
    st.markdown(f"### {a['name']}  ·  {a['role']}")
    st.info(f"Current status: {a['status']}  |  Current location: {a['location']}")
    x1,x2,x3,x4 = st.columns(4)
    x1.metric("Wallet Balance", f"{a['wallet']} 🪙")
    x2.metric("Mood Score", f"{a['mood']} / 100")
    x3.metric("Productivity", f"{a['productivity']}%")
    x4.metric("Health", f"{a['health']} / 100")
    st.markdown("### Inventory breakdown")
    inv1,inv2,inv3,inv4 = st.columns(4)
    inv1.metric("Raw Food", a["food"])
    inv2.metric("Wood", a["wood"])
    inv3.metric("Meals", a["meals"])
    inv4.metric("Tools", a["tools"])
    st.markdown("### Resident directory")
    st.dataframe(pd.DataFrame(agents), use_container_width=True, hide_index=True)

elif page == "Village Digital Twin":
    st.markdown("## 🗺️ Village Digital Twin")
    st.write("A live, simplified spatial view of the simulated village. Resident cards reflect the current local simulation state.")
    place_cols = st.columns(5)
    place_data = [("🌾 Farm", [a for a in agents if a["role"] == "Farmer"]),
                  ("🌲 Forest", [a for a in agents if a["role"] == "Forester"]),
                  ("🏪 Market", [a for a in agents if a["role"] == "Merchant"]),
                  ("🔧 Workshop", [a for a in agents if a["role"] in ["Blacksmith", "Builder"]]),
                  ("🏘️ Village Square", [a for a in agents if a["role"] in ["Cook", "Doctor"]])]
    for col, (place, people) in zip(place_cols, place_data):
        with col:
            st.markdown(f"<div class='panel'><b>{place}</b><br><span class='small-muted'>{len(people)} assigned resident(s)</span></div>", unsafe_allow_html=True)
            for a in people:
                st.markdown(f"**{a['name']}**  ·  {a['mood']}% mood")
    st.info("This is a conceptual digital-twin view, not a GPS-accurate village map. Locations are simulated categories.")

elif page == "AI Agent Intelligence":
    st.markdown("## 🧠 AI Agent Intelligence")
    st.write("Inspect each resident's role, needs and rule-based behaviour signals. These are local simulated agents, not independent LLM agents.")
    for a in agents:
        with st.expander(f"{a['name']} · {a['role']} · {a['status']}"):
            c1,c2,c3 = st.columns(3)
            c1.metric("Mood", f"{a['mood']} / 100")
            c2.metric("Health", f"{a['health']} / 100")
            c3.metric("Productivity", f"{a['productivity']}%")
            if a["role"] == "Farmer":
                decision = "Produces food during each simulation step."
            elif a["role"] == "Forester":
                decision = "Collects wood during each simulation step."
            elif a["role"] == "Cook":
                decision = "Uses available food to prepare meals."
            elif a["role"] == "Blacksmith":
                decision = "Uses available wood to craft tools."
            else:
                decision = "Participates in village social and economic simulation."
            st.write(f"**Current need:** {a['need']}  \n**Behaviour rule:** {decision}")

elif page == "Village Economy":
    st.markdown("## 🪙 Village Economy")
    m1,m2,m3 = st.columns(3)
    m1.metric("Resident wallet total", f"{economy} tokens")
    m2.metric("Public tax pool", f"{st.session_state.tax_pool} tokens")
    m3.metric("Average wallet", f"{round(economy / len(agents), 1)} tokens")
    econ_df = pd.DataFrame([{"Resident":a["name"],"Wallet":a["wallet"],"Food":a["food"],"Wood":a["wood"],"Meals":a["meals"],"Tools":a["tools"]} for a in agents])
    st.dataframe(econ_df, use_container_width=True, hide_index=True)
    st.bar_chart(econ_df.set_index("Resident")[["Wallet", "Food", "Wood"]])

elif page == "AI Prediction System":
    st.markdown("## 🔮 AI Prediction System")
    st.write("Rule-based indicators based on current simulated values. These are simple heuristic signals, not trained machine-learning forecasts.")
    low_mood = [a for a in agents if a["mood"] < 40]
    low_health = [a for a in agents if a["health"] < 40]
    no_food = [a for a in agents if a["food"] == 0]
    if low_health or no_food:
        st.warning(f"Attention forecast: {len(set(a['id'] for a in low_health + no_food))} resident(s) may need support if current conditions continue.")
    else:
        st.success("No resident currently crosses the health/food alert thresholds.")
    if low_mood:
        st.info(f"Wellbeing signal: {', '.join(a['name'] for a in low_mood)} have mood below 40.")
    else:
        st.info("Wellbeing signal: no resident currently has a mood score below 40.")
    st.caption("Prediction method: threshold-based inspection of the current state; no future outcome is guaranteed.")

elif page == "Resident Wellbeing":
    st.markdown("## 💚 Resident Wellbeing")
    wellbeing = pd.DataFrame([{"Resident":a["name"],"Mood":a["mood"],"Health":a["health"],"Need":a["need"]} for a in agents])
    st.dataframe(wellbeing, use_container_width=True, hide_index=True)
    st.bar_chart(wellbeing.set_index("Resident")[["Mood", "Health"]])
    st.write(f"**Average mood:** {avg_mood}%  ·  **Residents needing attention:** {critical}")

elif page == "Research & Analytics":
    st.markdown("## 📊 Research & Analytics")
    st.write("Current-run metrics for observing the village simulation.")
    st.metric("Simulation steps completed", st.session_state.tick)
    analytics = pd.DataFrame([{"Resident":a["name"],"Mood":a["mood"],"Health":a["health"],"Productivity":a["productivity"],"Wallet":a["wallet"]} for a in agents])
    st.dataframe(analytics, use_container_width=True, hide_index=True)
    st.bar_chart(analytics.set_index("Resident")[["Mood", "Health", "Productivity"]])
    st.download_button("Download current simulation data (CSV)", analytics.to_csv(index=False).encode("utf-8"), file_name="oakhaven_simulation_data.csv", mime="text/csv")

else:
    st.markdown("## 📘 Village Intelligence")
    st.write("Reference guide to the local rules governing agent behaviour, economy and wellbeing.")
    st.markdown("### 1. Inventory & production")
    st.markdown("""- **Food:** Farmers add food to their inventory. Cooks use available food to prepare meals.
- **Wood:** Foresters collect wood. Blacksmiths use wood to craft tools.
- **Economy:** Residents hold local token balances and the simulation maintains a public tax pool.""")
    st.markdown("### 2. Resident wellbeing")
    st.markdown("""- **Mood:** Changes with social interaction and daily simulation events.
- **Health:** Changes gradually as simulation steps advance.
- **Productivity:** Varies during simulation steps.
- **Needs:** Each resident has a displayed need such as food or social connection.""")
    st.markdown("### 3. Simulation clock")
    st.markdown("""- Each simulation step represents ten minutes of village time.
- Speed controls advance one, two or five steps per refresh.
- The current weather label is illustrative, not connected to a live weather service.""")
    st.markdown("### 4. Local intelligence")
    st.markdown("""- Resident behaviour is implemented with transparent Python rules.
- The village assistant uses current local simulation metrics and keyword-based responses.
- No Gemini API, external LLM service or API key is required.""")
    st.markdown("### 5. Project scope")
    st.markdown("This version provides a local rule-based multi-agent simulation with dashboard views, resident inspection, heuristic alerts and downloadable current-run analytics. It does not claim independent LLM planning or trained predictive models.")

st.markdown("---")
st.caption("Oakhaven AI · Local multi-agent simulation · Built with Python and Streamlit")
