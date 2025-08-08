#!/usr/bin/env python3
"""
Run all documentation tests and provide a summary report.
"""

import subprocess
import sys
from pathlib import Path
from typing import Dict, Tuple

def run_test(test_file: str) -> Tuple[int, str]:
    """Run a single test and capture output."""
    test_path = Path(__file__).parent / test_file
    
    try:
        result = subprocess.run(
            [sys.executable, str(test_path)],
            capture_output=True,
            text=True
        )
        return result.returncode, result.stdout
    except Exception as e:
        return 1, f"Error running test: {e}"

def main():
    # Define tests to run
    tests = {
        'Navigation Structure': 'test_navigation_structure.py',
        'Manifest Validation': 'test_manifest_validation.py',
        'Root Directory Files': 'test_root_directory_files.py'
    }
    
    print("🧪 Running All Documentation Tests")
    print("=" * 60)
    
    results = {}
    all_passed = True
    
    # Run each test
    for test_name, test_file in tests.items():
        print(f"\n📋 Running: {test_name}")
        print("-" * 40)
        
        returncode, output = run_test(test_file)
        results[test_name] = {
            'passed': returncode == 0,
            'output': output
        }
        
        if returncode != 0:
            all_passed = False
        
        # Extract status from output
        if '✅ PASSED' in output:
            print(f"✅ {test_name}: PASSED")
        elif '❌ FAILED' in output:
            print(f"❌ {test_name}: FAILED")
        else:
            print(f"⚠️  {test_name}: Unknown status (code: {returncode})")
    
    # Print summary
    print("\n" + "=" * 60)
    print("📊 Test Summary")
    print("=" * 60)
    
    passed_count = sum(1 for r in results.values() if r['passed'])
    total_count = len(results)
    
    print(f"\nTests passed: {passed_count}/{total_count}")
    print(f"Overall status: {'✅ ALL TESTS PASSED' if all_passed else '❌ SOME TESTS FAILED'}")
    
    # Print details for failed tests
    failed_tests = [name for name, result in results.items() if not result['passed']]
    if failed_tests:
        print(f"\n⚠️  Failed tests:")
        for test_name in failed_tests:
            print(f"  - {test_name}")
            
            # Extract key issues from output
            output_lines = results[test_name]['output'].split('\n')
            for line in output_lines:
                if 'Need to move' in line or 'Target:' in line:
                    print(f"    {line.strip()}")
    
    # Print recommendations
    print("\n💡 Recommendations:")
    print("-" * 40)
    
    if 'Root Directory Files' in failed_tests:
        print("1. Move non-essential documentation files from root to appropriate docs/ subdirectories")
        print("2. Consider archiving old reports to docs/archive/reports/")
        print("3. Keep only essential files (README.md, CLAUDE.md, LICENSE, etc.) in root")
    
    if 'Navigation Structure' in results and not results['Navigation Structure']['passed']:
        print("1. Add table of contents to docs/README.md")
        print("2. Update README files in each section with proper navigation links")
        print("3. Ensure all sections have parent directory links")
    
    if 'Manifest Validation' in results and not results['Manifest Validation']['passed']:
        print("1. Complete pending file moves as listed in DOCUMENTATION_MANIFEST.md")
        print("2. Delete files marked for removal")
        print("3. Create any missing essential documentation files")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())