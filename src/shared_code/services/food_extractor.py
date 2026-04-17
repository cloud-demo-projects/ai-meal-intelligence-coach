
def extract_foods(meal_text: str):

    # VERY simple tokenizer (upgrade later)
    stop_words = {"with", "and", "the", "a", "of"}

    words = meal_text.lower().replace(",", "").split()

    foods = [w for w in words if w not in stop_words]

    return list(set(foods))  # unique foods