from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import List, Literal
from uuid import UUID

class Macros(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)
    protein: str
    carbs: str
    fat: str

class FoodEstimate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_to_lower=True)
    name: str = Field(min_length=1, max_length=100)
    glycemicImpact: Literal["low", "medium", "high", "unknown"] = "unknown"

    @field_validator("glycemicImpact", mode="before")
    @classmethod
    def normalize_impact(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class MealAnalysis(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)
    foods: list[FoodEstimate] = Field(default_factory=list)
    macros: Macros
    glycemicImpact: Literal["low", "medium", "high"]
    predictedSpike: str
    suggestions: List[str]

    @field_validator("glycemicImpact", mode="before")
    @classmethod
    def normalize_impact(cls, value):
        return value.strip().lower() if isinstance(value, str) else value

class MealLog(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    userId: UUID
    mealText: str = Field(min_length=1)
    mealType: str | None = None

class User(BaseModel):
    email: str
    displayName: str = None

class SuggestionRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    request: str = Field(min_length=1, max_length=500)


class MealSuggestion(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    mealType: Literal["Breakfast", "Lunch", "Dinner", "Snack"]
    meal: str = Field(min_length=1, max_length=500)
    preparation: str = Field(min_length=1, max_length=800)
    reason: str = Field(min_length=1, max_length=500)
