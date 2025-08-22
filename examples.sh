#!/bin/bash

# Mac Battery Status CLI - Example Usage Scripts
# Demonstrates various ways to use the battery analysis tool

echo "Mac Battery Status CLI - Examples"
echo "=================================="
echo

# Check if the CLI tool is available
CLI_SCRIPT="./mac_battery_cli.py"
if [ ! -f "$CLI_SCRIPT" ]; then
    echo "Error: CLI script not found. Run from the project directory."
    exit 1
fi

echo "Example 1: Current Battery Status"
echo "----------------------------------"
python3 "$CLI_SCRIPT" --current
echo

echo "Example 2: Yesterday's Battery Summary"
echo "-------------------------------------"
python3 "$CLI_SCRIPT"
echo

echo "Example 3: Detailed Analysis for Today"
echo "--------------------------------------"
python3 "$CLI_SCRIPT" --date "$(date +%Y-%m-%d)" --format detailed
echo

echo "Example 4: Work Hours Analysis (After 8 AM)"
echo "--------------------------------------------"
python3 "$CLI_SCRIPT" --after 08:00 --format summary
echo

echo "Example 5: JSON Output for Data Processing"
echo "------------------------------------------"
echo "# Saving JSON output to file:"
echo "python3 $CLI_SCRIPT --format json > battery_report.json"
python3 "$CLI_SCRIPT" --format json | head -20
echo "... (truncated)"
echo

echo "Example 6: Verbose Analysis with Debug Info"
echo "-------------------------------------------"
python3 "$CLI_SCRIPT" --verbose | head -10
echo "... (truncated)"
echo

echo "Example 7: Multiple Date Analysis"
echo "---------------------------------"
echo "# Analyzing last 3 days:"
for i in {1..3}; do
    date_to_check=$(date -v-${i}d +%Y-%m-%d 2>/dev/null || date -d "${i} days ago" +%Y-%m-%d 2>/dev/null || echo "2024-01-$(printf %02d $((20-i)))")
    echo "=== $date_to_check ==="
    python3 "$CLI_SCRIPT" --date "$date_to_check" --format summary | grep -E "(Sessions|Total Usage|Total Battery)" | head -3
    echo
done

echo "Example 8: Battery Health Monitoring"
echo "------------------------------------"
echo "# Daily battery usage tracking script:"
echo 'python3 mac_battery_cli.py --current | grep "Battery Level"'
python3 "$CLI_SCRIPT" --current | grep "Battery Level"
echo

echo "Usage Tips:"
echo "----------"
echo "1. Add to your shell profile for easy access:"
echo "   alias battery='python3 $PWD/mac_battery_cli.py'"
echo
echo "2. Create daily monitoring cron job:"
echo "   0 18 * * * python3 $PWD/mac_battery_cli.py --current >> ~/battery_log.txt"
echo
echo "3. Weekly battery analysis:"
echo "   python3 $PWD/mac_battery_cli.py --format detailed > weekly_battery_\$(date +\%Y\%m\%d).txt"
echo
echo "4. JSON processing with jq:"
echo "   python3 $PWD/mac_battery_cli.py --format json | jq '.summary_stats.average_usage_rate_per_hour'"
echo

echo "For more options, run: python3 $CLI_SCRIPT --help"