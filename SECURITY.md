# Security Policy

## Supported Versions

| Version Series | Security Updates | Status |
| :--- | :---: | :--- |
| `0.6.x` | Yes | **Active / Current** (currently `v0.6.10`) |
| `0.5.x` | Yes | Maintenance |
| `0.4.x` | No | End of Life |
| `0.3.x` | No | End of Life |
| `0.2.x` | No | End of Life |
| `0.1.x` | No | End of Life |

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories on `Abeta-dev/abeta-aidlc` or by emailing [security@abeta.dev](mailto:security@abeta.dev). Never open a public issue with exploit details or secret material.

## Supply-Chain & Hygiene Controls
- Zero third-party Python runtime dependencies in `scripts/`, `harness/`, `evals/`, and `mcp/`.
- Automated `gitleaks` secret scanning, `ShellCheck`, CodeQL analysis (`python` + `actions`), OpenSSF Scorecard, SHA-pinned GitHub Actions, local-path-leak blocking, and wire-contract security invariant verification on every pull request.
