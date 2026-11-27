# -*- coding: utf-8 -*-
"""Chinese display labels only; canonical names, IDs and travel data stay unchanged."""
from functools import lru_cache
from importlib.resources import files
import json


@lru_cache(maxsize=1)
def _data():
    return json.loads(files(__package__).joinpath("i18n.json").read_text(encoding="utf-8"))


def translate(value):
    if not isinstance(value, str):
        return value
    data = _data()
    if value in data["phrases"]:
        return data["phrases"][value]
    if value in data["labels"]:
        return data["labels"][value]
    result = value
    for source, target in sorted(data["fragments"].items(), key=lambda pair: -len(pair[0])):
        result = result.replace(source, target)
    for source, target in sorted(data["labels"].items(), key=lambda pair: -len(pair[0])):
        if source in result:
            result = result.replace(source, target)
    return result


def _name_key(name):
    return " ".join(name.casefold().replace("\u2018", "'").replace("\u2019", "'").split())


@lru_cache(maxsize=1)
def _boss_names():
    # Shipped with this mod so it works even without Item Cards installed or enabled.
    data = json.loads(files(__package__).joinpath("boss_name_cn.json").read_text(encoding="utf-8"))
    return {_name_key(name): cn for name, cn in data.items()}


def _boss_translation(name):
    if not isinstance(name, str):
        return None
    key = _name_key(name)
    # Both spellings occur in the catalog's exact aliases for lockdown_tedframe.
    if key == "jason and his frame":
        key = "jayson and his frame"
    return _boss_names().get(key)


def localize(value, *, boss=False):
    if isinstance(value, list):
        return [localize(item, boss=boss) for item in value]
    if not isinstance(value, dict):
        return value
    result = {key: localize(item, boss=(key == "bosses")) for key, item in value.items()}
    map_names = value.get("map_names")
    # Catalog tooltips may pass a single row. Do not apply boss translations to its drops.
    boss_cn = _boss_translation(value.get("name")) if boss or isinstance(map_names, list) else None
    previous_cn = value.get("cn_name")
    if boss_cn:
        result["cn_name"] = boss_cn
    for key in ("name", "kind_label", "region_name", "note", "destination_note", "reason", "processor_notice"):
        if isinstance(value.get(key), str) and value[key] and "cn_" + key not in result:
            result["cn_" + key] = translate(value[key])
    if "Teleport Failed Reason" in value:
        result["cn_failure_reason"] = translate(value["Teleport Failed Reason"])
    if isinstance(value.get("boss_names"), list):
        result["cn_boss_names"] = [_boss_translation(name) or translate(name) for name in value["boss_names"]]
    if isinstance(value.get("labels"), list):
        result.setdefault("cn_labels", [translate(item) for item in value["labels"]])
    if "element" in value:
        result.setdefault("cn_element", translate(value["element"]))
    if "health_label" in value:
        result.setdefault("cn_health_label", translate(value["health_label"]))
    # Keep the original aliases (including the previous Chinese title) for map recognition.
    if isinstance(map_names, list):
        aliases = result.get("cn_map_names")
        if aliases is None:
            aliases = [translate(item) for item in map_names if isinstance(item, str)]
            aliases.append(previous_cn or translate(value.get("name")))
        if boss_cn and boss_cn != previous_cn:
            aliases = aliases + [boss_cn]
        result["cn_map_names"] = list(dict.fromkeys(item for item in aliases if item))
    for key in result.keys() & _data()["boss_aliases"].keys():
        aliases = _data()["boss_aliases"][key]
        if isinstance(result[key], dict) and "map_names" in result[key]:
            result[key]["cn_map_names"] = list(dict.fromkeys(result[key].get("cn_map_names", []) + aliases))
    return result
