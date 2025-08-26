#!/bin/bash
# Battery Daemon Control Script

DAEMON_DIR="/Users/kimen/Projects/Mac-Battery-Status-CLI"
DAEMON_SCRIPT="$DAEMON_DIR/battery_daemon.py"
PID_FILE="/tmp/battery_daemon.pid"
LOG_FILE="/tmp/battery_daemon.log"

case "$1" in
    start)
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "Battery daemon already running (PID: $PID)"
                exit 1
            else
                rm -f "$PID_FILE"
            fi
        fi
        
        echo "Starting battery daemon..."
        cd "$DAEMON_DIR"
        python3 "$DAEMON_SCRIPT" --interval 300 &
        PID=$!
        echo $PID > "$PID_FILE"
        echo "Battery daemon started (PID: $PID)"
        echo "Log: $LOG_FILE"
        ;;
        
    stop)
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "Stopping battery daemon (PID: $PID)..."
                kill -TERM "$PID"
                sleep 2
                if kill -0 "$PID" 2>/dev/null; then
                    echo "Force killing daemon..."
                    kill -KILL "$PID"
                fi
                rm -f "$PID_FILE"
                echo "Battery daemon stopped"
            else
                echo "Battery daemon not running"
                rm -f "$PID_FILE"
            fi
        else
            echo "Battery daemon not running (no PID file)"
        fi
        ;;
        
    status)
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "Battery daemon running (PID: $PID)"
                echo "Log file: $LOG_FILE"
            else
                echo "Battery daemon not running (stale PID file)"
                rm -f "$PID_FILE"
            fi
        else
            echo "Battery daemon not running"
        fi
        ;;
        
    restart)
        $0 stop
        sleep 1
        $0 start
        ;;
        
    log)
        if [ -f "$LOG_FILE" ]; then
            tail -f "$LOG_FILE"
        else
            echo "No log file found at $LOG_FILE"
        fi
        ;;
        
    *)
        echo "Usage: $0 {start|stop|status|restart|log}"
        echo ""
        echo "Commands:"
        echo "  start   - Start the battery daemon"
        echo "  stop    - Stop the battery daemon" 
        echo "  status  - Check daemon status"
        echo "  restart - Restart the daemon"
        echo "  log     - Follow the daemon log"
        exit 1
        ;;
esac