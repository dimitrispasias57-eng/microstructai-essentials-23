"""MicroStructAI Essentials on Streamlit Community Cloud."""
from legacy.accepted_beta6.research.product import runtime_profile
runtime_profile.configure()

import base64
from datetime import datetime, timezone
from pathlib import Path
import re
import streamlit as st
from streamlit.components.v1 import declare_component

st.set_page_config(page_title="MicroStructAI Essentials 2.3", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown("""<style>
header[data-testid="stHeader"], [data-testid="stDecoration"] {display:none}
[data-testid="stMainBlockContainer"] {padding:0!important; max-width:none!important}
[data-testid="stVerticalBlock"] {gap:0!important}
iframe[title*="essentials"] {display:block;height:100dvh!important;border:none}
</style>""", unsafe_allow_html=True)

essentials = declare_component("essentials", path=str(Path(__file__).parent / "web"))


def compute(request):
    # Keep samples and the guide independent of the first model load.
    import engine
    mode = request["mode"]
    import analysis
    if mode not in analysis.titles:
        raise ValueError("Choose one tool.")
    limit = {"cell": 1, "movie": 32}.get(mode, 8) * 1048576
    items = request["files"]
    low, high = {"compare": (2,2), "track": (3,100), "movie": (1,2), "camera": (2,40)}.get(mode,(1,1))
    if request.get("config",{}).get("input")=="images":
        if mode=="movie": high,limit=200,8*1048576
        if mode=="track": low,high=1,40
    config=request.get("config",{})
    if config.get("studio"):
        if mode=="compare":low=1
        if mode=="track":low,high,limit=1,100,(32 if config.get("input")=="video" else 8)*1048576
    if not isinstance(items,list) or not low <= len(items) <= high or sum(map(len,items)) > 44800000:
        raise ValueError("Check the number of files.")
    files = []
    for item in items:
        if not isinstance(item, str) or not item or len(item) > 4 * ((limit + 2) // 3):
            raise ValueError("Choose a nonempty file within the upload limit.")
        raw = base64.b64decode(item, validate=True)
        if len(raw) > limit:
            raise ValueError("File exceeds the upload limit.")
        files.append(raw)
    config = request.get("config", {})
    if len(str(config)) > 4096 or sum(map(len,files)) > 32*1048576+5000:
        raise ValueError("Choose a smaller upload.")
    options = {k:config[k] for k in ("profile","diameter","resolved","crop","compact","practice","method","input","polarity","identity","event","onset","fps","scale","positive","trials","presetRate","presetOK") if k in config}
    review = config.get("review")
    if review is not None:
        options["review"] = {k: review[k] for k in ("grade", "code", "inspected", "mask", "source")}
        options["review"]["utc"] = datetime.now(timezone.utc).isoformat()
    if not engine.analysis_lock.acquire(timeout=12):
        raise ValueError("Another analysis is running. Please retry in a moment.")
    try:
        if config.get("studio"):
            import studio
            decision=request.get("decision")
            if decision is not None and (not isinstance(decision,dict) or len(str(decision))>2800000):
                raise ValueError("Invalid review size.")
            return studio.run(mode,files,options,decision)
        return analysis.compute(mode,files,options)
    finally:
        engine.analysis_lock.release()


request = essentials(reply=st.session_state.get("reply"), key="essentials", default=None)
if isinstance(request, dict):
    identifier = request.get("id")
    if "ack" in request and request["ack"] == st.session_state.get("last"):
        if st.session_state.pop("reply", None) is not None:
            st.rerun()
    elif (isinstance(identifier, str) and re.fullmatch(r"[a-f0-9-]{36}", identifier)
          and identifier != st.session_state.get("last")):
        try:
            result = compute(request)
        except ValueError as exc:
            result = {"error": str(exc)[:350]}
        except Exception:
            result = {"error": "Could not read this file. Check its format and dimensions, or try a sample."}
        st.session_state.last = identifier
        st.session_state.reply = {"id": identifier, "result": result}
        st.rerun()
