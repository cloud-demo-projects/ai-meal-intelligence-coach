from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator, model_validator


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid")
    value: Decimal = Field(gt=0, decimal_places=2, max_digits=10)
    unit: Literal["mg/dL", "mmol/L"]
    context: Literal["fasting", "pre-meal", "post-meal", "other"]
    recordedAt: AwareDatetime
    mealId: UUID | None = None

    @field_validator("recordedAt")
    @classmethod
    def check_time(cls, value):
        if value > datetime.now(timezone.utc):
            raise ValueError("Reading time must not be in the future")
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def check_meal(self):
        if self.mealId and self.context not in ("pre-meal", "post-meal"):
            raise ValueError("Only pre-meal and post-meal readings can link to meals")
        return self

    def to_record(self, user_id):
        return {
            "user_id": user_id,
            "meal_id": str(self.mealId) if self.mealId else None,
            "value": float(self.value * (18 if self.unit == "mmol/L" else 1)),
            "context": self.context,
            "recorded_at": self.recordedAt.isoformat(),
        }
