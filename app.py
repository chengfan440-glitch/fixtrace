"""FixTrace — a local-first maintenance request builder.

Step 1: paste a maintenance note (or load a synthetic example).
Step 2: the local model extracts facts; every quote is checked against
        the original note (Step 2: quote verification).
Step 3: the user edits and confirms the facts, then a fixed template
        builds the repair message. Nothing unconfirmed enters the message.
"""

import json
from pathlib import Path

import streamlit as st

from src.export import build_message
from src.grounding import verify
from src.llm import MODEL, LlmError, extract
from src.storage import clear_records, load_records, save_record

BASE_DIR = Path(__file__).resolve().parent
EXAMPLES_PATH = BASE_DIR / "data" / "examples.json"


def load_examples() -> list[dict]:
    if not EXAMPLES_PATH.exists():
        return []
    return json.loads(EXAMPLES_PATH.read_text(encoding="utf-8"))


def init_state() -> None:
    st.session_state.setdefault("note", "")
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("rows", None)
    st.session_state.setdefault("confirmed", None)
    st.session_state.setdefault("message", "")
    st.session_state.setdefault("saved_id", None)


def main() -> None:
    st.set_page_config(page_title="FixTrace", layout="wide")
    init_state()

    st.title("FixTrace — Local Maintenance Request Builder")
    st.caption(
        "Runs fully on this device with a local model "
        f"({MODEL} via Ollama). No account, no cloud inference. "
        "Demo notes are synthetic."
    )

    # ---- Step 1: input -------------------------------------------------
    st.header("Step 1 — Your maintenance note")
    examples = load_examples()
    example_titles = ["(choose an example)"] + [
        f"{e['title']} (synthetic)" for e in examples
    ]
    choice = st.selectbox("Load a synthetic example", example_titles)
    if choice != "(choose an example)":
        picked = examples[example_titles.index(choice) - 1]
        if st.session_state.get("loaded_example") != picked["id"]:
            st.session_state["note_input"] = picked["note"]
            st.session_state["loaded_example"] = picked["id"]
            st.session_state["result"] = None
            st.session_state["rows"] = None
            st.session_state["confirmed"] = None
            st.session_state["message"] = ""
    note = st.text_area(
        "Paste your maintenance note",
        height=160,
        key="note_input",
    )
    st.session_state["note"] = note

    if st.button("Extract facts with the local model", type="primary"):
        if not note.strip():
            st.error("Please paste a maintenance note first.")
        else:
            with st.spinner("Local model is reading your note..."):
                try:
                    result = extract(note)
                except LlmError as exc:
                    st.error(str(exc))
                    st.session_state["result"] = None
                else:
                    st.session_state["result"] = result
                    st.session_state["rows"] = verify(result, note)
                    st.session_state["confirmed"] = None
                    st.session_state["message"] = ""
                    st.success("Extraction done. Review the facts below.")

    result = st.session_state.get("result")
    if result is None:
        st.info("Paste a note and click Extract to see the local model's result.")
        show_saved_records()
        return

    # ---- Step 2: extraction + quote verification -----------------------
    st.header("Step 2 — Model extraction & quote verification")
    st.subheader(f"Issue type: {result.issue_type}")
    rows = st.session_state["rows"]
    n_ok = sum(1 for r in rows if r["verified"])
    st.write(f"Quotes verified against your note: **{n_ok}/{len(rows)}**")
    for i, row in enumerate(rows):
        badge = "✅ Verified" if row["verified"] else "⚠️ Needs verification"
        with st.expander(f"{row['label']}: {row['detail']} — {badge}"):
            st.write(f"**Quote:** “{row['quote']}”")
            if not row["verified"]:
                st.warning(
                    "This quote was not found in your note. "
                    "It will not enter the final message unless you fix "
                    "and confirm it below."
                )

    if result.missing_info:
        st.subheader("Missing information (not in your note)")
        for item in result.missing_info:
            st.write(f"- {item}")
        st.caption("The model did not invent these details — they are listed as missing.")
    else:
        st.write("No missing information was flagged.")

    # ---- Step 3: user confirmation -------------------------------------
    st.header("Step 3 — Review, confirm, and generate the message")
    st.write(
        "Edit any fact below. Only facts you tick as confirmed will be "
        "used in the message."
    )
    confirmed: list[dict] = []
    for i, row in enumerate(rows):
        col_check, col_label = st.columns([2, 10])
        with col_check:
            keep = st.checkbox(
                "Confirm",
                value=row["verified"],
                key=f"keep_{i}",
                help="Untick to leave this fact out of the message.",
            )
        with col_label:
            label = st.text_input("Label", value=row["label"], key=f"label_{i}")
            detail = st.text_area("Detail", value=row["detail"], key=f"detail_{i}", height=100)
            if not row["verified"]:
                st.warning("⚠️ Needs verification — quote not found in the original note.")
        if keep:
            confirmed.append({"label": label, "detail": detail})

    missing = st.multiselect(
        "Missing details to mention in the message (optional)",
        options=result.missing_info,
        default=[],
    )

    if st.button("Generate message from confirmed facts", type="primary"):
        if not confirmed:
            st.error("Confirm at least one fact before generating the message.")
        else:
            message = build_message(result.issue_type, confirmed, missing)
            st.session_state["message"] = message
            st.session_state["confirmed"] = confirmed
            st.session_state["saved_id"] = None

    message = st.session_state.get("message", "")
    if message:
        st.subheader("Your repair message (editable)")
        edited = st.text_area("Message", value=message, height=320, key="message_edit")
        st.session_state["message"] = edited
        st.download_button(
            "Download as Markdown",
            data=edited,
            file_name="maintenance-request.md",
            mime="text/markdown",
        )
        if st.button("Save record locally"):
            stored = save_record(
                {
                    "issue_type": result.issue_type,
                    "facts": st.session_state["confirmed"],
                    "missing_info": missing,
                    "message": edited,
                }
            )
            st.session_state["saved_id"] = stored["id"]
            st.success(f"Saved locally as record #{stored['id']}.")

    st.divider()
    show_saved_records()


def show_saved_records() -> None:
    """List locally saved records and offer to clear them."""
    st.header("Saved records (this device only)")
    records = load_records()
    if not records:
        st.write("No saved records yet.")
        return
    for rec in records:
        with st.expander(
            f"#{rec['id']} — {rec.get('issue_type', '')} "
            f"({rec.get('created_at', '')[:10]})"
        ):
            st.write(rec.get("message", ""))
    if st.button("Clear all saved records"):
        clear_records()
        st.success("All local records were deleted.")
        st.rerun()


if __name__ == "__main__":
    main()
