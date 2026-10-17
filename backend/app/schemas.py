import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator
from tonsdk.utils import Address, InvalidAddressError

from app.models import CommitmentStatus, PayoutDestinationType


class CommitmentCreateSchema(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    verification_instruction: str = Field(min_length=3, max_length=2000)
    deposit_stars: int = Field(ge=1, le=100000)
    deadline_at: datetime
    payout_destination_type: PayoutDestinationType = PayoutDestinationType.PLATFORM
    payout_destination_label: str | None = Field(default=None, max_length=255)
    payout_destination_address: str | None = Field(default=None, max_length=255)

    @field_validator("deadline_at")
    @classmethod
    def deadline_must_be_future(cls, v: datetime) -> datetime:
        # comparison happens in the router with tz-aware "now"; keep validator light here
        return v

    @model_validator(mode="after")
    def validate_destination(self) -> "CommitmentCreateSchema":
        if self.payout_destination_type == PayoutDestinationType.PLATFORM:
            return self
        if not self.payout_destination_address:
            raise ValueError("payout_destination_address is required for CHARITY/CUSTOM")
        try:
            Address(self.payout_destination_address)
        except (InvalidAddressError, ValueError) as exc:
            raise ValueError(f"Invalid TON address: {exc}") from exc
        return self


class CommitmentOut(BaseModel):
    id: uuid.UUID
    title: str
    verification_instruction: str
    deposit_stars: int
    deadline_at: datetime
    status: CommitmentStatus
    ai_verdict: dict | None = None
    payout_destination_type: PayoutDestinationType
    payout_destination_label: str | None = None

    class Config:
        from_attributes = True


class CommitmentCreateResponse(BaseModel):
    invoice_link: str
    commitment_id: uuid.UUID
