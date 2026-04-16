import json
import re

def clean_json_response(content: str):
    # remove ```json ... ``` wrappers if they appear
    content = re.sub(r"```json|```", "", content).strip()

    return json.loads(content)