"""
Test Whisper transcription with Jeff Bezos video
"""
import asyncio
import sys
import os
import json
from pathlib import Path
from datetime import datetime

# Fix Windows encoding for emojis
if sys.platform == 'win32':
    import locale
    if locale.getpreferredencoding().upper() != 'UTF-8':
        os.environ['PYTHONIOENCODING'] = 'utf-8'

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from enhanced_ai_orchestrator import EnhancedAIOrchestrator
from backend.core.shared_whisper_service import SharedWhisperService

async def test_video_transcription():
    video_path = r"C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\What Jeff Bezos Says About Sleep - Sleep Gods (1080p, h264).mp4"
    
    print(f"\n{'='*60}")
    print(f"Testing Whisper with Jeff Bezos video")
    print(f"{'='*60}")
    print(f"Video: {os.path.basename(video_path)}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")
    
    # Check if video exists
    if not os.path.exists(video_path):
        print(f"[ERROR] Video file not found at {video_path}")
        return
    
    print(f"[OK] Video file found: {os.path.getsize(video_path) / 1024 / 1024:.2f} MB")
    
    # Initialize enhanced orchestrator
    print("\n[INFO] Initializing Enhanced AI Orchestrator...")
    orchestrator = EnhancedAIOrchestrator()
    await orchestrator.initialize()
    
    # Check Whisper status
    whisper_service = SharedWhisperService()
    print(f"\n[WHISPER] Status:")
    print(f"  - Available: {whisper_service.is_available()}")
    print(f"  - Model loaded: {whisper_service.model is not None}")
    if whisper_service.model_name:
        print(f"  - Model name: {whisper_service.model_name}")
    
    # Test direct Whisper transcription first
    print(f"\n{'='*60}")
    print("TEST 1: Direct Whisper Transcription")
    print(f"{'='*60}")
    
    try:
        print("[LOADING] Loading Whisper model...")
        direct_result = await whisper_service.transcribe(video_path)
        
        if direct_result and 'text' in direct_result:
            text = direct_result['text'].strip()
            print(f"\n[SUCCESS] Direct transcription successful!")
            print(f"[TEXT] First 500 chars: {text[:500]}...")
            print(f"[STATS] Total length: {len(text)} characters")
            
            # Check if it's mock data
            if "mock transcription" in text.lower() or "[placeholder]" in text.lower():
                print("[WARNING] This appears to be mock data!")
            else:
                print("[SUCCESS] This appears to be real transcription data!")
        else:
            print("[ERROR] Direct transcription failed - no text returned")
            
    except Exception as e:
        print(f"[ERROR] Direct transcription error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Test through orchestrator
    print(f"\n{'='*60}")
    print("TEST 2: Orchestrator Video Processing")
    print(f"{'='*60}")
    
    try:
        print("[PROCESSING] Processing video through orchestrator...")
        
        result = await orchestrator.process_video({
            'video_path': video_path,
            'video_id': 'test_jeff_bezos_001',
            'upload_id': 'test_upload_001',
            'user_id': 'test_user',
            'platform': 'test'
        })
        
        if result and 'clips' in result:
            print(f"\n[SUCCESS] Video processing complete!")
            print(f"[CLIPS] Generated {len(result['clips'])} clips")
            
            # Check transcriptions in clips
            transcription_found = False
            for i, clip in enumerate(result['clips'][:3]):  # Check first 3 clips
                if 'transcription' in clip:
                    trans = clip['transcription']
                    if trans and trans.strip():
                        print(f"\n[CLIP {i+1}] Transcription:")
                        print(f"   {trans[:200]}...")
                        
                        if "mock" not in trans.lower() and "[placeholder]" not in trans.lower():
                            transcription_found = True
            
            if transcription_found:
                print("\n[SUCCESS] REAL TRANSCRIPTIONS FOUND IN CLIPS!")
            else:
                print("\n[WARNING] No real transcriptions found in clips")
                
            # Save detailed results
            output_file = f"whisper_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"\n[SAVED] Full results saved to: {output_file}")
            
        else:
            print("[ERROR] Orchestrator processing failed - no clips generated")
            
    except Exception as e:
        print(f"[ERROR] Orchestrator processing error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Check AI systems status
    print(f"\n{'='*60}")
    print("AI Systems Status")
    print(f"{'='*60}")
    
    status = await orchestrator.get_system_status()
    if 'ai_systems' in status:
        print(f"Total AI systems: {status['ai_systems']['total']}")
        print(f"Active systems: {status['ai_systems']['active']}")
        print(f"Real AI systems: {status['ai_systems'].get('real_ai_count', 0)}")
        
        # Show which systems have real AI
        if 'systems' in status['ai_systems']:
            real_ai_systems = [
                name for name, info in status['ai_systems']['systems'].items()
                if info.get('has_real_ai', False)
            ]
            if real_ai_systems:
                print(f"\nSystems with real AI:")
                for sys_name in real_ai_systems[:5]:  # Show first 5
                    print(f"  [OK] {sys_name}")

if __name__ == "__main__":
    asyncio.run(test_video_transcription())