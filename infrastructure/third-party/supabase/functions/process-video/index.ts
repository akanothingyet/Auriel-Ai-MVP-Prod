import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
}

interface ProcessingRequest {
  video_id: string
  video_path?: string
  processing_type?: string
  platform_target?: string
  priority?: 'low' | 'medium' | 'high' | 'critical'
  systems_required?: string[]
  user_preferences?: Record<string, any>
  processing_config?: Record<string, any>
  enable_progress_tracking?: boolean
  callback_url?: string
}

interface AIOrchestrationResponse {
  request_id: string
  video_path: string
  platform_target: string
  processing_time: number
  success: boolean
  processing_status?: 'queued' | 'processing' | 'completed' | 'failed' | 'partial'
  progress_percentage?: number
  estimated_completion_time?: number
  queue_position?: number
  processing_stages?: Array<{
    stage: string
    status: 'pending' | 'processing' | 'completed' | 'failed'
    start_time?: string
    completion_time?: string
    progress?: number
  }>
  performance_metrics?: {
    queue_wait_time: number
    actual_processing_time: number
    memory_usage_mb: number
    cpu_utilization: number
    gpu_utilization?: number
  }
  intake_results?: Record<string, any>
  clip_selection_results?: Record<string, any>
  face_emotion_results?: Record<string, any>
  transcription_results?: Record<string, any>
  pattern_recognition_results?: Record<string, any>
  batch_processing_results?: Record<string, any>
  real_time_learning_results?: Record<string, any>
  duration_intelligence_results?: Record<string, any>
  pattern_database_results?: Record<string, any>
  intelligent_effects_results?: Record<string, any>
  audio_intelligence_results?: Record<string, any>
  visual_learning_results?: Record<string, any>
  quality_prediction_results?: Record<string, any>
  platform_intelligence_results?: Record<string, any>
  viral_intelligence_results?: Record<string, any>
  performance_optimization_results?: Record<string, any>
  overall_viral_score: number
  platform_scores: Record<string, number>
  optimization_recommendations: string[]
  error_messages: string[]
}

async function callAIOrchestrationEngine(request: ProcessingRequest): Promise<AIOrchestrationResponse> {
  // Call the AI Orchestration Engine via bridge service
  const bridgeUrl = Deno.env.get('AI_BRIDGE_URL') || Deno.env.get('AI_ORCHESTRATOR_URL') || Deno.env.get('AI_SERVICE_URL') || 'http://vcom-tunnel:8001'
  
  // All 52 AI Systems for comprehensive analysis
  const allAISystems = [
    'intake', 'clip_selection', 'face_emotion', 'pattern_recognition', 'audio_intelligence',
    'visual_learning', 'quality_prediction', 'platform_intelligence', 'viral_intelligence',
    'transcription', 'sound_effect_impact', 'music_sync', 'voice_pattern', 'audio_trend',
    'loop_point', 'brand_consistency', 'visual_appeal', 'color_analysis', 'composition',
    'lighting', 'engagement_predictor', 'emotion_matcher', 'hook_detector', 'retention_analyzer',
    'call_to_action', 'tiktok_optimizer', 'youtube_optimizer', 'instagram_optimizer', 
    'twitter_optimizer', 'linkedin_optimizer', 'story_arc', 'pacing_analyzer', 'theme_detector',
    'trend_alignment', 'authenticity', 'video_quality', 'compression', 'resolution',
    'frame_rate', 'bitrate', 'sentiment_analysis', 'context_understanding', 'cultural_analysis',
    'demographic_targeting', 'competitor_analysis', 'batch_coordinator', 'resource_allocator',
    'gpu_accelerator', 'cache_optimizer', 'load_balancer', 'export_engine', 'thumbnail_generator'
  ]
  
  const orchestrationRequest = {
    request_id: crypto.randomUUID(),
    video_path: request.video_path || `/videos/${request.video_id}`,
    platform_target: request.platform_target || 'youtube',
    priority: request.priority || 'medium',
    systems_required: request.systems_required || allAISystems,
    user_preferences: request.user_preferences || {},
    processing_config: {
      ...request.processing_config || {},
      enable_progress_tracking: request.enable_progress_tracking !== false,
      callback_url: request.callback_url,
      performance_monitoring: true,
      detailed_timing: true,
      enable_streaming_response: true,
      batch_processing: true,
      parallel_execution: true
    }
  }

  try {
    const response = await fetch(`${bridgeUrl}/ai/orchestration/process-video`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(orchestrationRequest)
    })

    if (!response.ok) {
      throw new Error(`AI Orchestration Engine error: ${response.statusText}`)
    }

    const result = await response.json()
    return result as AIOrchestrationResponse
    
  } catch (error) {
    console.error('Error calling AI Orchestration Engine:', error)
    
    // Fallback mock response if AI bridge is unavailable
    return {
      request_id: orchestrationRequest.request_id,
      video_path: orchestrationRequest.video_path,
      platform_target: orchestrationRequest.platform_target,
      processing_time: 2.5,
      success: false,
      overall_viral_score: 0.0,
      platform_scores: {},
      optimization_recommendations: [],
      error_messages: [`AI Orchestration Engine unavailable: ${error.message}`]
    }
  }
}

// Helper functions for comprehensive results aggregation
function calculateOverallConfidence(aiResult: AIOrchestrationResponse): number {
  const confidenceScores = [
    aiResult.intake_results?.confidence || 0.7,
    aiResult.clip_selection_results?.confidence || 0.7,
    aiResult.face_emotion_results?.confidence || 0.7,
    aiResult.pattern_recognition_results?.confidence || 0.7,
    aiResult.audio_intelligence_results?.confidence_level || 0.7,
    aiResult.visual_learning_results?.confidence || 0.7,
    aiResult.quality_prediction_results?.confidence || 0.7,
    aiResult.platform_intelligence_results?.confidence || 0.7,
    aiResult.viral_intelligence_results?.confidence || 0.7
  ];
  return confidenceScores.reduce((sum, score) => sum + score, 0) / confidenceScores.length;
}

function calculateEngagementPrediction(aiResult: AIOrchestrationResponse): number {
  const emotionScore = aiResult.face_emotion_results?.engagement_score || 0.5;
  const audioScore = aiResult.audio_intelligence_results?.engagement_prediction || 0.5;
  const viralScore = aiResult.overall_viral_score || 0.5;
  const qualityScore = aiResult.quality_prediction_results?.overall_score || 0.5;
  
  return (emotionScore * 0.3 + audioScore * 0.3 + viralScore * 0.25 + qualityScore * 0.15);
}

function calculateContentQuality(aiResult: AIOrchestrationResponse): number {
  const technicalQuality = aiResult.quality_prediction_results?.technical_score || 0.5;
  const contentQuality = aiResult.quality_prediction_results?.content_score || 0.5;
  const audioQuality = aiResult.audio_intelligence_results?.audio_quality_score || 0.5;
  const visualQuality = aiResult.visual_learning_results?.appeal_score || 0.5;
  
  return (technicalQuality * 0.3 + contentQuality * 0.3 + audioQuality * 0.2 + visualQuality * 0.2);
}

function prioritizeRecommendations(recommendations: string[], aiResult: AIOrchestrationResponse): Array<{recommendation: string, priority: 'high' | 'medium' | 'low', impact_score: number}> {
  if (!recommendations || !Array.isArray(recommendations)) return [];
  
  return recommendations.map(rec => ({
    recommendation: rec,
    priority: rec.toLowerCase().includes('viral') || rec.toLowerCase().includes('engagement') ? 'high' : 
             rec.toLowerCase().includes('quality') || rec.toLowerCase().includes('optimization') ? 'medium' : 'low',
    impact_score: rec.toLowerCase().includes('viral') ? 0.9 : 
                  rec.toLowerCase().includes('engagement') ? 0.8 : 
                  rec.toLowerCase().includes('quality') ? 0.7 : 0.5
  })).sort((a, b) => b.impact_score - a.impact_score);
}

function extractTopOpportunities(aiResult: AIOrchestrationResponse): string[] {
  const opportunities = [];
  
  if ((aiResult.overall_viral_score || 0) < 0.6) {
    opportunities.push("Improve viral potential through trending elements");
  }
  if ((aiResult.audio_intelligence_results?.viral_potential || 0) < 0.5) {
    opportunities.push("Enhance audio for better engagement");
  }
  if ((aiResult.face_emotion_results?.engagement_score || 0) < 0.6) {
    opportunities.push("Optimize emotional engagement through expressions");
  }
  if ((aiResult.quality_prediction_results?.overall_score || 0) < 0.7) {
    opportunities.push("Improve overall content quality");
  }
  
  return opportunities.slice(0, 3); // Top 3 opportunities
}

function generatePlatformSuggestions(aiResult: AIOrchestrationResponse): Record<string, string[]> {
  const suggestions: Record<string, string[]> = {};
  const platforms = ['youtube', 'tiktok', 'instagram', 'twitter'];
  
  platforms.forEach(platform => {
    suggestions[platform] = [];
    
    if (platform === 'tiktok') {
      suggestions[platform].push("Optimize for mobile vertical format");
      suggestions[platform].push("Focus on hook in first 3 seconds");
    } else if (platform === 'youtube') {
      suggestions[platform].push("Enhance thumbnail appeal");
      suggestions[platform].push("Optimize for longer engagement");
    } else if (platform === 'instagram') {
      suggestions[platform].push("Consider story format optimization");
      suggestions[platform].push("Enhance visual aesthetics");
    }
  });
  
  return suggestions;
}

function analyzeAudioVisualAlignment(aiResult: AIOrchestrationResponse): {score: number, insights: string[]} {
  const audioScore = aiResult.audio_intelligence_results?.overall_score || 0.5;
  const visualScore = aiResult.visual_learning_results?.appeal_score || 0.5;
  const alignmentScore = 1 - Math.abs(audioScore - visualScore);
  
  const insights = [];
  if (alignmentScore < 0.6) {
    insights.push("Audio and visual elements could be better synchronized");
  }
  if (audioScore > visualScore + 0.2) {
    insights.push("Visual elements could be enhanced to match audio quality");
  } else if (visualScore > audioScore + 0.2) {
    insights.push("Audio elements could be enhanced to match visual quality");
  }
  
  return { score: alignmentScore, insights };
}

function analyzeEmotionEngagement(aiResult: AIOrchestrationResponse): {correlation: number, insights: string[]} {
  const emotionScore = aiResult.face_emotion_results?.engagement_score || 0.5;
  const viralScore = aiResult.overall_viral_score || 0.5;
  const correlation = Math.min(1, emotionScore * 1.2 * viralScore);
  
  const insights = [];
  if (correlation > 0.8) {
    insights.push("Strong emotional engagement supports viral potential");
  } else if (correlation < 0.5) {
    insights.push("Emotional engagement could be improved for better viral performance");
  }
  
  return { correlation, insights };
}

function analyzePatternViralCorrelation(aiResult: AIOrchestrationResponse): {strength: number, insights: string[]} {
  const patternScore = aiResult.pattern_recognition_results?.viral_score || 0.5;
  const viralScore = aiResult.overall_viral_score || 0.5;
  const strength = (patternScore + viralScore) / 2;
  
  const insights = [];
  if (strength > 0.7) {
    insights.push("Detected patterns strongly support viral potential");
  } else {
    insights.push("Consider incorporating more trending patterns");
  }
  
  return { strength, insights };
}

function analyzeQualityViralRelationship(aiResult: AIOrchestrationResponse): {balance: number, insights: string[]} {
  const qualityScore = aiResult.quality_prediction_results?.overall_score || 0.5;
  const viralScore = aiResult.overall_viral_score || 0.5;
  const balance = 1 - Math.abs(qualityScore - viralScore);
  
  const insights = [];
  if (balance < 0.5) {
    insights.push("Quality and viral potential could be better balanced");
  }
  
  return { balance, insights };
}

function getBestClipScore(clipResults: any): number {
  if (!clipResults?.clips || !Array.isArray(clipResults.clips)) return 0;
  return Math.max(...clipResults.clips.map((clip: any) => clip.score || 0));
}

function getDominantEmotions(emotionResults: any): string[] {
  if (!emotionResults?.emotions) return [];
  return Object.entries(emotionResults.emotions)
    .sort(([,a]: any, [,b]: any) => b - a)
    .slice(0, 3)
    .map(([emotion]: any) => emotion);
}

function getEmotionEngagementScore(emotionResults: any): number {
  return emotionResults?.engagement_score || 0.5;
}

function getViralPatternsCount(patternResults: any): number {
  return patternResults?.viral_patterns?.length || 0;
}

function getPatternStrengthScore(patternResults: any): number {
  return patternResults?.pattern_strength || 0.5;
}

function countSuccessfulAnalyses(aiResult: AIOrchestrationResponse): number {
  let count = 0;
  if (aiResult.intake_results) count++;
  if (aiResult.clip_selection_results) count++;
  if (aiResult.face_emotion_results) count++;
  if (aiResult.pattern_recognition_results) count++;
  if (aiResult.audio_intelligence_results) count++;
  if (aiResult.visual_learning_results) count++;
  if (aiResult.quality_prediction_results) count++;
  if (aiResult.platform_intelligence_results) count++;
  if (aiResult.viral_intelligence_results) count++;
  if (aiResult.transcription_results) count++;
  return count;
}

function calculateSuccessRate(aiResult: AIOrchestrationResponse, systemsRequired: string[] = []): number {
  const totalSystems = systemsRequired.length || 10;
  const successfulSystems = countSuccessfulAnalyses(aiResult);
  return successfulSystems / totalSystems;
}

function generateKeyInsights(aiResult: AIOrchestrationResponse): string[] {
  const insights = [];
  
  if ((aiResult.overall_viral_score || 0) > 0.8) {
    insights.push("Content shows strong viral potential");
  }
  if ((aiResult.audio_intelligence_results?.viral_potential || 0) > 0.7) {
    insights.push("Audio elements are well-optimized for engagement");
  }
  if ((aiResult.face_emotion_results?.engagement_score || 0) > 0.7) {
    insights.push("Emotional expressions support viewer engagement");
  }
  if ((aiResult.quality_prediction_results?.overall_score || 0) > 0.8) {
    insights.push("High content quality detected");
  }
  
  return insights;
}

function generateImprovementPriorities(aiResult: AIOrchestrationResponse): Array<{area: string, priority: number, description: string}> {
  const priorities = [];
  
  if ((aiResult.overall_viral_score || 0) < 0.6) {
    priorities.push({
      area: "Viral Optimization",
      priority: 1,
      description: "Focus on incorporating trending elements and viral patterns"
    });
  }
  
  if ((aiResult.audio_intelligence_results?.viral_potential || 0) < 0.5) {
    priorities.push({
      area: "Audio Enhancement",
      priority: 2,
      description: "Improve audio quality, music selection, or voice optimization"
    });
  }
  
  if ((aiResult.quality_prediction_results?.overall_score || 0) < 0.7) {
    priorities.push({
      area: "Content Quality",
      priority: 3,
      description: "Enhance overall production quality and content structure"
    });
  }
  
  return priorities.sort((a, b) => a.priority - b.priority);
}

function generateActionableSteps(aiResult: AIOrchestrationResponse): string[] {
  const steps = [];
  
  if ((aiResult.overall_viral_score || 0) < 0.6) {
    steps.push("Research and incorporate current trending elements");
  }
  if ((aiResult.audio_intelligence_results?.enhancement_suggestions || []).length > 0) {
    steps.push("Apply recommended audio enhancements");
  }
  if ((aiResult.clip_selection_results?.clips || []).length > 0) {
    steps.push("Focus on the highest-scoring clip segments");
  }
  
  return steps;
}

function calculateImprovementPotential(aiResult: AIOrchestrationResponse): number {
  const currentScore = aiResult.overall_viral_score || 0.5;
  const maxPossibleImprovement = 1.0 - currentScore;
  const improvementFactors = [
    aiResult.audio_intelligence_results?.viral_potential || 0.5,
    aiResult.quality_prediction_results?.overall_score || 0.5,
    aiResult.face_emotion_results?.engagement_score || 0.5
  ];
  
  const avgImprovementFactor = improvementFactors.reduce((sum, factor) => sum + factor, 0) / improvementFactors.length;
  return maxPossibleImprovement * avgImprovementFactor;
}

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders })
  }

  try {
    const requestData: ProcessingRequest = await req.json()
    
    if (!requestData.video_id) {
      throw new Error('video_id is required')
    }

    console.log(`Starting AI-powered video processing for video ${requestData.video_id}`)

    // Process video through AI Orchestration Engine
    const aiResult = await callAIOrchestrationEngine(requestData)
    
    // Format response for Edge Function consumers
    const result = {
      video_id: requestData.video_id,
      status: aiResult.processing_status || (aiResult.success ? 'completed' : 'failed'),
      job_id: aiResult.request_id,
      processing_type: requestData.processing_type || 'full',
      processing_time: aiResult.processing_time,
      
      // Processing status tracking
      processing_tracking: {
        progress_percentage: aiResult.progress_percentage || (aiResult.success ? 100 : 0),
        estimated_completion_time: aiResult.estimated_completion_time,
        queue_position: aiResult.queue_position,
        processing_stages: aiResult.processing_stages || [],
        current_stage: aiResult.processing_stages?.find(stage => stage.status === 'processing')?.stage || 'completed'
      },
      
      // Performance metrics
      performance_metrics: {
        queue_wait_time: aiResult.performance_metrics?.queue_wait_time || 0,
        actual_processing_time: aiResult.performance_metrics?.actual_processing_time || aiResult.processing_time,
        memory_usage_mb: aiResult.performance_metrics?.memory_usage_mb || 0,
        cpu_utilization: aiResult.performance_metrics?.cpu_utilization || 0,
        gpu_utilization: aiResult.performance_metrics?.gpu_utilization || 0,
        total_processing_time: aiResult.processing_time,
        systems_processed: requestData.systems_required?.length || 0
      },
      
      // Comprehensive AI Processing Results with Aggregation
      ai_results: {
        // Unified Scores and Rankings
        overall_viral_score: aiResult.overall_viral_score,
        platform_scores: aiResult.platform_scores,
        confidence_score: calculateOverallConfidence(aiResult),
        engagement_prediction: calculateEngagementPrediction(aiResult),
        content_quality_score: calculateContentQuality(aiResult),
        
        // Prioritized Recommendations (ranked by impact)
        optimization_recommendations: prioritizeRecommendations(aiResult.optimization_recommendations, aiResult),
        top_improvement_opportunities: extractTopOpportunities(aiResult),
        platform_specific_suggestions: generatePlatformSuggestions(aiResult),
        
        // Cross-System Correlation Analysis
        correlation_insights: {
          audio_visual_alignment: analyzeAudioVisualAlignment(aiResult),
          emotion_engagement_correlation: analyzeEmotionEngagement(aiResult),
          pattern_viral_correlation: analyzePatternViralCorrelation(aiResult),
          quality_viral_relationship: analyzeQualityViralRelationship(aiResult)
        },
        
        // Consolidated System Results
        system_results: {
          intake_analysis: {
            ...aiResult.intake_results,
            system_confidence: aiResult.intake_results?.confidence || 0.7,
            processing_success: !!aiResult.intake_results
          },
          
          clip_recommendations: {
            ...aiResult.clip_selection_results,
            recommended_clips_count: aiResult.clip_selection_results?.clips?.length || 0,
            best_clip_score: getBestClipScore(aiResult.clip_selection_results),
            system_confidence: aiResult.clip_selection_results?.confidence || 0.7
          },
          
          emotion_analysis: {
            ...aiResult.face_emotion_results,
            dominant_emotions: getDominantEmotions(aiResult.face_emotion_results),
            emotion_engagement_score: getEmotionEngagementScore(aiResult.face_emotion_results),
            system_confidence: aiResult.face_emotion_results?.confidence || 0.7
          },
          
          pattern_detection: {
            ...aiResult.pattern_recognition_results,
            viral_patterns_detected: getViralPatternsCount(aiResult.pattern_recognition_results),
            pattern_strength_score: getPatternStrengthScore(aiResult.pattern_recognition_results),
            system_confidence: aiResult.pattern_recognition_results?.confidence || 0.7
          },
          
          audio_analysis: {
            ...aiResult.audio_intelligence_results,
            audio_quality_assessment: aiResult.audio_intelligence_results?.audio_quality_score || 0.0,
            enhancement_recommendations: aiResult.audio_intelligence_results?.enhancement_suggestions || [],
            viral_audio_potential: aiResult.audio_intelligence_results?.viral_potential || 0.0,
            platform_audio_compatibility: aiResult.audio_intelligence_results?.platform_compatibility || {},
            audio_visual_sync_analysis: aiResult.audio_intelligence_results?.sync_analysis || {},
            audio_trend_detection: aiResult.audio_intelligence_results?.music_trends || [],
            voice_pattern_analysis: aiResult.audio_intelligence_results?.voice_patterns || [],
            sound_effect_impact: aiResult.audio_intelligence_results?.sound_effects || [],
            system_confidence: aiResult.audio_intelligence_results?.confidence_level || 0.7
          },
          
          visual_analysis: {
            ...aiResult.visual_learning_results,
            visual_appeal_score: aiResult.visual_learning_results?.appeal_score || 0.0,
            visual_trends_detected: aiResult.visual_learning_results?.trends || [],
            system_confidence: aiResult.visual_learning_results?.confidence || 0.7
          },
          
          quality_assessment: {
            ...aiResult.quality_prediction_results,
            overall_quality_score: aiResult.quality_prediction_results?.overall_score || 0.0,
            technical_quality: aiResult.quality_prediction_results?.technical_score || 0.0,
            content_quality: aiResult.quality_prediction_results?.content_score || 0.0,
            system_confidence: aiResult.quality_prediction_results?.confidence || 0.7
          },
          
          platform_optimization: {
            ...aiResult.platform_intelligence_results,
            platform_compatibility_scores: aiResult.platform_intelligence_results?.compatibility || {},
            optimization_potential: aiResult.platform_intelligence_results?.optimization_score || 0.0,
            system_confidence: aiResult.platform_intelligence_results?.confidence || 0.7
          },
          
          viral_prediction: {
            ...aiResult.viral_intelligence_results,
            viral_score: aiResult.viral_intelligence_results?.viral_score || aiResult.overall_viral_score,
            viral_factors: aiResult.viral_intelligence_results?.factors || [],
            trend_alignment: aiResult.viral_intelligence_results?.trend_alignment || 0.0,
            system_confidence: aiResult.viral_intelligence_results?.confidence || 0.7
          },
          
          transcription: {
            ...aiResult.transcription_results,
            transcript_quality: aiResult.transcription_results?.quality_score || 0.0,
            keyword_density: aiResult.transcription_results?.keyword_density || {},
            system_confidence: aiResult.transcription_results?.confidence || 0.7
          }
        },
        
        // Comprehensive Processing Report
        processing_report: {
          systems_analyzed: requestData.systems_required?.length || 0,
          successful_analyses: countSuccessfulAnalyses(aiResult),
          overall_processing_success_rate: calculateSuccessRate(aiResult, requestData.systems_required),
          key_insights: generateKeyInsights(aiResult),
          improvement_priorities: generateImprovementPriorities(aiResult),
          actionable_next_steps: generateActionableSteps(aiResult),
          estimated_improvement_potential: calculateImprovementPotential(aiResult)
        }
      },
      
      // Processing metadata
      systems_used: requestData.systems_required || [],
      platform_target: requestData.platform_target || 'youtube',
      priority: requestData.priority || 'medium',
      
      // Error handling
      errors: aiResult.error_messages,
      completed_at: new Date().toISOString()
    }

    return new Response(
      JSON.stringify(result),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: aiResult.success ? 200 : 206 // 206 = Partial Content if there were errors
      }
    )
    
  } catch (error) {
    console.error('Video processing error:', error)
    
    return new Response(
      JSON.stringify({ 
        error: error.message,
        status: 'failed',
        timestamp: new Date().toISOString()
      }),
      { 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        status: 400 
      }
    )
  }
})