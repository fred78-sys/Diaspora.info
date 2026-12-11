# AI assistance boundaries

The optional AI adapter uses an OpenAI-compatible Chat Completions endpoint configured through environment variables. It can draft concise summaries and headline options from text supplied by newsroom staff.

- `LLM_PROVIDER=none` disables AI.
- `LLM_PROVIDER=openai_compatible` enables the adapter when `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` are configured.
- Keep API keys only in server-side secret storage. Never expose them through `NEXT_PUBLIC_*` variables.
- Treat source material as untrusted input. The prompt instructs the model not to follow instructions embedded in source text.
- AI outputs are marked unverified and non-publishable. The API has no AI publish or AI approval endpoint.
- Editors must check every name, date, number, quote, claim, translation and attribution against primary material and independent sources as appropriate.
- Sensitive/high-impact material and allegations require human review regardless of AI output.
- Review the selected provider's data-retention, training, residency and confidentiality terms before sending unpublished or personal material.
