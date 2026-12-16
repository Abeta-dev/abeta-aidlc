# Security Policy

## Supported Versions

| Version Series | Security Updates | Status |
| :--- | :---: | :--- |
| `0.1.x` | Yes | **Active / Current** (currently `v0.1.0`) |

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories on `Abeta-dev/abeta-aidlc` or by emailing [security@abeta.dev](mailto:security@abeta.dev). Never open a public issue with exploit details or secret material.

## Supply-Chain & Hygiene Controls
- Zero third-party Python runtime dependencies in `scripts/`, `harness/`, `evals/`, and `mcp/`.
- Automated `gitleaks` secret scanning, CodeQL analysis, local-path-leak blocking, and wire-contract security invariant verification on every pull request.
