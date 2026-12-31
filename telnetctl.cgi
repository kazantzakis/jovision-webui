#!/bin/sh
echo "Content-type: application/json"
echo ""
case "$QUERY_STRING" in
    *action=stop*)
        killall telnetd 2>/dev/null
        echo "1" > /etc/conf.d/.telnet_disabled
        echo '{"status":"stopped"}'
        ;;
    *action=start*)
        rm -f /etc/conf.d/.telnet_disabled
        echo '{"status":"running"}'
        ;;
    *)
        if pidof telnetd > /dev/null 2>&1; then
            echo '{"status":"running"}'
        else
            echo '{"status":"stopped"}'
        fi
        ;;
esac
