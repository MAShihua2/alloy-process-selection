"""Convert archived tensile rates and export source-checked physical metadata.

The model design matrices retain the archived encoding.
See data/README.md for the source of each conversion.
"""

RATE = "test/strain_rate_s_inv"
# Per-series validation prevents accidental double conversion or filling missing rates.
ENCODED = {"Borg/02": 1., "Borg/08": 1., "Zenodo/11": 1., "Zenodo/12": .83,
           "LPBF/22": .833, "LPBF/21": 1.}
COUNT = {"Borg/02": 3, "Borg/08": 4, "Zenodo/11": 4, "Zenodo/12": 7,
         "LPBF/22": 4, "LPBF/21": 4}
UNVERIFIED = "LPBF/21"
# Physical rates retrieved from the original studies after analysis, in s^-1.
# These apply only to the published metadata, never to fitting or matching.
EXPORT_ONLY = {"Borg/05": .001, "Zenodo/02": .001, "Zenodo/05": .0001,
               "Borg/CrCoNi-AlTi-anneal": .001}
EXPORT_COUNTS = {"Borg/05": 6, "Zenodo/02": 3, "Zenodo/05": 3, "Borg/CrCoNi-AlTi-anneal": 7}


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


def published_material(series, material):
    """Validate the nominal Wang/04 alloy before exporting physical records."""
    if series == "Zenodo/04":
        expected = {"element/Al": .03596404, "element/Co": .27272727,
                    "element/Cr": .18181818, "element/Fe": .18181818,
                    "element/Ni": .27272727, "element/Ti": .05494505}
        if dict(material) != expected:
            raise ValueError("Unexpected composition for Wang/04")
    return material


def published_settings(series, archived):
    """Add source-verified rates to an export copy of the original settings."""
    other = physical_settings(series, archived)
    if series in EXPORT_ONLY:
        if RATE in other:
            raise ValueError(f"Conflicting physical rate in {series}")
        other[RATE] = EXPORT_ONLY[series]
    if series in ("Borg/05", "Borg/CrCoNi-AlTi-anneal"):
        # Li et al., Section 2, and Yuan, Section 3.2.2, used rolling-direction specimens.
        other["test/direction/rd"] = 1.0
    return other
