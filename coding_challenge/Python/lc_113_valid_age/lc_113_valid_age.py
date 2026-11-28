import json
from pathlib import Path


file_path = Path(__file__).parent / "ages.json"

def valid_age(data: str) -> bool:
    try:
        age = json.loads(data)
    except ValueError:
        return False
    
    return type(age) is int and 18 <= age <= 65

with open(file_path, encoding="utf-8") as file:
    data = json.load(file)
    results = [valid_age(json.dumps(age)) for age in data]
    print(results)