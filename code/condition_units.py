"""Convert the archived tensile feature to a physical value for export and matching.

The original model designs and recorded prompts retain the archived encoding.
See docs/record_corrections.md for the source of each conversion.
"""

RATE = "test/strain_rate_s_inv"
# Per-series validation prevents accidental double conversion or filling missing rates.
ENCODED = {"Borg/02": 1., "Borg/08": 1., "Zenodo/11": 1., "Zenodo/12": .83,
           "LPBF/22": .833, "LPBF/21": 1.}
COUNT = {"Borg/02": 3, "Borg/08": 4, "Zenodo/11": 4, "Zenodo/12": 7,
         "LPBF/22": 4, "LPBF/21": 4}
UNVERIFIED = "LPBF/21"


def physical_settings(series, archived):
    """Return a copy with strain rate in inverse seconds when independently verified."""
    other = dict(archived)
    if series in ENCODED:
        if other.get(RATE) != ENCODED[series]:
            raise ValueError(f"Unexpected archived strain-rate feature in {series}")
        if series == UNVERIFIED:
            # Do not substitute the quasi-in-situ rate for conventional tensile testing.
            del other[RATE]
        else:
            other[RATE] = round(other[RATE] * .001, 9)
    elif RATE in other:
        raise ValueError(f"Unreviewed strain-rate feature in {series}")
    return other
