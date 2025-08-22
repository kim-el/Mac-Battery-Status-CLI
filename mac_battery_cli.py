#!/usr/bin/env python3
"""
Mac Battery Status CLI Tool

A comprehensive CLI tool for analyzing Mac battery usage sessions using pmset logs.
Detects lid open/close events, calculates session durations, and provides battery usage statistics.

Author: Claude Code
Version: 1.0.0
"""

import argparse
import subprocess
import json
import re
from datetime import datetime, timedelta, date
from typing import List, Dict, Optional, Tuple
import sys
from dataclasses import dataclass


@dataclass
class BatteryEvent:
    """Represents a battery event from pmset logs."""
    timestamp: datetime
    event_type: str
    battery_level: Optional[int] = None
    raw_line: str = ""


@dataclass
class BatterySession:
    """Represents a battery usage session between lid open/close events."""
    start_time: datetime
    end_time: datetime
    start_battery: int
    end_battery: int
    duration_minutes: float
    battery_usage: int
    usage_rate_per_hour: float


@dataclass
class ActiveBatterySession:
    """Represents an active (ongoing) battery usage session."""
    start_time: datetime
    start_battery: int
    current_battery: int
    duration_minutes: float
    battery_usage: int
    usage_rate_per_hour: float
    is_active: bool = True


class MacBatteryAnalyzer:
    """Main class for analyzing Mac battery usage."""

    def __init__(self):
        # Updated regex to match actual pmset log format
        self.battery_regex = re.compile(r'Charge:(\d+)%')
        self.time_regex = re.compile(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})')
        
        # Patterns for detecting different event types
        self.wake_pattern = re.compile(r'Wake.*lid.*Using BATT.*Charge:(\d+)%', re.IGNORECASE)
        self.sleep_pattern = re.compile(r'Entering Sleep.*Clamshell.*Using Batt.*Charge:(\d+)%', re.IGNORECASE)
        self.display_on_pattern = re.compile(r'Display is turned on')
        self.display_off_pattern = re.compile(r'Display is turned off')
    
    def get_current_battery_status(self) -> Dict:
        """Get current battery status using pmset."""
        try:
            result = subprocess.run(['pmset', '-g', 'batt'], 
                                  capture_output=True, text=True, check=True)
            
            status = {}
            lines = result.stdout.strip().split('\n')
            
            for line in lines:
                if 'InternalBattery' in line:
                    # Extract battery percentage - try both formats
                    battery_match = self.battery_regex.search(line)
                    if battery_match:
                        status['battery_level'] = int(battery_match.group(1))
                    else:
                        # Try alternative format for current battery status
                        alt_battery_regex = re.compile(r'(\d+)%;')
                        alt_match = alt_battery_regex.search(line)
                        if alt_match:
                            status['battery_level'] = int(alt_match.group(1))
                    
                    # Extract charging status
                    if 'charging' in line.lower():
                        status['charging'] = True
                    elif 'discharging' in line.lower():
                        status['charging'] = False
                    else:
                        status['charging'] = None
                    
                    # Extract time remaining
                    if 'no estimate' in line.lower():
                        status['time_remaining'] = 'No estimate'
                    elif ':' in line:
                        time_parts = re.findall(r'(\d+:\d+)', line)
                        if time_parts:
                            status['time_remaining'] = time_parts[0]
                    
                    status['raw_output'] = line
            
            return status
        
        except subprocess.CalledProcessError as e:
            return {'error': f'Failed to get battery status: {e}'}
    
    def get_pmset_logs(self, target_date: date, after_time: str = None) -> List[str]:
        """Get pmset logs for a specific date."""
        try:
            # Format date for pmset log command
            date_str = target_date.strftime('%Y-%m-%d')
            
            # Get logs using pmset
            result = subprocess.run(['pmset', '-g', 'log'], 
                                  capture_output=True, text=True, check=True)
            
            lines = result.stdout.strip().split('\n')
            filtered_lines = []
            
            for line in lines:
                # Filter by date
                if date_str in line:
                    # Apply time filtering if specified
                    if after_time:
                        time_match = self.time_regex.search(line)
                        if time_match:
                            line_time = datetime.strptime(time_match.group(1), '%Y-%m-%d %H:%M:%S')
                            filter_time = datetime.strptime(f"{date_str} {after_time}", '%Y-%m-%d %H:%M')
                            if line_time >= filter_time:
                                filtered_lines.append(line)
                    else:
                        filtered_lines.append(line)
            
            return filtered_lines
        
        except subprocess.CalledProcessError as e:
            print(f"Error getting pmset logs: {e}")
            return []
    
    def parse_battery_events(self, log_lines: List[str]) -> List[BatteryEvent]:
        """Parse battery events from pmset log lines."""
        events = []
        
        for line in log_lines:
            # Extract timestamp
            time_match = self.time_regex.search(line)
            if not time_match:
                continue
            
            timestamp = datetime.strptime(time_match.group(1), '%Y-%m-%d %H:%M:%S')
            
            # Detect different event types based on actual pmset log format
            event_type = None
            battery_level = None
            
            # Check for wake events (lid open)
            wake_match = self.wake_pattern.search(line)
            if wake_match:
                event_type = 'lid_open'
                battery_level = int(wake_match.group(1))
            
            # Check for sleep events (lid close)
            elif self.sleep_pattern.search(line):
                sleep_match = self.sleep_pattern.search(line)
                event_type = 'lid_close'
                battery_level = int(sleep_match.group(1))
            
            # Check for display events
            elif self.display_on_pattern.search(line):
                event_type = 'display_on'
                # Extract battery if present in same timeframe
                battery_match = self.battery_regex.search(line)
                if battery_match:
                    battery_level = int(battery_match.group(1))
            
            elif self.display_off_pattern.search(line):
                event_type = 'display_off'
                # Extract battery if present in same timeframe  
                battery_match = self.battery_regex.search(line)
                if battery_match:
                    battery_level = int(battery_match.group(1))
            
            if event_type:
                events.append(BatteryEvent(
                    timestamp=timestamp,
                    event_type=event_type,
                    battery_level=battery_level,
                    raw_line=line.strip()
                ))
        
        return sorted(events, key=lambda x: x.timestamp)
    
    def create_battery_sessions(self, events: List[BatteryEvent]) -> List[BatterySession]:
        """Create battery usage sessions from events."""
        sessions = []
        session_start = None
        start_battery = None
        
        for i, event in enumerate(events):
            # Session starts with lid_open event (wake from clamshell)
            if event.event_type == 'lid_open' and event.battery_level is not None:
                session_start = event.timestamp
                start_battery = event.battery_level
            
            # Session ends with lid_close event (clamshell sleep)
            elif event.event_type == 'lid_close' and session_start and start_battery is not None:
                if event.battery_level is not None:
                    # Calculate session metrics
                    duration = (event.timestamp - session_start).total_seconds() / 60  # minutes
                    battery_usage = start_battery - event.battery_level
                    usage_rate = (battery_usage / (duration / 60)) if duration > 0 else 0
                    
                    # Only create session if it has reasonable duration (> 1 minute)
                    if duration > 1:
                        sessions.append(BatterySession(
                            start_time=session_start,
                            end_time=event.timestamp,
                            start_battery=start_battery,
                            end_battery=event.battery_level,
                            duration_minutes=duration,
                            battery_usage=battery_usage,
                            usage_rate_per_hour=usage_rate
                        ))
                
                # Reset for next session
                session_start = None
                start_battery = None
        
        return sessions
    
    def detect_active_session(self, events: List[BatteryEvent]) -> Optional[ActiveBatterySession]:
        """Detect if there's an active session (lid open without corresponding close)."""
        if not events:
            return None
            
        # Look for the most recent lid_open event
        last_lid_open = None
        last_lid_open_battery = None
        
        # Iterate through events to find unmatched lid_open
        open_session = None
        for event in events:
            if event.event_type == 'lid_open' and event.battery_level is not None:
                open_session = (event.timestamp, event.battery_level)
            elif event.event_type == 'lid_close' and open_session:
                # This closes the session
                open_session = None
        
        # If we have an unmatched lid_open, we have an active session
        if open_session:
            start_time, start_battery = open_session
            current_status = self.get_current_battery_status()
            
            if 'battery_level' in current_status:
                current_battery = current_status['battery_level']
                current_time = datetime.now()
                
                # Calculate session metrics
                duration = (current_time - start_time).total_seconds() / 60  # minutes
                battery_usage = start_battery - current_battery
                usage_rate = (battery_usage / (duration / 60)) if duration > 0 else 0
                
                return ActiveBatterySession(
                    start_time=start_time,
                    start_battery=start_battery,
                    current_battery=current_battery,
                    duration_minutes=duration,
                    battery_usage=battery_usage,
                    usage_rate_per_hour=usage_rate,
                    is_active=True
                )
        
        return None
    
    def calculate_summary_stats(self, sessions: List[BatterySession]) -> Dict:
        """Calculate summary statistics from battery sessions."""
        if not sessions:
            return {
                'total_sessions': 0,
                'total_usage_time_hours': 0,
                'total_battery_used': 0,
                'average_session_duration_minutes': 0,
                'average_battery_usage_per_session': 0,
                'average_usage_rate_per_hour': 0,
                'max_session_duration_minutes': 0,
                'max_battery_usage': 0,
                'sessions_with_significant_usage': 0
            }
        
        total_duration = sum(s.duration_minutes for s in sessions)
        total_battery = sum(s.battery_usage for s in sessions)
        valid_rates = [s.usage_rate_per_hour for s in sessions if s.usage_rate_per_hour > 0]
        significant_sessions = [s for s in sessions if s.battery_usage >= 5]
        
        return {
            'total_sessions': len(sessions),
            'total_usage_time_hours': round(total_duration / 60, 2),
            'total_battery_used': total_battery,
            'average_session_duration_minutes': round(total_duration / len(sessions), 1),
            'average_battery_usage_per_session': round(total_battery / len(sessions), 1),
            'average_usage_rate_per_hour': round(sum(valid_rates) / len(valid_rates), 2) if valid_rates else 0,
            'max_session_duration_minutes': round(max(s.duration_minutes for s in sessions), 1),
            'max_battery_usage': max(s.battery_usage for s in sessions),
            'sessions_with_significant_usage': len(significant_sessions)
        }
    
    def format_output(self, sessions: List[BatterySession], stats: Dict, 
                     format_type: str, target_date: date, 
                     active_session: Optional[ActiveBatterySession] = None) -> str:
        """Format output based on the requested format type."""
        
        if format_type == 'json':
            return self._format_json_output(sessions, stats, target_date, active_session)
        elif format_type == 'detailed':
            return self._format_detailed_output(sessions, stats, target_date, active_session)
        else:  # summary
            return self._format_summary_output(sessions, stats, target_date, active_session)
    
    def _format_json_output(self, sessions: List[BatterySession], 
                           stats: Dict, target_date: date,
                           active_session: Optional[ActiveBatterySession] = None) -> str:
        """Format output as JSON."""
        data = {
            'date': target_date.isoformat(),
            'summary_stats': stats,
            'sessions': [],
            'active_session': None
        }
        
        for session in sessions:
            data['sessions'].append({
                'start_time': session.start_time.isoformat(),
                'end_time': session.end_time.isoformat(),
                'start_battery': session.start_battery,
                'end_battery': session.end_battery,
                'duration_minutes': round(session.duration_minutes, 1),
                'battery_usage': session.battery_usage,
                'usage_rate_per_hour': round(session.usage_rate_per_hour, 2),
                'status': 'completed'
            })
        
        if active_session:
            data['active_session'] = {
                'start_time': active_session.start_time.isoformat(),
                'start_battery': active_session.start_battery,
                'current_battery': active_session.current_battery,
                'duration_minutes': round(active_session.duration_minutes, 1),
                'battery_usage': active_session.battery_usage,
                'usage_rate_per_hour': round(active_session.usage_rate_per_hour, 2),
                'status': 'ACTIVE'
            }
        
        return json.dumps(data, indent=2)
    
    def _format_detailed_output(self, sessions: List[BatterySession], 
                               stats: Dict, target_date: date,
                               active_session: Optional[ActiveBatterySession] = None) -> str:
        """Format detailed output."""
        lines = [
            f"Mac Battery Usage Analysis - {target_date.strftime('%Y-%m-%d')}",
            "=" * 60,
            "",
            "SUMMARY STATISTICS:",
            f"  Total Sessions: {stats['total_sessions']}",
            f"  Total Usage Time: {stats['total_usage_time_hours']} hours",
            f"  Total Battery Used: {stats['total_battery_used']}%",
            f"  Average Session Duration: {stats['average_session_duration_minutes']} minutes",
            f"  Average Battery Usage per Session: {stats['average_battery_usage_per_session']}%",
            f"  Average Usage Rate: {stats['average_usage_rate_per_hour']}% per hour",
            f"  Sessions with Significant Usage (≥5%): {stats['sessions_with_significant_usage']}",
            ""
        ]
        
        # Show active session first if present
        if active_session:
            lines.extend([
                "ACTIVE SESSION:",
                "-" * 60,
                f"Session ACTIVE:",
                f"  Start Time: {active_session.start_time.strftime('%I:%M %p')}",
                f"  Duration: {active_session.duration_minutes:.1f} minutes (ongoing)",
                f"  Battery: {active_session.start_battery}% → {active_session.current_battery}% (used {active_session.battery_usage}%)",
                f"  Usage Rate: {active_session.usage_rate_per_hour:.2f}% per hour",
                ""
            ])
        
        if sessions:
            lines.extend([
                "COMPLETED SESSIONS:",
                "-" * 60
            ])
            
            for i, session in enumerate(sessions, 1):
                lines.extend([
                    f"Session {i}:",
                    f"  Time: {session.start_time.strftime('%I:%M %p')} - {session.end_time.strftime('%I:%M %p')}",
                    f"  Duration: {session.duration_minutes:.1f} minutes",
                    f"  Battery: {session.start_battery}% → {session.end_battery}% (used {session.battery_usage}%)",
                    f"  Usage Rate: {session.usage_rate_per_hour:.2f}% per hour",
                    ""
                ])
        
        return "\n".join(lines)
    
    def _format_summary_output(self, sessions: List[BatterySession], 
                              stats: Dict, target_date: date,
                              active_session: Optional[ActiveBatterySession] = None) -> str:
        """Format summary output."""
        lines = [
            f"Mac Battery Summary - {target_date.strftime('%Y-%m-%d')}",
            "=" * 50,
            f"Sessions: {stats['total_sessions']}",
            f"Total Usage Time: {stats['total_usage_time_hours']} hours",
            f"Total Battery Used: {stats['total_battery_used']}%",
            f"Average Usage Rate: {stats['average_usage_rate_per_hour']}% per hour",
            ""
        ]
        
        # Show active session first if present
        if active_session:
            lines.extend([
                "ACTIVE SESSION:",
                "-" * 40,
                f"Start: {active_session.start_time.strftime('%I:%M %p')} ({active_session.start_battery}%)",
                f"Current: {active_session.current_battery}% (used {active_session.battery_usage}%)",
                f"Duration: {active_session.duration_minutes:.0f}min",
                f"Usage Rate: {active_session.usage_rate_per_hour:.1f}% per hour",
                ""
            ])
        
        if sessions:
            significant_sessions = [s for s in sessions if s.battery_usage >= 5]
            if significant_sessions:
                lines.extend([
                    "Notable Completed Sessions (≥5% battery usage):",
                    "-" * 40
                ])
                
                for session in significant_sessions:
                    lines.append(
                        f"{session.start_time.strftime('%I:%M %p')}-{session.end_time.strftime('%I:%M %p')}: "
                        f"{session.battery_usage}% used ({session.duration_minutes:.0f}min)"
                    )
        
        return "\n".join(lines)


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Analyze Mac battery usage from pmset logs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Analyze yesterday's battery usage
  %(prog)s --date 2024-01-15        # Analyze specific date
  %(prog)s --after 08:00 --detailed # Show detailed analysis after 8 AM
  %(prog)s --current                # Show current battery status
  %(prog)s --format json            # Output in JSON format
  %(prog)s --include-active         # Include active sessions with completed ones
  %(prog)s --active                 # Show only active sessions
  %(prog)s --active --detailed      # Show detailed view of active sessions only
        """
    )
    
    parser.add_argument(
        '--date', '-d',
        type=str,
        help='Date to analyze (YYYY-MM-DD). Default: yesterday'
    )
    
    parser.add_argument(
        '--after', '-a',
        type=str,
        help='Only analyze sessions after this time (HH:MM, e.g., 08:00)'
    )
    
    parser.add_argument(
        '--format', '-f',
        choices=['summary', 'detailed', 'json'],
        default='summary',
        help='Output format (default: summary)'
    )
    
    parser.add_argument(
        '--current', '-c',
        action='store_true',
        help='Show current battery status'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    parser.add_argument(
        '--include-active',
        action='store_true',
        help='Include active (ongoing) sessions in the output'
    )
    
    parser.add_argument(
        '--active',
        action='store_true',
        help='Show only active (ongoing) sessions'
    )
    
    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_arguments()
    analyzer = MacBatteryAnalyzer()
    
    # Show current battery status if requested
    if args.current:
        status = analyzer.get_current_battery_status()
        if 'error' in status:
            print(f"Error: {status['error']}")
            return 1
        
        print("Current Battery Status:")
        print("=" * 30)
        print(f"Battery Level: {status.get('battery_level', 'Unknown')}%")
        charging_status = "Charging" if status.get('charging') else "Discharging"
        if status.get('charging') is None:
            charging_status = "Unknown"
        print(f"Status: {charging_status}")
        print(f"Time Remaining: {status.get('time_remaining', 'Unknown')}")
        
        if args.verbose:
            print(f"Raw Output: {status.get('raw_output', 'N/A')}")
        
        print()
    
    # Determine target date
    if args.date:
        try:
            target_date = datetime.strptime(args.date, '%Y-%m-%d').date()
        except ValueError:
            print("Error: Invalid date format. Use YYYY-MM-DD")
            return 1
    else:
        target_date = date.today() - timedelta(days=1)
    
    # Validate after time format
    if args.after:
        try:
            datetime.strptime(args.after, '%H:%M')
        except ValueError:
            print("Error: Invalid time format. Use HH:MM (e.g., 08:00)")
            return 1
    
    if args.verbose:
        print(f"Analyzing battery usage for {target_date}")
        if args.after:
            print(f"Filtering sessions after {args.after}")
        print()
    
    # Get and analyze logs
    log_lines = analyzer.get_pmset_logs(target_date, args.after)
    
    if not log_lines:
        print(f"No battery logs found for {target_date}")
        if args.after:
            print(f"(after {args.after})")
        print("Note: pmset logs may not contain data for older dates")
        return 0
    
    if args.verbose:
        print(f"Found {len(log_lines)} log entries")
    
    # Parse events and create sessions
    events = analyzer.parse_battery_events(log_lines)
    sessions = analyzer.create_battery_sessions(events)
    active_session = None
    
    # Detect active session if requested or if including active sessions
    if args.active or args.include_active:
        active_session = analyzer.detect_active_session(events)
    
    # If --active flag is used, only show active session
    if args.active:
        if active_session:
            # Create empty stats for active-only display
            stats = {
                'total_sessions': 0,
                'total_usage_time_hours': 0,
                'total_battery_used': 0,
                'average_session_duration_minutes': 0,
                'average_battery_usage_per_session': 0,
                'average_usage_rate_per_hour': 0,
                'max_session_duration_minutes': 0,
                'max_battery_usage': 0,
                'sessions_with_significant_usage': 0
            }
            sessions = []  # Don't show completed sessions
        else:
            print(f"No active session found for {target_date}")
            return 0
    else:
        stats = analyzer.calculate_summary_stats(sessions)
    
    if args.verbose:
        print(f"Detected {len(events)} battery events")
        print(f"Created {len(sessions)} completed usage sessions")
        if active_session:
            print(f"Found 1 active session")
        print()
    
    # Format and display output
    output = analyzer.format_output(sessions, stats, args.format, target_date, active_session)
    print(output)
    
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)