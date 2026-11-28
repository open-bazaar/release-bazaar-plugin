# release-bazaar-plugin

GitHub Action to validate, deterministically package, and publish Bazaar Compute 0.4 plugins (`channel`, `harness`, `bridge`, `config-source`, `db-resolver`, `theme`, `auth`, `extension`, `relay`) to GitHub Releases.

Add the `bazaar-compute-plugin` topic to your repository so `bcn plugin search` discovers your plugin automatically via GitHub Topic search.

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
      - uses: open-bazaar/release-bazaar-plugin@v1
        with:
          tag: ${{ inputs.tag }}
          dry-run: ${{ inputs.dry_run || false }}
```

## License

[Apache-2.0](LICENSE)
