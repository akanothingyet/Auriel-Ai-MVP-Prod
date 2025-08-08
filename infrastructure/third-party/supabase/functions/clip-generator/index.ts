import { serve } from "https://deno.land/std@0.168.0/http/server.ts";
import { createClient } from 'https://esm.sh/@supabase/supabase-js@2';

const corsHeaders = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': 'authorization, x-client-info, apikey, content-type',
};

interface ClipGenerationRequest {
  videoId: string;
  clipSettings?: {
    minDuration: number;
    maxDuration: number;
    maxClips: number;
    qualityThreshold: number;
    includeAudio: boolean;
  };
  manualClips?: Array<{
    startTime: number;
    endTime: number;
    title?: string;
    description?: string;
  }>;
}

interface ClipData {
  start_time: number;
  end_time: number;
  title: string;
  description?: string;
  ai_confidence_score: number;
  viral_score: number;
  engagement_prediction: Record<string, any>;
  tags: string[];
}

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
      const request: ClipGenerationRequest = await req.json();
      
      if (!request.videoId) {
        return new Response(
          JSON.stringify({ error: 'Video ID required' }),
          { 
            status: 400, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      // Get video information and analysis results
      const [{ data: video }, { data: analysisResults }] = await Promise.all([
        supabase
          .from('videos')
          .select('*')
          .eq('id', request.videoId)
          .single(),
        supabase
          .from('analysis_results')
          .select('*')
          .eq('video_id', request.videoId)
      ]);

      if (!video) {
        return new Response(
          JSON.stringify({ error: 'Video not found' }),
          { 
            status: 404, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      const clipSettings = {
        minDuration: 15,
        maxDuration: 60,
        maxClips: 10,
        qualityThreshold: 0.7,
        includeAudio: true,
        ...request.clipSettings
      };

      const generatedClips: ClipData[] = [];

      // Process manual clips first
      if (request.manualClips && request.manualClips.length > 0) {
        for (const manualClip of request.manualClips) {
          const duration = manualClip.endTime - manualClip.startTime;
          
          if (duration >= clipSettings.minDuration && duration <= clipSettings.maxDuration) {
            generatedClips.push({
              start_time: manualClip.startTime,
              end_time: manualClip.endTime,
              title: manualClip.title || `Manual Clip at ${Math.floor(manualClip.startTime)}s`,
              description: manualClip.description,
              ai_confidence_score: 1.0, // Manual clips have full confidence
              viral_score: 0.8, // Default high score for manual selection
              engagement_prediction: {
                expected_views: 'high',
                retention_rate: 0.85,
                engagement_rate: 0.12
              },
              tags: ['manual', 'curated']
            });
          }
        }
      }

      // Generate AI-recommended clips
      if (analysisResults && analysisResults.length > 0) {
        // Find highlight detection results
        const highlightResults = analysisResults.find(r => r.analysis_type === 'highlight_detection');
        const viralResults = analysisResults.find(r => r.analysis_type === 'viral_prediction');
        const engagementResults = analysisResults.find(r => r.analysis_type === 'engagement_scoring');
        const clipRecommendations = analysisResults.find(r => r.analysis_type === 'clip_recommendation');

        let potentialClips: any[] = [];

        // Use clip recommendations if available
        if (clipRecommendations && clipRecommendations.results.clips) {
          potentialClips = clipRecommendations.results.clips;
        } else if (highlightResults && highlightResults.results.highlights) {
          // Fallback to highlight detection
          potentialClips = highlightResults.results.highlights.map((highlight: any) => ({
            start_time: highlight.start_time,
            end_time: highlight.end_time,
            confidence: highlight.confidence,
            type: highlight.type,
            description: highlight.description
          }));
        } else {
          // Generate clips based on other analysis results
          const videoDuration = video.duration || 60;
          const segmentDuration = Math.min(clipSettings.maxDuration, videoDuration / 4);
          
          for (let i = 0; i < Math.min(4, clipSettings.maxClips); i++) {
            const startTime = (videoDuration / 4) * i;
            const endTime = Math.min(startTime + segmentDuration, videoDuration);
            
            potentialClips.push({
              start_time: startTime,
              end_time: endTime,
              confidence: 0.6,
              type: 'auto_generated',
              description: `Auto-generated clip ${i + 1}`
            });
          }
        }

        // Filter and score clips
        for (const clip of potentialClips) {
          const duration = clip.end_time - clip.start_time;
          
          if (duration >= clipSettings.minDuration && 
              duration <= clipSettings.maxDuration &&
              clip.confidence >= clipSettings.qualityThreshold) {
            
            // Calculate viral score based on available analysis
            let viralScore = 0.5; // Default
            if (viralResults && viralResults.results.overall_score) {
              viralScore = viralResults.results.overall_score;
            }

            // Calculate engagement prediction
            let engagementPrediction = {
              expected_views: 'medium',
              retention_rate: 0.7,
              engagement_rate: 0.08
            };
            
            if (engagementResults && engagementResults.results) {
              engagementPrediction = {
                expected_views: engagementResults.results.view_prediction || 'medium',
                retention_rate: engagementResults.results.retention_rate || 0.7,
                engagement_rate: engagementResults.results.engagement_rate || 0.08
              };
            }

            // Generate tags based on analysis results
            const tags = ['ai_generated'];
            if (clip.type) tags.push(clip.type);
            if (viralScore > 0.8) tags.push('high_viral_potential');
            if (engagementPrediction.retention_rate > 0.8) tags.push('high_retention');

            generatedClips.push({
              start_time: clip.start_time,
              end_time: clip.end_time,
              title: clip.title || `AI Clip: ${clip.description || 'Highlight'}`,
              description: clip.description,
              ai_confidence_score: clip.confidence,
              viral_score: viralScore,
              engagement_prediction: engagementPrediction,
              tags
            });
          }
        }
      }

      // Sort clips by viral score and limit to maxClips
      generatedClips.sort((a, b) => b.viral_score - a.viral_score);
      const finalClips = generatedClips.slice(0, clipSettings.maxClips);

      // Save clips to database
      const clipIds = [];
      for (const clipData of finalClips) {
        const { data: savedClip, error: clipError } = await supabase
          .from('video_clips')
          .insert({
            video_id: request.videoId,
            team_id: video.team_id,
            start_time: clipData.start_time,
            end_time: clipData.end_time,
            title: clipData.title,
            description: clipData.description,
            ai_generated: !clipData.tags.includes('manual'),
            ai_confidence_score: clipData.ai_confidence_score,
            viral_score: clipData.viral_score,
            engagement_prediction: clipData.engagement_prediction,
            tags: clipData.tags,
            created_by: null // System generated
          })
          .select()
          .single();

        if (clipError) {
          console.error('Failed to save clip:', clipError);
        } else {
          clipIds.push(savedClip.id);
        }
      }

      // Trigger clip file generation for each clip
      const clipGenerationPromises = clipIds.map(async (clipId) => {
        try {
          await fetch(`${Deno.env.get('AI_PROCESSOR_URL')}/generate-clip`, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              'Authorization': `Bearer ${Deno.env.get('AI_PROCESSOR_API_KEY')}`
            },
            body: JSON.stringify({
              video_id: request.videoId,
              clip_id: clipId,
              video_path: video.file_path,
              settings: clipSettings
            })
          });
        } catch (error) {
          console.error(`Failed to trigger clip generation for ${clipId}:`, error);
        }
      });

      // Don't wait for clip generation to complete
      Promise.all(clipGenerationPromises).catch(console.error);

      return new Response(
        JSON.stringify({
          videoId: request.videoId,
          generated_clips: finalClips.length,
          clip_ids: clipIds,
          clips: finalClips.map((clip, index) => ({
            ...clip,
            clip_id: clipIds[index],
            duration: clip.end_time - clip.start_time
          }))
        }),
        { 
          status: 200, 
          headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
        }
      );
    }

    // Get clips for a video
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

      const { data: clips, error: clipsError } = await supabase
        .from('video_clips')
        .select('*')
        .eq('video_id', videoId)
        .order('viral_score', { ascending: false });

      if (clipsError) {
        return new Response(
          JSON.stringify({ error: 'Failed to fetch clips' }),
          { 
            status: 500, 
            headers: { ...corsHeaders, 'Content-Type': 'application/json' } 
          }
        );
      }

      return new Response(
        JSON.stringify({
          videoId,
          clips: clips?.map(clip => ({
            ...clip,
            duration: clip.end_time - clip.start_time
          })) || []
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