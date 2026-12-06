import json
from datetime import datetime
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="CineMind Voice Director",
    page_icon="🎬",
    layout="wide"
)

# Session state for live production board
for key in ["script_breakdowns", "shot_lists", "continuity_logs", "agent_logs"]:
    if key not in st.session_state:
        st.session_state[key] = []


# --- AGENTIC WORKFLOW TOOLS ---
def create_script_breakdown(
    scene_number: str,
    location: str,
    time_of_day: str,
    characters: list[str],
    props: list[str],
    lighting_mood: str,
) -> str:
    """Extracts and logs a structured script breakdown for a film scene."""
    entry = {
        "scene": scene_number,
        "location": location,
        "time": time_of_day,
        "characters": characters,
        "props": props,
        "lighting": lighting_mood,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    }
    st.session_state.script_breakdowns.append(entry)
    return json.dumps({"status": "success", "scene": scene_number})


def generate_shot_list(scene_number: str, shots: list[dict]) -> str:
    """Generates and logs a camera shot list for a scene."""
    entry = {
        "scene": scene_number,
        "shots": shots,
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    }
    st.session_state.shot_lists.append(entry)
    return json.dumps({"status": "success", "shots_count": len(shots)})


def log_continuity_and_ops(
    scene_number: str,
    category: str,
    note: str,
    assigned_department: str,
) -> str:
    """Logs a continuity detail or production-operations task."""
    entry = {
        "scene": scene_number,
        "category": category,
        "note": note,
        "department": assigned_department,
        "status": "Active",
        "timestamp": datetime.now().strftime("%H:%M:%S"),
    }
    st.session_state.continuity_logs.append(entry)
    return json.dumps({"status": "success", "department": assigned_department})


# Load Gemini API Key from Streamlit Secrets (no sidebar input box)
api_key = st.secrets.get("GEMINI_API_KEY", "")


# --- SIDEBAR ---
with st.sidebar:
    st.title("🎬 CineMind AI")
    st.caption("Voice-Driven Film Production & Ops Copilot")

    st.divider()
    st.subheader("🎙️ Sample Command")
    st.info(
        "\"Scene 4 takes place at a rainy midnight train station with Arjun and Meera. "
        "Props: vintage suitcase, umbrella, pocket watch. Low-key neon lighting. "
        "Generate 3 camera shots and log a continuity note for Wardrobe that Arjun's left shoulder stays wet.\""
    )

    if st.button("🗑️ Clear Board"):
        for key in ["script_breakdowns", "shot_lists", "continuity_logs", "agent_logs"]:
            st.session_state[key] = []
        st.rerun()


# --- MAIN UI ---
st.title("🎬 CineMind Voice Director")
st.markdown("Hands-free **Voice-Driven Agentic Workflow Automation** for film production & editing ops.")

if not api_key:
    st.error("`GEMINI_API_KEY` is not configured in Streamlit Secrets. Add it under Manage app -> Settings -> Secrets.")

col_left, col_right = st.columns([1, 1.35], gap="large")

with col_left:
    st.subheader("1. Voice or Text Command")
    audio_value = st.audio_input("Record voice command")
    text_command = st.text_area(
        "Or type command",
        placeholder="e.g., Break down Scene 7 in a courtroom at noon and create 3 shots..."
    )

    if st.button("🚀 Run Agentic Workflow", type="primary", use_container_width=True):
        if not api_key:
            st.error("Please configure GEMINI_API_KEY in Streamlit Secrets first.")
        elif not audio_value and not text_command.strip():
            st.warning("Please record a voice command or enter text.")
        else:
            with st.spinner("CineMind Agent is executing production tools..."):
                try:
                    client = genai.Client(api_key=api_key)
                    system_instruction = (
                        "You are CineMind Voice Director, an autonomous First AD and production-operations copilot. "
                        "Call all relevant tools (create_script_breakdown, generate_shot_list, log_continuity_and_ops) "
                        "based on the director's voice or text instruction, then provide a concise set-ready summary."
                    )

                    contents = []
                    if audio_value:
                        contents.append(
                            types.Part.from_bytes(
                                data=audio_value.read(),
                                mime_type="audio/wav",
                            )
                        )
                        contents.append("Listen to this director voice command and execute the required workflows.")
                    if text_command.strip():
                        contents.append(text_command.strip())

                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=contents,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            tools=[create_script_breakdown, generate_shot_list, log_continuity_and_ops],
                            temperature=0.2,
                        ),
                    )

                    st.session_state.agent_logs.insert(0, {
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "reply": response.text or "Workflow tools executed."
                    })
                    st.success("Workflow completed!")
                except Exception as e:
                    st.error(f"Error: {e}")

    if st.session_state.agent_logs:
        st.subheader("🤖 Agent Response")
        for log in st.session_state.agent_logs[:3]:
            with st.chat_message("assistant", avatar="🎬"):
                st.caption(f"Time: {log['time']}")
                st.write(log["reply"])

with col_right:
    st.subheader("2. Live Production Operations Board")
    tab1, tab2, tab3 = st.tabs([
        f"📋 Script Breakdown ({len(st.session_state.script_breakdowns)})",
        f"🎥 Shot Lists ({len(st.session_state.shot_lists)})",
        f"⚠️ Continuity & Ops ({len(st.session_state.continuity_logs)})"
    ])

    with tab1:
        if not st.session_state.script_breakdowns:
            st.info("No script breakdowns yet.")
        for item in reversed(st.session_state.script_breakdowns):
            with st.expander(f"Scene {item['scene']} — {item['location']} ({item['time']})", expanded=True):
                st.write(f"**Time of Day:** {item['time']}")
                st.write(f"**Characters:** {', '.join(item['characters'])}")
                st.write(f"**Props:** {', '.join(item['props'])}")
                st.write(f"**Lighting & Mood:** {item['lighting']}")

    with tab2:
        if not st.session_state.shot_lists:
            st.info("No shot lists yet.")
        for sl in reversed(st.session_state.shot_lists):
            with st.expander(f"Shot List — Scene {sl['scene']} ({sl['timestamp']})", expanded=True):
                st.table(sl["shots"])

    with tab3:
        if not st.session_state.continuity_logs:
            st.info("No continuity or ops notes yet.")
        for clog in reversed(st.session_state.continuity_logs):
            st.warning(
                f"**Scene {clog['scene']} | {clog['department']}** ({clog['category']}): {clog['note']}"
            )
