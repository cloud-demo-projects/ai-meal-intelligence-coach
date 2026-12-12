from pydantic import BaseModel, ConfigDict, Field
from typing import List, Literal
from uuid import UUID

class Macros(BaseModel):
    protein: str
    carbs: str
    fat: str

class MealAnalysis(BaseModel):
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