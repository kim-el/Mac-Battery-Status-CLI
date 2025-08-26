#!/usr/bin/env python3
"""
Efficient Battery Data Collection Daemon - Minimal system impact version
<50ms collection time, <0.1% CPU usage, 5-minute intervals
"""

import time
import signal
import sys
import os
import subprocess
from datetime import datetime
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '.internal'))
from efficient_collector import EfficientBatteryCollector

class BatteryDaemon:
    def __init__(self, collection_interval: int = 60):  # 1 minute default
        self.collection_interval = collection_interval
        self.collector = EfficientBatteryCollector()
        self.running = True
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        print(f"\nReceived signal {signum}, shutting down gracefully...")
        self.running = False
    
    def _log(self, message: str):
        """Log with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] {message}")
    
    def run(self):
        """Main daemon loop"""
        self._log(f"Battery daemon started (PID: {os.getpid()})")
        self._log(f"Collection interval: {self.collection_interval} seconds")
        
        # Initial collection
        try:
            self._log("Running initial efficient collection...")
            success = self.collector.collect_current_state()
            self._log(f"Initial collection: {'✓' if success else '✗'}")
        except Exception as e:
            self._log(f"Initial collection failed: {e}")
        
        # Cleanup old data weekly
        last_cleanup = 0
        
        # Main loop
        while self.running:
            try:
                # Wait for next collection cycle
                for i in range(self.collection_interval):
                    if not self.running:
                        break
                    time.sleep(1)
                
                if not self.running:
                    break
                
                # Efficient collection
                collection_start = time.time()
                success = self.collector.collect_current_state()
                
                # Process events into sessions immediately after collection
                self.collector.process_recent_events_into_sessions(hours_back=24)
                collection_time = (time.time() - collection_start) * 1000
                
                self._log(f"Collection: {'✓' if success else '✗'} ({collection_time:.1f}ms)")
                
                # Weekly cleanup
                current_time = time.time()
                if current_time - last_cleanup > 604800:  # 7 days
                    self._log("Running weekly cleanup...")
                    self.collector.cleanup_old_data()
                    last_cleanup = current_time
                
                # Memory monitoring
                memory_mb = self.collector.get_memory_usage()
                if memory_mb > 10:  # Warn if over 10MB
                    self._log(f"Warning: High memory usage ({memory_mb:.1f}MB)")
                
            except KeyboardInterrupt:
                self._log("Received keyboard interrupt")
                break
            except Exception as e:
                self._log(f"Collection error: {e}")
                # Continue running despite errors
        
        self._log("Battery daemon stopped")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Battery Data Collection Daemon")
    parser.add_argument("--interval", type=int, default=300, 
                       help="Collection interval in seconds (default: 300)")
    parser.add_argument("--foreground", action="store_true", 
                       help="Run in foreground (don't daemonize)")
    
    args = parser.parse_args()
    
    if not args.foreground:
        print(f"Starting daemon in background...")
        # Simple background process without complex forking
        import subprocess
        import sys
        
        # Start daemon as background subprocess
        cmd = [sys.executable, __file__, '--foreground', '--interval', str(args.interval)]
        
        with open('/tmp/battery_daemon.log', 'a') as log_file:
            process = subprocess.Popen(
                cmd,
                stdout=log_file,
                stderr=log_file,
                stdin=subprocess.DEVNULL,
                start_new_session=True
            )
            
            # Write PID file
            with open('/tmp/battery_daemon.pid', 'w') as pid_file:
                pid_file.write(str(process.pid))
                
            print(f"Battery daemon started with PID: {process.pid}")
            return
    
    # Run daemon
    daemon = BatteryDaemon(collection_interval=args.interval)
    try:
        daemon.run()
    except Exception as e:
        print(f"Daemon crashed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()