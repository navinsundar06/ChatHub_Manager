"""
app.py
------
Main Streamlit web UI for ChatHub Manager.
Run this file with: streamlit run app.py
"""

import uuid
import streamlit as st

from src.auth import load_users, verify_password
from src.chat_manager import load_config, load_conversation, save_conversation, send_message
from src.clipboard import add_clip, paste_clip, remove_clip
from src.crypto_utils import mask_key
from src.profile_manager import (
    add_profile,
    get_profile_api_key,
    get_profile_provider,
    get_usage,
    list_profiles,
    record_usage,
    remove_profile,
    rename_profile,
)

# Configure the browser tab title and wide layout.
st.set_page_config(page_title="ChatHub Manager", layout="wide")


def init_session_state() -> None:
    """
    Initializes Streamlit session_state variables on first load.
    - `tabs`: a list of open chat tabs, each with an id, title, profile, and thread_id.
    - `active_tab_id`: the ID of the currently selected chat tab.
    - `clipboard`: the in-app shared clipboard list.
    - `draft_prompt`: text pasted from the clipboard into the chat input box.
    """
    if "tabs" not in st.session_state:
        st.session_state.tabs = []
    if "active_tab_id" not in st.session_state:
        st.session_state.active_tab_id = None
    if "clipboard" not in st.session_state:
        st.session_state.clipboard = []
    if "draft_prompt" not in st.session_state:
        st.session_state.draft_prompt = ""


def create_new_tab(profile_name: str) -> None:
    """
    Opens a new dynamic chat tab for the given profile and makes it active.
    """
    tab_id = str(uuid.uuid4())[:8]
    tab_number = len(st.session_state.tabs) + 1
    new_tab = {
        "id": tab_id,
        "title": f"{profile_name} #{tab_number}",
        "profile": profile_name,
        "thread_id": f"thread_{tab_id}",
    }
    st.session_state.tabs.append(new_tab)
    st.session_state.active_tab_id = tab_id


def require_login() -> None:
    """
    Displays a simple username/password login screen if the user is not
    authenticated yet. Stops the app until a valid team login is entered.
    """
    if st.session_state.get("authenticated"):
        return

    st.title("ChatHub Manager — Team Login")
    users = load_users()
    if not users:
        st.error(
            "No team users are configured. Set `CHATHUB_USERS_JSON` or `[users]` "
            "in Streamlit Secrets before deploying."
        )
        st.stop()

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if submitted:
        stored_hash = users.get(username.strip(), "")
        if stored_hash and verify_password(password, stored_hash):
            st.session_state.authenticated = True
            st.session_state.current_user = username.strip()
            st.rerun()
        else:
            st.error("Invalid username or password.")

    st.stop()


def main() -> None:
    init_session_state()
    require_login()

    st.title("ChatHub Manager")
    config = load_config()
    st.caption(f"Active model: `{config.get('model', 'gpt-4o-mini')}`")

    # ------------------------------------------------------------------
    # SIDEBAR: Profile Management & Usage Stats
    # ------------------------------------------------------------------
    with st.sidebar:
        st.header("Profiles")

        try:
            profiles = list_profiles()
        except Exception as exc:
            st.error(f"Could not load profiles: {exc}")
            profiles = []

        # Show existing profiles with masked keys and usage stats.
        if profiles:
            for prof in profiles:
                usage = get_usage(prof)
                provider = get_profile_provider(prof)
                try:
                    raw_key = get_profile_api_key(prof)
                    masked = mask_key(raw_key)
                except ValueError:
                    masked = "(key locked)"

                with st.expander(f"{prof} ({provider})"):
                    st.write(f"Key: `{masked}`")
                    st.write(f"Requests: **{usage['requests']}** | Approx. tokens: **{usage['tokens']}**")
                    if st.button("Open New Chat Tab", key=f"open_{prof}"):
                        create_new_tab(prof)
                        st.rerun()
        else:
            st.info("No profiles yet. Add one below to get started.")

        st.divider()

        # Add a new profile.
        with st.expander("Add Profile"):
            new_name = st.text_input("Profile name (e.g., Work, Personal)")
            new_key = st.text_input("API key", type="password")
            new_provider = st.selectbox(
                "Provider preset (optional)",
                options=["openai", "ollama", "groq", "gemini"],
                index=0,
            )
            if st.button("Add Profile"):
                try:
                    add_profile(new_name, new_key, provider=new_provider)
                    st.success(f"Profile '{new_name}' added!")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        # Rename or remove an existing profile.
        if profiles:
            with st.expander("Rename / Remove Profile"):
                target_prof = st.selectbox("Select profile", profiles, key="manage_prof")
                rename_to = st.text_input("New name", key="rename_input")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Rename"):
                        try:
                            rename_profile(target_prof, rename_to)
                            # Update any open tabs that used the old profile name.
                            for tab in st.session_state.tabs:
                                if tab["profile"] == target_prof:
                                    tab["profile"] = rename_to.strip()
                            st.success("Renamed!")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
                with col2:
                    if st.button("Remove", type="primary"):
                        try:
                            remove_profile(target_prof)
                            st.session_state.tabs = [
                                t for t in st.session_state.tabs if t["profile"] != target_prof
                            ]
                            st.success("Removed!")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))

    # ------------------------------------------------------------------
    # MAIN AREA: Dynamic Chat Tabs (left) + Shared Clipboard (right)
    # ------------------------------------------------------------------
    chat_col, clip_col = st.columns([2, 1])

    with chat_col:
        st.subheader("Chat Threads")

        # If no tabs are open yet, let the user open one for the first profile.
        if not st.session_state.tabs:
            if profiles:
                if st.button(f"Start a chat with {profiles[0]}"):
                    create_new_tab(profiles[0])
                    st.rerun()
            else:
                st.info("Add a profile in the sidebar first.")
        else:
            # Dynamic tab switcher using st.selectbox (handles any number of open tabs).
            tab_titles = {t["id"]: t["title"] for t in st.session_state.tabs}
            tab_ids = list(tab_titles.keys())
            if st.session_state.active_tab_id not in tab_ids:
                st.session_state.active_tab_id = tab_ids[0]

            selected_id = st.selectbox(
                "Switch Chat Tab",
                options=tab_ids,
                format_func=lambda tid: tab_titles[tid],
                index=tab_ids.index(st.session_state.active_tab_id),
            )
            st.session_state.active_tab_id = selected_id
            active_tab = next(t for t in st.session_state.tabs if t["id"] == selected_id)

            # Close tab button.
            if st.button("Close This Tab"):
                st.session_state.tabs = [t for t in st.session_state.tabs if t["id"] != selected_id]
                st.session_state.active_tab_id = None
                st.rerun()

            # Load and display conversation history for the active tab.
            prof_name = active_tab["profile"]
            thread_id = active_tab["thread_id"]
            messages = load_conversation(prof_name, thread_id)

            for idx, msg in enumerate(messages):
                with st.chat_message(msg["role"]):
                    st.write(msg["content"])
                    if msg["role"] == "assistant":
                        if st.button("Copy to In-App Clipboard", key=f"copy_{selected_id}_{idx}"):
                            add_clip(st.session_state.clipboard, msg["content"], prof_name)
                            st.toast("Copied to shared clipboard!")

            # Input area: supports pasting from the in-app clipboard.
            user_input = st.text_area(
                "Your message",
                value=st.session_state.draft_prompt,
                key=f"input_{selected_id}",
                height=100,
            )
            if st.button("Send", type="primary"):
                if not user_input.strip():
                    st.warning("Please enter a message.")
                else:
                    st.session_state.draft_prompt = ""
                    messages.append({"role": "user", "content": user_input.strip()})
                    try:
                        api_key = get_profile_api_key(prof_name)
                        reply, tokens = send_message(prof_name, api_key, messages)
                        messages.append({"role": "assistant", "content": reply})
                        save_conversation(prof_name, messages, thread_id)
                        record_usage(prof_name, tokens)
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    # ------------------------------------------------------------------
    # SHARED CLIPBOARD PANEL
    # ------------------------------------------------------------------
    with clip_col:
        st.subheader("Shared Clipboard")
        if not st.session_state.clipboard:
            st.info("No clips yet. Click 'Copy to In-App Clipboard' on any AI reply.")
        else:
            for idx, item in enumerate(st.session_state.clipboard):
                with st.container(border=True):
                    st.caption(f"From **{item['source_profile']}** at {item['created_at']}")
                    # st.code includes Streamlit's built-in "Copy to system clipboard" button.
                    st.code(item["text"], language=None)
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Paste to Active Chat", key=f"paste_{idx}"):
                            st.session_state.draft_prompt = paste_clip(st.session_state.clipboard, idx)
                            st.rerun()
                    with c2:
                        if st.button("Remove", key=f"rem_{idx}"):
                            remove_clip(st.session_state.clipboard, idx)
                            st.rerun()


if __name__ == "__main__":
    main()
