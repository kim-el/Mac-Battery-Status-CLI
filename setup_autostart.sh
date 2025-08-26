#!/bin/bash
# Setup LaunchAgent for Battery Daemon Auto-start

PROJECT_DIR="/Users/kimen/Projects/Mac-Battery-Status-CLI"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.user.battery-daemon.plist"
PLIST_SOURCE="$PROJECT_DIR/$PLIST_NAME"
PLIST_TARGET="$LAUNCH_AGENTS_DIR/$PLIST_NAME"

echo "Setting up Battery Daemon auto-start..."

# Create LaunchAgents directory if it doesn't exist
if [ ! -d "$LAUNCH_AGENTS_DIR" ]; then
    echo "Creating LaunchAgents directory..."
    mkdir -p "$LAUNCH_AGENTS_DIR"
fi

# Check if daemon is already loaded
if launchctl list | grep -q "com.user.battery-daemon"; then
    echo "Battery daemon is already installed. Unloading first..."
    launchctl unload "$PLIST_TARGET" 2>/dev/null
fi

# Detect Python path
PYTHON_PATH=$(which python3)
if [ -z "$PYTHON_PATH" ]; then
    echo "❌ Python 3 not found. Please install Python 3."
    exit 1
fi

echo "Using Python at: $PYTHON_PATH"

# Update plist with correct Python path
echo "Installing LaunchAgent..."
sed "s|/opt/homebrew/bin/python3|$PYTHON_PATH|g" "$PLIST_SOURCE" > "$PLIST_TARGET"

if [ ! -f "$PLIST_TARGET" ]; then
    echo "❌ Failed to copy plist file"
    exit 1
fi

# Load the LaunchAgent
echo "Loading LaunchAgent..."
if launchctl load "$PLIST_TARGET"; then
    echo "✅ Battery daemon auto-start installed successfully!"
    echo ""
    echo "The daemon will now:"
    echo "  • Start automatically on login/reboot"
    echo "  • Restart if it crashes"
    echo "  • Collect battery data every 5 minutes"
    echo ""
    echo "Verify installation:"
    echo "  launchctl list | grep battery"
    echo "  ./battery status"
else
    echo "❌ Failed to load LaunchAgent"
    exit 1
fi