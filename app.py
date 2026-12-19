"""Summarize counts and coverage from labeled quadrats on a reef survey."""

from collections import Counter
from decimal import Decimal, InvalidOperation


def label(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text")
    return value.strip()


def area(value, field):
    if type(value) not in (str, int, float, Decimal):
        raise ValueError(f"{field} must be a positive area in square metres")
    try:
        exact = Decimal(str(value))
        if not exact.is_finite() or not 0 < exact <= 1_000_000:
            raise ValueError
        digits = "".join(map(str, exact.as_tuple().digits))
        trailing = len(digits) - len(digits.rstrip("0"))
        if exact.as_tuple().exponent + trailing < -3:
            raise ValueError
        return int(exact * 1000)
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field} must be 0.001 to 1000000 m² with at most three decimal places") from None


def summarize(document):
    if not isinstance(document, dict) or not isinstance(document.get("zones"), dict):
        raise ValueError("use an object with a zones mapping and a quadrats array")
    zones = {}
    for key, value in document["zones"].items():
        name = label(key, "zone name")
        if name in zones:
            raise ValueError(f"duplicate zone {name}")
        zones[name] = {"area": area(value, f"{name} zone"), "sampled": 0, "counts": Counter(), "quadrats": 0}
    if not zones or not isinstance(document.get("quadrats"), list):
        raise ValueError("declare at least one zone and provide a quadrats array")
    ids = set()
    for row in document["quadrats"]:
        if not isinstance(row, dict):
            raise ValueError("each quadrat must be an object")
        identity = label(row.get("id"), "quadrat id")
        zone_name = label(row.get("zone"), f"{identity} zone")
        if identity in ids:
            raise ValueError(f"duplicate quadrat {identity}")
        if zone_name not in zones:
            raise ValueError(f"{identity} refers to unknown zone {zone_name}")
        ids.add(identity)
        zone = zones[zone_name]
        zone["sampled"] += area(row.get("area_m2"), f"{identity} sampled area")
        if zone["sampled"] > zone["area"]:
            raise ValueError(f"sampled area exceeds {zone_name} zone area")
        zone["quadrats"] += 1
        counts = row.get("counts")
        if not isinstance(counts, dict):
            raise ValueError(f"{identity} counts must be an object")
        observed = set()
        for key, count in counts.items():
            species = label(key, "species").casefold()
            if species in observed:
                raise ValueError(f"{identity} lists {species} more than once")
            if type(count) is not int or not 0 <= count <= 1_000_000:
                raise ValueError(f"{identity} {species} count must be a nonnegative integer up to 1000000")
            observed.add(species)
            zone["counts"][species] += count

    def report(zone):
        sampled = zone["sampled"]
        total = sum(zone["counts"].values())
        return {
            "mapped_m2": zone["area"] / 1000,
            "sampled_m2": sampled / 1000,
            "coverage_pct": round(100 * sampled / zone["area"], 2),
            "quadrats": zone["quadrats"],
            "total_count": total,
            "count_per_m2": round(1000 * total / sampled, 3) if sampled else None,
            "species": {
                name: {"count": count, "relative_pct": round(100 * count / total, 2) if total else None}
                for name, count in sorted(zone["counts"].items())
            },
        }

    pooled = {"area": 0, "sampled": 0, "quadrats": 0, "counts": Counter()}
    for zone in zones.values():
        for field in ("area", "sampled", "quadrats"):
            pooled[field] += zone[field]
        pooled["counts"].update(zone["counts"])
    return {"observed_species": sum(count > 0 for count in pooled["counts"].values()),
            "zones": {key: report(value) for key, value in zones.items()}, "overall": report(pooled)}


def show(result):
    overall = result["overall"]
    lines = [
        "Reef photo belt transect",
        f"Coverage: {overall['sampled_m2']:g} / {overall['mapped_m2']:g} m² "
        f"({overall['coverage_pct']:g}%) across {overall['quadrats']} quadrats",
        "",
        "Zone              Sampled m²    Coverage     Count    Count / m²",
    ]
    for zone, entry in result["zones"].items():
        density = "—" if entry["count_per_m2"] is None else f"{entry['count_per_m2']:g}"
        lines.append(f"{zone:<18}{entry['sampled_m2']:>9g}{entry['coverage_pct']:>10g}%"
                     f"{entry['total_count']:>10}{density:>14}")
    lines.extend(["", f"Relative counts ({overall['total_count']} observations)"])
    for name, entry in overall["species"].items():
        percent = "—" if entry["relative_pct"] is None else f"{entry['relative_pct']:g}%"
        lines.append(f"  {name:<19} {entry['count']:>4}    {percent:>7}")
    lines.append(f"Observed species: {result['observed_species']}")
    return "\n".join(lines)


def cli():
    import argparse
    from decimal import DecimalException
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="path to a JSON input file")
    parser.add_argument("--json", action="store_true", help="write the report as JSON")
    args = parser.parse_args()

    def unique_object(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate JSON key {key}")
            out[key] = value
        return out

    def invalid_number(token):
        raise ValueError(f"invalid JSON number {token}")

    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal,
                          parse_constant=invalid_number, object_pairs_hook=unique_object)
        result = summarize(data)
    except (OSError, ValueError, DecimalException, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, allow_nan=False) if args.json else show(result))


if __name__ == "__main__":
    cli()
