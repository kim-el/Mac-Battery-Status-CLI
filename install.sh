#!/bin/bash

# Installation script for Mac Battery Status CLI
# This script sets up the Mac Battery Status CLI tool for easy system-wide access.

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLI_SCRIPT="$SCRIPT_DIR/mac_battery_cli.py"

echo -e "${GREEN}Mac Battery Status CLI Installer${NC}"
echo "=================================="
echo

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed or not in PATH${NC}"
    echo "Please install Python 3 and try again."
    exit 1
fi

echo -e "${GREEN}✓${NC} Python 3 found: $(python3 --version)"

# Check if the CLI script exists
if [ ! -f "$CLI_SCRIPT" ]; then
    echo -e "${RED}Error: CLI script not found at $CLI_SCRIPT${NC}"
    exit 1
fi

echo -e "${GREEN}✓${NC} CLI script found"

# Make the script executable
chmod +x "$CLI_SCRIPT"
echo -e "${GREEN}✓${NC} Made CLI script executable"

# Create symlink in /usr/local/bin (if it exists and is writable)
INSTALL_DIR="/usr/local/bin"
SYMLINK_NAME="mac-battery"

if [ -d "$INSTALL_DIR" ] && [ -w "$INSTALL_DIR" ]; then
    # Remove existing symlink if it exists
    if [ -L "$INSTALL_DIR/$SYMLINK_NAME" ]; then
        rm "$INSTALL_DIR/$SYMLINK_NAME"
        echo -e "${YELLOW}Removed existing symlink${NC}"
    fi
    
    # Create new symlink
    ln -s "$CLI_SCRIPT" "$INSTALL_DIR/$SYMLINK_NAME"
    echo -e "${GREEN}✓${NC} Created symlink: $INSTALL_DIR/$SYMLINK_NAME"
    echo
    echo -e "${GREEN}Installation complete!${NC}"
    echo
    echo "You can now use the tool with:"
    echo "  mac-battery --help"
    echo "  mac-battery --current"
    echo "  mac-battery --detailed"
    echo
else
    echo -e "${YELLOW}Warning: Cannot write to $INSTALL_DIR${NC}"
    echo "You can still use the tool directly:"
    echo "  $CLI_SCRIPT --help"
    echo
    echo "To install system-wide, run:"
    echo "  sudo ln -s '$CLI_SCRIPT' '$INSTALL_DIR/$SYMLINK_NAME'"
fi

# Test the installation
echo "Testing installation..."
if command -v mac-battery &> /dev/null; then
    echo -e "${GREEN}✓${NC} Installation test passed"
    echo
    echo "Running current battery status test:"
    mac-battery --current
else
    echo -e "${YELLOW}Note: 'mac-battery' command not in PATH${NC}"
    echo "You can still use: python3 '$CLI_SCRIPT'"
fi

echo
echo "For help and examples, run: mac-battery --help"