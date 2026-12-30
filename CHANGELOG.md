# Changelog

All notable changes to this project are documented in this file.

The format is based on Keep a Changelog, and this project adheres to Semantic
Versioning.

## [0.9.0] - 2026-12-30

Initial public release of station-panel, a web control panel for rooted Linux
smart speakers.

### Added

- Station Legato UI redesign with Ceramic light and Dusk dark themes, a 4-tab
  navigation layout, an RU/EN interface toggle, a pure CSS 7-segment clock
  preview, and a 15-model catalog.
- Allowlisted static `.webp` asset serving under a strict
  `Content-Security-Policy` (`img-src 'self'`, `style-src 'self'`).
- Voice routing, detail, and auto-listen preferences, plus Master volume and
  Bluetooth output controls.
- Guarded RGB ring and sunrise animations, with a clock weather and
  temperature override.
- Conversation pairing, latency insights (median, P95), and verified playback
  history.
- UBIFS storage usage view and a reference release catalog.
- Privilege-separated `station-profiles` and `station-ops` systemd socket
  adapters.
