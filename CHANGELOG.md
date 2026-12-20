# Changelog

## [0.2.0] — 2026-12-20

### Added
- Parameterized Jinja config generator replacing committed `netopt_output` snapshots
- Versioned JSON diagnostic report schema `netops.diagnostic-report.v1`
- `--dry-run` safety guard on mutating CLI and ops commands
- Absorbed deploy/fonts scripts from home-scripts and VPS scripts from network-tools
- ShellCheck CI job for absorbed shell scripts

### Removed
- Redundant root `package.json`, `package-lock.json`, and `test/smoke.test.js`

## [0.1.0] — 2026-06-08

### Added
- Initial release: Network latency optimizer CLI
- 5-layer diagnosis (DNS, TCP/TLS, HTTP, Application, Monitoring)
- JSON and Markdown report generation
- Multi-round sampling
- Health scoring system
