# Build and publication

This repository validates canonical records in `data/` and generates the machine-readable static API. The separate `simpsons-api-web` repository owns HTML and deployment. A checkout of this repository needs only Python 3.12; the build uses the standard library and does not read SMRP or the web repository.

From this repository's root, run:

```sh
python -m unittest discover -s tests -v
python scripts/build.py
```

The second command validates all records before replacing `dist/v1/`. A validation error exits nonzero. To build elsewhere, use `python scripts/build.py --source data --out /path/to/output/v1`.

The output contains the v1 dataset and identifier lookup JSON files, `dist/v1/manifest.json`, and `dist/v1/openapi.json`. The same OpenAPI description is also written to `dist/openapi.json` for the existing root URL. The manifest lists the twelve dataset and lookup files with SHA-256 checksums of their exact UTF-8 bytes; it does not include itself or the OpenAPI descriptions. The build does not generate HTML or deployment configuration.

GitHub Actions runs both commands on pull requests, pushes to `main`, and manual dispatch. After success, it uploads `dist/` as the `api-<commit SHA>` build artifact. A consumer should select the artifact for the exact metadata commit it intends to publish. This workflow does not deploy it.

Before publishing, compare the artifact's manifest and OpenAPI description with production, review intended metadata changes, and verify that the web build uses the selected metadata revision. The live site and Cloudflare deployment are managed separately.
