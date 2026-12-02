# release-bazaar-plugin

GitHub Action to validate, deterministically package, and publish Bazaar Compute 0.4 plugins (`channel`, `harness`, `starlink`, `locale`) to GitHub Releases.

Add the `bazaar-compute-plugin` topic to your repository so `bcn plugin search` discovers your plugin automatically via GitHub Topic search.

The manifest requires `name`, `version`, and `kind`; `name` is the plugin identifier returned by the `plugin-id` output. Executable plugins also require a `.lua` `main`. The obsolete `id`, `api_version`, `min_host_version`, and `license` manifest fields are not supported. License files are included when present.

Any kind may declare `[locales]` with language tags mapped to packaged JSON catalogs. A `locale` package must contain catalogs and cannot declare an entrypoint, options, or permissions. Run `open-bazaar/test-bazaar-plugin/offline@v0` before releasing to check installation and catalog contents with BCN.

## Usage

```yaml
name: Release

on:
  push:
    tags:
      - 'v*'
  workflow_dispatch:
    inputs:
      tag:
        description: Tag to release (defaults to v<plugin.toml version>)
        required: false
        type: string
      dry_run:
        description: Validate and package without publishing a GitHub Release
        required: false
        default: false
        type: boolean

permissions:
  contents: write

jobs:
  release:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: open-bazaar/release-bazaar-plugin@v0
        with:
          tag: ${{ inputs.tag }}
          dry-run: ${{ inputs.dry_run || false }}
```

## License

[Apache-2.0](LICENSE)
