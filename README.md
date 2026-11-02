# Oakhaven AI — Village Research Simulator

A Streamlit-based educational prototype of a virtual village with simulated residents, an economy, wellbeing indicators and interaction logs.

## Features
- Environment dashboard with village mood, economy, tax pool and critical-needs indicators
- Resident directory and individual agent profiles
- Simulated production, inventory, mood, health and productivity changes
- Live interaction log between residents
- Village rules and systems documentation
- Optional Gemini API-powered village assistant
- Works without an API key in local demo mode

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this project folder.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Start the app:
   ```bash
   streamlit run app.py
   ```

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository and upload all files in this folder.
2. Open Streamlit Community Cloud and connect the repository.
3. Set the main file path to `app.py`.
4. Deploy.

## Optional Gemini API
The Live Chat Logs page accepts a Gemini API key in a password field. The key is used only for that request and is not saved by this app. For a public deployment, do not hard-code API keys in source files. Use Streamlit Secrets for private deployments.

Example `.streamlit/secrets.toml` (do not commit this file):
```toml
GEMINI_API_KEY = "your-key-here"
```

## Important project scope
This is a working prototype with rule-based simulated residents. The optional Gemini integration powers the village assistant, but the residents are not yet independent LLM-driven agents. Describe it accurately in a project report. You can extend it with a database, independent agent planning, market-clearing logic, experiment comparison and automated evaluation.

## Project structure
```text
oakhaven_ai_project/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .streamlit/
    └── secrets.toml.example
```
