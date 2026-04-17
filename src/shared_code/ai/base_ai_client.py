from abc import ABC, abstractmethod

class BaseAIClient(ABC):

    @abstractmethod
    def analyze_meal(self, meal_text: str) -> dict:
        pass