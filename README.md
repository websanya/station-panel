# Station Panel

The panel shows speaker status, accepts messages, and starts background search. The speaker keeps its queue on the device. To hear a message, say "Alisa, read the notifications" or "Yandex, read the notifications". The address word depends on the speaker's settings. Everyone in the room hears the content.

In the "all speakers status" section you see the bridge and device service versions, availability, and ring state. Each speaker keeps its own draft when you switch between speakers. Drafts are lost on page reload. The browser stores only the appearance and interface language choices.

## Interface

The interface is built on Vue 3 and Legato UI 1.7.0 with the Station · Legato UI look. Two themes ship, Ceramic (light, #FDFDFC) and Dusk (dark, #131519). The appearance switcher offers System, Light, and Dark. The interface language toggles between RU and EN. Four top-level tabs group the pages (On Air, Speaker, Journals, and System). Subtabs are underlined. A contextual hero shelf shows the summary on the On Air tab. The 7-segment clock preview is pure CSS. Live hardware controls (ring, clock, and storage) are supported on Yandex Station Midi (`cucumber`) and Station Lite 2 (`plum`). The catalog lists 15 jailbreakable models for identification and preview (Yandex Station Midi, Lite 2, Lite, Fiero Hi, Mini, Mini 2, Mini 3, Mini 3 Pro, Station 2, Station 3, Max, Gen 1, Street, JBL Link Music, and JBL Link Portable).

## What changed in 0.9.0

In "Voice and sound" choose who answers general questions, how detailed the ChatGPT answer is, and whether the speaker should wait for a continuation. "Automatic" leaves the choice to the bridge. With the current configuration it already prefers ChatGPT for ordinary questions. Timers, the player, an unfinished dialog, and device commands keep their own rules. Changes apply from the next request on the selected speaker.

Volume is set as a percentage of the mixer Master. Alisa has her own scale. On Midi you can connect or disconnect headphones if they are already paired and listed in the device profile. The panel shows the Bluetooth connection state. Where the sound is audible at a given moment can only be checked in the room.

In "Light and clock" pick a color and brightness for 5–300 seconds or a warm "Sunrise" for 30–300 seconds. "Sunrise" starts only on a free ring. If the stock animation delays showing the solid color, the wait counts toward the lit time. On restart the service compares the frame with the saved color and removes a matching light. A foreign frame stays on the ring.

The clock can show the outdoor temperature or a manual value from −60 to +60 °C. The display time limits how long the temperature alternates with the clock. The timer and the stock indication take priority. The next weather update can replace the value earlier. "Plain clock" removes the temperature until the next update.

"Statistics and music" counts latency from the start of the request to passing the answer to the speaker. The median and the 95th percentile count only answers with a known latency. Silence and interruptions are shown separately. The "Load earlier" button extends the period from the local journal. The dialog joins the calculation when its beginning loads.

In "Statistics and music" the Music section shows the request, the player command, and the track name if it came in the answer. The "Player confirmed the stream" mark appears when the speaker reports playing the same stream within 90 seconds after the command. The confirmation belongs to the latest run. If the player sends no next message, the sent-command mark stays. The history does not cover playback that bypasses the bridge.

In "Services and storage" you see how much space is left for programs and updates. The free space is read from the device UBIFS partition. Versions are compared with the catalog shipped with the panel. Installing updates from the browser is unavailable.

## Controls from 0.8.0

- In "Light and clock" under "Speaker" you can turn on the legacy night light for 15, 30, or 60 minutes and turn it off earlier. Check the speaker name and confirm the command. If the device did not confirm the mode change, the panel warns about it.
- In "Reminders" the time is set by the browser clock. The new reminder goes to the selected speaker. You can finish it or postpone it by 10, 30, or 60 minutes from now. The Adult profile also sees shared reminders. Changing a shared reminder affects all its receivers.
- "Pager" shows the shared unread message list for adults. Reading the list does not change the marks. Sending needs a bot and receivers in [Station Companion](https://github.com/websanya/station-suite).
- In "News" an adult can disable a source or mark it "18+". Changes apply to all speakers. The source list is set by the Station Companion administrator.
- "Services and storage" shows whether the bridge, the device service, and the server services run. Service start control stays on the server.

## Profiles

The current profile shows under the speaker name. Pick "Adult" or "Child", check the speaker name, and press "Apply". When you switch to another speaker the panel drops the unconfirmed choice. If another window already changed the profile, refresh the data and pick it again.

Profiles live in Station Companion. The Child profile limits access to radio, news, and reminders in that service. It does not change Yandex settings and does not filter ChatGPT answers. If the service is unreachable or the speaker has no record, the panel shows "Unavailable".

## Journals

Open "Journals" for the speaker you need. In "Turns and logs" the question and answer appear together. The route, the time to answer, and the playback state sit next to them. The panel shows the answer passed to the speaker. If the text was not recorded, a mark appears next to the question. The intermediate answer and the spoken text appear separately when they differ from the answer.

For new requests bridge 0.8.0 records the routing decision reason and the stage durations. "Before recognition" covers the phrase itself. "Model and tools" includes web search. "Speech preparation" shows waiting for the speech data. "Audio length" is computed from the sound packets passed on. Player events confirm playback separately. Stages can overlap. In old records the panel keeps only the known values.

Expand "Request events" for details. "All events" returns the line-by-line journal, including entries without text. On open the panel looks for the first readable pair within five pages. Older records can be loaded manually.

In the "Bridge" section you can find the routing decision and the search events. "Device" shows the hardware service journal. "Alisa" and "Player" show the stock service events.

"Load all" reads the history of the selected source with rotation in mind. Search and the error filter work over loaded records. "Download JSONL" saves all loaded records, including those the filter hides. The export can contain private conversations. "Follow new" refreshes the last page every ten seconds while the tab is on screen.

The bridge reads files on the speaker. Without a connection the journal is unavailable. Restarting the bridge or deleting an old file during rotation can interrupt the load. Press "Refresh journal" then. Service packets, closed fields, and unknown-format lines are not revealed.

## Commands

| Action | What happens |
| --- | --- |
| Queue a message | The speaker saves the text. The ring lights briefly when free. |
| "Find in background what movies are on today" | ChatGPT gets the question for a web search. The music keeps playing. |
| "What's new?" | The speaker reads the last unread notification or reports that the search continues. With an empty queue the normal route runs. |
| "Read the messages" or "Read the search results" | The speaker picks only the requested record type. |
| "More notifications" or "Repeat the notification" | Move to the next record or repeat the last one within three minutes. |
| "Mark as read" | The read record moves to history. You can also do this in the panel. |
| "Cancel the background search" | If there are several tasks, pick the right one in the panel. |

The queue holds 32 records. When full, a new record pushes out the oldest read one. If all records still matter, the panel offers to free space. A search interrupted by a restart must be started again.

## Build and install

The interface is built on Vue 3 and Legato UI 1.7.0. Building needs Node.js 24 or newer. In the panel directory run

```sh
npm ci --ignore-scripts
npm run build
```

The build creates `login.js`, `app.js`, and `styles.css` in the project root. Edit the sources in `src/`. The login page loads a separate script. The server serves `app.js` only after login. Node.js is not needed on the server.

1. Copy `assets/` into the same directory as `server.py`, `index.html`, `login.html`, `app.js`, `login.js`, and `styles.css` on Linux. Also place the systemd units `station-ops.socket`, `station-ops@.service`, `station-profiles.socket`, `station-profiles@.service`, and `config.example.json` there. The app needs Python 3.12 with the standard library and scrypt support.
2. Create a private JSON file outside the project with mode `0600`. Pass it to the service through systemd `LoadCredential` under the name `panel.json`. Run `python3 -IB /path/to/server.py` as a separate unprivileged user.
3. Serve only the app routes over HTTPS. On the proxy set the exact site name in Host, keep Origin, and rate limit requests to `/login`. Turn off logging of request bodies, cookies, and authorization headers. The server listens on IPv4 localhost only.
4. Bind the service's outgoing connections to the VPN interface and the speaker addresses. The binding uses SO_BINDTODEVICE. Create a separate random key for each speaker. If the interface binding fails, the panel shows a connection loss.

## Content security policy

The page sends a strict CSP. `default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'`. The app runtime has zero inline scripts, zero inline style attributes, and zero SVG. The static `.webp` assets under `assets/` are allowlisted, 20 files in total.

## Settings

Set `host` without a scheme, a local `port`, a random `salt` of at least 16 bytes, and `hash` in hexadecimal. The `password_hash` function takes the password and the salt. Enter the password through secure input. Keep only the salt and the hash in the file.

In the `stations` object the key is the speaker identifier. The `label` field sets the interface name. A card with only a name stays disabled. For a connection set a private IPv4 in `address`, the server VPN interface in `interface`, the bridge port in `port`, and a random key in `bearer`. You can add `hardware_port` for device state.

An optional `wake_word` per station holds 1 to 24 characters with no control characters. When the field is omitted, the voice hint on the page shows `Алиса`. Upgraded installs whose stations use the Yandex wake word, previously hardcoded to `lite2`, must set `"wake_word": "Яндекс"` in `panel.json`.

The bridge accepts `POST /v1/inbox` from the server. In its private settings `listen` holds the speaker address and port, `peer` sets the server address, and `interface` names the speaker VPN interface. The `bearer` key must match on both sides. Use at least 32 random bytes in base64url encoding.

The panel is built for one administrator. The password opens all connected speakers. The session lives in a cookie named `__Host-station`. The session lasts eight hours and ends on logout or process restart. A search question goes to the provider. Do not enter personal data.

## Profile and journal wiring

Voice and sound needs bridge 0.9.0 with the queue enabled in hybrid ChatGPT mode. Requests to `POST /v1/preferences` go through the same private channel as the queue. The bridge stores settings in `preferences.json` next to `panel.json` with mode `0600`. If another window changed the record, re-read the settings before retrying. No separate port needs to be open.

Light and clock needs `hardware_port` and an updated `operations.py`. Color and sunrise work only with `panel_ring=guarded-v1` in the `station-hw` response. Service 0.9.0 needs the private directory `/run/station-ring` to write the current color. On a read error the service blocks new commands until the next successful comparison. The old night light stays in "Light and clock" on the "Speaker" tab.

Journals need the station [quasar-bridge](https://github.com/websanya/quasar-bridge) with `POST /v1/logs` support (from version 0.7.1). It uses the same private channel and key as the queue. For "Turns and logs" enable the local journal at `/data/opt/quasar-bridge/private/conversations.jsonl`. Do not expose the speaker port to the internet.

Profiles need a working Station Companion database with records in `station_profiles`. The panel creates no tables and assigns no default profile.

1. Create the system group `station-profiles`. Install `profiles.py` at the path from the [service template](station-profiles@.service). Install the template and the [socket](station-profiles.socket) in `/etc/systemd/system/`.
2. In `/etc/station-panel/profiles.env` with mode `0600` set `STATION_DB` to the absolute database path and `STATION_ALIASES` to the list of allowed identifiers, comma separated, no spaces. The identifiers must match the speaker keys in the panel settings.
3. In the local `[Service]` overrides for `station-profiles@.service` set the database directory in `ReadWritePaths=`. Run the handler with rights to the database and the SQLite helper files. The panel itself needs no access to the database directory.
4. In the panel `[Service]` section add `SupplementaryGroups=station-profiles` and `Environment=STATION_PROFILE_SOCKET=/run/station-profiles.sock`. Allow `AF_UNIX` if you restrict address families. Reload the systemd configuration, enable and start `station-profiles.socket`, then restart the panel.

## Control wiring

The panel sends commands over a local socket. Only the handlers need database and Station Companion key access. Install `operations.py`, `station-ops.socket`, and `station-ops@.service`. Check the path in `ExecStart`. Create the system account `station-ops` without login. In `operations.env` set the `STATION_DB` paths, `STATION_NEWS_POLICY`, and the `STATION_ALIASES` list of allowed identifiers, comma separated. The handler gets the Station Companion settings file through `LoadCredential`. Pass `COMPANION_MCP_TOKEN` to `station-ops@.service` through a protected environment file, never to the web process.

Set `STATION_PAGER_ENABLED` to `0` or `1` to override the legacy check for `TELEGRAM_BOT_TOKEN`. The `station-ops@.service` unit unsets `TELEGRAM_BOT_TOKEN`, `RSS_BRIDGE_TOKEN`, and `STATION_HW_TOKEN` through `UnsetEnvironment=`, which applies after `EnvironmentFile=`. An install that relied on `TELEGRAM_BOT_TOKEN` to enable pager sending must therefore set `STATION_PAGER_ENABLED=1` in `operations.env`. Set `STATION_UNITS` to a comma-separated list of 1 to 16 systemd unit names without the `.service` suffix (default `station-panel,station-companion-mcp`); one trailing `.service` is stripped automatically. An install that wants `tonearm` and `tg-mtproto-rss` in the service list must set `STATION_UNITS=station-panel,station-companion-mcp,tonearm,tg-mtproto-rss` in `operations.env`. The `panel_units` list lives in `companion.toml` (`STATION_CONFIG`), not in `panel.json`.

Allow the handler to write only to the SQLite database directory and a separate policy directory through `ReadWritePaths`. After a restart check that both processes can reach the database and its helper files. Note that `StateDirectory` can change the group and permissions at start. In `IPAddressAllow` and `RestrictNetworkInterfaces` allow the local connection to the Station Companion address.

For `STATION_NEWS_POLICY` set the same path in both services. Create a JSON object with the names of all configured sources. Each name maps to an object with the boolean fields `enabled` and `adult`. On first run move the labels from the source settings. If the path is set but the rules cannot be read, the service serves no news.

Enable `station-ops.socket`, set `STATION_OPS_SOCKET=/run/station-ops.sock` for the panel, and allow access to the socket group. Restart the panel. To check, open the reminder, pager, source, and service lists. These actions start no sound and change no lighting.

## Regression without speakers

After the build run `npm test` and `python3 -B -m unittest`. For the browser check run `python3 -B demo.py`. Open the address from the terminal and enter `demo` in the password field. The stand listens on loopback only. Instead of device connections and web search it changes the queue in memory. Do not publish the stand through a proxy. The regression has nine steps.

1. Enter a wrong password, then sign in. Switch the appearance and reload the page.
2. Start a message on the first speaker. Switch to the second, ask a background search question, and return to the draft. The text and the mode must stay with their speakers.
3. Queue a message, mark it read, and find it in history. Decline the delete, then confirm it. Cancel the background search.
4. Enter `[409]` to fake a full queue. After the error the text must stay in the field. Unavailable and unconnected speakers have no send forms.
5. Compare the readings in the shared summary and at the selected speaker. On a narrow screen only the speaker list scrolls. Sign out and reload the page. The panel must ask for login again.
6. After signing in pick another profile and switch speakers before confirming. Return, apply the new profile, and check that the second speaker kept its previous one.
7. In "Turns and logs" the question about the museum and the answer must appear together, even if the first page holds only service events. Find the answer by the word "seven". The question must stay visible. Clear the search, load older replies, and turn on "All events". Go to bridge errors and switch speakers. The first speaker's records must disappear.
8. In "Statistics and music" open "Music". The request "Play jazz" must have a player confirmation. "Errors" shows a separate question about the time.
9. Pick another route and confirm it. Check that the second speaker's choice stayed the same. Start a lighting setup and switch speakers before confirming. On the second speaker with the old device service the color change is unavailable.

## Scope and license

This project is not affiliated with Yandex. The delivery ships no rooting guides and no vendor firmware. The panel does not modify a device by itself without explicit confirmation. The code is released under the MIT license.

## Documentation

- [Русская документация](README.ru.md)
- [Project page](https://websanya.github.io/station-panel/)
- [station-suite](https://websanya.github.io/station-suite/) (Rust hardware daemon and MCP server)
- [tonearm](https://websanya.github.io/tonearm/) (headless Apple Music daemon with `/live.mp3` and `/live.flac` streams)
- [tg-mtproto-rss](https://websanya.github.io/tg-mtproto-rss/) (passive MTProto-to-RSS 2.0 bridge)
