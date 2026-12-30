# Changelog

All notable changes to this project are documented in this file.

The format is based on Keep a Changelog, and this project adheres to Semantic
Versioning.

## [0.9.1] - 2026-12-30

### Changed

- Gave each station an optional `wake_word` field validated to 1 to 24 characters without control characters (#2)
- Added `STATION_UNITS` and the matching `panel_units` config list for the service units, defaulting to `station-panel,station-companion-mcp`. `STATION_UNITS` strips one trailing `.service` from each name, and `panel_units` is read from `companion.toml` (`STATION_CONFIG`), not from `panel.json` (#2)
- Added `STATION_PAGER_ENABLED` and `UnsetEnvironment=TELEGRAM_BOT_TOKEN RSS_BRIDGE_TOKEN STATION_HW_TOKEN` in `station-ops@.service` (#2)
- Added a `6.0s` RPC deadline budget between calls with a `0.5s` minimum remaining per-call timeout and read deadline check in `operations.py` (#2)

### Fixed

- Forward known model codenames from `server.py` without claiming hardware features (#2)

### Documentation

- Aligned README navigation labels with the current panel tabs and subtabs (#2)
- Documented the control wiring environment in both READMEs and linked `station-suite` and `quasar-bridge` (#2)

### Upgrade notes

- Set `STATION_PAGER_ENABLED=1` in `operations.env` if pager sending relied on `TELEGRAM_BOT_TOKEN`, because `UnsetEnvironment=` in `station-ops@.service` overrides `EnvironmentFile=`.
- Add `"wake_word": "Яндекс"` in `panel.json` for stations that use the Yandex wake word, previously hardcoded for `lite2`.
- Set `STATION_UNITS=station-panel,station-companion-mcp,tonearm,tg-mtproto-rss` in `operations.env` to keep those units in the service list.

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
