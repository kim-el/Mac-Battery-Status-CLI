#!/usr/bin/env python3
"""
Test script for Mac Battery CLI Tool.

This module provides comprehensive tests for the Mac Battery Status CLI tool,
including unit tests for core functionality, integration tests, and validation
of CLI behavior across different scenarios.

Author: Claude Code
Version: 1.0.0
"""

import unittest
import sys
import os
import tempfile
import json
from datetime import datetime, date, timedelta
from unittest.mock import patch, MagicMock, call
from io import StringIO

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import modules to test
import mac_battery_cli
from mac_battery_cli import MacBatteryAnalyzer, BatteryEvent, BatterySession
from config import Config, BatteryThresholds, OutputFormatting
from utils import TimeUtils, BatteryUtils, DataExportUtils, ValidationUtils


class TestBatteryEvent(unittest.TestCase):
    """Test cases for BatteryEvent dataclass."""
    
    def test_battery_event_creation(self):
        """Test creating a BatteryEvent instance."""
        timestamp = datetime.now()
        event = BatteryEvent(
            timestamp=timestamp,
            event_type="lid_open",
            battery_level=75,
            raw_line="2024-01-15 08:30:00 lid open 75%"
        )
        
        self.assertEqual(event.timestamp, timestamp)
        self.assertEqual(event.event_type, "lid_open")
        self.assertEqual(event.battery_level, 75)
        self.assertIn("lid open", event.raw_line)


class TestBatterySession(unittest.TestCase):
    """Test cases for BatterySession dataclass."""
    
    def test_battery_session_creation(self):
        """Test creating a BatterySession instance."""
        start_time = datetime(2024, 1, 15, 8, 30)
        end_time = datetime(2024, 1, 15, 10, 45)
        
        session = BatterySession(
            start_time=start_time,
            end_time=end_time,
            start_battery=80,
            end_battery=65,
            duration_minutes=135.0,
            battery_usage=15,
            usage_rate_per_hour=6.67
        )
        
        self.assertEqual(session.start_time, start_time)
        self.assertEqual(session.end_time, end_time)
        self.assertEqual(session.start_battery, 80)
        self.assertEqual(session.end_battery, 65)
        self.assertEqual(session.duration_minutes, 135.0)
        self.assertEqual(session.battery_usage, 15)
        self.assertEqual(session.usage_rate_per_hour, 6.67)


class TestMacBatteryAnalyzer(unittest.TestCase):
    """Test cases for MacBatteryAnalyzer class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.analyzer = MacBatteryAnalyzer()
    
    @patch('subprocess.run')
    def test_get_current_battery_status_success(self, mock_run):
        """Test successful battery status retrieval."""
        mock_result = MagicMock()
        mock_result.stdout = """Now drawing from 'Battery Power'
 -InternalBattery-0 (id=1234567)	75%; discharging; 4:32 remaining present: true"""
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        status = self.analyzer.get_current_battery_status()
        
        self.assertEqual(status['battery_level'], 75)
        self.assertEqual(status['charging'], False)
        self.assertEqual(status['time_remaining'], '4:32')
        
        mock_run.assert_called_once_with(
            ['pmset', '-g', 'batt'],
            capture_output=True,
            text=True,
            check=True
        )
    
    @patch('subprocess.run')
    def test_get_current_battery_status_error(self, mock_run):
        """Test battery status retrieval error handling."""
        mock_run.side_effect = subprocess.CalledProcessError(1, 'pmset')
        
        status = self.analyzer.get_current_battery_status()
        
        self.assertIn('error', status)
        self.assertIn('Failed to get battery status', status['error'])
    
    def test_parse_battery_events(self):
        """Test parsing battery events from log lines."""
        log_lines = [
            "2024-01-15 08:30:00 +0000 lid open 80%",
            "2024-01-15 10:45:00 +0000 lid close 65%",
            "2024-01-15 14:20:00 +0000 wake 70%",
            "invalid line without timestamp"
        ]
        
        events = self.analyzer.parse_battery_events(log_lines)
        
        self.assertEqual(len(events), 3)
        
        # Test first event
        self.assertEqual(events[0].event_type, "lid_open")
        self.assertEqual(events[0].battery_level, 80)
        
        # Test second event
        self.assertEqual(events[1].event_type, "lid_close")
        self.assertEqual(events[1].battery_level, 65)
        
        # Test third event
        self.assertEqual(events[2].event_type, "wake")
        self.assertEqual(events[2].battery_level, 70)
    
    def test_create_battery_sessions(self):
        """Test creating battery sessions from events."""
        events = [
            BatteryEvent(
                timestamp=datetime(2024, 1, 15, 8, 30),
                event_type="lid_open",
                battery_level=80
            ),
            BatteryEvent(
                timestamp=datetime(2024, 1, 15, 10, 45),
                event_type="lid_close",
                battery_level=65
            )
        ]
        
        sessions = self.analyzer.create_battery_sessions(events)
        
        self.assertEqual(len(sessions), 1)
        
        session = sessions[0]
        self.assertEqual(session.start_battery, 80)
        self.assertEqual(session.end_battery, 65)
        self.assertEqual(session.battery_usage, 15)
        self.assertEqual(session.duration_minutes, 135.0)  # 2h 15m = 135 minutes
    
    def test_calculate_summary_stats_empty(self):
        """Test summary statistics calculation with empty sessions."""
        stats = self.analyzer.calculate_summary_stats([])
        
        self.assertEqual(stats['total_sessions'], 0)
        self.assertEqual(stats['total_usage_time_hours'], 0)
        self.assertEqual(stats['total_battery_used'], 0)
    
    def test_calculate_summary_stats_with_sessions(self):
        """Test summary statistics calculation with sessions."""
        sessions = [
            BatterySession(
                start_time=datetime(2024, 1, 15, 8, 30),
                end_time=datetime(2024, 1, 15, 10, 45),
                start_battery=80,
                end_battery=65,
                duration_minutes=135.0,
                battery_usage=15,
                usage_rate_per_hour=6.67
            ),
            BatterySession(
                start_time=datetime(2024, 1, 15, 14, 0),
                end_time=datetime(2024, 1, 15, 15, 30),
                start_battery=70,
                end_battery=62,
                duration_minutes=90.0,
                battery_usage=8,
                usage_rate_per_hour=5.33
            )
        ]
        
        stats = self.analyzer.calculate_summary_stats(sessions)
        
        self.assertEqual(stats['total_sessions'], 2)
        self.assertEqual(stats['total_usage_time_hours'], 3.75)  # 225 minutes = 3.75 hours
        self.assertEqual(stats['total_battery_used'], 23)
        self.assertEqual(stats['sessions_with_significant_usage'], 2)


class TestTimeUtils(unittest.TestCase):
    """Test cases for TimeUtils class."""
    
    def test_parse_time_string(self):
        """Test time string parsing."""
        time_obj = TimeUtils.parse_time_string("14:30")
        self.assertEqual(time_obj.hour, 14)
        self.assertEqual(time_obj.minute, 30)
        
        # Test invalid format
        invalid_time = TimeUtils.parse_time_string("invalid")
        self.assertIsNone(invalid_time)
    
    def test_format_duration(self):
        """Test duration formatting."""
        # Test compact format
        self.assertEqual(TimeUtils.format_duration(90), "1h 30m")
        self.assertEqual(TimeUtils.format_duration(60), "1h")
        self.assertEqual(TimeUtils.format_duration(45), "45m")
        self.assertEqual(TimeUtils.format_duration(0), "0m")
        
        # Test verbose format
        self.assertEqual(TimeUtils.format_duration(90, verbose=True), "1 hour 30 minutes")
        self.assertEqual(TimeUtils.format_duration(60, verbose=True), "1 hour")
        self.assertEqual(TimeUtils.format_duration(1, verbose=True), "1 minute")
        self.assertEqual(TimeUtils.format_duration(2, verbose=True), "2 minutes")
    
    def test_format_time_range(self):
        """Test time range formatting."""
        start = datetime(2024, 1, 15, 8, 30)
        end = datetime(2024, 1, 15, 10, 45)
        
        time_range = TimeUtils.format_time_range(start, end)
        self.assertEqual(time_range, "08:30 - 10:45")


class TestBatteryUtils(unittest.TestCase):
    """Test cases for BatteryUtils class."""
    
    def test_format_battery_level(self):
        """Test battery level formatting."""
        self.assertEqual(BatteryUtils.format_battery_level(75), "75%")
        self.assertEqual(BatteryUtils.format_battery_level(75, include_symbol=False), "75")
    
    def test_format_battery_change(self):
        """Test battery change formatting."""
        self.assertEqual(BatteryUtils.format_battery_change(80, 65), "-15%")
        self.assertEqual(BatteryUtils.format_battery_change(60, 75), "+15%")
        self.assertEqual(BatteryUtils.format_battery_change(50, 50), "0%")
    
    def test_calculate_usage_rate(self):
        """Test usage rate calculation."""
        rate = BatteryUtils.calculate_usage_rate(15, 2.5)
        self.assertEqual(rate, 6.0)
        
        # Test zero duration
        rate = BatteryUtils.calculate_usage_rate(15, 0)
        self.assertEqual(rate, 0.0)
    
    def test_get_battery_health_status(self):
        """Test battery health status determination."""
        status, color = BatteryUtils.get_battery_health_status(85)
        self.assertEqual(status, "Excellent")
        self.assertEqual(color, "green")
        
        status, color = BatteryUtils.get_battery_health_status(15)
        self.assertEqual(status, "Critical")
        self.assertEqual(color, "red")


class TestDataExportUtils(unittest.TestCase):
    """Test cases for DataExportUtils class."""
    
    def test_generate_export_filename(self):
        """Test export filename generation."""
        test_date = date(2024, 1, 15)
        filename = DataExportUtils.generate_export_filename(
            "battery_analysis", "json", test_date, "/tmp"
        )
        
        self.assertEqual(filename, "/tmp/battery_analysis_20240115.json")
    
    def test_convert_sessions_to_export_format(self):
        """Test converting sessions to export format."""
        sessions = [
            BatterySession(
                start_time=datetime(2024, 1, 15, 8, 30),
                end_time=datetime(2024, 1, 15, 10, 45),
                start_battery=80,
                end_battery=65,
                duration_minutes=135.0,
                battery_usage=15,
                usage_rate_per_hour=6.67
            )
        ]
        
        export_data = DataExportUtils.convert_sessions_to_export_format(sessions)
        
        self.assertEqual(len(export_data), 1)
        self.assertEqual(export_data[0]['start_battery_level'], 80)
        self.assertEqual(export_data[0]['end_battery_level'], 65)
        self.assertEqual(export_data[0]['battery_usage_percent'], 15)


class TestValidationUtils(unittest.TestCase):
    """Test cases for ValidationUtils class."""
    
    def test_is_valid_battery_level(self):
        """Test battery level validation."""
        self.assertTrue(ValidationUtils.is_valid_battery_level(50))
        self.assertTrue(ValidationUtils.is_valid_battery_level(0))
        self.assertTrue(ValidationUtils.is_valid_battery_level(100))
        self.assertFalse(ValidationUtils.is_valid_battery_level(150))
        self.assertFalse(ValidationUtils.is_valid_battery_level(-10))
        self.assertFalse(ValidationUtils.is_valid_battery_level("invalid"))
    
    def test_is_valid_date_string(self):
        """Test date string validation."""
        self.assertTrue(ValidationUtils.is_valid_date_string("2024-01-15"))
        self.assertFalse(ValidationUtils.is_valid_date_string("invalid-date"))
        self.assertFalse(ValidationUtils.is_valid_date_string("15-01-2024"))
    
    def test_is_valid_time_string(self):
        """Test time string validation."""
        self.assertTrue(ValidationUtils.is_valid_time_string("14:30"))
        self.assertTrue(ValidationUtils.is_valid_time_string("08:00"))
        self.assertFalse(ValidationUtils.is_valid_time_string("25:00"))
        self.assertFalse(ValidationUtils.is_valid_time_string("invalid"))
    
    def test_sanitize_filename(self):
        """Test filename sanitization."""
        dirty_filename = "test<>file*.txt"
        clean_filename = ValidationUtils.sanitize_filename(dirty_filename)
        self.assertEqual(clean_filename, "test__file_.txt")


class TestConfig(unittest.TestCase):
    """Test cases for Config class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Use temporary file for config testing
        self.temp_config = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
        self.temp_config.close()
        self.config = Config(self.temp_config.name)
    
    def tearDown(self):
        """Clean up test fixtures."""
        if os.path.exists(self.temp_config.name):
            os.unlink(self.temp_config.name)
    
    def test_config_defaults(self):
        """Test default configuration values."""
        self.assertEqual(self.config.battery_thresholds.critical_low, 10)
        self.assertEqual(self.config.battery_thresholds.low, 20)
        self.assertEqual(self.config.output_formatting.default_format, "summary")
        self.assertTrue(self.config.log_settings.enable_logging)
    
    def test_threshold_checking(self):
        """Test threshold checking methods."""
        self.assertTrue(self.config.is_battery_level_critical(5))
        self.assertFalse(self.config.is_battery_level_critical(15))
        
        self.assertTrue(self.config.is_battery_level_low(15))
        self.assertFalse(self.config.is_battery_level_low(25))
        
        self.assertTrue(self.config.is_usage_rate_high(20))
        self.assertFalse(self.config.is_usage_rate_high(10))
    
    def test_config_save_load(self):
        """Test configuration save and load."""
        # Modify configuration
        self.config.battery_thresholds.critical_low = 5
        self.config.output_formatting.default_format = "detailed"
        
        # Save configuration
        self.config.save_config()
        
        # Create new config instance with same file
        new_config = Config(self.temp_config.name)
        
        # Verify settings were loaded
        self.assertEqual(new_config.battery_thresholds.critical_low, 5)
        self.assertEqual(new_config.output_formatting.default_format, "detailed")


class TestCLIIntegration(unittest.TestCase):
    """Integration tests for CLI functionality."""
    
    @patch('mac_battery_cli.MacBatteryAnalyzer')
    @patch('sys.argv', ['mac_battery_cli.py', '--current'])
    def test_current_battery_status_cli(self, mock_analyzer):
        """Test CLI current battery status functionality."""
        # Mock analyzer instance
        mock_instance = MagicMock()
        mock_analyzer.return_value = mock_instance
        
        # Mock battery status response
        mock_instance.get_current_battery_status.return_value = {
            'battery_level': 75,
            'charging': False,
            'time_remaining': '4:32',
            'raw_output': 'InternalBattery-0 75%; discharging; 4:32 remaining'
        }
        
        # Capture stdout
        captured_output = StringIO()
        
        with patch('sys.stdout', captured_output):
            with patch('sys.exit') as mock_exit:
                mac_battery_cli.main()
                mock_exit.assert_called_with(0)
        
        output = captured_output.getvalue()
        self.assertIn("Current Battery Status:", output)
        self.assertIn("Battery Level: 75%", output)
        self.assertIn("Status: Discharging", output)
    
    @patch('mac_battery_cli.MacBatteryAnalyzer')
    @patch('sys.argv', ['mac_battery_cli.py', '--date', 'invalid-date'])
    def test_invalid_date_cli(self, mock_analyzer):
        """Test CLI with invalid date format."""
        with patch('sys.exit') as mock_exit:
            with patch('sys.stdout', StringIO()):
                mac_battery_cli.main()
                mock_exit.assert_called_with(1)


def run_cli_smoke_test():
    """Run a smoke test to ensure CLI can be imported and basic functions work."""
    print("Running CLI smoke test...")
    
    try:
        # Test imports
        import mac_battery_cli
        from config import get_config
        from utils import TimeUtils, BatteryUtils
        
        # Test basic functionality
        analyzer = mac_battery_cli.MacBatteryAnalyzer()
        config = get_config()
        
        # Test utility functions
        duration_str = TimeUtils.format_duration(90)
        assert duration_str == "1h 30m"
        
        battery_str = BatteryUtils.format_battery_level(75)
        assert battery_str == "75%"
        
        print("✓ CLI smoke test passed - basic functionality working")
        return True
        
    except Exception as e:
        print(f"✗ CLI smoke test failed: {e}")
        return False


def main():
    """Main test runner."""
    print("Mac Battery CLI Test Suite")
    print("=" * 50)
    
    # Run smoke test first
    if not run_cli_smoke_test():
        print("Smoke test failed - aborting test suite")
        return 1
    
    print()
    
    # Run unit tests
    print("Running unit tests...")
    test_suite = unittest.TestLoader().loadTestsFromModule(sys.modules[__name__])
    
    # Run tests with detailed output
    runner = unittest.TextTestRunner(verbosity=2, buffer=True)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\nTest Summary:")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped) if result.skipped else 0}")
    
    if result.failures:
        print("\nFailures:")
        for test, traceback in result.failures:
            print(f"  {test}: {traceback}")
    
    if result.errors:
        print("\nErrors:")
        for test, traceback in result.errors:
            print(f"  {test}: {traceback}")
    
    # Return exit code
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())