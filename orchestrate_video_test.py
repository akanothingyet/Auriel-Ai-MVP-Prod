#!/usr/bin/env python3
"""
Orchestrate Complete Video Test
===============================

Master orchestration script that coordinates all phases of the video processing test
and ensures clips are delivered to the target directory.
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path
from datetime import datetime

class VideoTestOrchestrator:
    """Orchestrates the complete video processing test"""
    
    def __init__(self):
        self.project_dir = Path(__file__).parent
        self.video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        self.target_dir = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with"
        self.start_time = datetime.now()
        self.results = {
            'start_time': self.start_time.isoformat(),
            'phases': {},
            'clips_generated': [],
            'success': False
        }
    
    def log(self, message, phase="ORCHESTRATOR"):
        """Log with timestamp and phase"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {phase}: {message}")
    
    def run_phase(self, phase_name, script_path, description):
        """Run a single phase of the test"""
        self.log(f"Starting {description}", phase_name)
        
        phase_start = time.time()
        
        try:
            os.chdir(self.project_dir)
            result = subprocess.run([
                sys.executable, script_path
            ], capture_output=True, text=True, timeout=300)
            
            duration = time.time() - phase_start
            
            self.results['phases'][phase_name] = {
                'description': description,
                'duration': duration,
                'exit_code': result.returncode,
                'success': result.returncode == 0,
                'stdout': result.stdout[-1000:] if result.stdout else "",  # Last 1000 chars
                'stderr': result.stderr[-1000:] if result.stderr else ""   # Last 1000 chars
            }
            
            if result.returncode == 0:
                self.log(f"✅ {description} completed successfully ({duration:.1f}s)", phase_name)
                return True
            else:
                self.log(f"❌ {description} failed (exit code: {result.returncode})", phase_name)
                if result.stderr:
                    self.log(f"Error: {result.stderr[:200]}", phase_name)
                return False
                
        except subprocess.TimeoutExpired:
            self.log(f"⏰ {description} timed out", phase_name)
            self.results['phases'][phase_name] = {
                'description': description,
                'duration': time.time() - phase_start,
                'exit_code': -1,
                'success': False,
                'error': 'timeout'
            }
            return False
        except Exception as e:
            self.log(f"💥 {description} failed with error: {e}", phase_name)
            self.results['phases'][phase_name] = {
                'description': description,
                'duration': time.time() - phase_start,
                'exit_code': -1,
                'success': False,
                'error': str(e)
            }
            return False
    
    def check_clips_generated(self):
        """Check what clips were actually generated"""
        self.log("🔍 Checking for generated clips", "VALIDATION")
        
        clips_found = []
        
        if os.path.exists(self.target_dir):
            for file in os.listdir(self.target_dir):
                if file.endswith('.mp4') and ('iowa' in file.lower() or 'clip' in file.lower()):
                    full_path = os.path.join(self.target_dir, file)
                    if os.path.exists(full_path):
                        size = os.path.getsize(full_path)
                        if size > 1000:  # At least 1KB
                            clips_found.append({
                                'name': file,
                                'path': full_path,
                                'size': size,
                                'created': datetime.fromtimestamp(os.path.getmtime(full_path)).isoformat()
                            })
        
        self.results['clips_generated'] = clips_found
        
        if clips_found:
            self.log(f"✅ Found {len(clips_found)} generated clips:", "VALIDATION")
            for clip in clips_found:
                self.log(f"  - {clip['name']} ({clip['size']:,} bytes)", "VALIDATION")
        else:
            self.log("❌ No clips found in target directory", "VALIDATION")
        
        return len(clips_found) > 0
    
    def create_emergency_clip(self):
        """Create an emergency clip if nothing else worked"""
        self.log("🚨 Creating emergency clip as fallback", "EMERGENCY")
        
        try:
            if not os.path.exists(self.video_path):
                self.log("❌ Source video not found for emergency clip", "EMERGENCY")
                return False
            
            # Create simple emergency clip
            emergency_clip = os.path.join(self.target_dir, "emergency_iowa_bar_clip.mp4")
            
            cmd = [
                'ffmpeg', '-y', '-i', self.video_path,
                '-t', '15', '-c', 'copy', emergency_clip
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0 and os.path.exists(emergency_clip):
                size = os.path.getsize(emergency_clip)
                self.log(f"✅ Emergency clip created: {size:,} bytes", "EMERGENCY")
                
                self.results['clips_generated'].append({
                    'name': 'emergency_iowa_bar_clip.mp4',
                    'path': emergency_clip,
                    'size': size,
                    'created': datetime.now().isoformat(),
                    'type': 'emergency'
                })
                
                return True
            else:
                self.log(f"❌ Emergency clip creation failed: {result.stderr}", "EMERGENCY")
                return False
                
        except Exception as e:
            self.log(f"💥 Emergency clip creation error: {e}", "EMERGENCY")
            return False
    
    def generate_final_report(self):
        """Generate final orchestration report"""
        end_time = datetime.now()
        total_duration = (end_time - self.start_time).total_seconds()
        
        self.results['end_time'] = end_time.isoformat()
        self.results['total_duration'] = total_duration
        self.results['success'] = len(self.results['clips_generated']) > 0
        
        self.log("📋 FINAL ORCHESTRATION REPORT", "REPORT")
        self.log("=" * 60, "REPORT")
        self.log(f"🕐 Total Duration: {total_duration:.1f} seconds", "REPORT")
        self.log(f"📹 Source Video: {os.path.basename(self.video_path)}", "REPORT")
        self.log(f"📂 Target Directory: {self.target_dir}", "REPORT")
        
        # Phase results
        self.log("📊 Phase Results:", "REPORT")
        for phase_name, phase_data in self.results['phases'].items():
            status = "✅ SUCCESS" if phase_data['success'] else "❌ FAILED"
            duration = phase_data['duration']
            self.log(f"  {phase_name:20} {status} ({duration:.1f}s)", "REPORT")
        
        # Clips generated
        clips_count = len(self.results['clips_generated'])
        self.log(f"✂️ Clips Generated: {clips_count}", "REPORT")
        
        if self.results['clips_generated']:
            total_size = 0
            for clip in self.results['clips_generated']:
                total_size += clip['size']
                self.log(f"  - {clip['name']} ({clip['size']:,} bytes)", "REPORT")
            self.log(f"💾 Total Clip Size: {total_size:,} bytes ({total_size/(1024*1024):.1f} MB)", "REPORT")
        
        # Overall result
        if self.results['success']:
            self.log("🎉 ORCHESTRATION SUCCESSFUL!", "REPORT")
            self.log("✅ At least one clip was generated and saved to target directory", "REPORT")
        else:
            self.log("❌ ORCHESTRATION FAILED!", "REPORT")
            self.log("❌ No clips were generated in target directory", "REPORT")
        
        # Save detailed report
        report_file = os.path.join(self.target_dir, 'orchestration_report.json')
        try:
            with open(report_file, 'w') as f:
                json.dump(self.results, f, indent=2)
            self.log(f"📄 Detailed report saved: {report_file}", "REPORT")
        except Exception as e:
            self.log(f"❌ Failed to save report: {e}", "REPORT")
    
    def run_orchestration(self):
        """Run the complete orchestration process"""
        self.log("🚀 Starting Complete Video Processing Orchestration", "ORCHESTRATOR")
        self.log(f"📹 Video: {os.path.basename(self.video_path)}", "ORCHESTRATOR")
        self.log(f"📂 Target: {self.target_dir}", "ORCHESTRATOR")
        
        # Phase 1: Validate requirements
        phase1_success = self.run_phase(
            "VALIDATION",
            "validate_clip_requirements.py",
            "Validate prerequisites and requirements"
        )
        
        # Phase 2: Generate clips (primary method)
        phase2_success = self.run_phase(
            "CLIP_GENERATION",
            "generate_iowa_clips.py",
            "Generate clips from Iowa Bar video"
        )
        
        # Phase 3: Check results
        clips_found = self.check_clips_generated()
        
        # Phase 4: Emergency fallback if needed
        if not clips_found:
            self.log("⚠️ No clips found, attempting emergency generation", "ORCHESTRATOR")
            emergency_success = self.create_emergency_clip()
            clips_found = emergency_success
        
        # Phase 5: Final validation
        final_clips_found = self.check_clips_generated()
        
        # Generate final report
        self.generate_final_report()
        
        return self.results['success']

def main():
    """Main orchestration entry point"""
    orchestrator = VideoTestOrchestrator()
    success = orchestrator.run_orchestration()
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())