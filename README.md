# Jovision / Hosafe IPC — Custom Web UI

A modern, single-file web UI for the Jovision JVS-HI3518EP camera
(Hosafe-housed JVS-N61-NA family, firmware V2.2.4227 — the final one).

It talks to the camera's own CGI API (`/cgi-bin/jvsweb.cgi`) and can run in
two modes:

* **LIVE** — when served *from the camera* (`http://<camera>/_notes/`) the
  page is same-origin with the CGI, so it reads settings automatically.
* **MANUAL** — opened as a plain file, it can still *send* every command
  (responses appear in the response drawer); "view JSON" links + paste
  import bring current values into the forms.

## Deploy

    python3 deploy.py            # camera defaults to 192.168.1.12

The script uploads two files to the camera's writable config partition and
bind-mounts the UI over the unused `_notes` directory of the stock web root:

    /etc/conf.d/jovision/webui/index.html   <- the UI
    /etc/conf.d/startup.sh                  <- boot hook (re-mounts at boot)
    http://<camera>/_notes/                 <- the result

The stock UI at `http://<camera>/` stays fully intact.

## Files

| file | purpose |
|---|---|
| `index.html` | the UI — no dependencies, works offline |
| `hook/startup.sh` | boot hook installed to `/etc/conf.d/startup.sh` |
| `deploy.py` | one-command deployment (temporary HTTP server + telnet) |

## Features

Dashboard (device info, live snapshot preview, RTSP links),
Video (both streams: resolution/fps/bitrate/GOP/QP/audio), Image, OSD,
**Network (the IP changer)**, Accounts, Motion detection zones, Privacy
masks, Email alarm, Audio detection, Audio, System (device name/timezone,
browser clock sync, reboot/reset), and a raw **Console** that can run every
command the firmware advertises.

## Security notes (read this)

* The camera firmware **ignores credentials on its API**. This UI does not
  change that — treat the camera as unauthenticated and keep it on a
  trusted LAN. Never port-forward it.
* The boot hook can optionally (flags inside `hook/startup.sh`):
  * `ROOT_PW_CHANGE=1` — bind-mount a custom root password (requires
    `/etc/conf.d/jovision/passwd`), replacing the public vendor default
    `jvbzd`
  * `KILL_TELNETD=1` — stop telnet entirely at boot
* Undo everything: `rm /etc/conf.d/startup.sh` and reboot, or factory-reset
  the camera (reformats the config partition).

## Rescue paths

* Wrong IP: the camera always answers on **169.254.0.1** (direct cable,
  link-local), or falls back to DHCP if `interface.cfg` is invalid.
* Broken hook: telnet is started *before* the hook runs, so it stays
  reachable; serial console (115200 8N1) always works.
