from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
CATALOGS = {"official": ROOT / "official.json", "community": ROOT / "community.json"}
PLUGIN_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
ALLOWED_ROOT_FIELDS = {"$schema", "schema_version", "source", "plugins"}
ALLOWED_PLUGIN_FIELDS = {"id", "repository", "author", "channel", "tags"}


@dataclass(frozen=True)
class Entry:
    plugin_id: str
    repository: str
    source: str


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate CLI-Downloader plugin catalogs.")
    parser.add_argument(
        "--skip-remote",
        action="store_true",
        help="Validate catalog structure without fetching plugin.json files.",
    )
    args = parser.parse_args(argv)

    errors: list[str] = []
    entries: dict[str, list[Entry]] = {}
    for source, path in CATALOGS.items():
        entries[source] = _validate_catalog(path, source, errors)
    _validate_difference(entries["official"], entries["community"], errors)
    if not args.skip_remote:
        for entry in (*entries["official"], *entries["community"]):
            _validate_remote_metadata(entry, errors)

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(
        "Catalog validation passed: "
        f"{len(entries['official'])} official, {len(entries['community'])} community."
    )
    return 0


def _validate_catalog(path: Path, expected_source: str, errors: list[str]) -> list[Entry]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.name}: cannot read valid JSON: {exc}")
        return []
    if not isinstance(payload, dict):
        errors.append(f"{path.name}: root must be an object")
        return []

    unknown_root = set(payload) - ALLOWED_ROOT_FIELDS
    if unknown_root:
        errors.append(f"{path.name}: unknown root fields: {sorted(unknown_root)}")
    if payload.get("schema_version") != 1:
        errors.append(f"{path.name}: schema_version must be 1")
    if payload.get("source") != expected_source:
        errors.append(f"{path.name}: source must be {expected_source!r}")
    raw_plugins = payload.get("plugins")
    if not isinstance(raw_plugins, list):
        errors.append(f"{path.name}: plugins must be an array")
        return []

    entries: list[Entry] = []
    ids: set[str] = set()
    repositories: set[str] = set()
    for index, raw in enumerate(raw_plugins):
        location = f"{path.name}: plugins[{index}]"
        if not isinstance(raw, dict):
            errors.append(f"{location} must be an object")
            continue
        unknown = set(raw) - ALLOWED_PLUGIN_FIELDS
        if unknown:
            errors.append(f"{location} has unknown fields: {sorted(unknown)}")
        plugin_id = raw.get("id")
        repository = raw.get("repository")
        if not isinstance(plugin_id, str) or PLUGIN_ID_PATTERN.fullmatch(plugin_id) is None:
            errors.append(f"{location}.id is invalid")
            continue
        if not isinstance(repository, str) or not _is_https_url(repository):
            errors.append(f"{location}.repository must be an HTTPS URL")
            continue
        repository_key = _repository_key(repository)
        if plugin_id in ids:
            errors.append(f"{path.name}: duplicate plugin id {plugin_id!r}")
        if repository_key in repositories:
            errors.append(f"{path.name}: duplicate repository {repository!r}")
        ids.add(plugin_id)
        repositories.add(repository_key)
        _validate_optional_fields(raw, location, errors)
        entries.append(Entry(plugin_id, repository, expected_source))
    return entries


def _validate_optional_fields(raw: dict[str, object], location: str, errors: list[str]) -> None:
    for key in ("author", "channel"):
        value = raw.get(key)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            errors.append(f"{location}.{key} must be a non-empty string")
    tags = raw.get("tags")
    if tags is not None:
        if not isinstance(tags, list) or not all(
            isinstance(tag, str) and tag.strip() for tag in tags
        ):
            errors.append(f"{location}.tags must contain non-empty strings")
        elif len(tags) != len(set(tags)):
            errors.append(f"{location}.tags must be unique")


def _validate_difference(
    official: list[Entry], community: list[Entry], errors: list[str]
) -> None:
    official_ids = {entry.plugin_id for entry in official}
    official_repositories = {_repository_key(entry.repository) for entry in official}
    for entry in community:
        if entry.plugin_id in official_ids:
            errors.append(f"community duplicates official plugin id {entry.plugin_id!r}")
        if _repository_key(entry.repository) in official_repositories:
            errors.append(f"community duplicates official repository {entry.repository!r}")


def _validate_remote_metadata(entry: Entry, errors: list[str]) -> None:
    metadata_url = _plugin_metadata_url(entry.repository)
    if metadata_url is None:
        errors.append(f"{entry.source}:{entry.plugin_id}: only GitHub repositories are supported")
        return
    try:
        request = urllib.request.Request(metadata_url, headers={"User-Agent": "CLI-Downloader"})
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        errors.append(f"{entry.source}:{entry.plugin_id}: cannot fetch plugin.json: {exc}")
        return
    if not isinstance(payload, dict) or payload.get("plugin_id") != entry.plugin_id:
        actual = payload.get("plugin_id") if isinstance(payload, dict) else None
        errors.append(
            f"{entry.source}:{entry.plugin_id}: plugin.json declares plugin_id {actual!r}"
        )


def _plugin_metadata_url(repository: str) -> str | None:
    match = re.fullmatch(r"https://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?", repository)
    if match is None:
        return None
    return (
        f"https://raw.githubusercontent.com/{match.group(1)}/{match.group(2)}/HEAD/plugin.json"
    )


def _is_https_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc) and not parsed.username


def _repository_key(value: str) -> str:
    return value.removesuffix("/").removesuffix(".git").lower()


if __name__ == "__main__":
    raise SystemExit(main())
