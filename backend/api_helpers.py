import pandas as pd
import json
from datetime import datetime

def safe_float(v, default=0.0):
    try:
        if v is None:
            return float(default)
        if isinstance(v, (int, float)):
            return float(v)
        return float(str(v).replace(",", "").strip())
    except:
        return float(default)


def parse_list(value):
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        cleaned = value.replace("[", "").replace("]", "").replace("'", "")
        return [x.strip() for x in cleaned.split(",") if x.strip()]
    return []



def preprocess_input(data):
    """Convert user input into a DataFrame for ML."""
    if data is None:
        data = {}

    row = {}

    for k in [
        "Body Type", "Sex", "Diet",
        "Heating Energy Source", "Transport",
        "Vehicle Type", "Social Activity"
    ]:
        row[k] = str(data.get(k, "")).strip().lower()

    row["cooking_count"] = len(parse_list(data.get("Cooking_With")))
    row["recycle_count"] = len(parse_list(data.get("Recycling")))

    numeric_fields = [
        "Vehicle Monthly Distance Km",
        "Monthly Grocery Bill",
        "Waste Bag Weekly Count",
        "Electricity Bill Monthly",
        "LPG Used Monthly",
        "How Long TV PC Daily Hour",
        "How Long Internet Daily Hour",
        "How Many New Clothes Monthly",
        "Air Conditioner Usage Daily Hour",
        "Heater Usage Daily Hour"
    ]

    for col in numeric_fields:
        row[col] = safe_float(data.get(col, 0))

    shower_map = {
        "less frequently": 1,
        "daily": 2,
        "more frequently": 3,
        "twice a day": 4,
        "rarely": 0
    }
    row["How Often Shower"] = shower_map.get(
        str(data.get("How Often Shower", "")).strip().lower(),
        2
    )

    air_map = {
        "never": 0,
        "rarely": 1,
        "sometimes": 2,
        "frequently": 3
    }
    row["Frequency of Traveling by Air"] = air_map.get(
        str(data.get("Frequency of Traveling by Air", "")).strip().lower(),
        0
    )

    size_map = {"small": 1, "medium": 2, "large": 3}
    row["Waste Bag Size"] = size_map.get(
        str(data.get("Waste Bag Size", "")).strip().lower(),
        2
    )

    eff_map = {"yes": 2, "sometimes": 1, "no": 0}
    row["Energy efficiency"] = eff_map.get(
        str(data.get("Energy efficiency", "")).strip().lower(),
        1
    )

    df = pd.DataFrame([row])
    return df




def breakdown_heuristic(data):
    km = safe_float(data.get("Vehicle Monthly Distance Km", 0))
    transport = km * 0.21

    elec = safe_float(data.get("Electricity Bill Monthly", 0))
    electricity = elec * 0.85

    lpg = safe_float(data.get("LPG Used Monthly", 0))
    cooking = lpg * 6.0

    grocery = safe_float(data.get("Monthly Grocery Bill", 0))
    food = grocery * 0.35

    tv = safe_float(data.get("How Long TV PC Daily Hour", 0)) * 30 * 0.12
    net = safe_float(data.get("How Long Internet Daily Hour", 0)) * 30 * 0.07
    electronics = tv + net

    clothes = safe_float(data.get("How Many New Clothes Monthly", 0))
    clothing = clothes * 2.5

    ac = safe_float(data.get("Air Conditioner Usage Daily Hour", 0)) * 30 * 0.5
    heater = safe_float(data.get("Heater Usage Daily Hour", 0)) * 30 * 0.4
    hvac = ac + heater

    recycling_list = parse_list(data.get("Recycling", []))
    recycling_offset = len(recycling_list) * -1.2

    total = (
        transport + electricity + cooking + food +
        electronics + clothing + hvac + recycling_offset
    )

    return {
        "transport": round(transport, 2),
        "electricity": round(electricity, 2),
        "cooking": round(cooking, 2),
        "food": round(food, 2),
        "electronics": round(electronics, 2),
        "clothing": round(clothing, 2),
        "hvac": round(hvac, 2),
        "recycling_offset": round(recycling_offset, 2),
        "total_estimate": round(total, 2)
    }



def generate_suggestions(data, b):
    """
    Automatically generate suggestions based on actual emission breakdown.
    More intelligent than rule-based.
    """

    categories = {k: v for k, v in b.items() if k != "total_estimate"}

    sorted_items = sorted(categories.items(), key=lambda x: x[1], reverse=True)

    suggestions = []

    for cat, value in sorted_items:

        if value <= 0:
            continue

        if cat == "transport":
            suggestions.append(
                f"Transport contributes {value} kg — try reducing monthly travel, carpooling, using EVs, or switching to public transport."
            )

        elif cat == "electricity":
            suggestions.append(
                f"Electricity emissions are {value} kg — use efficient appliances, reduce AC usage, and turn off unused devices."
            )

        elif cat == "food":
            suggestions.append(
                f"Food emissions are {value} kg — reduce processed foods, increase plant-based meals."
            )

        elif cat == "cooking":
            suggestions.append(
                f"Cooking adds {value} kg — switch to induction stoves or reduce LPG usage."
            )

        elif cat == "electronics":
            suggestions.append(
                f"Electronics account for {value} kg — reduce screen time and unplug devices."
            )

        elif cat == "clothing":
            suggestions.append(
                f"Clothing impact is {value} kg — reduce new purchases and choose sustainable brands."
            )

        elif cat == "hvac":
            suggestions.append(
                f"AC/Heater emissions are {value} kg — reduce cooling/heating hours and clean filters regularly."
            )

    if not suggestions:
        suggestions.append("Your footprint is low. Maintain these habits!")

    return suggestions


def compute_lifestyle_score(data, b):
    total = b["total_estimate"]
    return max(0, min(100, int(100 - (total / 6))))


def benchmark(total):
    return {
        "your_total": total,
        "global_avg": 300,
        "india_avg": 250,
        "vs_global_pct": round((total / 300) * 100, 1),
        "vs_india_pct": round((total / 250) * 100, 1),
    }

def offset_calculator(total):
    yearly = total * 12
    trees = int(yearly / 20)
    return {
        "trees_needed": trees,
        "approx_cost_usd": trees * 3
    }


def detailed_breakdown_percentages(b):
    """
    Convert raw breakdown values into percentage contribution.
    Calculates % for each emission category except total.
    """
    total = sum(
        v for k, v in b.items()
        if k != "total_estimate"
    )

    if total == 0:
        return {
            k: 0
            for k in b
            if k != "total_estimate"
        }

    return {
        k: round((v / total) * 100, 2)
        for k, v in b.items()
        if k != "total_estimate"
    }

