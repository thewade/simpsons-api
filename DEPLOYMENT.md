# Build and publication

## Repository responsibilities

This repository owns the canonical source JSON, data validation and generation of the machine-readable API. The separate web frontend (`simpsons-api-web`) owns HTML, styling, SEO, site deployment and presentation. The private research environment supplies reviewed corrections but is never a required build dependency.

## Intended publication workflow

1. Validate committed source records, identifiers and lookup consistency.
2. Generate the versioned JSON datasets, lookup files, manifest and OpenAPI description.
3. Make the validated API output available to the frontend build using a revision-addressable artifact or another explicitly pinned source revision.
4. Trigger the frontend's Cloudflare Pages build after successful publication. Build HTML and deploy JSON from the same validated revision.
5. Verify the deployed endpoints and record the metadata and frontend commit revisions for traceability.

Frontend-only changes should trigger its own deployment. Research activity and documentation-only changes need not trigger a metadata rebuild unless they affect published output.

## Migration note

The repository split is in progress. Restore or adapt the existing API build and validation tooling before enabling CI; verify actual paths and commands rather than relying on old monolithic repository assumptions. The private research repository must not be needed by public builds. This document describes the target architecture, not a claim that the new CI is already operational.

Cloudflare Pages deploy hooks can trigger builds from an external repository. Keep hook URLs and deployment credentials in secret storage. A successful hook request acknowledges a build trigger, not a successful deployment. See the [Cloudflare Pages deploy hook documentation](https://developers.cloudflare.com/pages/configuration/deploy-hooks/).

Before switching production, verify API compatibility, manifest checksums, CORS, static HTML and sitemap generation, and stable public URLs at `api.simpsonseh.com`.
