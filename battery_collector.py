#!/usr/bin/env python3
"""
Battery Data Collector - Populates SQLite database with battery session data
Runs periodically to collect and process battery events
"""

import sqlite3
import subprocess
import re
import json
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional

class BatteryDataCollector:
    def __init__(self, db_path: str = "~/.macbook_battery.db"):
        self.db_path = db_path.replace("~", "/Users/kimen")
        self.conn = sqlite3.connect(self.db_path)
        self.setup_database()
    
    def setup_database(self):
        """Ensure database tables exist"""
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS battery_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                event_type TEXT,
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
        
        # Indexes for performance
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_events_timestamp ON battery_events(timestamp)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_events_date ON battery_events(DATE(timestamp))")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_date ON battery_sessions(date)")
        
        self.conn.commit()
    
    def collect_from_pmset_logs(self, days_back: int = 1):
        """Collect battery events from pmset logs and process into sessions"""
        print(f"Collecting battery data from last {days_back} days...")
        
        # Get pmset log data
        try:
            result = subprocess.run(['pmset', '-g', 'log'], capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                print("Failed to get pmset logs")
                return
            
            log_lines = result.stdout.strip().split('\n')
            print(f"Processing {len(log_lines)} log entries...")
            
        except subprocess.TimeoutExpired:
            print("pmset command timed out")
            return
        except Exception as e:
            print(f"Error running pmset: {e}")
            return
        
        # Parse battery events
        events = self.parse_battery_events(log_lines)
        print(f"Found {len(events)} battery events")
        
        # Store events in database
        self.store_events(events)
        
        # Process events into sessions
        sessions = self.process_events_into_sessions(events)
        print(f"Created {len(sessions)} battery sessions")
        
        # Store sessions
        self.store_sessions(sessions)
        
        print("Data collection complete!")
    
    def parse_battery_events(self, log_lines: List[str]) -> List[Dict]:
        """Parse pmset log lines into battery events"""
        events = []
        
        # Patterns for battery events
        wake_pattern = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*Wake.*lid.*Using BATT.*Charge:(\d+)%')
        sleep_pattern = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*Entering Sleep.*Clamshell.*Using Batt.*Charge:(\d+)%')
        display_on_pattern = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}).*Display is turned on')
        
        for line in log_lines:
            # Wake events (lid open)
            match = wake_pattern.search(line)
            if match:
                timestamp_str, battery_level = match.groups()
                events.append({
                    'timestamp': datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S'),
                    'event_type': 'wake',
                    'battery_level': int(battery_level),
                    'is_charging': False,
                    'details': 'Lid opened'
                })
                continue
            
            # Sleep events (lid close) 
            match = sleep_pattern.search(line)
            if match:
                timestamp_str, battery_level = match.groups()
                events.append({
                    'timestamp': datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S'),
                    'event_type': 'sleep',
                    'battery_level': int(battery_level),
                    'is_charging': False,
                    'details': 'Clamshell sleep'
                })
                continue
            
            # Display events
            match = display_on_pattern.search(line)
            if match:
                timestamp_str = match.groups()[0]
                events.append({
                    'timestamp': datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S'),
                    'event_type': 'display_on',
                    'battery_level': None,  # Will be filled by nearby events
                    'is_charging': False,
                    'details': 'Display turned on'
                })
        
        return sorted(events, key=lambda x: x['timestamp'])
    
    def store_events(self, events: List[Dict]):
        """Store battery events in database"""
        for event in events:
            # Check if event already exists (avoid duplicates)
            cursor = self.conn.execute("""
                SELECT COUNT(*) FROM battery_events 
                WHERE timestamp = ? AND event_type = ?
            """, (event['timestamp'], event['event_type']))
            
            if cursor.fetchone()[0] == 0:  # Event doesn't exist
                self.conn.execute("""
                    INSERT INTO battery_events (timestamp, event_type, battery_level, is_charging, details)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    event['timestamp'], 
                    event['event_type'], 
                    event['battery_level'], 
                    event['is_charging'], 
                    event['details']
                ))
        
        self.conn.commit()
    
    def process_events_into_sessions(self, events: List[Dict]) -> List[Dict]:
        """Process battery events into usage sessions"""
        sessions = []
        
        # Group events by date and find wake/sleep pairs
        current_wake = None
        
        for event in events:
            if event['event_type'] == 'wake' and event['battery_level'] is not None:
                current_wake = event
            
            elif event['event_type'] == 'sleep' and current_wake and event['battery_level'] is not None:
                # Create session from wake to sleep
                duration = (event['timestamp'] - current_wake['timestamp']).total_seconds() / 60
                
                # Only create session if duration is reasonable (1 minute to 24 hours)
                if 1 <= duration <= 1440:
                    battery_usage = current_wake['battery_level'] - event['battery_level']
                    usage_rate = (battery_usage / duration * 60) if duration > 0 else 0
                    
                    session = {
                        'date': current_wake['timestamp'].date(),
                        'start_time': current_wake['timestamp'],
                        'end_time': event['timestamp'],
                        'start_battery': current_wake['battery_level'],
                        'end_battery': event['battery_level'],
                        'duration_minutes': duration,
                        'battery_usage': battery_usage,
                        'usage_rate_per_hour': usage_rate
                    }
                    sessions.append(session)
                
                current_wake = None
        
        return sessions
    
    def store_sessions(self, sessions: List[Dict]):
        """Store battery sessions in database"""
        for session in sessions:
            # Check if session already exists (avoid duplicates)
            cursor = self.conn.execute("""
                SELECT COUNT(*) FROM battery_sessions 
                WHERE start_time = ? AND end_time = ?
            """, (session['start_time'], session['end_time']))
            
            if cursor.fetchone()[0] == 0:  # Session doesn't exist
                self.conn.execute("""
                    INSERT INTO battery_sessions 
                    (date, start_time, end_time, start_battery, end_battery, 
                     duration_minutes, battery_usage, usage_rate_per_hour)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    session['date'],
                    session['start_time'],
                    session['end_time'],
                    session['start_battery'],
                    session['end_battery'],
                    session['duration_minutes'],
                    session['battery_usage'],
                    session['usage_rate_per_hour']
                ))
        
        self.conn.commit()
    
    def get_database_stats(self):
        """Get statistics about stored data"""
        events_count = self.conn.execute("SELECT COUNT(*) FROM battery_events").fetchone()[0]
        sessions_count = self.conn.execute("SELECT COUNT(*) FROM battery_sessions").fetchone()[0]
        
        date_range = self.conn.execute("""
            SELECT MIN(date), MAX(date) FROM battery_sessions
        """).fetchone()
        
        return {
            'events_count': events_count,
            'sessions_count': sessions_count,
            'date_range': date_range
        }

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Battery Data Collector")
    parser.add_argument("--days", type=int, default=7, help="Number of days to collect (default: 7)")
    parser.add_argument("--stats", action="store_true", help="Show database statistics")
    
    args = parser.parse_args()
    
    collector = BatteryDataCollector()
    
    if args.stats:
        stats = collector.get_database_stats()
        print("Database Statistics:")
        print(f"  Battery Events: {stats['events_count']}")
        print(f"  Battery Sessions: {stats['sessions_count']}")
        if stats['date_range'][0]:
            print(f"  Date Range: {stats['date_range'][0]} to {stats['date_range'][1]}")
    else:
        collector.collect_from_pmset_logs(args.days)

if __name__ == "__main__":
    main()