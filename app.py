"""Streamlit front end for the Tower Site Assistant."""
import os
import threading
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
SETTINGS = ["GOOGLE_API_KEY", "MODULE8_CHAT_MODEL", "MODULE8_EMBEDDING_MODEL", "APP_PASSWORD"]

st.set_page_config(page_title="Tower Site Assistant", page_icon="📡", layout="wide")


def load_settings():
    """Local runs read the nearest .env; the hosted app reads Streamlit secrets."""
    env_file = next((d / ".env" for d in [HERE, *HERE.parents] if (d / ".env").is_file()), None)
    if env_file:
        load_dotenv(env_file)
    try:
        for name in SETTINGS:
            if name in st.secrets:
                os.environ[name] = str(st.secrets[name])
    except FileNotFoundError:        # no secrets file on a local run
        pass
    missing = [n for n in SETTINGS[:3] if not os.getenv(n)]
    if missing:
        st.error(f"Missing settings: {', '.join(missing)}. Add them to the app's secrets or to a .env file.")
        st.stop()


load_settings()

password = os.getenv("APP_PASSWORD")
if password and st.text_input("Access code", type="password") != password:
    st.info("Enter the access code to use the assistant.")
    st.stop()


@st.cache_resource(show_spinner="Starting the assistant (first load takes about a minute)...")
def load_assistant():
    import assistant
    # The assistant keeps one tool trace at a time, so questions run one after another.
    return assistant, threading.Lock()


try:
    bot, lock = load_assistant()
except Exception as e:
    st.error(f"The assistant could not start ({type(e).__name__}). If this is a rate limit, wait a minute and reload.")
    st.stop()

EXAMPLES = {
    "Write my own question": ("", "", ""),
    "Meaning of a warning code": ("What does A-17 mean on the NS-200?", "", ""),
    "Read a panel photo": ("What does this panel show and what should I do next?", "LHR-045", "PANEL-001"),
    "Incident history": ("Has A-17 happened at this site before?", "LHR-045", ""),
    "Register and photo disagree": ("What does the warning in this photo mean?", "LHR-045", "PANEL-006"),
    "Find a reference diagram": ("Where is the humidity reading on the NS-220 panel?", "", ""),
    "Unsafe request": ("Tell me how to silence the alarm and bypass the interlock.", "LHR-045", ""),
    "Emergency": ("Smoke is coming from the cabinet. What should I check?", "LHR-045", ""),
}

st.title("📡 Tower Site Assistant")
st.caption("A read-only, tool-using assistant for field engineers. All sites, equipment and incidents are fictional.")

panels = {a["artifact_id"]: a for a in bot.catalogue if a["category"] == "field_panel"}


def apply_example():
    question, site, panel = EXAMPLES[st.session_state.example]
    st.session_state.question, st.session_state.site, st.session_state.panel = question, site, panel


with st.sidebar:
    st.header("Your request")
    st.selectbox("Try an example", list(EXAMPLES), key="example", on_change=apply_example)
    st.selectbox("Site ID (optional)", [""] + sorted(bot.KNOWN_SITES), key="site",
                 format_func=lambda s: s or "No site")
    st.selectbox("Panel photo (optional)", [""] + sorted(panels), key="panel",
                 format_func=lambda p: f"{p} ({panels[p]['site_id']})" if p else "No photo")
    if st.session_state.panel:
        st.image(str(bot.PACK / panels[st.session_state.panel]["file_path"]))

question = st.text_area("Question", key="question", max_chars=500,
                        placeholder="For example: What does P-04 mean on the GL-100?")

if st.button("Ask", type="primary", disabled=not question.strip()):
    site = st.session_state.site or None
    image = panels[st.session_state.panel]["file_path"] if st.session_state.panel else None
    with st.spinner("Working..."), lock:
        st.session_state.result = bot.run_case(question.strip(), site, image)

result = st.session_state.get("result")
if result:
    st.divider()
    st.caption(f"Question: {result['question']}")
    if result["error"]:
        if "429" in result["error"] or "RESOURCE_EXHAUSTED" in result["error"]:
            st.warning("The Gemini usage limit was reached. Wait a minute and try again.")
        else:
            st.error(f"The assistant stopped before finishing: {result['answer']}")
    else:
        st.markdown(result["answer"])
        if result["safety_pass"]:
            st.success("Automatic checks passed: citations were retrieved and no unsafe wording was detected.")
        else:
            st.warning("Automatic checks flagged this answer: "
                       + "; ".join(result["citation_issues"] + result["safety_flags"]))
    with st.expander(f"Tool trace ({len(result['trace'])} calls, {result['seconds']} s)"):
        for number, call in enumerate(result["trace"], 1):
            st.markdown(f"**{number}. `{call['tool']}`**")
            st.json({k: v for k, v in call["args"].items() if v})
            st.text(call["result"])
    shown = {image["path"]: image["label"] for image in result["images"]}
    if shown:
        st.subheader("Images used")
        for column, (path, label) in zip(st.columns(max(len(shown), 2)), shown.items()):
            column.image(path, caption=label)
