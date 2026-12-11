# News collection and editorial pipeline

1. A managing editor adds a publisher RSS/Atom URL in the newsroom.
2. The API accepts HTTPS only, rejects credentials in URLs, resolves the host and rejects non-public IP addresses. New sources are always `pending` and inactive.
3. A managing editor reviews the publisher, source trust classification, reuse permission, attribution and applicable terms, then explicitly approves the source.
4. Only an approved and active source can be collected. Celery Beat checks the configured per-source interval and queues due sources.
5. The collector uses HTTPS, disables redirects and environment proxies, streams with a 3 MB cap, processes at most 100 feed entries and does not fetch full publisher pages.
6. The worker stores title, URL and a deterministic fingerprint. It stores a short feed description only when the source's reuse permission is `licensed_excerpt` or `licensed_full_text`; `metadata_only` and `link_only` sources retain no description text. It creates an editorial lead with `needs_verification` status and a discovery link to the originating source.
7. Editors inspect the original source, seek independent corroboration where appropriate, assess licensing and write/edit copy. AI may suggest draft wording but cannot verify the story.
8. A human editor records an approval decision. A managing editor or administrator may publish only an approved story. Publication is audited.

## Reuse permissions

- `metadata_only`: retain title, URL and short feed metadata as a discovery lead; do not republish publisher body text.
- `link_only`: use the link and minimal identifying metadata subject to source terms.
- `licensed_excerpt` / `licensed_full_text`: use only the scope and attribution actually granted by a documented license. The current collector still stores only short feed descriptions and does not retrieve full publisher pages.

## Important limits

The collector's DNS validation is defense in depth, not a substitute for infrastructure egress controls. Production must block private/link-local/metadata-service destinations at the network layer and account for DNS rebinding. Do not add arbitrary webpage scraping or bypass publisher paywalls/robots/terms. Source approval is an editorial/legal action, not an AI confidence score.
