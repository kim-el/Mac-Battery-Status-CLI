# Mac Battery Status CLI - Quick Start

## 🚀 Ready to Use!

Your Mac Battery Status CLI is ready! Here are the most common commands:

### Basic Usage

```bash
cd ~/Projects/Mac-Battery-Status-CLI

# Show current battery status
./mac_battery_cli.py --current

# Analyze yesterday's battery usage (default)
./mac_battery_cli.py

# Show today's active session
./mac_battery_cli.py --date $(date +%Y-%m-%d) --active

# Detailed analysis of August 22nd (your test data)
./mac_battery_cli.py --date 2025-08-22 --after 14:00 --format detailed
```

### Your Specific Use Cases

```bash
# Reproduce the analysis we just did for Aug 22nd
./mac_battery_cli.py --date 2025-08-22 --after 14:00

# Check current active session (like now)
./mac_battery_cli.py --active

# Work day analysis (after 8 AM)
./mac_battery_cli.py --after 08:00

# Export data to JSON for further analysis
./mac_battery_cli.py --format json > battery_data.json
```

### Sample Output

```
Mac Battery Usage Analysis - 2025-08-22
============================================================

SUMMARY STATISTICS:
  Total Sessions: 4
  Total Usage Time: 4.12 hours
  Total Battery Used: 41%
  Average Session Duration: 61.9 minutes
  Average Battery Usage per Session: 10.2%
  Average Usage Rate: 9.77% per hour
  Sessions with Significant Usage (≥5%): 2

DETAILED SESSIONS:
------------------------------------------------------------
Session 1: 14:44 - 16:20 | 67% → 52% (15% used, 96.5 min)
Session 2: 18:57 - 19:04 | 52% → 51% (1% used, 7.8 min)
Session 3: 19:17 - 19:32 | 51% → 48% (3% used, 15.3 min)
Session 4: 20:37 - 22:44 | 48% → 26% (22% used, 127.8 min)
```

## 🔧 All Available Options

```bash
./mac_battery_cli.py --help
```

**Key Flags:**
- `--current` - Show current battery status
- `--date YYYY-MM-DD` - Analyze specific date
- `--after HH:MM` - Filter sessions after time
- `--format [summary|detailed|json]` - Output format
- `--active` - Show only active sessions
- `--include-active` - Show both completed and active
- `--verbose` - Debug output

## 🏃‍♂️ Next Time You Want This Data

Instead of asking me to analyze battery logs manually, just run:

```bash
cd ~/Projects/Mac-Battery-Status-CLI
./mac_battery_cli.py --date 2025-08-22 --format detailed
```

The CLI does exactly what we did manually but instantly! ⚡️