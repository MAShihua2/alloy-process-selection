"""Translate fixed-width archival model fields into physical process and test values.

These transformations are applied to *copies* of route descriptions from the
historical prompts. They do not change the original requests or responses.
See docs/record_corrections.md for the sources and scope of each conversion.
"""

from copy import deepcopy

RATE = "test/strain_rate_s_inv"
TEMPERATURE_K = {"POOL|c771dd22|31": 1123.0, "POOL|c771dd22|32": 1173.0}

# Series -> (archived value, verified rate in s^-1, number of conditions).
# LPBF/21 has no verified physical rate for the conventional tensile test.
RATE_RECORDS = {
    "Borg/02": (1.0, 0.001, 3),
    "Borg/08": (1.0, 0.001, 4),
    "Zenodo/11": (1.0, 0.001, 4),
    "Zenodo/12": (0.83, 0.00083, 7),
    "LPBF/21": (1.0, None, 4),
    "LPBF/22": (0.833, 0.000833, 4),
}


def physical_recipe(series, condition, recipe):
    """Return a corrected process description without altering the model archive."""
    recipe = deepcopy(recipe)
    if series == "Zenodo/02" and condition in TEMPERATURE_K:
        steps = recipe["ordered_process_steps"]
        kelvin = TEMPERATURE_K[condition]
        if len(steps) != 2 or steps[1]["temp_c"] != kelvin:
            raise ValueError(f"{condition}: unexpected archival temperature")
        steps[1]["temp_c"] = round(kelvin - 273.15, 2)

    settings = recipe["other_process_and_test_settings"]
    if series in RATE_RECORDS:
        encoded, rate, _ = RATE_RECORDS[series]
        if settings.pop(RATE, None) != encoded:
            raise ValueError(f"{series} {condition}: unexpected strain-rate encoding")
        if rate is not None:
            settings[RATE] = rate
    elif RATE in settings:
        raise ValueError(f"{series} {condition}: unreviewed strain-rate encoding")
    return recipe
