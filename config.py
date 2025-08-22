#!/usr/bin/env python3
"""
Configuration management for Mac Battery CLI Tool.

This module provides configuration settings and management functionality
for the Mac Battery Status CLI tool, including battery thresholds,
time zones, output formatting preferences, and log file locations.

Author: Claude Code
Version: 1.0.0
"""

import os
from pathlib import Path
from typing import Dict, Any, Optional
import json
from dataclasses import dataclass, asdict
from datetime import timezone, timedelta


@dataclass
class BatteryThresholds:
    """Battery level thresholds for warnings and notifications."""
    critical_low: int = 10  # Critical low battery warning (%)
    low: int = 20          # Low battery warning (%)
    high_usage_rate: float = 15.0  # High usage rate warning (% per hour)
    significant_drain: int = 5     # Minimum battery usage to consider significant (%)


@dataclass
class OutputFormatting:
    """Output formatting preferences."""
    default_format: str = "summary"  # Default output format
    time_format: str = "%H:%M"      # Time display format
    date_format: str = "%Y-%m-%d"   # Date display format
    decimal_places: int = 2         # Decimal places for percentages
    show_colors: bool = True        # Enable colored output
    compact_mode: bool = False      # Use compact output format


@dataclass
class LogSettings:
    """Log file settings and locations."""
    enable_logging: bool = True
    log_level: str = "INFO"
    log_file: str = "~/.mac_battery_cli.log"
    max_log_size_mb: int = 10
    backup_count: int = 3
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"


@dataclass
class TimeZoneSettings:
    """Time zone configuration."""
    default_timezone: str = "local"  # Can be 'local', 'UTC', or timezone name
    display_timezone: str = "local"  # Timezone for display purposes
    utc_offset_hours: Optional[int] = None  # Manual UTC offset if needed


@dataclass
class ExportSettings:
    """Data export configuration."""
    default_export_format: str = "json"  # Default export format
    csv_delimiter: str = ","
    include_headers: bool = True
    export_directory: str = "~/Downloads"
    filename_template: str = "battery_analysis_{date}_{format}"


class Config:
    """Main configuration class for Mac Battery CLI Tool."""
    
    def __init__(self, config_file: Optional[str] = None):
        """
        Initialize configuration with default values.
        
        Args:
            config_file: Optional path to configuration file
        """
        self.config_file = config_file or self._get_default_config_path()
        
        # Initialize with default configurations
        self.battery_thresholds = BatteryThresholds()
        self.output_formatting = OutputFormatting()
        self.log_settings = LogSettings()
        self.timezone_settings = TimeZoneSettings()
        self.export_settings = ExportSettings()
        
        # Load configuration from file if it exists
        self.load_config()
    
    def _get_default_config_path(self) -> str:
        """Get the default configuration file path."""
        return str(Path.home() / ".mac_battery_cli_config.json")
    
    def load_config(self) -> None:
        """Load configuration from file."""
        if not os.path.exists(self.config_file):
            return
        
        try:
            with open(self.config_file, 'r') as f:
                config_data = json.load(f)
            
            # Update configurations with loaded data
            if 'battery_thresholds' in config_data:
                self.battery_thresholds = BatteryThresholds(**config_data['battery_thresholds'])
            
            if 'output_formatting' in config_data:
                self.output_formatting = OutputFormatting(**config_data['output_formatting'])
            
            if 'log_settings' in config_data:
                self.log_settings = LogSettings(**config_data['log_settings'])
            
            if 'timezone_settings' in config_data:
                self.timezone_settings = TimeZoneSettings(**config_data['timezone_settings'])
            
            if 'export_settings' in config_data:
                self.export_settings = ExportSettings(**config_data['export_settings'])
                
        except (json.JSONDecodeError, TypeError, ValueError) as e:
            print(f"Warning: Failed to load configuration from {self.config_file}: {e}")
            print("Using default configuration.")
    
    def save_config(self) -> None:
        """Save current configuration to file."""
        config_data = {
            'battery_thresholds': asdict(self.battery_thresholds),
            'output_formatting': asdict(self.output_formatting),
            'log_settings': asdict(self.log_settings),
            'timezone_settings': asdict(self.timezone_settings),
            'export_settings': asdict(self.export_settings)
        }
        
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            
            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=2)
                
        except (OSError, IOError) as e:
            print(f"Warning: Failed to save configuration to {self.config_file}: {e}")
    
    def get_expanded_log_path(self) -> str:
        """Get the expanded log file path."""
        return os.path.expanduser(self.log_settings.log_file)
    
    def get_expanded_export_directory(self) -> str:
        """Get the expanded export directory path."""
        return os.path.expanduser(self.export_settings.export_directory)
    
    def is_battery_level_critical(self, level: int) -> bool:
        """Check if battery level is critically low."""
        return level <= self.battery_thresholds.critical_low
    
    def is_battery_level_low(self, level: int) -> bool:
        """Check if battery level is low."""
        return level <= self.battery_thresholds.low
    
    def is_usage_rate_high(self, rate: float) -> bool:
        """Check if battery usage rate is high."""
        return rate >= self.battery_thresholds.high_usage_rate
    
    def is_drain_significant(self, drain: int) -> bool:
        """Check if battery drain is significant."""
        return drain >= self.battery_thresholds.significant_drain
    
    def get_timezone(self) -> Optional[timezone]:
        """Get timezone object based on configuration."""
        if self.timezone_settings.default_timezone == "local":
            return None  # Use system local timezone
        elif self.timezone_settings.default_timezone == "UTC":
            return timezone.utc
        elif self.timezone_settings.utc_offset_hours is not None:
            return timezone(timedelta(hours=self.timezone_settings.utc_offset_hours))
        else:
            # For named timezones, would need pytz library
            # For now, return None (local timezone)
            return None
    
    def update_setting(self, section: str, key: str, value: Any) -> bool:
        """
        Update a specific configuration setting.
        
        Args:
            section: Configuration section name
            key: Setting key
            value: New value
            
        Returns:
            True if setting was updated successfully, False otherwise
        """
        try:
            if section == "battery_thresholds":
                if hasattr(self.battery_thresholds, key):
                    setattr(self.battery_thresholds, key, value)
                    return True
            elif section == "output_formatting":
                if hasattr(self.output_formatting, key):
                    setattr(self.output_formatting, key, value)
                    return True
            elif section == "log_settings":
                if hasattr(self.log_settings, key):
                    setattr(self.log_settings, key, value)
                    return True
            elif section == "timezone_settings":
                if hasattr(self.timezone_settings, key):
                    setattr(self.timezone_settings, key, value)
                    return True
            elif section == "export_settings":
                if hasattr(self.export_settings, key):
                    setattr(self.export_settings, key, value)
                    return True
            
            return False
            
        except (TypeError, ValueError):
            return False
    
    def reset_to_defaults(self) -> None:
        """Reset all configuration to default values."""
        self.battery_thresholds = BatteryThresholds()
        self.output_formatting = OutputFormatting()
        self.log_settings = LogSettings()
        self.timezone_settings = TimeZoneSettings()
        self.export_settings = ExportSettings()
    
    def get_all_settings(self) -> Dict[str, Any]:
        """Get all configuration settings as a dictionary."""
        return {
            'battery_thresholds': asdict(self.battery_thresholds),
            'output_formatting': asdict(self.output_formatting),
            'log_settings': asdict(self.log_settings),
            'timezone_settings': asdict(self.timezone_settings),
            'export_settings': asdict(self.export_settings)
        }
    
    def __str__(self) -> str:
        """String representation of configuration."""
        return json.dumps(self.get_all_settings(), indent=2)


# Global configuration instance
_config_instance = None


def get_config(config_file: Optional[str] = None) -> Config:
    """
    Get the global configuration instance.
    
    Args:
        config_file: Optional path to configuration file
        
    Returns:
        Config instance
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = Config(config_file)
    return _config_instance


def reload_config() -> Config:
    """Reload configuration from file."""
    global _config_instance
    _config_instance = None
    return get_config()


# Example usage and configuration validation
if __name__ == "__main__":
    # Demo configuration usage
    config = get_config()
    
    print("Mac Battery CLI Configuration")
    print("=" * 40)
    print(f"Config file: {config.config_file}")
    print(f"Log file: {config.get_expanded_log_path()}")
    print(f"Export directory: {config.get_expanded_export_directory()}")
    print()
    
    print("Battery Thresholds:")
    print(f"  Critical low: {config.battery_thresholds.critical_low}%")
    print(f"  Low: {config.battery_thresholds.low}%")
    print(f"  High usage rate: {config.battery_thresholds.high_usage_rate}% per hour")
    print(f"  Significant drain: {config.battery_thresholds.significant_drain}%")
    print()
    
    print("Output Formatting:")
    print(f"  Default format: {config.output_formatting.default_format}")
    print(f"  Time format: {config.output_formatting.time_format}")
    print(f"  Date format: {config.output_formatting.date_format}")
    print(f"  Decimal places: {config.output_formatting.decimal_places}")
    print(f"  Show colors: {config.output_formatting.show_colors}")
    print()
    
    # Test threshold checking
    print("Threshold Tests:")
    print(f"  15% battery is critical: {config.is_battery_level_critical(15)}")
    print(f"  5% battery is critical: {config.is_battery_level_critical(5)}")
    print(f"  20% per hour usage is high: {config.is_usage_rate_high(20)}")
    print(f"  10% drain is significant: {config.is_drain_significant(10)}")