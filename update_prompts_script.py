#!/usr/bin/env python3
"""
Script to update AURIEL_AI_ORCHESTRATE_PROMPTS.md
Converts numbered lists to checkbox format and adds testing instructions
"""

import re

# System mappings for folder/file names
SYSTEM_MAPPINGS = {
    6: "emotion_detector",
    7: "text_extractor", 
    8: "color_analyzer",
    9: "scene_intelligence",
    10: "pattern_database",
    11: "synchronized_recognition",
    12: "story_arc_detector",
    13: "audio_analyzer",
    14: "music_matcher",
    15: "speech_analyzer",
    16: "copyright_detection",
    17: "transcription_engine",
    18: "audio_intelligence",
    19: "audio_analysis_suite",
    20: "music_separator",
    21: "quality_assessment",
    22: "loop_detection",
    23: "viral_predictor",
    24: "trend_analyzer",
    25: "quality_scorer",
    26: "edit_suggester",
    27: "viral_intelligence_engine",
    28: "quality_prediction",
    29: "platform_intelligence",
    30: "duration_intelligence",
    31: "competitive_intelligence",
    32: "multimodal_clip",
    33: "caption_hook_generator",
    34: "thumbnail_intelligence",
    35: "effects_engine",
    36: "visual_learning",
    37: "color_grading",
    38: "content_creation_assistant",
    39: "video_processing_suite",
    40: "export_optimizer",
    41: "hashtag_intelligence",
    42: "trend_prediction",
    43: "posting_time_optimization",
    44: "realtime_trend_surfing",
    45: "recommendation_engine",
    46: "cross_platform_learning",
    47: "content_moderation",
    48: "brand_consistency",
    49: "performance_analytics",
    50: "ab_testing_framework",
    51: "performance_optimization",
    52: "quality_assurance"
}

def update_prompts_file():
    file_path = "AURIEL_AI_ORCHESTRATE_PROMPTS.md"
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern to match numbered lists after "Include:"
    numbered_list_pattern = r'(Include:\n)((?:(?:\d+\. .+\n)+))'
    
    # Pattern to match the end of each system block (before closing backticks)
    system_end_pattern = r'([^\n]+\.)(\n```)'
    
    def convert_to_checkbox(match):
        include_line = match.group(1)
        numbered_items = match.group(2)
        
        # Convert each numbered item to checkbox
        checkbox_items = re.sub(r'(\d+\. )', '- [ ] ', numbered_items)
        
        return include_line + checkbox_items
    
    # Convert all numbered lists to checkboxes
    content = re.sub(numbered_list_pattern, convert_to_checkbox, content)
    
    # Add testing instructions to each system
    system_counter = 6  # Starting from system 6 (already updated 1-5)
    
    def add_testing_instructions(match):
        nonlocal system_counter
        
        ending_line = match.group(1)
        closing_backticks = match.group(2)
        
        system_name = SYSTEM_MAPPINGS.get(system_counter, f"system_{system_counter}")
        system_id = f"{system_counter:02d}"
        
        testing_instructions = f"""

Testing Instructions:
Run the system: python src/backend/agents/ai_ml/{system_name}/{system_name}_engine.py
Test endpoint: curl -X POST http://localhost:7777/api/v1/ai/systems/{system_id}/process -d '{{"video_id": "test_video"}}'

What to look for:
- System should initialize without errors
- Health check endpoint should return "ready" status
- Processing should complete within expected time limits
- Output should show in the video editing interface
- Metrics should appear in monitoring dashboard

Integration verification:
- Upload a test video through the UI
- Check if this system processes the video
- Verify results appear in the editing timeline
- Confirm improvements to video quality/engagement metrics

{ending_line}{closing_backticks}"""
        
        system_counter += 1
        return testing_instructions
    
    # Add testing instructions before each closing backticks (but skip systems 1-5 already done)
    # We need to be more precise to avoid updating the wrong sections
    
    return content

if __name__ == "__main__":
    print("This script shows the approach but needs manual implementation due to file complexity")
    print("Continuing with manual updates...")