#!/bin/bash
# Battery Daemon Control Script

DAEMON_DIR="/Users/kimen/Projects/Mac-Battery-Status-CLI"
DAEMON_SCRIPT="$DAEMON_DIR/battery_daemon.py"
PID_FILE="/tmp/battery_daemon.pid"
LOG_FILE="/tmp/battery_daemon.log"
LAUNCHAGENT_PLIST="$HOME/Library/LaunchAgents/com.user.battery-daemon.plist"

# Check if LaunchAgent is installed
is_launchagent_installed() {
    [ -f "$LAUNCHAGENT_PLIST" ]
}

# Check if LaunchAgent daemon is running
is_launchagent_running() {
    launchctl list | grep -q "com.user.battery-daemon"
}

case "$1" in
    start)
        # Check if LaunchAgent is managing the daemon
        if is_launchagent_installed; then
            if is_launchagent_running; then
                echo "✅ Battery daemon is managed by LaunchAgent (auto-start enabled)"
                echo "Use './daemon_control.sh uninstall' to disable auto-start first"
                exit 1
            else
                echo "🔄 Starting LaunchAgent daemon..."
                launchctl load "$LAUNCHAGENT_PLIST"
                echo "✅ LaunchAgent daemon started"
                exit 0
            fi
        fi
        
        # Manual daemon start
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "Battery daemon already running (PID: $PID)"
                exit 1
            else
                rm -f "$PID_FILE"
            fi
        fi
        
        echo "Starting manual battery daemon..."
        cd "$DAEMON_DIR"
        python3 "$DAEMON_SCRIPT" --interval 60 &
        PID=$!
        echo $PID > "$PID_FILE"
        echo "Battery daemon started (PID: $PID)"
        echo "Log: $LOG_FILE"
        ;;
        
    stop)
        # Handle LaunchAgent daemon
        if is_launchagent_running; then
            echo "🔄 Stopping LaunchAgent daemon..."
            launchctl unload "$LAUNCHAGENT_PLIST"
            sleep 2
            if is_launchagent_running; then
                echo "⚠️ LaunchAgent daemon may still be running"
            else
                echo "✅ LaunchAgent daemon stopped"
            fi
        fi
        
        # Handle manual daemon
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "Stopping manual daemon (PID: $PID)..."
                kill -TERM "$PID"
                sleep 2
                if kill -0 "$PID" 2>/dev/null; then
                    echo "Force killing daemon..."
                    kill -KILL "$PID"
                fi
                rm -f "$PID_FILE"
                echo "Manual daemon stopped"
            else
                echo "Manual daemon not running"
                rm -f "$PID_FILE"
            fi
        elif ! is_launchagent_running; then
            echo "No daemons running"
        fi
        ;;
        
    status)
        # Check LaunchAgent status
        if is_launchagent_installed; then
            if is_launchagent_running; then
                LAUNCH_PID=$(launchctl list | grep "com.user.battery-daemon" | awk '{print $1}')
                echo "✅ LaunchAgent daemon running (PID: $LAUNCH_PID)"
                echo "   Auto-start: ENABLED"
                echo "   Log file: $LOG_FILE"
            else
                echo "⚠️ LaunchAgent installed but not running"
                echo "   Auto-start: DISABLED"
            fi
        fi
        
        # Check manual daemon status
        if [ -f "$PID_FILE" ]; then
            PID=$(cat "$PID_FILE")
            if kill -0 "$PID" 2>/dev/null; then
                echo "✅ Manual daemon running (PID: $PID)"
                echo "   Log file: $LOG_FILE"
            else
                echo "⚠️ Manual daemon not running (stale PID file)"
                rm -f "$PID_FILE"
            fi
        elif ! is_launchagent_installed; then
            echo "❌ No daemons configured"
            echo "Run './daemon_control.sh install' to set up auto-start"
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
        
    install)
        echo "Installing auto-start for battery daemon..."
        ./setup_autostart.sh
        ;;
        
    uninstall)
        echo "Uninstalling auto-start for battery daemon..."
        ./uninstall_autostart.sh
        ;;
        
    *)
        echo "Usage: $0 {start|stop|status|restart|log|install|uninstall}"
        echo ""
        echo "Commands:"
        echo "  start     - Start the battery daemon"
        echo "  stop      - Stop the battery daemon" 
        echo "  status    - Check daemon status"
        echo "  restart   - Restart the daemon"
        echo "  log       - Follow the daemon log"
        echo "  install   - Set up auto-start on login/reboot"
        echo "  uninstall - Remove auto-start"
        exit 1
        ;;
esac