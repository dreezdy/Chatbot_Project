"""Chatbot Project."""
import os
import uuid
import streamlit as st
from src import database as db
from src.llm import stream_reply

st.set_page_config(page_title="ErikodxAI", layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"] {min-width: 260px;}
.block-container {max-width: 900px; padding-top: 1.5rem; padding-bottom: 4rem;}
[data-testid="stSidebar"] {background: #101827;}
[data-testid="stSidebar"] * {color: #f1f5f9;}
[data-testid="stSidebar"] button {border-radius: 9px;}
[data-testid="stChatMessage"] {border-radius: 14px; margin-bottom: .6rem;}
h1 {letter-spacing: -.04em;}
</style>""", unsafe_allow_html=True)

DB_PATH = os.getenv("DB_PATH", "data/chats.db")
BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
db.init_db(DB_PATH)

# Educational local app: the browser session ID is NOT secure authentication.
if "owner" not in st.session_state:
    st.session_state.owner = str(uuid.uuid4())
if "chat_id" not in st.session_state:
    st.session_state.chat_id = None

owner = st.session_state.owner
with st.sidebar:
    st.title("ErikodxAI")
    if st.button("+ New Chat", use_container_width=True, type="primary"):
        st.session_state.chat_id = None 
        st.rerun()
    st.markdown("### Chat History")
    for chat in db.list_chats(DB_PATH, owner):
        if st.button(chat["title"][:35], key=f"chat_" + chat['id'], use_container_width=True):
            st.session_state.chat_id = chat["id"]
            st.rerun()


chat_id = st.session_state.chat_id
if chat_id and not db.chat_exists(DB_PATH, owner, chat_id):
    chat_id = None
    st.session_state.chat_id = None

st.title("ErikodxAI")
if chat_id:
    col1, col2 = st.columns([5, 1])
    with col1:
        new_title = st.text_input("Conversation Title", value=next(
            (c["title"] for c in db.list_chats(DB_PATH, owner) if c["id"] == chat_id), "New conversation"),
            label_visibility="collapsed")
        if st.button("Rename", key="rename"):
            db.rename_chat(DB_PATH, owner, chat_id, new_title)
            st.rerun()
    with col2:
        if st.button(use_container_width= True):
            db.delete_chat(DB_PATH, owner, chat_id)
            st.session_state.chat_id = None
            st.rerun()

history = db.messages(DB_PATH, owner, chat_id) if chat_id else []
for message in history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Message ErikodxAI...")
if prompt:
    if not chat_id:
        chat_id = db.new_chat(DB_PATH, owner, prompt[:50].strip() or "NEW CONVERSATION")
        st.session_state.chat_id = chat_id
    db.add_message(DB_PATH, owner, chat_id, "user", prompt)
    history = db.messages(DB_PATH, owner, chat_id)
    with st.chat_message("user", avatar=":material/person"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar=":material/support_agent:"):
        try:
            # Streamlit renders tokens as the model generates them
            response = st.write_stream(stream_reply(BASE_URL, DEFAULT_MODEL, history[-20:], 0.4))
            if not isinstance(response, str)or not response.strip():
                st.warning("The model returned an empty response. Try again.")
            else:
                db.add_message(DB_PATH, owner, chat_id, "assistant", response)
        except Exception as exc:
            st.error(f"Ollama request failed: {exc}. Ensure Ollama is running and the model is downloaded.")