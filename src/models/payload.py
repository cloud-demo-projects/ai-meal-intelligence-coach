from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator
from typing import List, Literal
from uuid import UUID

class Macros(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)
    calories: str | None = None
    fibre: str | None = Field(default=None, validation_alias=AliasChoices("fibre", "fiber"))
    protein: str
    carbs: str
    fat: str

def impact_label(score):
    return "low" if score <= 3 else "high" if score >= 8 else "medium"


class ImpactEstimate(BaseModel):
    impactScore: int | None = Field(default=None, ge=1, le=10, strict=True)

    @model_validator(mode="before")
    @classmethod
    def normalize_impact(cls, data):
        if not isinstance(data, dict):
            return data
        data = dict(data)
        level = data.get("glycemicImpact")
        score = data.get("impactScore")
        if isinstance(score, str) and score.strip().isdecimal():
            score = int(score.strip())
            data["impactScore"] = score
        if type(score) is int:
            data["glycemicImpact"] = impact_label(score)
        elif isinstance(level, str):
            data["glycemicImpact"] = level.strip().lower()
        return data


class FoodEstimate(ImpactEstimate):
    model_config = ConfigDict(str_strip_whitespace=True, str_to_lower=True)
    name: str = Field(min_length=1, max_length=100)
    glycemicImpact: Literal["low", "medium", "high", "unknown"] = "unknown"


class MealAnalysis(ImpactEstimate):
    model_config = ConfigDict(coerce_numbers_to_str=True)
    foods: list[FoodEstimate] = Field(default_factory=list)
    macros: Macros
    glycemicImpact: Literal["low", "medium", "high"]
    predictedSpike: str
    suggestions: List[str]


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
