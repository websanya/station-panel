# Security Policy

## Reporting a vulnerability

Send vulnerability reports privately through the GitHub Security Advisory form:

<https://github.com/websanya/station-panel/security/advisories/new>

Do not open a public issue for a security report. Public issues are not a
confidential channel, and publishing details before a fix ships exposes every
deployment.

Please include the following so a report can be triaged quickly:

- The affected file, version, and commit (or tag) where the issue was found.
- Reproduction steps, including the exact request, configuration, or command
  needed to trigger the problem.
- An impact assessment describing what an attacker can read, change, or reach,
  and under what conditions.

Reports are acknowledged within 72 hours. Coordinated disclosure is preferred.
Please allow a reasonable fix window before publishing details.

## Security model

The panel is a small service with explicit boundaries. The controls below are
what the code relies on.

### Network binding

The HTTP server binds to loopback only (`127.0.0.1`). It is never exposed
directly. A TLS reverse proxy in front of it terminates client connections and
forwards to loopback, so all external traffic arrives over TLS through that
proxy.

### Authentication and sessions

- Passwords are hashed with scrypt using `n=32768, r=8, p=1`.
- The session cookie is named `__Host-station` and is set with `HttpOnly`,
  `Secure`, and `SameSite=Strict`.
- Sessions expire after 8 hours.

### Content Security Policy

Each response sets a strict `Content-Security-Policy`:

- `default-src 'none'`
- `script-src 'self'`
- `style-src 'self'`
- `connect-src 'self'`
- `img-src 'self'`
- `frame-ancestors 'none'`
- `base-uri 'none'`
- `form-action 'self'`

There are zero inline scripts and zero inline style attributes. Scripts and
styles load only from same-origin files.

### Static assets

Static asset serving uses explicit `frozenset` allowlists. Only known asset
paths are served, which prevents path traversal through the static handler.

### VPN peer isolation

Outbound station connections use `SO_BINDTODEVICE` to pin traffic to the
configured interface. Every peer address is validated as a private IPv4 range
before a connection is attempted.

### Privilege separation

The `station-ops` and `station-profiles` adapters run as separate UNIX socket
services. Each is backed by a SQLite authorizer allowlist that restricts the
statements the adapter can execute.
