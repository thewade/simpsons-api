#!/usr/bin/env python3
"""Validate record JSON and compile consolidated, static API datasets."""

import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlparse
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
DATASETS = {
    "episodes": "episodes.json",
    "seasons": "seasons.json",
    "movies": "movies.json",
    "shorts": "shorts.json",
    "music-videos": "music-videos.json",
    "promotions": "promotions.json",
    "commercials": "commercials.json",
    "specials": "specials.json",
}
SOURCE_CATEGORIES = {
    "episodes": "episodes", "seasons": "seasons", "movies": "movies",
    "shorts/tracey-ullman": "shorts", "shorts/disney-plus": "shorts",
    "shorts/theatrical": "shorts", "shorts/political": "shorts",
    "shorts/web": "shorts", "music-videos": "music-videos",
    "promotions/fortnite": "promotions", "commercials": "commercials",
    "specials": "specials",
}
COMPATIBILITY_DATASETS = {
    "disney-plus-episodes": "disney-plus-episodes.json",
    "shorts/tracey-ullman": "shorts/tracey-ullman.json",
    "shorts/disney-plus": "shorts/disney-plus.json",
}
LEGACY_DISNEY_SHORT_IDS = {
    "apocalypse-doh", "multiplidiocy", "playdate-with-destiny",
    "sugar-high", "te-deseo-lo-mejor", "the-incredible-bulk",
    "the-longest-daycare",
}
SCHEMES = ("production", "tvdb", "tmdb", "imdb")
EXTERNAL_ID_KEYS = {"tvdb_episode", "tvdb_season", "tvdb_movie",
                    "tmdb_episode", "tmdb_movie"}
# Pragmatic subset of BCP 47: common language, script, region and variant tags.
LANG_TAG = re.compile(r"^[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?(?:-[a-zA-Z0-9]{4,8})*$")
EPISODE_ID = re.compile(r"^s[0-9]{2,}e[0-9]{2,}$")
DISNEY_EPISODE_ID = re.compile(r"^sdpe[0-9]{2,}$")
OTHER_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
TITLE_SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_KEYS = {"wikipedia", "wikipedia_fr", "wikidata", "simpsonspark", "simpsonspark_part_2",
             "ina", "simpsons_archive", "simpsonswiki", "tvdb_movie"}
SOURCE_TYPES = {"press_release", "news_article", "television_listing", "archival_record",
                "official_website", "reference_database", "print_publication"}
SOURCE_FIELDS = {"publisher", "title", "type", "url", "published_at", "accessed_at",
                 "language", "author", "archive_url", "locator", "supports"}


class ValidationError(Exception):
    pass


def reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def valid_date(value, reduced=False):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?" if reduced else r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value + ("-01-01" if len(value) == 4 else "-01" if len(value) == 7 else ""))
    except ValueError:
        return False
    return True


def valid_https_url(value):
    if not isinstance(value, str) or not value or value != value.strip() or re.search(r"\s", value):
        return False
    try:
        parsed = urlparse(value)
        return (parsed.scheme == "https" and bool(parsed.hostname) and
                parsed.username is None and parsed.password is None)
    except ValueError:
        return False


def validate_sources(record, path):
    if "sources" not in record:
        return
    sources = record["sources"]
    if not isinstance(sources, list) or not sources:
        raise ValidationError(f"{path}: sources must be a nonempty array")
    for number, source in enumerate(sources, 1):
        label = f"sources[{number}]"
        if not isinstance(source, dict) or set(source) - SOURCE_FIELDS:
            raise ValidationError(f"{path}: {label} has unsupported fields")
        for field in ("publisher", "title", "type"):
            if not isinstance(source.get(field), str) or not source[field].strip() or source[field] != source[field].strip():
                raise ValidationError(f"{path}: {label}.{field} must be nonempty text")
        if source["type"] not in SOURCE_TYPES:
            raise ValidationError(f"{path}: {label}.type is unsupported")
        for field in ("author", "locator"):
            if field in source and (not isinstance(source[field], str) or not source[field].strip()
                                    or source[field] != source[field].strip()):
                raise ValidationError(f"{path}: {label}.{field} must be nonempty text")
        for field in ("url", "archive_url"):
            if field in source and not valid_https_url(source[field]):
                raise ValidationError(f"{path}: {label}.{field} must be an HTTPS URL")
        if "url" not in source and "locator" not in source:
            raise ValidationError(f"{path}: {label} needs a URL or a physical locator")
        if ("url" in source or "archive_url" in source) and "accessed_at" not in source:
            raise ValidationError(f"{path}: {label}.accessed_at is required for online sources")
        if "accessed_at" in source and not valid_date(source["accessed_at"]):
            raise ValidationError(f"{path}: {label}.accessed_at must be YYYY-MM-DD")
        if "published_at" in source and not valid_date(source["published_at"], reduced=True):
            raise ValidationError(f"{path}: {label}.published_at must be YYYY, YYYY-MM or YYYY-MM-DD")
        if "language" in source and (not isinstance(source["language"], str)
                                     or not LANG_TAG.fullmatch(source["language"])):
            raise ValidationError(f"{path}: {label}.language must be a BCP 47 language tag")
        if "supports" in source:
            descriptions = source["supports"]
            if not isinstance(descriptions, list) or not all(
                    isinstance(description, str) and description.strip() for description in descriptions):
                raise ValidationError(f"{path}: {label}.supports must be an array of nonempty descriptions")


def parse_record(path, dataset, as_of=None):
    try:
        record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_keys)
    except (ValueError, UnicodeError) as exc:
        raise ValidationError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(record, dict):
        raise ValidationError(f"{path}: record must be a JSON object")
    ident = record.get("id")
    if not isinstance(ident, str) or ident != path.stem:
        raise ValidationError(f"{path}: id must be a string equal to filename stem")
    if dataset == "episodes":
        if not ((EPISODE_ID.fullmatch(ident) and not ident.startswith("s00")
                 and not re.search(r"e0+$", ident)) or
                (DISNEY_EPISODE_ID.fullmatch(ident) and int(ident[4:]) > 0)):
            raise ValidationError(f"{path}: expected aired ID such as s01e01")
    elif dataset == "disney-plus-episodes":
        if not DISNEY_EPISODE_ID.fullmatch(ident) or int(ident[4:]) == 0:
            raise ValidationError(f"{path}: expected Disney+ episode ID such as sdpe01")
    elif not OTHER_ID.fullmatch(ident):
        raise ValidationError(f"{path}: invalid ID")
    if dataset == "seasons" and not re.fullmatch(r"s[0-9]{2,}", ident):
        raise ValidationError(f"{path}: season id must be sXX")
    if dataset == "movies" and not re.fullmatch(r"movie-[0-9]{4}", ident):
        raise ValidationError(f"{path}: movie id must be movie-YYYY")
    if dataset in ("shorts/disney-plus", "shorts/theatrical", "shorts/political",
                   "shorts/web", "music-videos", "promotions/fortnite", "specials") and not TITLE_SLUG.fullmatch(ident):
        raise ValidationError(f"{path}: {dataset} id must be a lowercase title slug")
    if dataset in ("shorts/tracey-ullman", "commercials") and record.get("production_code") != ident:
        raise ValidationError(f"{path}: non-episode id must equal production_code")
    if "original_aspect_ratio" in record:
        if dataset not in ("episodes", "disney-plus-episodes"):
            raise ValidationError(f"{path}: original_aspect_ratio is only for episodes")
        ratio = record["original_aspect_ratio"]
        parts = ratio.split(":") if isinstance(ratio, str) else []
        if len(parts) != 2 or not all(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", part)
                                      and float(part) > 0 for part in parts):
            raise ValidationError(f"{path}: original_aspect_ratio must be a positive ratio")
    titles = record.get("titles")
    if not isinstance(titles, dict) or not titles:
        raise ValidationError(f"{path}: titles must be a nonempty object")
    for lang, title in titles.items():
        if not LANG_TAG.fullmatch(lang) or not isinstance(title, str) or not title.strip():
            raise ValidationError(f"{path}: invalid language tag/title {lang!r}")
    for field in ("production_code", "imdb"):
        if field in record and (not isinstance(record[field], str) or not record[field].strip()):
            raise ValidationError(f"{path}: {field} must be a nonempty string when present")
    if "tvdb" in record or "tmdb" in record:
        raise ValidationError(f"{path}: move tvdb and tmdb IDs into external_ids with a type-specific key")
    if "external_ids" in record:
        external_ids = record["external_ids"]
        if not isinstance(external_ids, dict) or not external_ids:
            raise ValidationError(f"{path}: external_ids must be a nonempty object")
        if set(external_ids) - EXTERNAL_ID_KEYS:
            raise ValidationError(f"{path}: unsupported external_ids keys: {sorted(set(external_ids) - EXTERNAL_ID_KEYS)}")
        for key, value in external_ids.items():
            if type(value) is not int or value <= 0:
                raise ValidationError(f"{path}: external_ids.{key} must be a positive integer")
    for singular, plural in (("production_code", "production_codes"),
                             ("overall_number", "overall_numbers")):
        if plural in record:
            values = record[plural]
            if (dataset not in ("episodes", "disney-plus-episodes") or not ident.startswith("sdpe")
                    or singular in record or not isinstance(values, list) or len(values) < 2):
                raise ValidationError(f"{path}: invalid {plural}")
            if singular == "production_code" and not all(isinstance(value, str) and value.strip() for value in values):
                raise ValidationError(f"{path}: invalid {plural}")
            if singular == "overall_number" and not all(type(value) is int and value > 0 for value in values):
                raise ValidationError(f"{path}: invalid {plural}")
            if len(values) != len(set(values)):
                raise ValidationError(f"{path}: duplicate {plural}")
    if "links" in record:
        links = record["links"]
        if not isinstance(links, dict) or not links:
            raise ValidationError(f"{path}: links must be a nonempty object")
        for site, url in links.items():
            if site not in LINK_KEYS:
                raise ValidationError(f"{path}: invalid link name {site!r}")
            if url is None:
                continue
            if not valid_https_url(url):
                raise ValidationError(f"{path}: links.{site} must be an HTTPS URL or null")
    if "amazon_listings" in record:
        listings = record["amazon_listings"]
        if dataset not in ("seasons", "movies") or not isinstance(listings, list) or not listings:
            raise ValidationError(f"{path}: amazon_listings must be a nonempty season or movie listing array")
        formats = set()
        for listing in listings:
            if not isinstance(listing, dict) or set(listing) != {"url", "asin", "format"}:
                raise ValidationError(f"{path}: each Amazon listing needs url, asin and format")
            asin, media_format = listing["asin"], listing["format"]
            if not isinstance(asin, str) or not re.fullmatch(r"[A-Z0-9]{10}", asin):
                raise ValidationError(f"{path}: invalid Amazon ASIN")
            if media_format not in ("dvd", "blu_ray") or media_format in formats:
                raise ValidationError(f"{path}: invalid or duplicate Amazon format")
            formats.add(media_format)
            if listing["url"] != f"https://www.amazon.ca/dp/{asin}":
                raise ValidationError(f"{path}: Amazon URL must be the clean HTTPS ASIN link")
    if dataset == "movies" and "original_air_date" in record:
        raise ValidationError(f"{path}: movies use release_date or releases")
    if (dataset in ("episodes", "disney-plus-episodes") or dataset.startswith("shorts/") or dataset in ("music-videos", "promotions/fortnite")) and "original_air_date" in record:
        raise ValidationError(f"{path}: original_air_date is derived from releases; omit it from source")
    if "planned_release_date" in record or "planned_releases" in record:
        raise ValidationError(f"{path}: use releases for officially scheduled dates")
    for date_field in ("original_air_date", "release_date"):
        if date_field in record:
            value = record[date_field]
            if not valid_date(value):
                raise ValidationError(f"{path}: {date_field} must be YYYY-MM-DD")
    today = as_of if as_of is not None else datetime.now(timezone.utc).date()
    if dataset == "movies" and "release_date" in record and date.fromisoformat(record["release_date"]) > today:
        raise ValidationError(f"{path}: future movie release_date belongs in releases")
    if "releases" in record:
        releases = record["releases"]
        if dataset == "seasons" or not isinstance(releases, list) or not releases:
            raise ValidationError(f"{path}: releases must be a nonempty array for a title")
        seen = set()
        dated = []
        for number, release in enumerate(releases, 1):
            label = f"releases[{number}]"
            if not isinstance(release, dict) or not set(release) <= {
                    "language", "date", "country", "network", "network_episode_number"}:
                raise ValidationError(f"{path}: {label} has unsupported fields")
            if not isinstance(release.get("language"), str) or not LANG_TAG.fullmatch(release["language"]):
                raise ValidationError(f"{path}: {label}.language must be a language tag")
            if "network_episode_number" in release and (
                    type(release["network_episode_number"]) is not int or release["network_episode_number"] < 1):
                raise ValidationError(f"{path}: {label}.network_episode_number must be a positive integer")
            if "date" in release:
                value = release["date"]
                if not valid_date(value):
                    raise ValidationError(f"{path}: {label}.date must be YYYY-MM-DD or omitted")
                if date.fromisoformat(value) <= today:
                    dated.append(value)
            if "country" in release and (not isinstance(release["country"], str)
                                         or not re.fullmatch(r"[A-Z]{2}", release["country"])):
                raise ValidationError(f"{path}: {label}.country must be a two-letter country code")
            if "network" in release and (not isinstance(release["network"], str)
                                         or not release["network"].strip() or release["network"] != release["network"].strip()):
                raise ValidationError(f"{path}: {label}.network must be a nonempty string")
            signature = tuple(sorted(release.items()))
            if signature in seen:
                raise ValidationError(f"{path}: duplicate release {number}")
            seen.add(signature)
        if (dataset in ("episodes", "disney-plus-episodes") or dataset.startswith("shorts/") or dataset in ("music-videos", "promotions/fortnite")) and dated:
            record["original_air_date"] = min(dated)
    streaming = record.get("streaming", {})
    if not isinstance(streaming, dict):
        raise ValidationError(f"{path}: streaming must be an object")
    disney = streaming.get("disney_plus")
    if disney is not None:
        if not isinstance(disney, dict) or not disney:
            raise ValidationError(f"{path}: streaming.disney_plus must be a nonempty object")
        allowed = {"content_id", "url", "season", "episode", "titles",
                   "audio_languages", "subtitle_languages", "observed_at"}
        if set(disney) - allowed:
            raise ValidationError(f"{path}: unsupported Disney+ playback field(s): {sorted(set(disney) - allowed)}")
        content_id = disney.get("content_id")
        url = disney.get("url")
        if content_id is not None and (not isinstance(content_id, str) or not re.fullmatch(r"[A-Za-z0-9-]+", content_id)):
            raise ValidationError(f"{path}: invalid Disney+ content_id")
        if url is not None:
            if not isinstance(url, str):
                raise ValidationError(f"{path}: Disney+ url must be a string")
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname not in {"disneyplus.com", "www.disneyplus.com"} or not re.fullmatch(r"/play/[A-Za-z0-9-]+/?", parsed.path) or parsed.query or parsed.fragment:
                raise ValidationError(f"{path}: Disney+ url must be a direct https://www.disneyplus.com/play/<id> link (no query/fragment)")
            url_id = parsed.path.strip("/").split("/")[-1]
            if content_id is not None and content_id != url_id:
                raise ValidationError(f"{path}: Disney+ URL and content_id disagree")
        if "season" in disney:
            if dataset == "episodes" and not ident.startswith("sdpe"):
                if type(disney["season"]) is not int or disney["season"] < 1:
                    raise ValidationError(f"{path}: Disney+ season must be a positive season number")
            elif dataset == "disney-plus-episodes" or (dataset == "episodes" and ident.startswith("sdpe")):
                if not isinstance(disney["season"], str) or not disney["season"].strip():
                    raise ValidationError(f"{path}: Disney+ exclusive season must be a nonempty label")
            else:
                raise ValidationError(f"{path}: Disney+ season is only for episodes")
        if "episode" in disney and (dataset not in ("episodes", "disney-plus-episodes")
                                    or type(disney["episode"]) is not int or disney["episode"] < 1):
            raise ValidationError(f"{path}: Disney+ episode must be a positive episode number")
        if (dataset == "disney-plus-episodes" or (dataset == "episodes" and ident.startswith("sdpe"))) and ("season" in disney) != ("episode" in disney):
            raise ValidationError(f"{path}: Disney+ exclusive season and episode must be supplied together")
        for field in ("titles",):
            if field in disney:
                values = disney[field]
                if not isinstance(values, dict) or not values or any(
                    not isinstance(lang, str) or not LANG_TAG.fullmatch(lang)
                    or not isinstance(value, str) or not value.strip()
                    for lang, value in values.items()
                ):
                    raise ValidationError(f"{path}: Disney+ {field} must map language tags to nonempty text")
        for field in ("audio_languages", "subtitle_languages"):
            if field in disney:
                values = disney[field]
                if not isinstance(values, list) or any(
                    not isinstance(lang, str) or not LANG_TAG.fullmatch(lang) for lang in values
                ) or len(values) != len(set(values)):
                    raise ValidationError(f"{path}: Disney+ {field} must be a unique list of language tags")
        if "observed_at" in disney:
            value = disney["observed_at"]
            try:
                if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                    raise ValueError("format")
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValidationError(f"{path}: Disney+ observed_at must be YYYY-MM-DD") from exc
    validate_sources(record, path)
    return record


def collect(source, as_of=None):
    as_of = as_of if as_of is not None else datetime.now(timezone.utc).date()
    catalog = {dataset: {} for dataset in DATASETS}
    index = {scheme: {} for scheme in SCHEMES}
    for source_dataset, public_dataset in SOURCE_CATEGORIES.items():
        folder = source / source_dataset
        if not folder.is_dir():
            raise ValidationError(f"Missing dataset directory: {folder}")
        for path in sorted(folder.iterdir()):
            if path.name == ".gitkeep":
                continue
            if path.suffix != ".json" or not path.is_file():
                raise ValidationError(f"Unexpected file in {folder}: {path.name}")
            dataset = public_dataset
            record = parse_record(path, source_dataset, as_of=as_of)
            if dataset in ("shorts", "promotions"):
                record["category"] = source_dataset.split("/", 1)[1]
            ident = record["id"]
            if ident in catalog[dataset]:
                raise ValidationError(f"Duplicate internal ID in {dataset}: {ident}")
            catalog[dataset][ident] = record
            target = {"dataset": dataset, "id": ident}
            for scheme in SCHEMES:
                if scheme == "production":
                    values = record.get("production_codes", [])
                    if "production_code" in record:
                        values = [record["production_code"]]
                elif scheme == "imdb":
                    values = [record["imdb"]] if "imdb" in record else []
                else:
                    values = [str(value) for key, value in record.get("external_ids", {}).items()
                              if key.startswith(scheme + "_")]
                for value in values:
                    if value in index[scheme] and index[scheme][value] != target:
                        raise ValidationError(f"Duplicate {scheme} ID {value!r}: {index[scheme][value]} and {target}")
                    index[scheme][value] = target
    return catalog, index


def json_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def openapi_document():
    """Minimal OpenAPI contract for the published, read-only static JSON datasets."""
    descriptions = {
        "episodes": "Television episodes, keyed by aired-order sXXeYY or Disney+ exclusive sdpeXX.",
        "seasons": "Season catalogue entries, including legacy Amazon listings.",
        "movies": "Feature films, including announced releases.",
        "shorts": "Shorts in all production categories; category identifies the subtype.",
        "music-videos": "Music videos, keyed by stable title slug.",
        "promotions": "Promotional productions; category identifies the campaign.",
        "commercials": "Commercials, keyed by production code.",
        "specials": "Unnumbered specials, keyed by stable title slug; production code optional.",
        "disney-plus-episodes": "Compatibility subset of Disney+ exclusive episodes; use episodes.json.",
        "shorts/tracey-ullman": "Compatibility subset of Tracey Ullman shorts; use shorts.json.",
        "shorts/disney-plus": "Compatibility view of the former Disney+ shorts dataset; use the canonical datasets.",
        "production": "Production code to dataset and internal ID.",
        "tvdb": "TVDB identifier to dataset and internal ID.",
        "tmdb": "TMDB identifier to dataset and internal ID.",
        "imdb": "IMDb identifier to dataset and internal ID.",
        "manifest": "Published filenames and their SHA-256 hashes.",
    }
    paths = {}
    for name, description in descriptions.items():
        path = f"/v1/{DATASETS[name]}" if name in DATASETS else f"/v1/{COMPATIBILITY_DATASETS[name]}" if name in COMPATIBILITY_DATASETS else f"/v1/{name}.json"
        value_schema = ({"$ref": "#/components/schemas/CanonicalRecord"}
                        if name in DATASETS or name in COMPATIBILITY_DATASETS else True)
        paths[path] = {"get": {
            "tags": ["Datasets" if name in DATASETS or name in COMPATIBILITY_DATASETS else "Lookups" if name != "manifest" else "Metadata"],
            "deprecated": name in COMPATIBILITY_DATASETS,
            "summary": description,
            "operationId": "get_" + name.replace("/", "_").replace("-", "_"),
            "responses": {"200": {
                "description": "JSON object (static, no server-side filtering).",
                "content": {"application/json": {"schema": {"type": "object", "additionalProperties": value_schema}}}
            }}
        }}
    return {
        "openapi": "3.0.3",
        "info": {"title": "Simpsons Metadata API", "version": "1.0.0",
                 "description": "Free, static, read-only JSON datasets. Each endpoint returns a complete dataset or mapping. No authentication, pagination or server-side queries. Metadata is licensed CC BY 4.0."},
        "servers": [{"url": "https://api.simpsonseh.com", "description": "Production"}],
        "tags": [{"name": "Datasets"}, {"name": "Lookups"}, {"name": "Metadata"}],
        "paths": paths,
        "components": {"schemas": {
            "CanonicalRecord": {
                "type": "object",
                "description": "Canonical metadata record. Other fields depend on the dataset; sources are optional.",
                "properties": {
                    "category": {"type": "string", "description": "Generated shorts subtype or promotion campaign."},
                    "external_ids": {"$ref": "#/components/schemas/ExternalIds"},
                    "links": {"$ref": "#/components/schemas/ExternalReferences"},
                    "sources": {"type": "array", "minItems": 1,
                                "items": {"$ref": "#/components/schemas/Source"}},
                    "releases": {"type": "array", "minItems": 1,
                                 "description": "Territorial releases, including officially scheduled dates.",
                                 "items": {"$ref": "#/components/schemas/Release"}},
                    "release_date": {"type": "string", "format": "date",
                                     "description": "Completed domestic theatrical release date."},
                    "original_air_date": {"type": "string", "format": "date",
                                          "description": "Derived earliest nonfuture recorded release as of the UTC build date. Announced dates may later be corrected."},
                },
                "additionalProperties": True,
            },
            "ExternalIds": {
                "type": "object", "minProperties": 1,
                "description": "Type-specific external database IDs. Values are positive integers.",
                "properties": {key: {"type": "integer", "minimum": 1}
                               for key in sorted(EXTERNAL_ID_KEYS)},
                "additionalProperties": False,
            },
            "ExternalReferences": {
                "type": "object", "minProperties": 1,
                "description": "Recognized production reference records; supporting publications belong in sources.",
                "properties": {key: {"type": "string", "nullable": True, "format": "uri",
                                    "pattern": "^https://"} for key in sorted(LINK_KEYS)},
                "additionalProperties": False,
            },
            "Release": {
                "type": "object", "required": ["language"],
                "description": "A known or announced release. Future dates may reflect schedules and remain subject to correction.",
                "properties": {
                    "language": {"type": "string", "pattern": LANG_TAG.pattern,
                                 "description": "BCP 47 language version."},
                    "date": {"type": "string", "format": "date"},
                    "country": {"type": "string", "pattern": "^[A-Z]{2}$"},
                    "network": {"type": "string"},
                    "network_episode_number": {"type": "integer", "minimum": 1},
                },
                "additionalProperties": False,
            },
            "Source": {
                "type": "object", "required": ["publisher", "title", "type"],
                "description": "Supporting publication or archival citation. Optional supports entries describe the claims in plain language.",
                "properties": {
                    "publisher": {"type": "string", "minLength": 1},
                    "title": {"type": "string", "minLength": 1},
                    "type": {"type": "string", "enum": sorted(SOURCE_TYPES)},
                    "url": {"type": "string", "format": "uri", "pattern": "^https://"},
                    "published_at": {"type": "string", "pattern": "^[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?$"},
                    "accessed_at": {"type": "string", "format": "date"},
                    "language": {"type": "string", "pattern": LANG_TAG.pattern,
                                 "description": "BCP 47 language tag."},
                    "author": {"type": "string", "minLength": 1},
                    "archive_url": {"type": "string", "format": "uri", "pattern": "^https://"},
                    "locator": {"type": "string", "minLength": 1},
                    "supports": {"type": "array",
                                 "items": {"type": "string", "minLength": 1, "pattern": "\\S"}},
                },
                "oneOf": [
                    {"required": ["url", "accessed_at"]},
                    {"required": ["locator"], "not": {"required": ["url"]},
                     "anyOf": [{"not": {"required": ["archive_url"]}},
                               {"required": ["archive_url", "accessed_at"]}]},
                ],
                "additionalProperties": False,
            },
        }},
    }



def build(source, destination):
    catalog, index = collect(source)  # validate everything before touching output
    files = {DATASETS[d]: records for d, records in catalog.items()}
    files["disney-plus-episodes.json"] = {
        ident: record for ident, record in catalog["episodes"].items() if ident.startswith("sdpe")}
    files["shorts/tracey-ullman.json"] = {
        ident: record for ident, record in catalog["shorts"].items()
        if record["category"] == "tracey-ullman"}
    legacy_short_ids = {path.stem for path in (source / "shorts/disney-plus").glob("*.json")}
    legacy_short_ids.update(LEGACY_DISNEY_SHORT_IDS &
                            (catalog["shorts"].keys() | catalog["music-videos"].keys() |
                             catalog["promotions"].keys()))
    files["shorts/disney-plus.json"] = {
        ident: catalog["shorts"].get(ident) or catalog["music-videos"].get(ident)
        or catalog["promotions"].get(ident) for ident in sorted(legacy_short_ids)}
    files.update({f"{scheme}.json": records for scheme, records in index.items()})
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    checksums = {}
    for relative, content in sorted(files.items()):
        path = destination / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json_bytes(content)
        path.write_bytes(payload)
        checksums[relative] = sha256(payload).hexdigest()
    (destination / "manifest.json").write_bytes(json_bytes({"api_version": 1, "files": checksums}))
    spec = json_bytes(openapi_document())
    (destination / "openapi.json").write_bytes(spec)
    (destination.parent / "openapi.json").write_bytes(spec)
    return sum(map(len, catalog.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data")
    parser.add_argument("--out", type=Path, default=ROOT / "dist" / "v1")
    args = parser.parse_args()
    try:
        count = build(args.source, args.out)
    except ValidationError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Validated {count} records; generated API in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
