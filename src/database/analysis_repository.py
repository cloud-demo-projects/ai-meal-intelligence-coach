import logging
from database.base_repository import BaseRepository

class AnalysisRepository(BaseRepository):

    def generate_insights(self, ai_meal_analysis, database_meal_id):

        # The existing text column holds either a legacy label or an exact integer.
        impact = ai_meal_analysis.get("impactScore") or ai_meal_analysis["glycemicImpact"]
        analysis_res = self.db.table("meal_analysis").insert({
                "meal_id": database_meal_id,
                "protein": ai_meal_analysis["macros"].get("protein"),
                "carbs": ai_meal_analysis["macros"].get("carbs"),
                "fat": ai_meal_analysis["macros"].get("fat"),
                "glycemic_impact": str(impact),
                "predicted_spike": ai_meal_analysis.get("predictedSpike"),
                "suggestions": ai_meal_analysis.get("suggestions", [])
            }).execute()

        if not analysis_res.data:
            raise Exception("Analysis insert failed")

        logging.info("Saved analysis for meal %s", database_meal_id)
        logging.debug("Saved meal analysis: %s", analysis_res.data)
