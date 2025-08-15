#!/usr/bin/env python3
"""
Simple AI Systems Validation Test
=================================
Quick test to determine system functionality levels
"""

import os
import sys
import json
from pathlib import Path

# Add project paths
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))
sys.path.insert(0, str(project_root / "src" / "backend"))

def test_system_loading():
    """Quick test of system loading"""
    results = {}
    
    # Define critical systems for viral short creation
    critical_systems = {
        '01': 'Scene Detection',
        '02': 'Object Detection', 
        '13': 'Audio Analysis',
        '23': 'Viral Prediction',
        '24': 'Trend Analysis',
        '30': 'Duration Intelligence',
        '32': 'Multimodal CLIP',
        '33': 'Caption Hook',
        '39': 'Video Processing'
    }
    
    systems_dir = project_root / "src" / "backend" / "systems"
    
    for system_num in range(1, 53):
        system_id = str(system_num).zfill(2)
        
        # Find system directory
        system_dirs = list(systems_dir.glob(f"system_{system_id}_*"))
        
        status = "LOAD_FAILED"
        has_real_implementation = False
        is_critical = system_id in critical_systems
        
        if system_dirs:
            system_dir = system_dirs[0]
            main_engine = system_dir / "main_engine.py"
            
            if main_engine.exists():
                # Read the file to analyze implementation
                try:
                    with open(main_engine, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Check for real implementation indicators
                    real_indicators = [
                        'import cv2', 'import librosa', 'import tensorflow', 
                        'import torch', 'import sklearn', 'import numpy',
                        'def process', 'async def process'
                    ]
                    
                    mock_indicators = [
                        'placeholder', 'mock', 'TODO', 'not implemented',
                        '"type": "placeholder"', 'coming soon'
                    ]
                    
                    real_count = sum(1 for indicator in real_indicators if indicator in content)
                    mock_count = sum(1 for indicator in mock_indicators if indicator.lower() in content.lower())
                    
                    if mock_count > 0:
                        status = "MOCK_ONLY"
                    elif real_count >= 3:
                        if 'process' in content and ('cv2' in content or 'librosa' in content):
                            status = "FULLY_WORKING"
                            has_real_implementation = True
                        else:
                            status = "PARTIALLY_WORKING"
                    else:
                        status = "NOT_WORKING"
                        
                except Exception as e:
                    status = f"READ_ERROR: {str(e)}"
            else:
                status = "NO_MAIN_ENGINE"
        else:
            status = "NO_DIRECTORY"
        
        results[system_id] = {
            'system_id': system_id,
            'name': critical_systems.get(system_id, f"System {system_id}"),
            'status': status,
            'has_real_implementation': has_real_implementation,
            'is_critical': is_critical
        }
    
    return results

def generate_summary(results):
    """Generate summary report"""
    total = len(results)
    
    status_counts = {}
    critical_working = 0
    critical_total = 0
    
    for result in results.values():
        status = result['status']
        status_counts[status] = status_counts.get(status, 0) + 1
        
        if result['is_critical']:
            critical_total += 1
            if status == 'FULLY_WORKING':
                critical_working += 1
    
    print("=" * 60)
    print("AURIEL AI - 52 SYSTEMS FUNCTIONALITY ANALYSIS")
    print("=" * 60)
    print()
    print(f"Total Systems: {total}")
    print(f"Critical Systems Working: {critical_working}/{critical_total}")
    print()
    
    print("STATUS BREAKDOWN:")
    for status, count in status_counts.items():
        percentage = (count / total) * 100
        print(f"  {status}: {count} systems ({percentage:.1f}%)")
    
    print()
    print("CRITICAL SYSTEMS FOR VIRAL SHORT CREATION:")
    print("-" * 50)
    
    for system_id, result in results.items():
        if result['is_critical']:
            status_emoji = {
                'FULLY_WORKING': '[WORKING]',
                'PARTIALLY_WORKING': '[PARTIAL]',
                'MOCK_ONLY': '[MOCK]',
                'NOT_WORKING': '[BROKEN]',
                'LOAD_FAILED': '[FAILED]'
            }.get(result['status'], '[UNKNOWN]')
            
            print(f"  System {system_id}: {result['name']} - {status_emoji}")
    
    print()
    print("DETAILED BREAKDOWN:")
    print("-" * 50)
    
    categories = {
        'FULLY_WORKING': [],
        'PARTIALLY_WORKING': [],
        'MOCK_ONLY': [],
        'NOT_WORKING': [],
        'LOAD_FAILED': []
    }
    
    for system_id, result in results.items():
        status = result['status']
        if status in categories:
            categories[status].append(system_id)
        else:
            categories['LOAD_FAILED'].append(system_id)
    
    for status, systems in categories.items():
        if systems:
            print(f"\n{status} ({len(systems)} systems):")
            print(f"  Systems: {', '.join(systems)}")
    
    print()
    print("RECOMMENDATIONS:")
    print("-" * 50)
    
    fully_working = len(categories['FULLY_WORKING'])
    
    if fully_working < total * 0.3:
        print("  CRITICAL: Less than 30% of systems are functional")
        print("  - Most systems need major implementation work")
        print("  - Focus on core video processing pipeline first")
    elif critical_working < critical_total:
        print("  WARNING: Critical systems for viral shorts are not ready")
        print("  - Viral short creation pipeline is compromised")
        print("  - Priority: Fix systems 01, 13, 23, 30, 39")
    else:
        print("  GOOD: Core functionality appears operational")
        print("  - Focus on enhancing partially working systems")
    
    print(f"\nViable for viral short creation: {'YES' if critical_working >= 5 else 'NO'}")

def main():
    """Main execution"""
    print("Analyzing AI systems implementation status...")
    
    results = test_system_loading()
    generate_summary(results)
    
    # Save results
    with open('ai_systems_analysis.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nDetailed results saved to: ai_systems_analysis.json")

if __name__ == "__main__":
    main()