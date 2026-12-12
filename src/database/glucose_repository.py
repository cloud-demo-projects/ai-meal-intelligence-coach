from database.base_repository import BaseRepository


class GlucoseRepository(BaseRepository):
    def meal_belongs_to(self, user_id, meal_id):
        return bool(self.db.table("meals").select("id")
                    .eq("user_id", user_id).eq("id", meal_id).limit(1).execute().data)

    def save(self, record):
        rows = self.db.table("glucose_readings").insert(record).execute().data
        return rows[0] if rows else None

    def history(self, user_id, meal_id, limit, offset):
        query = (self.db.table("glucose_readings")
                 .select("id,meal_id,value,context,recorded_at")
                 .eq("user_id", user_id))
        if meal_id:
            query = query.eq("meal_id", meal_id)
        return (query.order("recorded_at", desc=True).order("id", desc=True)
                .range(offset, offset + limit).execute().data)
