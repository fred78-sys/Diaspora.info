# Source onboarding and media licensing

Before activating a source, review and document its owner, canonical URL, source type, coverage, terms URL, collection method, permitted reuse, attribution wording, frequency and contact/escalation details. The current `Source` record stores its feed URL, trust classification, reuse permission, attribution notes, publisher terms URL, permission evidence URL and collection interval. Approval requires a terms URL; licensed excerpt/full-text permissions additionally require permission evidence. The publisher must still review the linked terms and evidence rather than treating the presence of a URL as legal approval.

Prefer RSS/Atom metadata, licensed APIs and direct publisher permission. Respect terms, paywalls, authentication, rate limits and copyright. Do not scrape private social accounts or bypass technical restrictions. Infrastructure egress controls are required to protect against DNS rebinding and SSRF; application URL checks alone are not sufficient.

For each image, retain original URL, rights holder, photographer if known, license/permission evidence, attribution, acquisition date, dimensions, alt text and editorial approval. An image being publicly viewable does not mean it is reusable. Media upload/storage and image licensing workflows are not implemented in this build.
