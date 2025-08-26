#!/usr/bin/env python3
"""Simple daemon test without forking"""

import time
from efficient_collector import EfficientBatteryCollector

print("Starting simple daemon test...")

collector = EfficientBatteryCollector()
print("Collector created successfully")

for i in range(3):
    print(f"\n--- Collection {i+1} ---")
    start = time.time()
    success = collector.collect_current_state()
    duration = (time.time() - start) * 1000
    
    print(f"Collection: {'✓' if success else '✗'} ({duration:.1f}ms)")
    memory = collector.get_memory_usage()
    print(f"Memory: {memory:.1f}MB")
    
    if i < 2:  # Don't sleep on last iteration
        print("Waiting 10 seconds...")
        time.sleep(10)

print("\nDaemon test completed successfully!")
collector.close()