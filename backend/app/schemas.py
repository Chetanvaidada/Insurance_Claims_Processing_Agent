from typing import Literal

from pydantic import BaseModel, Field


class ExtractedFields(BaseModel):
    policyNumber: str = ""
    policyholderName: str = ""
    effectiveDates: str = ""
    date: str = ""
    time: str = ""
    location: str = ""
    description: str = ""
    claimant: str = ""
    thirdParties: str = ""
    contactDetails: str = ""
    assetType: str = ""
    assetID: str = ""
    estimatedDamage: float | None = None
    claimType: str = ""
    attachments: str = ""
    initialEstimate: float | None = None


class ClaimProcessResponse(BaseModel):
    extractedFields: ExtractedFields
    missingFields: list[str]
    recommendedRoute: Literal[
        "Fast-track",
        "Manual review",
        "Investigation Flag",
        "Specialist Queue",
    ]
    reasoning: str


class GeminiExtractionPayload(BaseModel):
    extractedFields: ExtractedFields = Field(description="Structured FNOL fields from the document.")
