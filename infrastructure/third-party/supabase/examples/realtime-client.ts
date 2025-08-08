// Auriel AI Real-time Client Example
// This example shows how to integrate with the Supabase real-time features

import { createClient, RealtimeChannel } from '@supabase/supabase-js';

const supabaseUrl = process.env.SUPABASE_URL || 'http://localhost:54321';
const supabaseKey = process.env.SUPABASE_ANON_KEY || 'your-anon-key';

export class AurielRealtimeClient {
  private supabase;
  private subscriptions: Map<string, RealtimeChannel> = new Map();

  constructor() {
    this.supabase = createClient(supabaseUrl, supabaseKey);
  }

  /**
   * Subscribe to video processing updates across all 52 AI systems
   */
  subscribeToVideoProcessing(
    videoId: string, 
    callbacks: {
      onProgress?: (progress: number, systemsCompleted: number, totalSystems: number) => void;
      onComplete?: (videoId: string, analysisResults: any[]) => void;
      onError?: (error: string) => void;
      onSystemComplete?: (systemName: string, result: any) => void;
    }
  ): () => void {
    const channelName = `video-processing-${videoId}`;
    
    // Remove existing subscription if any
    this.unsubscribe(channelName);

    const channel = this.supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: 'UPDATE',
          schema: 'public',
          table: 'processing_queue',
          filter: `video_id=eq.${videoId}`
        },
        (payload) => {
          const queueItem = payload.new;
          
          if (queueItem.status === 'completed' && callbacks.onSystemComplete) {
            callbacks.onSystemComplete(queueItem.task_type, queueItem);
          }
        }
      )
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'analysis_results',
          filter: `video_id=eq.${videoId}`
        },
        async (payload) => {
          const result = payload.new;
          
          if (callbacks.onSystemComplete) {
            callbacks.onSystemComplete(result.analysis_type, result);
          }

          // Calculate overall progress
          const { data: totalResults } = await this.supabase
            .from('analysis_results')
            .select('analysis_type')
            .eq('video_id', videoId);

          const completedSystems = totalResults?.length || 0;
          const totalSystems = 52; // All AI systems
          const progress = Math.round((completedSystems / totalSystems) * 100);

          if (callbacks.onProgress) {
            callbacks.onProgress(progress, completedSystems, totalSystems);
          }

          // Check if all systems completed
          if (completedSystems >= totalSystems && callbacks.onComplete) {
            callbacks.onComplete(videoId, totalResults || []);
          }
        }
      )
      .on(
        'postgres_changes',
        {
          event: 'UPDATE',
          schema: 'public',
          table: 'videos',
          filter: `id=eq.${videoId}`
        },
        (payload) => {
          const video = payload.new;
          
          if (video.processing_status === 'failed' && callbacks.onError) {
            callbacks.onError('Video processing failed');
          }
        }
      )
      .subscribe();

    this.subscriptions.set(channelName, channel);

    return () => this.unsubscribe(channelName);
  }

  /**
   * Subscribe to clip generation updates
   */
  subscribeToClipGeneration(
    videoId: string,
    callbacks: {
      onClipGenerated?: (clip: any) => void;
      onClipReady?: (clipId: string, downloadUrl: string) => void;
      onError?: (error: string) => void;
    }
  ): () => void {
    const channelName = `clip-generation-${videoId}`;
    
    this.unsubscribe(channelName);

    const channel = this.supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'video_clips',
          filter: `video_id=eq.${videoId}`
        },
        (payload) => {
          const clip = payload.new;
          
          if (callbacks.onClipGenerated) {
            callbacks.onClipGenerated(clip);
          }
        }
      )
      .subscribe();

    this.subscriptions.set(channelName, channel);

    return () => this.unsubscribe(channelName);
  }

  /**
   * Subscribe to export job updates
   */
  subscribeToExportUpdates(
    exportJobId: string,
    callbacks: {
      onStatusChange?: (status: string, exportJob: any) => void;
      onComplete?: (publishedUrl: string, platform: string) => void;
      onError?: (error: string) => void;
    }
  ): () => void {
    const channelName = `export-updates-${exportJobId}`;
    
    this.unsubscribe(channelName);

    const channel = this.supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: 'UPDATE',
          schema: 'public',
          table: 'export_jobs',
          filter: `id=eq.${exportJobId}`
        },
        (payload) => {
          const exportJob = payload.new;
          
          if (callbacks.onStatusChange) {
            callbacks.onStatusChange(exportJob.status, exportJob);
          }

          if (exportJob.status === 'completed' && callbacks.onComplete) {
            callbacks.onComplete(exportJob.published_url, exportJob.platform);
          }

          if (exportJob.status === 'failed' && callbacks.onError) {
            callbacks.onError(exportJob.error_message || 'Export failed');
          }
        }
      )
      .subscribe();

    this.subscriptions.set(channelName, channel);

    return () => this.unsubscribe(channelName);
  }

  /**
   * Subscribe to team collaboration features
   */
  subscribeToTeamCollaboration(
    teamId: string,
    callbacks: {
      onNewComment?: (comment: any) => void;
      onVideoShared?: (video: any) => void;
      onMemberActivity?: (activity: any) => void;
    }
  ): () => void {
    const channelName = `team-collaboration-${teamId}`;
    
    this.unsubscribe(channelName);

    const channel = this.supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'video_comments',
          filter: `team_id=eq.${teamId}`
        },
        (payload) => {
          const comment = payload.new;
          
          if (callbacks.onNewComment) {
            callbacks.onNewComment(comment);
          }
        }
      )
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'videos',
          filter: `team_id=eq.${teamId}`
        },
        (payload) => {
          const video = payload.new;
          
          if (callbacks.onVideoShared) {
            callbacks.onVideoShared(video);
          }
        }
      )
      .subscribe();

    this.subscriptions.set(channelName, channel);

    return () => this.unsubscribe(channelName);
  }

  /**
   * Subscribe to system alerts and monitoring
   */
  subscribeToSystemAlerts(
    callbacks: {
      onAlert?: (alert: any) => void;
      onPerformanceMetric?: (metric: any) => void;
    }
  ): () => void {
    const channelName = 'system-alerts';
    
    this.unsubscribe(channelName);

    const channel = this.supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'system_metrics',
          filter: 'metric_type=in.(error,performance_degradation,capacity_warning)'
        },
        (payload) => {
          const metric = payload.new;
          
          if (callbacks.onAlert) {
            callbacks.onAlert(metric);
          }
        }
      )
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'system_metrics',
          filter: 'metric_type=eq.performance'
        },
        (payload) => {
          const metric = payload.new;
          
          if (callbacks.onPerformanceMetric) {
            callbacks.onPerformanceMetric(metric);
          }
        }
      )
      .subscribe();

    this.subscriptions.set(channelName, channel);

    return () => this.unsubscribe(channelName);
  }

  /**
   * Subscribe to platform webhook events
   */
  subscribeToPlatformWebhooks(
    teamId: string,
    callbacks: {
      onPublishComplete?: (platform: string, publishedUrl: string, exportJobId: string) => void;
      onPublishFailed?: (platform: string, error: string, exportJobId: string) => void;
    }
  ): () => void {
    const channelName = `platform-webhooks-${teamId}`;
    
    this.unsubscribe(channelName);

    const channel = this.supabase
      .channel(channelName)
      .on(
        'postgres_changes',
        {
          event: 'INSERT',
          schema: 'public',
          table: 'system_metrics',
          filter: 'metric_type=eq.webhook_event'
        },
        (payload) => {
          const metric = payload.new;
          const webhookData = metric.metadata;
          
          if (webhookData.team_id === teamId) {
            if (webhookData.data.event_type === 'video_published' && callbacks.onPublishComplete) {
              callbacks.onPublishComplete(
                webhookData.platform,
                webhookData.data.published_url,
                webhookData.export_job_id
              );
            }
            
            if (webhookData.data.event_type === 'video_failed' && callbacks.onPublishFailed) {
              callbacks.onPublishFailed(
                webhookData.platform,
                webhookData.data.error,
                webhookData.export_job_id
              );
            }
          }
        }
      )
      .subscribe();

    this.subscriptions.set(channelName, channel);

    return () => this.unsubscribe(channelName);
  }

  /**
   * Unsubscribe from a specific channel
   */
  private unsubscribe(channelName: string): void {
    const channel = this.subscriptions.get(channelName);
    if (channel) {
      this.supabase.removeChannel(channel);
      this.subscriptions.delete(channelName);
    }
  }

  /**
   * Unsubscribe from all channels
   */
  unsubscribeAll(): void {
    for (const [channelName, channel] of this.subscriptions) {
      this.supabase.removeChannel(channel);
    }
    this.subscriptions.clear();
  }

  /**
   * Get current connection status
   */
  getConnectionStatus(): string {
    return this.supabase.realtime.connection?.connectionState || 'disconnected';
  }
}

// Usage examples
export const realtimeExamples = {
  // Example 1: Video processing with progress updates
  videoProcessingExample: () => {
    const client = new AurielRealtimeClient();
    const videoId = 'your-video-id';

    const unsubscribe = client.subscribeToVideoProcessing(videoId, {
      onProgress: (progress, completed, total) => {
        console.log(`Processing: ${progress}% (${completed}/${total} systems complete)`);
        // Update UI progress bar
      },
      onSystemComplete: (systemName, result) => {
        console.log(`AI System "${systemName}" completed:`, result);
        // Update UI with individual system results
      },
      onComplete: (videoId, results) => {
        console.log(`All AI processing complete for video ${videoId}`);
        console.log('Analysis results:', results);
        // Show completion notification
      },
      onError: (error) => {
        console.error('Processing error:', error);
        // Show error notification
      }
    });

    // Cleanup when component unmounts
    return unsubscribe;
  },

  // Example 2: Export job monitoring
  exportMonitoringExample: () => {
    const client = new AurielRealtimeClient();
    const exportJobId = 'your-export-job-id';

    const unsubscribe = client.subscribeToExportUpdates(exportJobId, {
      onStatusChange: (status, exportJob) => {
        console.log(`Export status: ${status}`);
        // Update UI status indicator
      },
      onComplete: (publishedUrl, platform) => {
        console.log(`Video published to ${platform}: ${publishedUrl}`);
        // Show success notification with link
      },
      onError: (error) => {
        console.error('Export error:', error);
        // Show error notification
      }
    });

    return unsubscribe;
  },

  // Example 3: Team collaboration
  teamCollaborationExample: () => {
    const client = new AurielRealtimeClient();
    const teamId = 'your-team-id';

    const unsubscribe = client.subscribeToTeamCollaboration(teamId, {
      onNewComment: (comment) => {
        console.log('New comment:', comment);
        // Add comment to UI in real-time
      },
      onVideoShared: (video) => {
        console.log('New video shared:', video.title);
        // Add video to team feed
      }
    });

    return unsubscribe;
  }
};

export default AurielRealtimeClient;