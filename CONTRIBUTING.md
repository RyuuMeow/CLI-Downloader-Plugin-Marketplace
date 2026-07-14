# Contributing Plugins

Submit catalog changes through a pull request. Add a plugin to exactly one catalog and keep entries
focused on discovery metadata.

## Choosing a catalog

- `official.json`: maintained or explicitly curated by the CLI-Downloader project.
- `community.json`: independently maintained third-party plugins accepted for discovery.

Community is not a weaker copy of Official. An ID or repository already present in Official must not
also appear in Community.

## Entry format

```json
{
  "id": "example",
  "repository": "https://github.com/owner/example-plugin.git",
  "author": "owner",
  "channel": "stable",
  "tags": ["images"]
}
```

Required fields:

- `id`: must exactly match `plugin_id` in the remote `plugin.json`.
- `repository`: an HTTPS GitHub repository containing `plugin.json` at its root.

Optional fields:

- `author`: informational publisher or maintainer name; it is not a trust signal.
- `channel`: release channel, defaulting to `stable`.
- `tags`: unique discovery labels.

Do not copy plugin version, name, description, dependencies, Python requirements, or
`requires_core_api` into the catalog. Those values are authoritative only in `plugin.json`.

## Pull request checklist

1. The plugin ID and repository are not duplicated in either catalog.
2. The repository is public and its root `plugin.json` is reachable.
3. The catalog ID exactly matches `plugin.json.plugin_id`.
4. The plugin documents its supported URLs, authentication, settings, and limitations.
5. `python scripts/validate_catalogs.py` passes.
