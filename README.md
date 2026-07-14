# CLI-Downloader Plugin Marketplace

This repository is the discovery source used by
[CLI-Downloader](https://github.com/RyuuMeow/CLI-Downloader). It contains catalog metadata only;
plugin code and runtime metadata remain in each plugin's own repository.

## Catalogs

- `official.json` contains project-curated plugins.
- `community.json` contains reviewed third-party plugins.
- Official entries take precedence. Community must not repeat an Official plugin ID or repository.

Catalog entries may contain an ID, HTTPS repository URL, author, channel, and tags. Plugin version,
display name, description, runtime requirements, and the optional `requires_core_api` compatibility
constraint belong in the plugin repository's `plugin.json`.

See [CONTRIBUTING.md](CONTRIBUTING.md) before proposing an entry.

## Validation

Run structural and policy checks without network access:

```console
python scripts/validate_catalogs.py --skip-remote
```

Run the complete validation, including each remote `plugin.json`:

```console
python scripts/validate_catalogs.py
```
