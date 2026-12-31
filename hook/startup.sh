#!/bin/sh
# ==============================================================
#  Custom boot hook v2 - camera-hosted web UI + telnet control
#
#  Installed at: /etc/conf.d/startup.sh   (writable config partition)
#  Runs at every boot from /home/bashrc.sh, instead of ./startup.sh
#
#  REMOVE:    rm /etc/conf.d/startup.sh  (then reboot)
#  RECOVERY:  - factory reset reformats this partition (hook gone)
#             - even if this script fails, telnetd is already up
#               (bashrc.sh starts it BEFORE calling this hook)
#             - serial console (ttyAMA0 115200) always works
# ==============================================================

# ---- feature switches (1 = on, 0 = off) ----
WEBUI_MOUNT=1       # serve custom web UI at http://<camera-ip>/_notes/
ROOT_PW_CHANGE=0    # use our own root password (needs /etc/conf.d/jovision/passwd)

# ---- 1. camera-hosted web UI ----
if [ "$WEBUI_MOUNT" = "1" ] && [ -d /etc/conf.d/jovision/webui ]; then
        if ! mountpoint /progs/html/_notes 2>/dev/null; then
                mount /etc/conf.d/jovision/webui /progs/html/_notes
        fi
        # bind-mount the telnet control CGI into the CGI path
        if [ -f /etc/conf.d/jovision/webui/telnetctl.cgi ]; then
                if ! mountpoint /progs/html/cgi-bin/telnetctl.cgi 2>/dev/null; then
                        mount -o bind /etc/conf.d/jovision/webui/telnetctl.cgi /progs/html/cgi-bin/transfer_8127 2>/dev/null
                fi
        fi
fi

# ---- 2. root password: bind-mount our own passwd over /etc/passwd ----
if [ "$ROOT_PW_CHANGE" = "1" ] && [ -f /etc/conf.d/jovision/passwd ]; then
        if ! mountpoint /etc/passwd 2>/dev/null; then
                mount /etc/conf.d/jovision/passwd /etc/passwd
        fi
fi

# ---- 3. telnet watchdog: respects the GUI toggle (flag file) ----
(
    while true; do
        if [ -f /etc/conf.d/.telnet_disabled ]; then
            killall telnetd 2>/dev/null
        else
            pidof telnetd > /dev/null 2>&1 || telnetd 2>/dev/null
        fi
        sleep 3
    done
) &

echo "[jvs-hook] custom boot hook active" >/var/jvs_hook.log

# ---- 4. stock camera startup (MUST always run) ----
cd /progs
./startup.sh &
