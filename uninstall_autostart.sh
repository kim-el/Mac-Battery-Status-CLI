#!/bin/bash
# Uninstall LaunchAgent for Battery Daemon

LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.user.battery-daemon.plist"
PLIST_TARGET="$LAUNCH_AGENTS_DIR/$PLIST_NAME"

echo "Uninstalling Battery Daemon auto-start..."

# Check if LaunchAgent exists
if [ ! -f "$PLIST_TARGET" ]; then
    echo "⚠️  Battery daemon auto-start is not installed"
    exit 0
fi

# Check if daemon is loaded
if launchctl list | grep -q "com.user.battery-daemon"; then
    echo "Stopping and unloading LaunchAgent..."
    launchctl unload "$PLIST_TARGET"
    
    # Wait a moment for clean shutdown
    sleep 2
    
    if launchctl list | grep -q "com.user.battery-daemon"; then
        echo "⚠️  LaunchAgent may still be running"
    else
        echo "✅ LaunchAgent stopped successfully"
    fi
else
    echo "LaunchAgent was not running"
fi

# Remove plist file
echo "Removing LaunchAgent file..."
rm -f "$PLIST_TARGET"

if [ ! -f "$PLIST_TARGET" ]; then
    echo "✅ Battery daemon auto-start uninstalled successfully!"
    echo ""
    echo "The daemon will no longer:"
    echo "  • Start automatically on login/reboot"
    echo "  • Restart if it crashes"
    echo ""
    echo "You can still run it manually:"
    echo "  ./daemon_control.sh start"
else
    echo "❌ Failed to remove plist file"
    exit 1
fi