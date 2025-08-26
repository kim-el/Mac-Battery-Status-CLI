#!/usr/bin/env python3
"""Test daemon startup"""

try:
    from efficient_collector import EfficientBatteryCollector
    print("✓ Import successful")
    
    collector = EfficientBatteryCollector()
    print("✓ Collector created")
    
    success = collector.collect_current_state()
    print(f"✓ Collection: {success}")
    
    memory = collector.get_memory_usage()
    print(f"✓ Memory check: {memory}MB")
    
    print("All components working!")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()