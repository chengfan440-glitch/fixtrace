"""Pydantic schemas for FixTrace structured extraction output."""

from pydantic import BaseModel, Field


class ExtractedFact(BaseModel):
    """One fact stated in the renter's note, with a quote from the note."""

    label: str = Field(description="Short name of the fact, e.g. 'Location'.")
    detail: str = Field(description="The fact itself, in the renter's own terms.")
    quote: str = Field(description="Exact substring copied from the original note.")


class ExtractionResult(BaseModel):
    """Structured result returned by the local model for one note."""

    issue_type: str = Field(
        description="Issue category, e.g. 'Water leak', 'Heating failure'."
    )
    facts: list[ExtractedFact] = Field(
        default_factory=list, description="Facts explicitly stated in the note."
    )
    missing_info: list[str] = Field(
        default_factory=list,
        description="Useful details the note does NOT mention (dates, locations, ...).",
    )
