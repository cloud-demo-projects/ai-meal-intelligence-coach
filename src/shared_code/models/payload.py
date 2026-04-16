from pydantic import BaseModel
from typing import List

class Macros(BaseModel):
    protein: str
    carbs: str
    fat: str

class MealAnalysis(BaseModel):
    macros: Macros
    glycemicImpact: str
    predictedSpike: str
    suggestions: List[str]