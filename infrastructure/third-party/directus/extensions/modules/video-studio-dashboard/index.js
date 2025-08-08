/**
 * Video Studio Dashboard Module for Directus
 * Adds "Video Studio" to the main navigation for easy access to video preview functionality
 */

export default {
  id: 'video-studio-dashboard',
  name: 'Video Studio',
  icon: 'video_library',
  color: '#6366F1',
  routes: [
    {
      name: 'video-studio',
      path: '',
      component: 'video-studio-view',
    },
  ],
  preRegisterCheck(user, permissions) {
    // Allow access for all authenticated users
    return true;
  }
};

// Video Studio View Component
const VideoStudioView = {
  template: `
    <div class="video-studio-dashboard">
      <div class="studio-header">
        <div class="header-content">
          <div class="header-icon">
            <v-icon size="48" color="primary">video_library</v-icon>
          </div>
          <div class="header-text">
            <h1>Video Studio</h1>
            <p>Manage and preview your long-form videos and generated short clips</p>
          </div>
        </div>
        
        <div class="header-actions">
          <v-btn 
            color="primary" 
            @click="navigateToUpload"
            large
          >
            <v-icon left>upload</v-icon>
            Upload Video
          </v-btn>
        </div>
      </div>

      <div class="studio-stats" v-if="stats">
        <div class="stat-card">
          <div class="stat-icon">
            <v-icon color="blue">videocam</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ stats.totalVideos }}</div>
            <div class="stat-label">Total Videos</div>
          </div>
        </div>
        
        <div class="stat-card">
          <div class="stat-icon">
            <v-icon color="green">content_cut</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ stats.totalClips }}</div>
            <div class="stat-label">Generated Clips</div>
          </div>
        </div>
        
        <div class="stat-card">
          <div class="stat-icon">
            <v-icon color="orange">trending_up</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ stats.avgViralScore }}%</div>
            <div class="stat-label">Avg Viral Score</div>
          </div>
        </div>
        
        <div class="stat-card">
          <div class="stat-icon">
            <v-icon color="purple">smart_toy</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ stats.processingJobs }}</div>
            <div class="stat-label">Processing</div>
          </div>
        </div>
      </div>

      <div class="studio-content">
        <div class="content-section">
          <h2>Recent Videos</h2>
          <div class="video-grid" v-if="recentVideos.length > 0">
            <div 
              v-for="video in recentVideos" 
              :key="video.id"
              class="video-card"
              @click="openVideo(video)"
            >
              <div class="video-thumbnail">
                <img 
                  v-if="video.thumbnail" 
                  :src="getThumbnailUrl(video.thumbnail)" 
                  :alt="video.title"
                />
                <div v-else class="no-thumbnail">
                  <v-icon size="48" color="grey">videocam</v-icon>
                </div>
                
                <div class="video-overlay">
                  <div class="video-duration">{{ formatDuration(video.duration) }}</div>
                  <div class="video-status" :class="video.status">
                    {{ video.status }}
                  </div>
                </div>
              </div>
              
              <div class="video-info">
                <h3 class="video-title">{{ video.title || 'Untitled Video' }}</h3>
                <p class="video-meta">
                  {{ formatDate(video.created_at) }} • 
                  {{ video.clips_count || 0 }} clips generated
                </p>
                
                <div class="video-actions">
                  <v-btn 
                    small 
                    @click.stop="previewVideo(video)"
                    :disabled="!video.file"
                  >
                    <v-icon left small>play_arrow</v-icon>
                    Preview
                  </v-btn>
                  <v-btn 
                    small 
                    @click.stop="editVideo(video)"
                    :disabled="video.status !== 'completed'"
                  >
                    <v-icon left small>edit</v-icon>
                    Edit
                  </v-btn>
                </div>
              </div>
            </div>
          </div>
          
          <div v-else class="empty-state">
            <v-icon size="64" color="grey lighten-2">video_library</v-icon>
            <h3>No videos yet</h3>
            <p>Upload your first video to get started with AI-powered clip generation</p>
            <v-btn color="primary" @click="navigateToUpload">
              <v-icon left>upload</v-icon>
              Upload First Video
            </v-btn>
          </div>
        </div>

        <div class="content-section">
          <h2>Quick Actions</h2>
          <div class="quick-actions">
            <div class="action-card" @click="navigateToCollection('video_projects')">
              <v-icon size="32" color="primary">folder_open</v-icon>
              <h4>All Videos</h4>
              <p>Browse all video projects</p>
            </div>
            
            <div class="action-card" @click="navigateToCollection('video_clips')">
              <v-icon size="32" color="green">content_cut</v-icon>
              <h4>Generated Clips</h4>
              <p>View all generated clips</p>
            </div>
            
            <div class="action-card" @click="navigateToCollection('analysis_results')">
              <v-icon size="32" color="orange">analytics</v-icon>
              <h4>AI Analysis</h4>
              <p>Review AI analysis results</p>
            </div>
            
            <div class="action-card" @click="openProcessingQueue">
              <v-icon size="32" color="purple">queue</v-icon>
              <h4>Processing Queue</h4>
              <p>Monitor active jobs</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,

  data() {
    return {
      stats: null,
      recentVideos: [],
      loading: true
    };
  },

  async mounted() {
    await this.loadDashboardData();
  },

  methods: {
    async loadDashboardData() {
      try {
        this.loading = true;
        
        // Load recent videos
        const videosResponse = await this.$api.get('/items/video_projects', {
          params: {
            sort: '-created_at',
            limit: 6,
            fields: '*,file.*,clips.*'
          }
        });
        this.recentVideos = videosResponse.data.data || [];
        
        // Load statistics
        await this.loadStats();
        
      } catch (error) {
        console.error('Failed to load dashboard data:', error);
      } finally {
        this.loading = false;
      }
    },

    async loadStats() {
      try {
        // Get total videos count
        const videosCount = await this.$api.get('/items/video_projects', {
          params: { aggregate: { count: '*' } }
        });
        
        // Get total clips count
        const clipsCount = await this.$api.get('/items/video_clips', {
          params: { aggregate: { count: '*' } }
        });
        
        // Get average viral score
        const viralScores = await this.$api.get('/items/analysis_results', {
          params: {
            filter: { analysis_type: { _eq: 'viral_prediction' } },
            fields: 'result_data'
          }
        });
        
        let avgViralScore = 0;
        if (viralScores.data.data.length > 0) {
          const scores = viralScores.data.data
            .map(r => r.result_data?.viral_score || 0)
            .filter(s => s > 0);
          avgViralScore = scores.length > 0 
            ? Math.round(scores.reduce((a, b) => a + b, 0) / scores.length * 100)
            : 0;
        }
        
        // Get processing jobs count
        const processingJobs = await this.$api.get('/items/video_projects', {
          params: {
            filter: { status: { _in: ['processing', 'queued'] } },
            aggregate: { count: '*' }
          }
        });

        this.stats = {
          totalVideos: videosCount.data.data[0]?.count || 0,
          totalClips: clipsCount.data.data[0]?.count || 0,
          avgViralScore,
          processingJobs: processingJobs.data.data[0]?.count || 0
        };
        
      } catch (error) {
        console.error('Failed to load stats:', error);
        this.stats = {
          totalVideos: 0,
          totalClips: 0,
          avgViralScore: 0,
          processingJobs: 0
        };
      }
    },

    navigateToUpload() {
      this.$router.push('/content/video_projects/+');
    },

    navigateToCollection(collection) {
      this.$router.push(`/content/${collection}`);
    },

    openVideo(video) {
      this.$router.push(`/content/video_projects/${video.id}`);
    },

    previewVideo(video) {
      // Open video in preview mode
      this.$router.push(`/content/video_projects/${video.id}?preview=true`);
    },

    editVideo(video) {
      this.$router.push(`/content/video_projects/${video.id}?mode=edit`);
    },

    openProcessingQueue() {
      this.$router.push('/content/processing_queue');
    },

    getThumbnailUrl(fileId) {
      return `/assets/${fileId}?width=300&height=200&fit=cover`;
    },

    formatDuration(seconds) {
      if (!seconds) return '0:00';
      const mins = Math.floor(seconds / 60);
      const secs = Math.floor(seconds % 60);
      return `${mins}:${secs.toString().padStart(2, '0')}`;
    },

    formatDate(dateString) {
      if (!dateString) return '';
      return new Date(dateString).toLocaleDateString();
    }
  }
};

// Register the component globally
if (typeof window !== 'undefined' && window.Vue) {
  window.Vue.component('video-studio-view', VideoStudioView);
}