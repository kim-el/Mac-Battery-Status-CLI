#!/usr/bin/env python3
"""
Utility functions for Mac Battery CLI Tool.

This module provides helper functions for time parsing and formatting,
battery percentage formatting, duration formatting, and data export
functionality for the Mac Battery Status CLI tool.

Author: Claude Code
Version: 1.0.0
"""

import csv
import json
import os
from datetime import datetime, timedelta, date, time
from typing import List, Dict, Any, Optional, Union, Tuple
from pathlib import Path
import re


class TimeUtils:
    """Utility functions for time parsing and formatting."""
    
    @staticmethod
    def parse_time_string(time_str: str, date_format: str = "%H:%M") -> Optional[time]:
        """
        Parse a time string into a time object.
        
        Args:
            time_str: Time string to parse
            date_format: Format string for parsing
            
        Returns:
            time object or None if parsing fails
        """
        try:
            parsed_time = datetime.strptime(time_str, date_format).time()
            return parsed_time
        except ValueError:
            return None
    
    @staticmethod
    def parse_datetime_string(datetime_str: str, 
                            date_format: str = "%Y-%m-%d %H:%M:%S") -> Optional[datetime]:
        """
        Parse a datetime string into a datetime object.
        
        Args:
            datetime_str: DateTime string to parse
            date_format: Format string for parsing
            
        Returns:
            datetime object or None if parsing fails
        """
        try:
            return datetime.strptime(datetime_str, date_format)
        except ValueError:
            return None
    
    @staticmethod
    def format_duration(minutes: float, verbose: bool = False) -> str:
        """
        Format duration in minutes to human-readable string.
        
        Args:
            minutes: Duration in minutes
            verbose: If True, use verbose format (e.g., "2 hours 30 minutes")
            
        Returns:
            Formatted duration string
        """
        if minutes < 0:
            return "0 minutes" if verbose else "0m"
        
        hours = int(minutes // 60)
        mins = int(minutes % 60)
        
        if verbose:
            if hours == 0:
                return f"{mins} minute{'s' if mins != 1 else ''}"
            elif mins == 0:
                return f"{hours} hour{'s' if hours != 1 else ''}"
            else:
                return f"{hours} hour{'s' if hours != 1 else ''} {mins} minute{'s' if mins != 1 else ''}"
        else:
            if hours == 0:
                return f"{mins}m"
            elif mins == 0:
                return f"{hours}h"
            else:
                return f"{hours}h {mins}m"
    
    @staticmethod
    def format_time_range(start_time: datetime, end_time: datetime, 
                         time_format: str = "%H:%M") -> str:
        """
        Format a time range as a string.
        
        Args:
            start_time: Start datetime
            end_time: End datetime
            time_format: Format for time display
            
        Returns:
            Formatted time range string
        """
        start_str = start_time.strftime(time_format)
        end_str = end_time.strftime(time_format)
        return f"{start_str} - {end_str}"
    
    @staticmethod
    def seconds_to_minutes(seconds: float) -> float:
        """Convert seconds to minutes."""
        return seconds / 60.0
    
    @staticmethod
    def minutes_to_hours(minutes: float) -> float:
        """Convert minutes to hours."""
        return minutes / 60.0
    
    @staticmethod
    def is_within_time_range(check_time: time, start_time: time, 
                           end_time: time) -> bool:
        """
        Check if a time is within a specified range.
        
        Args:
            check_time: Time to check
            start_time: Start of time range
            end_time: End of time range
            
        Returns:
            True if time is within range
        """
        if start_time <= end_time:
            return start_time <= check_time <= end_time
        else:
            # Handle overnight ranges (e.g., 22:00 - 06:00)
            return check_time >= start_time or check_time <= end_time


class BatteryUtils:
    """Utility functions for battery-related formatting and calculations."""
    
    @staticmethod
    def format_battery_level(level: int, include_symbol: bool = True) -> str:
        """
        Format battery level with optional percentage symbol.
        
        Args:
            level: Battery level (0-100)
            include_symbol: Include % symbol
            
        Returns:
            Formatted battery level string
        """
        symbol = "%" if include_symbol else ""
        return f"{level}{symbol}"
    
    @staticmethod
    def format_battery_change(start_level: int, end_level: int, 
                            show_direction: bool = True) -> str:
        """
        Format battery level change.
        
        Args:
            start_level: Starting battery level
            end_level: Ending battery level
            show_direction: Show + or - symbols
            
        Returns:
            Formatted battery change string
        """
        change = end_level - start_level
        
        if show_direction:
            if change > 0:
                return f"+{change}%"
            elif change < 0:
                return f"{change}%"  # Already has negative sign
            else:
                return "0%"
        else:
            return f"{abs(change)}%"
    
    @staticmethod
    def calculate_usage_rate(battery_used: int, duration_hours: float) -> float:
        """
        Calculate battery usage rate per hour.
        
        Args:
            battery_used: Battery percentage used
            duration_hours: Duration in hours
            
        Returns:
            Usage rate as percentage per hour
        """
        if duration_hours <= 0:
            return 0.0
        return battery_used / duration_hours
    
    @staticmethod
    def estimate_remaining_time(current_level: int, usage_rate_per_hour: float) -> float:
        """
        Estimate remaining battery time in hours.
        
        Args:
            current_level: Current battery level (%)
            usage_rate_per_hour: Usage rate (% per hour)
            
        Returns:
            Estimated remaining time in hours
        """
        if usage_rate_per_hour <= 0:
            return float('inf')
        return current_level / usage_rate_per_hour
    
    @staticmethod
    def get_battery_health_status(level: int) -> Tuple[str, str]:
        """
        Get battery health status and color code.
        
        Args:
            level: Battery level (%)
            
        Returns:
            Tuple of (status, color_code)
        """
        if level >= 80:
            return ("Excellent", "green")
        elif level >= 60:
            return ("Good", "yellow")
        elif level >= 40:
            return ("Fair", "orange")
        elif level >= 20:
            return ("Poor", "red")
        else:
            return ("Critical", "red")
    
    @staticmethod
    def format_usage_rate(rate: float, decimal_places: int = 2) -> str:
        """
        Format usage rate with specified decimal places.
        
        Args:
            rate: Usage rate (% per hour)
            decimal_places: Number of decimal places
            
        Returns:
            Formatted usage rate string
        """
        return f"{rate:.{decimal_places}f}% per hour"


class DataExportUtils:
    """Utility functions for data export functionality."""
    
    @staticmethod
    def export_to_csv(data: List[Dict[str, Any]], filepath: str, 
                     delimiter: str = ",", include_headers: bool = True) -> bool:
        """
        Export data to CSV file.
        
        Args:
            data: List of dictionaries containing data
            filepath: Output file path
            delimiter: CSV delimiter
            include_headers: Include header row
            
        Returns:
            True if export successful, False otherwise
        """
        if not data:
            return False
        
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = list(data[0].keys())
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames, 
                                      delimiter=delimiter)
                
                if include_headers:
                    writer.writeheader()
                
                for row in data:
                    writer.writerow(row)
            
            return True
            
        except (IOError, OSError) as e:
            print(f"Error exporting to CSV: {e}")
            return False
    
    @staticmethod
    def export_to_json(data: Any, filepath: str, indent: int = 2) -> bool:
        """
        Export data to JSON file.
        
        Args:
            data: Data to export
            filepath: Output file path
            indent: JSON indentation
            
        Returns:
            True if export successful, False otherwise
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            with open(filepath, 'w', encoding='utf-8') as jsonfile:
                json.dump(data, jsonfile, indent=indent, default=str)
            
            return True
            
        except (IOError, OSError, TypeError) as e:
            print(f"Error exporting to JSON: {e}")
            return False
    
    @staticmethod
    def generate_export_filename(base_name: str, export_format: str, 
                               date_obj: Optional[date] = None, 
                               directory: str = "~/Downloads") -> str:
        """
        Generate export filename with timestamp.
        
        Args:
            base_name: Base filename
            export_format: File format (csv, json, etc.)
            date_obj: Date object for filename
            directory: Export directory
            
        Returns:
            Full file path for export
        """
        if date_obj is None:
            date_obj = date.today()
        
        date_str = date_obj.strftime("%Y%m%d")
        filename = f"{base_name}_{date_str}.{export_format}"
        
        directory = os.path.expanduser(directory)
        return os.path.join(directory, filename)
    
    @staticmethod
    def convert_sessions_to_export_format(sessions: List[Any]) -> List[Dict[str, Any]]:
        """
        Convert battery sessions to export-friendly format.
        
        Args:
            sessions: List of BatterySession objects
            
        Returns:
            List of dictionaries suitable for export
        """
        export_data = []
        
        for session in sessions:
            export_data.append({
                'start_time': session.start_time.isoformat(),
                'end_time': session.end_time.isoformat(),
                'start_battery_level': session.start_battery,
                'end_battery_level': session.end_battery,
                'duration_minutes': round(session.duration_minutes, 2),
                'battery_usage_percent': session.battery_usage,
                'usage_rate_per_hour': round(session.usage_rate_per_hour, 2),
                'date': session.start_time.date().isoformat()
            })
        
        return export_data


class ValidationUtils:
    """Utility functions for data validation."""
    
    @staticmethod
    def is_valid_battery_level(level: Union[int, float]) -> bool:
        """
        Validate battery level is within valid range.
        
        Args:
            level: Battery level to validate
            
        Returns:
            True if valid battery level
        """
        try:
            return 0 <= float(level) <= 100
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def is_valid_date_string(date_str: str, date_format: str = "%Y-%m-%d") -> bool:
        """
        Validate date string format.
        
        Args:
            date_str: Date string to validate
            date_format: Expected date format
            
        Returns:
            True if valid date string
        """
        try:
            datetime.strptime(date_str, date_format)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def is_valid_time_string(time_str: str, time_format: str = "%H:%M") -> bool:
        """
        Validate time string format.
        
        Args:
            time_str: Time string to validate
            time_format: Expected time format
            
        Returns:
            True if valid time string
        """
        try:
            datetime.strptime(time_str, time_format)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """
        Sanitize filename by removing invalid characters.
        
        Args:
            filename: Original filename
            
        Returns:
            Sanitized filename
        """
        # Remove invalid characters for most filesystems
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Remove leading/trailing spaces and dots
        filename = filename.strip(' .')
        
        # Limit filename length
        if len(filename) > 255:
            name, ext = os.path.splitext(filename)
            filename = name[:255-len(ext)] + ext
        
        return filename


class ColorUtils:
    """Utility functions for colored terminal output."""
    
    COLORS = {
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'purple': '\033[95m',
        'cyan': '\033[96m',
        'white': '\033[97m',
        'orange': '\033[38;5;208m',
        'reset': '\033[0m',
        'bold': '\033[1m',
        'underline': '\033[4m'
    }
    
    @staticmethod
    def colorize(text: str, color: str, enable_colors: bool = True) -> str:
        """
        Colorize text for terminal output.
        
        Args:
            text: Text to colorize
            color: Color name
            enable_colors: Enable color output
            
        Returns:
            Colorized text string
        """
        if not enable_colors or color not in ColorUtils.COLORS:
            return text
        
        return f"{ColorUtils.COLORS[color]}{text}{ColorUtils.COLORS['reset']}"
    
    @staticmethod
    def get_battery_level_color(level: int) -> str:
        """
        Get appropriate color for battery level.
        
        Args:
            level: Battery level (%)
            
        Returns:
            Color name
        """
        if level >= 60:
            return 'green'
        elif level >= 30:
            return 'yellow'
        elif level >= 15:
            return 'orange'
        else:
            return 'red'


# Example usage and testing
if __name__ == "__main__":
    print("Mac Battery CLI Utilities Demo")
    print("=" * 40)
    
    # Time utilities demo
    print("Time Utilities:")
    duration_mins = 125.5
    print(f"  Duration: {TimeUtils.format_duration(duration_mins)} (compact)")
    print(f"  Duration: {TimeUtils.format_duration(duration_mins, verbose=True)} (verbose)")
    
    start_time = datetime.now()
    end_time = start_time + timedelta(hours=2, minutes=30)
    print(f"  Time range: {TimeUtils.format_time_range(start_time, end_time)}")
    print()
    
    # Battery utilities demo
    print("Battery Utilities:")
    start_battery = 85
    end_battery = 72
    print(f"  Battery change: {start_battery}% → {end_battery}%")
    print(f"  Change format: {BatteryUtils.format_battery_change(start_battery, end_battery)}")
    
    usage_rate = BatteryUtils.calculate_usage_rate(13, 2.5)
    print(f"  Usage rate: {BatteryUtils.format_usage_rate(usage_rate)}")
    
    status, color = BatteryUtils.get_battery_health_status(72)
    print(f"  Health status: {status} ({color})")
    print()
    
    # Export utilities demo
    print("Export Utilities:")
    export_file = DataExportUtils.generate_export_filename("battery_analysis", "json")
    print(f"  Generated filename: {export_file}")
    
    # Color utilities demo
    print("Color Utilities:")
    sample_text = "Battery level: 45%"
    color = ColorUtils.get_battery_level_color(45)
    colored_text = ColorUtils.colorize(sample_text, color)
    print(f"  Colored text: {colored_text}")
    
    # Validation demo
    print("Validation:")
    print(f"  Valid battery level (75): {ValidationUtils.is_valid_battery_level(75)}")
    print(f"  Valid battery level (150): {ValidationUtils.is_valid_battery_level(150)}")
    print(f"  Valid date (2024-01-15): {ValidationUtils.is_valid_date_string('2024-01-15')}")
    print(f"  Valid time (14:30): {ValidationUtils.is_valid_time_string('14:30')}")