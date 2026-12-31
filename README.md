# Jovision Web UI — Resurrecting a 2015 IP Camera

A modern, self-contained web interface for the **Jovision JVS-HI3518EP** (Hosafe-branded JVS-N61-NA family), replacing a dead vendor UI and turning an unconfigurable paperweight into a fully manageable camera — ready for **Frigate NVR**. It talks to the camera's own CGI API (`/cgi-bin/jvsweb.cgi`) — no middleware, no external server, just the camera and your browser.

## Why this exists

The vendor's original web interface was built entirely around an **Internet Explorer ActiveX plugin** (`x.cab`). In any modern browser — Chrome, Firefox, Edge — the configuration menus are silently hidden by the page's own JavaScript (it checks for IE and strips non-IE elements). The only thing you could see was a login page that led nowhere.

Without an ancient Windows machine running IE, the camera was **a headless brick**: you could ping it, stream from it, but you couldn't change a single setting — not the IP, not the resolution, not the timezone, nothing.

This project gives the camera a **modern web interface served by the camera itself** — no external server, no dependencies, no build step. One HTML file deployed to the camera's writable config partition, served by the camera's own thttpd at `http://<camera-ip>/_notes/`. The camera went from "e-waste" to a fully manageable device.

## Frigate NVR integration

- **RTSP**: `rtsp://<ip>:554/live0.264` (1280×720 H.264 main) and `/live1.264` (352×288 sub) — Frigate's ideal setup: sub-stream for detection, main stream for recording
- **ONVIF**: supported (minimal, but enough for Frigate's auto-discovery)
- **No stream authentication** — Frigate connects without credentials
- **The sweet spot**: 720p H.264 is lightweight enough for Frigate's detector, the sub-stream keeps CPU usage low, the camera draws ~2W, and it's silent (no fan). Old hardware, perfectly modern workflow.

## Features

- **12 live tabs** — every setting the firmware supports, editable from any browser
- **Video**: per-channel stream config (resolution, bitrate, GOP, QP, rate control)
- **OSD**: per-channel overlay (name, timestamp, position, invert color)
- **Network**: static/DHCP with instant IP change + auto-redirect to the new address
- **Motion detection**: per-channel zones, sensitivity, thresholds
- **Privacy masks**: zones that black out areas in the video
- **Accounts**: user management with per-row edit/delete
- **Clock sync**: from your browser (no NTP, no internet needed — the camera auto-corrects on every dashboard visit)
- **Services**: telnet toggle with boot-persistent watchdog
- **Console**: raw access to every firmware command

## Deploy

```bash
python3 deploy.py            # camera defaults to 192.168.1.12
# or
python3 deploy.py 192.168.1.50
```

The script uploads two files to the camera's writable partition and bind-mounts the UI over the unused `_notes/` directory of the stock web root:

```
/etc/conf.d/jovision/webui/index.html   ← the UI
/etc/conf.d/startup.sh                  ← boot hook (re-mounts at every boot)
```

The stock UI at `http://<camera-ip>/` stays fully intact.

## Camera details

| | |
|---|---|
| **Model** | Jovision JVS-N61-NA family (Hosafe-housed) |
| **Hardware ID** | JVS-HI3518EP (internal: H8E-P-10) |
| **SoC** | HiSilicon Hi3518E (ARM926EJ-S, Linux 3.0.8) |
| **Sensor** | OmniVision OV9712 (1/4″, 720p) |
| **Flash** | Macronix MX25L6406E, 8MB SPI NOR |
| **RAM** | 64MB |
| **Firmware** | V2.2.4227 (final — no newer version exists) |

## Security notes

- The firmware **ignores credentials on its API** — treat the camera as unauthenticated on your LAN
- Telnet runs with the vendor's hardcoded root password (`jvbzd`, publicly documented) — use the Services tab to disable it
- **Never port-forward this camera** — keep it on a trusted/isolated LAN
- If you want real authentication in front of the camera, put a reverse proxy with auth between Frigate and the camera

## Remove / Recovery

| Action | Command |
|---|---|
| Remove the custom UI | `rm /etc/conf.d/startup.sh` on the camera, then reboot |
| Factory reset | Camera web UI → System → Factory reset (reformats the config partition) |
| Serial console | 115200 8N1 on the UART pads (always works, regardless of firmware state) |
| Wrong IP rescue | Camera always answers on `169.254.0.1` (link-local, direct cable) |
