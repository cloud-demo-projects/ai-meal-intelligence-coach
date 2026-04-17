from supabase import create_client
import os

supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

def get_recent_meals(user_id, limit=10):

    res = supabase.table("meals") \
        .select("id, meal_type, meal_time, meal_analysis(*)") \
        .eq("user_id", user_id) \
        .order("meal_time", desc=True) \
        .limit(limit) \
        .execute()

    return res.data if res.data else []