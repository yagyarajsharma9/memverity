# Security Policy

## Supported versions

The latest commit on the default branch is the only supported research version.
No production-security support is promised for the 0.x series.

## Reporting a vulnerability

Do not open a public issue containing credentials, private memory records, or a
working exploit. Use GitHub's private vulnerability-reporting feature after it
is enabled for the repository. Until then, contact the repository owner through
a private channel listed on their GitHub profile.

Include:

- affected commit and component;
- reproduction steps with synthetic data;
- expected and observed behavior;
- potential impact;
- suggested mitigation, if known.

## Known security limitations

- `scripts/serve.py` has no authentication, authorization, TLS, rate limiting,
  or multi-user isolation. Bind it to loopback only.
- JSONL memory is stored unencrypted on disk.
- Sensitive-data rejection is a keyword heuristic and will miss some private
  data or credentials. It blocks common authentication, financial, government
  identifier, and precise-address keys or contexts.
- Web and document ingestion processes untrusted text.
- OpenAI-compatible backends receive prompts and active-memory context; use only
  endpoints whose data-handling policy is acceptable.
- The MCP server gives a connected agent read and write access to its configured
  JSONL store. Configure it only in trusted clients and use a separate store per
  project or user.
- Patch verification protects structural memory invariants. It does not prove
  that a proposed fact is truthful, non-toxic, or authorized by the correct user.

Do not deploy this prototype with real personal data without authentication,
encryption, tenant isolation, retention controls, audit logging, and a privacy
review.
