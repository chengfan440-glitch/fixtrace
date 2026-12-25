"""Build the final repair message from user-confirmed facts only.

The message is assembled by a fixed Python template, never by the model,
so nothing unconfirmed can slip into it.
"""


def build_message(issue_type: str, facts: list[dict], missing_info: list[str]) -> str:
    """Render a polite repair request in Markdown from confirmed facts."""
    lines = [f"# Maintenance Request — {issue_type}", ""]
    lines.append("Hello,")
    lines.append("")
    lines.append("I would like to report the following maintenance issue:")
    lines.append("")
    for fact in facts:
        lines.append(f"- **{fact['label']}**: {fact['detail']}")
    if missing_info:
        lines.append("")
        lines.append("Information I still need to provide:")
        for item in missing_info:
            lines.append(f"- {item}")
    lines.append("")
    lines.append(
        "Could you please let me know the next steps and an estimated "
        "time for the repair? Thank you very much."
    )
    lines.append("")
    lines.append("Best regards,")
    return "\n".join(lines)
