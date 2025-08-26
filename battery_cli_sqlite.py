#!/usr/bin/env python3
"""
Mac Battery CLI - SQLite Version
Ultra-fast battery session analysis using local SQLite database
"""

import sqlite3
import json
import subprocess
import argparse
import time
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class BatterySession:
    start_time: datetime
    end_time: datetime
    start_battery: int
    end_battery: int
    duration_minutes: float
    battery_usage: int
    usage_rate_per_hour: float

class BatteryDB:
    def __init__(self, db_path: str = "~/.macbook_battery.db"):
        self.db_path = db_path.replace("~", "/Users/kimen")
        self.conn = sqlite3.connect(self.db_path)
        self.setup_database()
    
    def setup_database(self):
        """Create database tables if they don't exist"""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS battery_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                event_type TEXT,  -- 'wake', 'sleep', 'status'
                battery_level INTEGER,
                is_charging BOOLEAN,
                details TEXT
            )
        """)
        
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS battery_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE,
                start_time DATETIME,
                end_time DATETIME,
                start_battery INTEGER,
                end_battery INTEGER,
                duration_minutes REAL,
                battery_usage INTEGER,
                usage_rate_per_hour REAL
            )
        """)
        
        # Create indexes for fast queries
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_events_date ON battery_events(DATE(timestamp))")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_date ON battery_sessions(date)")
        self.conn.commit()
    
    def store_battery_event(self, event_type: str, battery_level: int, is_charging: bool, details: str = ""):
        """Store a single battery event"""
        self.conn.execute("""
            INSERT INTO battery_events (timestamp, event_type, battery_level, is_charging, details)
            VALUES (?, ?, ?, ?, ?)
        """, (datetime.now(), event_type, battery_level, is_charging, details))
        self.conn.commit()
    
    def get_sessions_for_date(self, date: str) -> List[BatterySession]:
        """Get battery sessions for a specific date - INSTANT query"""
        cursor = self.conn.execute("""
            SELECT start_time, end_time, start_battery, end_battery,
                   duration_minutes, battery_usage, usage_rate_per_hour
            FROM battery_sessions
            WHERE date = ?
            ORDER BY start_time
        """, (date,))
        
        sessions = []
        for row in cursor.fetchall():
            sessions.append(BatterySession(
                start_time=datetime.fromisoformat(row[0]),
                end_time=datetime.fromisoformat(row[1]),
                start_battery=row[2],
                end_battery=row[3],
                duration_minutes=row[4],
                battery_usage=row[5],
                usage_rate_per_hour=row[6]
            ))
        return sessions
    
    def get_current_battery_status(self):
        """Get current battery status"""
        try:
            result = subprocess.run(['pmset', '-g', 'batt'], capture_output=True, text=True)
            if result.returncode == 0:
                output = result.stdout
                # Parse battery level
                if 'InternalBattery' in output:
                    parts = output.split('\t')[1].split(';')
                    battery_level = int(parts[0].replace('%', ''))
                    is_charging = 'charging' in output.lower()
                    time_remaining = "Unknown"
                    
                    if len(parts) > 1:
                        time_part = parts[1].strip()
                        if 'remaining' in time_part:
                            time_remaining = time_part.replace(' remaining', '')
                    
                    return {
                        'level': battery_level,
                        'charging': is_charging,
                        'time_remaining': time_remaining
                    }
            return None
        except Exception:
            return None
    
    def get_week_summary(self, end_date: str) -> dict:
        """Get week summary - INSTANT analytics query"""
        start_date = (datetime.strptime(end_date, '%Y-%m-%d') - timedelta(days=7)).strftime('%Y-%m-%d')
        
        cursor = self.conn.execute("""
            SELECT 
                date,
                COUNT(*) as sessions,
                ROUND(SUM(duration_minutes)/60.0, 1) as total_hours,
                SUM(battery_usage) as total_battery_used,
                ROUND(AVG(usage_rate_per_hour), 1) as avg_rate
            FROM battery_sessions
            WHERE date >= ? AND date <= ?
            GROUP BY date
            ORDER BY date DESC
        """, (start_date, end_date))
        
        week_data = cursor.fetchall()
        return {
            'days': week_data,
            'week_total_hours': sum(row[2] for row in week_data),
            'week_total_battery': sum(row[3] for row in week_data),
            'week_avg_rate': sum(row[4] for row in week_data) / len(week_data) if week_data else 0
        }
    
    def get_usage_patterns(self) -> dict:
        """Analyze usage patterns - INSTANT analytics"""
        cursor = self.conn.execute("""
            SELECT 
                strftime('%H', start_time) as hour,
                COUNT(*) as session_count,
                ROUND(AVG(battery_usage), 1) as avg_usage,
                ROUND(AVG(duration_minutes), 1) as avg_duration
            FROM battery_sessions
            WHERE date >= date('now', '-30 days')
            GROUP BY hour
            ORDER BY session_count DESC
        """)
        
        return cursor.fetchall()

class BatteryAnalyzer:
    def __init__(self):
        self.db = BatteryDB()
    
    def display_current_status(self):
        """Show current battery status"""
        status = self.db.get_current_battery_status()
        if status:
            print("Current Battery Status:")
            print("=" * 30)
            print(f"Battery Level: {status['level']}%")
            print(f"Status: {'Charging' if status['charging'] else 'Not Charging'}")
            print(f"Time Remaining: {status['time_remaining']}")
        else:
            print("Could not retrieve battery status")
    
    def display_sessions_for_date(self, date: str, format_type: str = "summary"):
        """Display battery sessions for a specific date"""
        sessions = self.db.get_sessions_for_date(date)
        
        if not sessions:
            print(f"No battery sessions found for {date}")
            return
        
        total_usage_time = sum(s.duration_minutes for s in sessions) / 60
        total_battery_used = sum(s.battery_usage for s in sessions)
        avg_rate = total_battery_used / total_usage_time if total_usage_time > 0 else 0
        significant_sessions = [s for s in sessions if s.battery_usage >= 5]
        
        print(f"Mac Battery Usage Analysis - {date}")
        print("=" * 60)
        print()
        print("SUMMARY STATISTICS:")
        print(f"  Total Sessions: {len(sessions)}")
        print(f"  Total Usage Time: {total_usage_time:.2f} hours")
        print(f"  Total Battery Used: {total_battery_used}%")
        print(f"  Average Session Duration: {sum(s.duration_minutes for s in sessions)/len(sessions):.1f} minutes")
        print(f"  Average Battery Usage per Session: {total_battery_used/len(sessions):.1f}%")
        print(f"  Average Usage Rate: {avg_rate:.2f}% per hour")
        print(f"  Sessions with Significant Usage (≥5%): {len(significant_sessions)}")
        
        if format_type == "detailed":
            print()
            print("DETAILED SESSIONS:")
            print("-" * 60)
            for i, session in enumerate(sessions, 1):
                print(f"Session {i}:")
                print(f"  Time: {session.start_time.strftime('%H:%M')} - {session.end_time.strftime('%H:%M')}")
                print(f"  Duration: {session.duration_minutes:.1f} minutes")
                print(f"  Battery: {session.start_battery}% → {session.end_battery}% (used {session.battery_usage}%)")
                print(f"  Usage Rate: {session.usage_rate_per_hour:.2f}% per hour")
                print()
        
        elif format_type == "timeline":
            print()
            print(f"📋 Complete Lid Open/Close Timeline - {date}")
            print()
            for i, session in enumerate(sessions, 1):
                duration_hours = int(session.duration_minutes // 60)
                duration_mins = int(session.duration_minutes % 60)
                duration_str = f"{duration_hours} hour{'s' if duration_hours != 1 else ''} {duration_mins} minutes" if duration_hours > 0 else f"{duration_mins} minutes"
                
                print(f"Session {i}:")
                print()
                print(f"  - 🟢 OPEN: {session.start_time.strftime('%I:%M %p').lstrip('0')} - Battery: {session.start_battery}% (lid opened)")
                print(f"  - 🔴 CLOSE: {session.end_time.strftime('%I:%M %p').lstrip('0')} - Battery: {session.end_battery}% (clamshell sleep)")
                # Fix charging display - show charging rate format
                if session.battery_usage < 0:
                    # Calculate charging rate per minute
                    charging_rate_per_min = abs(session.battery_usage) / session.duration_minutes
                    battery_change = f"Battery used: 🔋 Charging at {charging_rate_per_min:.1f}% per min"
                else:
                    battery_change = f"Battery used: {session.battery_usage}%"
                print(f"  - Duration: {duration_str} | {battery_change}")
                print()
    
    def display_week_summary(self, end_date: str):
        """Display weekly summary with analytics"""
        week_data = self.db.get_week_summary(end_date)
        
        print(f"Weekly Battery Usage Summary (ending {end_date})")
        print("=" * 60)
        print()
        print("Daily Breakdown:")
        print("-" * 40)
        for date, sessions, hours, battery, rate in week_data['days']:
            print(f"{date}: {sessions} sessions, {hours}h usage, {battery}% battery, {rate}%/h rate")
        
        print()
        print("Week Totals:")
        print(f"  Total Usage Time: {week_data['week_total_hours']:.1f} hours")
        print(f"  Total Battery Used: {week_data['week_total_battery']}%")
        print(f"  Average Usage Rate: {week_data['week_avg_rate']:.1f}% per hour")
    
    def display_usage_patterns(self):
        """Display usage pattern analysis"""
        patterns = self.db.get_usage_patterns()
        
        print("Usage Patterns (Last 30 Days)")
        print("=" * 40)
        print("Hour | Sessions | Avg Usage | Avg Duration")
        print("-" * 40)
        for hour, count, usage, duration in patterns[:12]:  # Top 12 hours
            print(f"{hour:2s}:00 | {count:8d} | {usage:8.1f}% | {duration:11.1f}m")

def main():
    parser = argparse.ArgumentParser(description="Mac Battery Status CLI - SQLite Version")
    parser.add_argument("--current", action="store_true", help="Show current battery status")
    parser.add_argument("--date", type=str, help="Analyze specific date (YYYY-MM-DD)")
    parser.add_argument("--format", choices=["summary", "detailed", "timeline"], default="summary", help="Output format")
    parser.add_argument("--week", action="store_true", help="Show weekly summary")
    parser.add_argument("--patterns", action="store_true", help="Show usage patterns")
    parser.add_argument("--benchmark", action="store_true", help="Run performance benchmark")
    
    args = parser.parse_args()
    analyzer = BatteryAnalyzer()
    
    if args.benchmark:
        # Performance benchmark
        print("Running performance benchmark...")
        start_time = time.time()
        
        # Simulate multiple queries
        for i in range(100):
            analyzer.db.get_sessions_for_date('2025-08-22')
        
        end_time = time.time()
        avg_time = (end_time - start_time) / 100
        print(f"Average query time: {avg_time*1000:.2f}ms")
        print(f"Queries per second: {1/avg_time:.0f}")
        return
    
    if args.current:
        analyzer.display_current_status()
    elif args.week:
        today = datetime.now().strftime('%Y-%m-%d')
        analyzer.display_week_summary(today)
    elif args.patterns:
        analyzer.display_usage_patterns()
    else:
        # Default: show sessions for specified date or yesterday
        if args.date:
            target_date = args.date
        else:
            yesterday = datetime.now() - timedelta(days=1)
            target_date = yesterday.strftime('%Y-%m-%d')
        
        analyzer.display_sessions_for_date(target_date, args.format)

if __name__ == "__main__":
    main()