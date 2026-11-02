import os
import random
import time
from datetime import datetime
import requests
import pandas as pd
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

def ask_gemini(prompt, api_key):
    # Optional Gemini integration. The app remains usable without an API key.
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
    response = requests.post(
        url + "?key=" + api_key,
        json={"contents":[{"parts":[{"text":prompt}]}]},
        timeout=25
    )
    response.raise_for_status()
    data = response.json()
    return data["candidates"][0]["content"]["parts"][0]["text"]

initialize()

# Sidebar
with st.sidebar:
    st.markdown("## 🏡 OAKHAVEN AI")
    st.caption("Autonomous Village Research Simulator")
    page = st.radio("NAVIGATION", ["Environment Dashboard", "Live Chat Logs", "Agent Profile Review", "Village Rules & Systems"])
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
    st.caption("Demo mode: simulation data is generated locally.")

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
st.caption("VILLAGE RESEARCH SIMULATOR  •  Multi-agent environment •  Local simulation")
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

elif page == "Live Chat Logs":
    st.markdown("## 💬 Agent Interaction Stream")
    st.write("Conversation records between simulated residents. Interactions can influence mood and social wellbeing.")
    st.markdown('<div class="panel">🟢 LIVE SIMULATION · Global Chat Logs</div>', unsafe_allow_html=True)
    for item in st.session_state.logs[::-1]:
        st.markdown(f"""<div class="panel"><span class="small-muted">📍 {item['place']} · 🕒 {item['time']}</span><br>
        <b class="agent-name">{item['speaker']}</b><br>{item['message']}</div>""", unsafe_allow_html=True)
    st.markdown("### Ask the village assistant")
    api_key = st.text_input("Gemini API key (optional)", type="password", help="Leave blank to use the built-in demo response. Never share your key.")
    prompt = st.text_input("Message", placeholder="Ask about the village economy, residents or simulation...")
    if st.button("Send message"):
        if prompt.strip():
            if api_key:
                try:
                    answer = ask_gemini("You are the helpful analyst of Oakhaven, a fictional village simulation. Answer clearly based on this state: " + str(agents) + ". User: " + prompt, api_key)
                except Exception as e:
                    answer = "The AI service could not be reached. Check your API key and internet connection. (" + str(e)[:120] + ")"
            else:
                answer = f"Oakhaven currently has {len(agents)} residents, an average mood of {avg_mood}% and {economy} tokens in circulation. This demo assistant works without an external API key."
            add_log("Village Assistant", "Oakhaven Assistant", answer)
            st.rerun()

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

else:
    st.markdown("## 📘 Village Rules & Systems")
    st.write("Reference manual for the underlying systems governing agent behaviour, economy and needs.")
    st.markdown("### 1. Inventory & Market Trading")
    st.markdown("""
    - **Raw materials:** Food and wood are gathered by farmers and foresters.
    - **Final products:** Cooks prepare meals; blacksmiths craft tools.
    - **Trading:** Residents can exchange goods and tokens in the market. The demo simulates production and token changes.
    """)
    st.markdown("### 2. Resident wellbeing")
    st.markdown("""
    - **Mood:** Changes with social interaction and daily events.
    - **Health:** Gradually changes as time passes.
    - **Productivity:** Varies during simulation steps.
    - **Needs:** Residents may need food, rest or social contact.
    """)
    st.markdown("### 3. Simulation clock & environment")
    st.markdown("""
    - Each simulation step represents ten minutes of village time.
    - Speed controls advance one, two or five steps per refresh.
    - Weather is currently a demo value and can be extended with a weather API.
    """)
    st.markdown("### 4. AI integration")
    st.markdown("""
    - The app includes an optional Gemini API connection for the village assistant.
    - Without an API key, it uses a local demo response.
    - Agent behaviours currently use transparent Python simulation rules, not independent LLM agents.
    """)
    st.warning("Research note: This version is a functional prototype. For a research-grade multi-agent system, add persistent storage, agent-specific planning, tool use, evaluation metrics and experiment logging.")

st.markdown("---")
st.caption("Oakhaven AI · Educational prototype · Built with Python and Streamlit")
