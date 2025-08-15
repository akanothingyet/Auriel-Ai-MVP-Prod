#!/usr/bin/env python3
"""Quick script to count implemented AI systems"""

import os
import re
from pathlib import Path

def count_implemented_systems():
    systems_dir = Path("src/backend/systems")
    
    if not systems_dir.exists():
        print(f"Systems directory not found: {systems_dir}")
        return
    
    # Find all directories that match system_XX_ pattern
    system_dirs = []
    pattern = re.compile(r'system_(\d+)_')
    
    for item in systems_dir.iterdir():
        if item.is_dir():
            match = pattern.match(item.name)
            if match:
                system_num = int(match.group(1))
                system_dirs.append((system_num, item.name))
    
    # Sort by system number
    system_dirs.sort(key=lambda x: x[0])
    
    print(f"AURIEL AI SYSTEMS COUNT")
    print(f"=" * 50)
    print(f"Total planned systems: 52")
    print(f"Systems implemented: {len(system_dirs)}")
    print(f"Systems remaining: {52 - len(system_dirs)}")
    print(f"Progress: {len(system_dirs)/52*100:.1f}%")
    
    print(f"\nIMPLEMENTED SYSTEMS:")
    print(f"-" * 30)
    for num, name in system_dirs:
        print(f"  {num:02d}: {name}")
    
    # Find missing system numbers
    implemented_nums = {num for num, _ in system_dirs}
    all_nums = set(range(1, 53))  # 1-52
    missing_nums = sorted(all_nums - implemented_nums)
    
    print(f"\nMISSING SYSTEMS ({len(missing_nums)}):")
    print(f"-" * 30)
    
    # Group missing systems for better readability
    ranges = []
    start = end = None
    
    for num in missing_nums:
        if start is None:
            start = end = num
        elif num == end + 1:
            end = num
        else:
            if start == end:
                ranges.append(f"{start:02d}")
            else:
                ranges.append(f"{start:02d}-{end:02d}")
            start = end = num
    
    if start is not None:
        if start == end:
            ranges.append(f"{start:02d}")
        else:
            ranges.append(f"{start:02d}-{end:02d}")
    
    print(f"  Missing: {', '.join(ranges)}")
    
    return len(system_dirs), 52 - len(system_dirs)

if __name__ == "__main__":
    count_implemented_systems()