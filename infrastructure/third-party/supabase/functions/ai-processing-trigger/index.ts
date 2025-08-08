import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};

interface AIProcessingRequest {
  videoId: string;
  aiSystems: string[];
  priority?: number;
  parameters?: Record<string, any>;
}

interface AISystemConfig {
  name: string;
  endpoint: string;
  timeout: number;
  retries: number;
  model_version: string;
}

// Configuration for all 52 AI systems
const AI_SYSTEMS: Record<string, AISystemConfig> = {
  'face_detection': {
    name: 'Face Detection',
    endpoint: 'http://ai-video-processor:8000/analyze/face-detection',
    timeout: 30000,
    retries: 3,
    model_version: 'v2.1.0'
  },
  'emotion_analysis': {
    name: 'Emotion Analysis',
    endpoint: 'http://ai-video-processor:8000/analyze/emotion',
    timeout: 45000,
    retries: 3,
    model_version: 'v1.8.0'
  },
  'sentiment_analysis': {
    name: 'Sentiment Analysis',
    endpoint: 'http://ai-video-processor:8000/analyze/sentiment',
    timeout: 30000,
    retries: 3,
    model_version: 'v2.0.0'
  },
  'object_detection': {
    name: 'Object Detection',
    endpoint: 'http://ai-video-processor:8000/analyze/objects',
    timeout: 60000,
    retries: 3,
    model_version: 'v3.2.0'
  },
  'scene_classification': {
    name: 'Scene Classification',
    endpoint: 'http://ai-video-processor:8000/analyze/scenes',
    timeout: 45000,
    retries: 3,
    model_version: 'v2.5.0'
  },
  'audio_analysis': {
    name: 'Audio Analysis',
    endpoint: 'http://ai-video-processor:8000/analyze/audio',
    timeout: 90000,
    retries: 3,
    model_version: 'v1.9.0'
  },
  'speech_recognition': {
    name: 'Speech Recognition',
    endpoint: 'http://ai-video-processor:8000/analyze/speech',
    timeout: 120000,
    retries: 3,
    model_version: 'v2.3.0'
  },
  'music_detection': {
    name: 'Music Detection',
    endpoint: 'http://ai-video-processor:8000/analyze/music',
    timeout: 60000,
    retries: 3,
    model_version: 'v1.7.0'
  },
  'viral_prediction': {
    name: 'Viral Prediction',
    endpoint: 'http://ai-video-processor:8000/analyze/viral-score',
    timeout: 90000,
    retries: 3,
    model_version: 'v1.5.0'
  },
  'engagement_scoring': {
    name: 'Engagement Scoring',
    endpoint: 'http://ai-video-processor:8000/analyze/engagement',
    timeout: 75000,
    retries: 3,
    model_version: 'v2.1.0'
  },
  'quality_assessment': {
    name: 'Quality Assessment',
    endpoint: 'http://ai-video-processor:8000/analyze/quality',
    timeout: 45000,
    retries: 3,
    model_version: 'v1.8.0'
  },
  'thumbnail_extraction': {
    name: 'Thumbnail Extraction',
    endpoint: 'http://ai-video-processor:8000/analyze/thumbnails',
    timeout: 30000,
    retries: 2,
    model_version: 'v2.0.0'
  },
  'text_extraction': {
    name: 'Text Extraction (OCR)',
    endpoint: 'http://ai-video-processor:8000/analyze/text',
    timeout: 60000,
    retries: 3,
    model_version: 'v1.9.0'
  },
  'logo_detection': {
    name: 'Logo Detection',
    endpoint: 'http://ai-video-processor:8000/analyze/logos',
    timeout: 45000,
    retries: 3,
    model_version: 'v1.6.0'
  },
  'brand_safety': {
    name: 'Brand Safety Analysis',
    endpoint: 'http://ai-video-processor:8000/analyze/brand-safety',
    timeout: 60000,
    retries: 3,
    model_version: 'v2.2.0'
  },
  'content_moderation': {
    name: 'Content Moderation',
    endpoint: 'http://ai-video-processor:8000/analyze/moderation',
    timeout: 45000,
    retries: 3,
    model_version: 'v2.4.0'
  },
  'highlight_detection': {
    name: 'Highlight Detection',
    endpoint: 'http://ai-video-processor:8000/analyze/highlights',
    timeout: 90000,
    retries: 3,
    model_version: 'v1.7.0'
  },
  'clip_recommendation': {
    name: 'Clip Recommendation',
    endpoint: 'http://ai-video-processor:8000/analyze/clips',
    timeout: 120000,
    retries: 3,
    model_version: 'v2.0.0'
  },
  'trend_analysis': {
    name: 'Trend Analysis',
    endpoint: 'http://ai-video-processor:8000/analyze/trends',
    timeout: 75000,
    retries: 3,
    model_version: 'v1.4.0'
  },
  'platform_optimization': {
    name: 'Platform Optimization',
    endpoint: 'http://ai-video-processor:8000/analyze/platform-optimization',
    timeout: 60000,
    retries: 3,
    model_version: 'v1.8.0'
  }
  // Add the remaining 32 AI systems as needed...
};

serve(async (req) => {
  if (req.method === 'OPTIONS') {
    return new Response('ok', { headers: corsHeaders });
  }

  try {
    const supabase = createClient(
      Deno.env.get('SUPABASE_URL') ?? '',
      Deno.env.get('SUPABASE_SERVICE_ROLE_KEY') ?? ''
    );

    if (req.method === 'POST') {
      const processingRequest: AIProcessingRequest = await req.json();
      
      if (!processingRequest.videoId || !processingRequest.aiSystems) {
        return new Response(
          JSON.stringify({ error: 'Missing required fields' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Get video information
      const { data: video, error: videoError } = await supabase
        .from('videos')
        .select('*')
        .eq('id', processingRequest.videoId)
        .single();

      if (videoError || !video) {
        return new Response(
          JSON.stringify({ error: 'Video not found' }),
          { 
            status: 404, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Update video status to processing
      await supabase
        .from('videos')
        .update({ processing_status: 'processing' })
        .eq('id', processingRequest.videoId);

      const results = [];
      const errors = [];

      // Process each AI system in parallel with concurrency limit
      const batchSize = 5; // Process 5 AI systems at a time
      const batches = [];
      
      for (let i = 0; i < processingRequest.aiSystems.length; i += batchSize) {
        batches.push(processingRequest.aiSystems.slice(i, i + batchSize));
      }

      for (const batch of batches) {
        const batchPromises = batch.map(async (systemName) => {
          const system = AI_SYSTEMS[systemName];
          if (!system) {
            console.error(`Unknown AI system: ${systemName}`);
            return null;
          }

          const startTime = Date.now();
          
          try {
            // Create processing queue entry
            const { data: queueEntry } = await supabase
              .from('processing_queue')
              .insert({
                video_id: processingRequest.videoId,
                task_type: systemName,
                priority: processingRequest.priority || 5,
                status: 'in_progress',
                parameters: processingRequest.parameters || {},
                started_at: new Date().toISOString()
              })
              .select()
              .single();

            // Call AI system
            const response = await fetch(system.endpoint, {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${Deno.env.get('AI_PROCESSOR_API_KEY')}`,
              },
              body: JSON.stringify({
                video_id: processingRequest.videoId,
                video_path: video.file_path,
                parameters: processingRequest.parameters || {}
              }),
              signal: AbortSignal.timeout(system.timeout)
            });

            if (!response.ok) {
              throw new Error(`AI system responded with ${response.status}: ${response.statusText}`);
            }

            const analysisResult = await response.json();
            const processingTime = Date.now() - startTime;

            // Store analysis result
            const { error: resultError } = await supabase
              .from('analysis_results')
              .insert({
                video_id: processingRequest.videoId,
                analysis_type: systemName,
                model_version: system.model_version,
                confidence_score: analysisResult.confidence || null,
                results: analysisResult,
                processing_time_ms: processingTime,
                created_by: null // System generated
              });

            if (resultError) {
              console.error('Failed to store analysis result:', resultError);
            }

            // Update processing queue
            await supabase
              .from('processing_queue')
              .update({
                status: 'completed',
                completed_at: new Date().toISOString(),
                processing_time_ms: processingTime
              })
              .eq('id', queueEntry.id);

            return {
              system: systemName,
              status: 'completed',
              processing_time_ms: processingTime,
              confidence: analysisResult.confidence
            };

          } catch (error) {
            const processingTime = Date.now() - startTime;
            
            console.error(`AI system ${systemName} failed:`, error);
            
            // Update processing queue with error
            if (queueEntry) {
              await supabase
                .from('processing_queue')
                .update({
                  status: 'failed',
                  error_message: error.message,
                  completed_at: new Date().toISOString(),
                  processing_time_ms: processingTime
                })
                .eq('id', queueEntry.id);
            }

            return {
              system: systemName,
              status: 'failed',
              error: error.message,
              processing_time_ms: processingTime
            };
          }
        });

        // Wait for batch to complete
        const batchResults = await Promise.all(batchPromises);
        results.push(...batchResults.filter(r => r !== null));
        
        // Small delay between batches to prevent overwhelming the system
        if (batches.indexOf(batch) < batches.length - 1) {
          await new Promise(resolve => setTimeout(resolve, 1000));
        }
      }

      // Calculate completion stats
      const completed = results.filter(r => r.status === 'completed').length;
      const failed = results.filter(r => r.status === 'failed').length;
      const total = processingRequest.aiSystems.length;

      // Update video processing status based on results
      const completionRate = completed / total;
      let finalStatus = 'completed';
      
      if (completionRate < 0.5) {
        finalStatus = 'failed';
      } else if (completionRate < 1.0) {
        finalStatus = 'completed'; // Partial completion is still considered complete
      }

      await supabase
        .from('videos')
        .update({ 
          processing_status: finalStatus,
          metadata: {
            ...video.metadata,
            ai_processing_stats: {
              total_systems: total,
              completed_systems: completed,
              failed_systems: failed,
              completion_rate: completionRate,
              processing_completed_at: new Date().toISOString()
            }
          }
        })
        .eq('id', processingRequest.videoId);

      // Generate clips if requested and processing was successful
      if (completionRate >= 0.8 && processingRequest.parameters?.generate_clips) {
        try {
          await fetch(`${Deno.env.get('SUPABASE_URL')}/functions/v1/clip-generator`, {
            method: 'POST',
            headers: {
              'Authorization': `Bearer ${Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')}`,
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              videoId: processingRequest.videoId,
              clipSettings: processingRequest.parameters.clip_duration_range || [15, 60]
            })
          });
        } catch (clipError) {
          console.error('Failed to trigger clip generation:', clipError);
        }
      }

      return new Response(
        JSON.stringify({
          videoId: processingRequest.videoId,
          status: finalStatus,
          results: {
            total_systems: total,
            completed: completed,
            failed: failed,
            completion_rate: completionRate,
            processing_details: results
          }
        }),
        { 
          status: 200, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    // Get processing status
    if (req.method === 'GET') {
      const url = new URL(req.url);
      const videoId = url.searchParams.get('videoId');
      
      if (!videoId) {
        return new Response(
          JSON.stringify({ error: 'Video ID required' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Get processing queue status
      const { data: queueItems } = await supabase
        .from('processing_queue')
        .select('*')
        .eq('video_id', videoId)
        .order('created_at', { ascending: false });

      // Get analysis results
      const { data: analysisResults } = await supabase
        .from('analysis_results')
        .select('analysis_type, confidence_score, processing_time_ms, created_at')
        .eq('video_id', videoId)
        .order('created_at', { ascending: false });

      const total = queueItems?.length || 0;
      const completed = queueItems?.filter(item => item.status === 'completed').length || 0;
      const inProgress = queueItems?.filter(item => item.status === 'in_progress').length || 0;
      const failed = queueItems?.filter(item => item.status === 'failed').length || 0;

      return new Response(
        JSON.stringify({
          videoId,
          processing_stats: {
            total,
            completed,
            in_progress: inProgress,
            failed,
            completion_rate: total > 0 ? completed / total : 0
          },
          queue_items: queueItems,
          analysis_results: analysisResults
        }),
        { 
          status: 200, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    return new Response(
      JSON.stringify({ error: 'Method not allowed' }),
      { 
        status: 405, 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    );

  } catch (error) {
    console.error('Function error:', error);
    return new Response(
      JSON.stringify({ 
        error: 'Internal server error',
        details: error.message 
      }),
      { 
        status: 500, 
        headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
      }
    );
  }
});