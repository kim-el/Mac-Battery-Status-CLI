# Mac Battery Status CLI

A comprehensive command-line tool for analyzing Mac battery usage patterns using pmset logs. This tool detects lid open/close events, calculates session durations, and provides detailed battery usage statistics.

## Features

- **Current Battery Status**: Real-time battery level, charging status, and time remaining
- **Historical Analysis**: Analyze battery usage sessions from pmset logs
- **Session Detection**: Automatically detect laptop usage sessions based on lid events
- **Usage Statistics**: Calculate battery drain rates, session durations, and usage patterns
- **Flexible Date Ranges**: Analyze specific dates or filter by time ranges
- **Multiple Output Formats**: Summary, detailed, and JSON output formats
- **Production Ready**: Error handling, validation, and robust parsing

## Installation

### Quick Install

```bash
# Clone or download the repository
cd ~/Projects/Mac-Battery-Status-CLI

# Run the installer
./install.sh
```

The installer will:
- Verify Python 3 is available
- Make the script executable
- Create a system-wide `mac-battery` command (if permissions allow)
- Test the installation

### Manual Installation

```bash
# Make the script executable
chmod +x mac_battery_cli.py

# Create a symlink for system-wide access (optional)
sudo ln -s "$(pwd)/mac_battery_cli.py" /usr/local/bin/mac-battery
```

## Usage

### Current Battery Status

```bash
# Show current battery level and charging status
mac-battery --current

# With verbose output
mac-battery --current --verbose
```

### Historical Battery Analysis

```bash
# Analyze yesterday's battery usage (default)
mac-battery

# Analyze a specific date
mac-battery --date 2024-01-15

# Analyze sessions after 8 AM only
mac-battery --after 08:00

# Show detailed session breakdown
mac-battery --detailed

# Output in JSON format
mac-battery --format json

# Verbose analysis with debug info
mac-battery --verbose --detailed
```

### Advanced Examples

```bash
# Analyze today's usage after 9 AM with detailed output
mac-battery --date $(date +%Y-%m-%d) --after 09:00 --format detailed

# Get JSON output for programmatic processing
mac-battery --date 2024-01-15 --format json > battery_report.json

# Quick current status check
mac-battery -c

# Analyze work hours only (9 AM - 6 PM equivalent)
mac-battery --after 09:00 --format detailed
```

## Output Formats

### Summary Format (Default)

```
Mac Battery Summary - 2024-01-15
==================================================
Sessions: 3
Total Usage Time: 6.5 hours
Total Battery Used: 45%
Average Usage Rate: 6.92% per hour

Notable Sessions (≥5% battery usage):
09:15-12:30: 18% used (195min)
14:00-17:45: 22% used (225min)
19:30-20:45: 8% used (75min)
```

### Detailed Format

```
Mac Battery Usage Analysis - 2024-01-15
============================================================

SUMMARY STATISTICS:
  Total Sessions: 3
  Total Usage Time: 6.5 hours
  Total Battery Used: 45%
  Average Session Duration: 130.0 minutes
  Average Battery Usage per Session: 15.0%
  Average Usage Rate: 6.92% per hour
  Sessions with Significant Usage (≥5%): 3

DETAILED SESSIONS:
------------------------------------------------------------
Session 1:
  Time: 09:15 - 12:30
  Duration: 195.0 minutes
  Battery: 87% → 69% (used 18%)
  Usage Rate: 5.54% per hour

Session 2:
  Time: 14:00 - 17:45
  Duration: 225.0 minutes
  Battery: 69% → 47% (used 22%)
  Usage Rate: 5.87% per hour
```

### JSON Format

```json
{
  "date": "2024-01-15",
  "summary_stats": {
    "total_sessions": 3,
    "total_usage_time_hours": 6.5,
    "total_battery_used": 45,
    "average_session_duration_minutes": 130.0,
    "average_battery_usage_per_session": 15.0,
    "average_usage_rate_per_hour": 6.92,
    "sessions_with_significant_usage": 3
  },
  "sessions": [
    {
      "start_time": "2024-01-15T09:15:00",
      "end_time": "2024-01-15T12:30:00",
      "start_battery": 87,
      "end_battery": 69,
      "duration_minutes": 195.0,
      "battery_usage": 18,
      "usage_rate_per_hour": 5.54
    }
  ]
}
```

## Command Line Options

| Option | Short | Description |
|--------|-------|-------------|
| `--help` | `-h` | Show help message and exit |
| `--date DATE` | `-d` | Date to analyze (YYYY-MM-DD), default: yesterday |
| `--after TIME` | `-a` | Only analyze sessions after this time (HH:MM) |
| `--format FORMAT` | `-f` | Output format: summary, detailed, json |
| `--current` | `-c` | Show current battery status |
| `--verbose` | `-v` | Enable verbose output with debug info |

## How It Works

### Battery Event Detection

The tool analyzes macOS pmset logs to detect:
- **Lid Open/Wake Events**: When the laptop starts a usage session
- **Lid Close/Sleep Events**: When the laptop ends a usage session
- **Battery Level Changes**: Tracks battery percentage during events

### Session Creation

1. **Session Start**: Detected when lid opens or system wakes with battery level
2. **Session End**: Detected when lid closes or system sleeps with battery level
3. **Duration Calculation**: Time difference between start and end events
4. **Usage Calculation**: Battery percentage difference and hourly drain rate

### Statistics Analysis

- **Total Usage Time**: Sum of all session durations
- **Battery Drain Rate**: Percentage used per hour across all sessions
- **Session Patterns**: Identifies sessions with significant battery usage (≥5%)
- **Average Metrics**: Mean values for duration, usage, and drain rates

## Technical Details

### Requirements

- **macOS**: Uses pmset command for battery logs and status
- **Python 3.6+**: Modern Python with dataclasses support
- **Permissions**: Standard user permissions (no sudo required for reading logs)

### Data Sources

- `pmset -g log`: Historical power management logs
- `pmset -g batt`: Current battery status and charging state

### Log Parsing

The tool uses regex patterns to extract:
- Timestamps in YYYY-MM-DD HH:MM:SS format
- Battery percentages from log entries
- Lid open/close and sleep/wake events
- Charging state changes

## Troubleshooting

### No Sessions Detected

If the tool shows 0 sessions:

1. **Check Date Range**: pmset logs may not go back very far
2. **Verify Lid Events**: Some Macs log differently (desktop vs laptop)
3. **Try Recent Dates**: Use today's date or yesterday
4. **Use Verbose Mode**: Add `--verbose` to see raw log parsing

```bash
# Debug recent activity
mac-battery --date $(date +%Y-%m-%d) --verbose

# Check what logs are available
pmset -g log | head -20
```

### Permission Issues

The tool should work with standard user permissions. If you encounter issues:

```bash
# Test pmset directly
pmset -g batt
pmset -g log | head -10

# Check if the script is executable
ls -la mac_battery_cli.py
```

### Installation Issues

If the installer fails:

```bash
# Manual installation
chmod +x mac_battery_cli.py
python3 mac_battery_cli.py --help

# Create alias in shell profile
echo 'alias mac-battery="python3 ~/Projects/Mac-Battery-Status-CLI/mac_battery_cli.py"' >> ~/.zshrc
```

## Use Cases

### Daily Battery Monitoring

```bash
# Add to daily routine
mac-battery --current
mac-battery --after 08:00
```

### Battery Health Analysis

```bash
# Check multiple days
for date in 2024-01-{10..15}; do
  echo "=== $date ==="
  mac-battery --date $date --format summary
done
```

### Work Session Tracking

```bash
# Analyze work hours
mac-battery --after 09:00 --format detailed > work_battery_$(date +%Y%m%d).txt
```

### JSON Data Processing

```bash
# Export for analysis
mac-battery --date 2024-01-15 --format json | jq '.sessions[].usage_rate_per_hour'
```

## Contributing

This tool was created to provide comprehensive Mac battery analysis. Feel free to extend it with additional features:

- Sleep/wake pattern analysis
- Power adapter usage detection
- Battery health trending
- Integration with other monitoring tools

## License

Created with Claude Code - Production-ready battery analysis for macOS.

## Version History

- **v1.0.0**: Initial release with full battery session analysis
  - Current battery status
  - Historical session detection
  - Multiple output formats
  - Comprehensive CLI interface
  - Production error handling