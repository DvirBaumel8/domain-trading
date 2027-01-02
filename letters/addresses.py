"""Is this a real US address? Two free checks, and neither ever blocks an order: they only ask the customer to look again.
1. ZIP code to city and state, from a file here (GeoNames, CC BY 4.0; `zips.txt.gz`, one line is ZIP, state, city).
2. The street the letter goes to, in the US Census Bureau's public address list. It gets the street, city, state and ZIP, never a name.
The list has no PO boxes and misses some new buildings, so "not found" is a question, not a no."""
import functools, gzip, json, pathlib, re, urllib.error, urllib.parse, urllib.request

CENSUS = "https://geocoding.geo.census.gov/geocoder/locations/address"
_BOX = re.compile(r"\b(p\.?\s*o\.?|post office)\s*(box|drawer)\b|^box\s+\d", re.I)


@functools.cache
def _zips():
    lines = gzip.decompress((pathlib.Path(__file__).parent / "zips.txt.gz").read_bytes()).decode().splitlines()
    return {x[:5]: (x[7:], x[5:7]) for x in lines}


def place(zip_code):
    """(city, state) of a ZIP code, or None."""
    return _zips().get(zip_code[:5])


def census(street, city, state, zip_code):
    """The matching address as the Census Bureau writes it, '' when it has none, None when it did not answer in time."""
    ask = urllib.parse.urlencode({"street": street, "city": city, "state": state, "zip": zip_code[:5], "benchmark": "Public_AR_Current", "format": "json"})
    try:
        with urllib.request.urlopen(f"{CENSUS}?{ask}", timeout=4) as r:
            found = json.load(r)["result"]["addressMatches"]
        return found[0]["matchedAddress"] if found else ""
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None


def _tidy(found):
    street, city, state, zip_code = found.rsplit(", ", 3)
    return f"{street.title()}, {city.title()}, {state} {zip_code}"


def _same_city(a, b):
    def plain(c):
        return re.sub(r"[^a-z]", "", re.sub(r"\bst\b\.?", "saint", c.lower()))
    return plain(a) == plain(b)


def doubts(v, look_up=None, sides=("to", "from")):
    """Sentences for the customer to read before paying. `look_up` is `census`, or None to stay offline."""
    out = []
    for side in sides:
        whose = "The address it goes to" if side == "to" else "Your own address"
        zip_code, city, state = v[side + "_zip"][:5], v[side + "_city"], v[side + "_state"]
        known = place(zip_code)
        street = v[side + "_line1"]
        found = look_up(street, city, state, zip_code) if look_up and side == "to" and not _BOX.search(street) else None
        if found and found.endswith(zip_code) and f", {state}, " in found:
            continue                                    # the street, state and ZIP agree; a city can have several names
        if found:
            out.append(f"{whose}: the public address list has it as {_tidy(found)}.")
        elif not known:
            out.append(f"{whose}: we do not know the ZIP code {zip_code}.")
        elif known[1] != state:
            out.append(f"{whose}: the ZIP code {zip_code} is in {known[0]}, {known[1]}, not in {state}.")
        elif found == "":
            out.append(f"{whose}: we did not find this street in the public address list. New buildings are sometimes missing from it.")
        elif not _same_city(known[0], city):
            out.append(f"{whose}: the ZIP code {zip_code} is usually {known[0]}, {known[1]}, and you wrote {city}.")
    return out
