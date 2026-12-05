# OAKHAVEN AI — Autonomous Village Intelligence Simulator

A Streamlit-based simulation of a fictional village. Residents have roles, inventories, mood, health, productivity and token balances. Their behaviour advances through transparent Python simulation rules.

## Features
- Environment dashboard with mood, economy, tax pool and critical-needs indicators
- Village Digital Twin with simulated locations and resident status
- AI Agent Intelligence view explaining resident behaviour
- Conversational AI chat assistant connected to an external language service
- Built-in village-data fallback when chat credentials are not configured
- Village economy and inventory analysis
- Resident wellbeing dashboard and threshold-based alerts
- Research & Analytics with downloadable current-run CSV data
- Resident directory and individual profiles
- Simulation controls: run, pause, advance and reset

## Configure the chat assistant
The chat interface is included in the app. To enable generated conversational replies, add a secret named `CHAT_API_KEY` in Streamlit Community Cloud:

1. Open your app in Streamlit Community Cloud.
2. Open **App settings** and then **Secrets**.
3. Add the following, replacing the placeholder with your private API key:

   ```toml
   CHAT_API_KEY = "paste-your-private-api-key-here"
   ```
4. Save the secrets and restart the app.

Keep the key private. Do not paste it into `app.py`, GitHub, screenshots or public messages. If the key is not configured, the built-in village-data assistant will answer questions using the current simulation metrics.

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set the `CHAT_API_KEY` environment variable if you want generated chat replies.
5. Start the app:
   ```bash
   streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud
1. Upload the project files to a GitHub repository.
2. Connect the repository in Streamlit Community Cloud.
3. Set the main file path to `app.py`.
4. Add the `CHAT_API_KEY` secret as described above and deploy.

## Project scope
Resident behaviour and village simulation are implemented with transparent Python rules. The chat assistant provides natural-language conversation when configured. Dashboard prediction indicators are threshold-based; they are not presented as a trained machine-learning model.
