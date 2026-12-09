# ChatHub Manager

A simple local web app built with Python and Streamlit that lets a team manage multiple ChatGPT-style profiles, open multiple chat threads at once, and share responses through a central clipboard.

## Setup Steps (for beginners)

### 1. Install Python
Download and install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). During installation on Windows, check **"Add Python to PATH"**.

### 2. Install Requirements
Open a terminal in the `ChatHub_Manager` folder and run:
```bash
pip install -r requirements.txt
```
*(Note: `pytest` is included in `requirements.txt` and is only needed if you want to run the automated tests.)*

### 3. Set Your Encryption Key
ChatHub Manager encrypts all API keys on disk using the `CHATHUB_ENCRYPTION_KEY` environment variable.

Generate a new key by running:
```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Then set it in your terminal before starting the app:
- **Windows (PowerShell):**
  ```powershell
  $env:CHATHUB_ENCRYPTION_KEY="paste-your-generated-key-here"
  ```
- **Mac / Linux:**
  ```bash
  export CHATHUB_ENCRYPTION_KEY="paste-your-generated-key-here"
  ```

### 4. Run the App
```bash
streamlit run app.py
```
Your browser will open automatically to `http://localhost:8501`.

---

## Using a free or local provider

1. Choose a provider from `provider_presets` in `config.json` (such as `ollama`, `groq`, or `gemini`).
2. Copy its `base_url` and `suggested_model` into the top-level `base_url` and `model` fields in `config.json`.
3. Enter the provider's API key in the profile form (for Ollama, any text works, e.g. `local`).

> **Warning:** Free tiers can use your prompts to improve their models, so do not send client or company data through them without approval. Ollama runs on your own computer and does not send data out.

---

## How it works (in plain English)

- **Profiles & Security (`src/crypto_utils.py`, `src/profile_manager.py`)**: Each profile gets its own folder in `data/profiles/<name>/` for chat history (`*.json`), usage counts (`usage.json`), and provider preset (`profile.json`). API keys are encrypted together in `data/keys.enc` using your `CHATHUB_ENCRYPTION_KEY` environment variable, and only the last 4 characters are shown in the UI.
- **Chat & Providers (`src/chat_manager.py`)**: Conversations are saved as JSON files. When you send a message, the app calls the official `openai` Python SDK using the model and optional `base_url` from `config.json`, and translates technical errors into plain-language messages.
- **Shared Clipboard (`src/clipboard.py`)**: Lets you copy any AI reply into an in-app clipboard and paste it into any other tab or profile with one click, or copy it to your system clipboard.
- **Audit Log (`src/audit_logger.py`)**: Records actions (like adding a profile or sending a message) in `data/activity.log` without ever logging message content or API keys.

---

## What you need to provide before first run

1. **`CHATHUB_ENCRYPTION_KEY`**: A Fernet key generated in Step 3 above.
2. **API Key(s)**: At least one OpenAI API key (or a key for Groq/Gemini, or any text if using local Ollama).
3. **Model Choice**: The default in `config.json` is `gpt-4o-mini` (you can change it anytime).

---

## Deploying to Streamlit Community Cloud

1. **Verify `requirements.txt`**: Confirm `requirements.txt` includes `streamlit`, `openai`, and `cryptography` (already included).
2. **Generate salted password hashes** for your team members by running:
   ```bash
   python -c "from src.auth import hash_password; print(hash_password('your-team-password'))"
   ```
3. **Push your repository to GitHub** (`.gitignore` already excludes `data/`, `.env`, and `.streamlit/secrets.toml`).
4. **Create a new app** on [share.streamlit.io](https://share.streamlit.io/), select your repository, and set the main file path to `app.py`.
5. **Add your secrets** in the Streamlit Cloud app's **Settings -> Secrets** panel:
   ```toml
   CHATHUB_ENCRYPTION_KEY = "paste-your-fernet-key-here"

   [users]
   alice = "paste-salted-hash-for-alice"
   ```
6. **Deploy**: Click **Deploy** and share the app URL with your team.
