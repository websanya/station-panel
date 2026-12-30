# station-panel

station-panel is a Vue 3 and Legato UI web panel that drives rooted Yandex Station speakers. It queues per-speaker messages with background web search, writes guarded RGB ring and 7-segment clock frames, shows journals with latency insights, verifies music playback, and separates privileges across hardware adapters behind a strict CSP.

Tested daily on rooted Yandex Station Midi (cucumber) and Yandex Station Lite 2 (plum) speakers. Not affiliated with or endorsed by Yandex, and it ships no rooting guides or vendor firmware.

## What the panel does

- On Air & voice routing. Per-speaker message queue with background web search, voice routing preferences for route, ChatGPT answer detail, and auto-listen continuation, plus Master volume and Bluetooth output.
- Guarded RGB ring & 7-segment clock. Color, brightness, and warm Sunrise animations guarded by panel_ring=guarded-v1, a manual or weather temperature override on the clock, and a pure CSS 7-segment preview.
- Journals / Insights / Music verification. Paired conversation turns, stage durations, median and P95 response latency, player-verified stream playback within 90 seconds, and a UBIFS storage view.
- Security & privilege-separated adapters. A Python server.py bound to IPv4 loopback behind an HTTPS proxy, a strict 8-directive CSP, scrypt auth, the __Host-station session cookie, SO_BINDTODEVICE VPN pinning, and privilege-separated station-profiles and station-ops UNIX socket handlers, with demo.py as the offline loopback demo stand using the password demo.

## 15-model hardware catalog

Fifteen jailbreakable speaker models for reference and preview. Live hardware controls are verified on Midi (cucumber) and Lite 2 (plum).

- Station Midi (cucumber, Amlogic A5, DNS). Faceted ring + LED clock
- Station Lite 2 (plum, Amlogic AXG, Retail CA). 3-zone RGB ring + 36-zone clock
- Station Lite (micro, Amlogic AXG, DNS). 3 RGB indicators, no clock
- Fiero Hi (blackthorn, Amlogic AXG, DNS (factory)). 3 RGB indicators, no clock
- Station Mini (YNDX-0004, Amlogic AXG, USB / DNS). 6-zone RGB ring + ToF, no clock
- Station Mini 2 (station-mini2, Amlogic AXG, DNS). 6-zone RGB ring + LED clock
- Station Mini 3 (bergamot, Amlogic AXG, Retail CA). 6-zone RGB ring + display
- Station Mini 3 Pro (pickle, Amlogic A4, DNS (factory-12)). 16-zone RGB rim + Zigbee + clock
- Station 2 (station-midi (DT), Amlogic AXG, DNS). 88 LED panel, no clock
- Station 3 (orion, Amlogic A5, DNS). 36-zone RGB ring + ambient + display
- Station Max (yandexstation_2, S905X2, Android 9, DNS + ADB Max). 24-zone RGB wheel + 25x11 matrix
- Station (Gen 1) (tulip-d1, R18, Android 6, AliceBridge). 24-zone RGB wheel + HDMI, no display
- Station Street (mango, A1, ARMv7, DNS). 3 RGBW + 4 charge LEDs (IP67)
- JBL Link Music (mt8167, MT8516, Yocto, ADB USB). 4 front LEDs, ARMv7
- JBL Link Portable (mt8167, MT8516, Yocto, ADB USB-C). Status + dock charging, ARMv7

## Install and run

```bash
npm ci --ignore-scripts
npm run build
python3 -B demo.py
```

## Frequently asked questions

### Does station-panel include rooting guides or firmware?

No. It assumes you already control a rooted speaker and ships no vendor firmware or rooting instructions.

### How is the panel secured on a LAN or VPN?

A Python server.py binds IPv4 loopback behind an HTTPS proxy, sets a strict 8-directive CSP, uses scrypt auth and the __Host-station session cookie, can pin sockets with SO_BINDTODEVICE, and hands work to privilege-separated station-profiles and station-ops UNIX socket handlers.

### Is there a demo I can try?

Yes. Run python3 -B demo.py and open the offline loopback demo stand with the password demo.

## Contributors

- [Alexander Goncharov (@websanya)](https://github.com/websanya)

## Source

- [station-panel](https://github.com/websanya/station-panel)
