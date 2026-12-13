# Build and publication

This repository validates canonical records in `data/` and generates the machine-readable static API. The separate `simpsons-api-web` repository owns HTML and deployment. A checkout of this repository needs only Python 3.12; the build uses the standard library and does not read SMRP or the web repository.

From this repository's root, run:

```sh
python -m unittest discover -s tests -v
python scripts/build.py
```

The second command validates all records before replacing `dist/v1/`. A validation error exits nonzero. To build elsewhere, use `python scripts/build.py --source data --out /path/to/output/v1`.

The output contains the v1 dataset and identifier lookup JSON files, `dist/v1/manifest.json`, and `dist/v1/openapi.json`. The same OpenAPI description is also written to `dist/openapi.json` for the existing root URL. The manifest lists the twelve dataset and lookup files with SHA-256 checksums of their exact UTF-8 bytes; it does not include itself or the OpenAPI descriptions. The build does not generate HTML or deployment configuration.

GitHub Actions runs both commands on pull requests, pushes to `main`, and manual dispatch. After success, it uploads `dist/` as the `api-<commit SHA>` build artifact. A consumer should select the artifact for the exact metadata commit it intends to publish. On a successful push to `main`, the workflow also POSTs to the Cloudflare Pages deploy hook named `api-update`. Set the `CLOUDFLARE_DEPLOY_HOOK` secret in this repository to the complete URL copied from Cloudflare, with no quotes, spaces, or line breaks. Pull requests and manual runs do not trigger the hook. The hook starts a build of the separate website repository; it does not deploy the API artifact directly.

Before publishing, compare the artifact's manifest and OpenAPI description with production and review intended metadata changes. The website's Cloudflare Pages build resolves the latest public API `main` commit and records its exact SHA in `dist/build-info.json`; local builds and website CI use the fixed commit in `api-revision.txt`. The live site and Cloudflare deployment are managed separately.
