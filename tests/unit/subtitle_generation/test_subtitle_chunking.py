"""
Test subtitle chunking to verify 2-3 words per subtitle
"""
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_latest_subtitles():
    """Check the most recent subtitle files for word count"""
    clips_dir = Path("clips")
    
    print("\n" + "="*60)
    print("SUBTITLE CHUNKING VERIFICATION")
    print("="*60)
    
    if not clips_dir.exists():
        print("[ERROR] Clips directory not found")
        return
    
    # Find all SRT files
    srt_files = list(clips_dir.glob("*.srt"))
    
    if not srt_files:
        print("[ERROR] No subtitle files found in clips directory")
        return
    
    # Sort by modification time, get latest
    srt_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    print(f"\n[INFO] Found {len(srt_files)} subtitle files")
    print(f"\n[ANALYZING] Latest 3 subtitle files:")
    
    for i, srt_file in enumerate(srt_files[:3]):
        print(f"\n{'='*50}")
        print(f"File {i+1}: {srt_file.name}")
        print(f"Modified: {Path(srt_file).stat().st_mtime}")
        
        with open(srt_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse subtitle blocks
        blocks = content.strip().split('\n\n')
        word_counts = []
        sample_subtitles = []
        
        for block in blocks:
            lines = block.strip().split('\n')
            if len(lines) >= 3:
                # Extract subtitle text (third line)
                text = lines[2]
                
                # Skip if it's a NOTE line
                if not text.startswith('NOTE'):
                    words = text.split()
                    word_counts.append(len(words))
                    
                    if len(sample_subtitles) < 5:
                        sample_subtitles.append((len(words), text))
        
        if word_counts:
            # Calculate statistics
            avg_words = sum(word_counts) / len(word_counts)
            compliant = sum(1 for wc in word_counts if 2 <= wc <= 3)
            compliance_rate = (compliant / len(word_counts)) * 100
            
            print(f"\n[STATISTICS]")
            print(f"  Total subtitles: {len(word_counts)}")
            print(f"  Average words: {avg_words:.1f}")
            print(f"  2-3 word compliance: {compliance_rate:.0f}%")
            print(f"  Min words: {min(word_counts)}")
            print(f"  Max words: {max(word_counts)}")
            
            print(f"\n[SAMPLE SUBTITLES]")
            for word_count, text in sample_subtitles:
                status = "✓" if 2 <= word_count <= 3 else "✗"
                print(f"  {status} ({word_count} words): {text}")
            
            # Check for karaoke timing
            if "NOTE word_timing:" in content:
                print(f"\n[KARAOKE] ✓ Word-level timing data found")
            else:
                print(f"\n[KARAOKE] ✗ No word-level timing data")
            
            # Overall assessment
            print(f"\n[ASSESSMENT]")
            if compliance_rate >= 80:
                print(f"  ✅ PASS: Subtitles are properly chunked (2-3 words)")
            else:
                print(f"  ❌ FAIL: Subtitles are NOT properly chunked")
                print(f"  Likely showing full sentences instead of 2-3 words")
    
    print(f"\n{'='*60}")
    print("RECOMMENDATION:")
    print("If subtitles are showing full sentences, check:")
    print("1. Server logs for [SUBTITLE-GENERATION] messages")
    print("2. Look for 'USING SUBTITLEINTELLIGENCEENGINE' vs 'USING FALLBACK'")
    print("3. Ensure SubtitleIntelligenceEngine is being called")
    print("="*60)

if __name__ == "__main__":
    check_latest_subtitles()