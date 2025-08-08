/**
 * Batch Clips Viewer Interface for Directus
 * 
 * A comprehensive interface for previewing and managing generated video clips
 * from batch processing operations. Features include:
 * 
 * - Video player for clip previews
 * - Viral score and analytics display
 * - Platform-specific organization (TikTok, YouTube, Instagram)
 * - Clip filtering and sorting functionality
 * - Individual and batch download functionality
 * - Detailed AI analysis results for each clip
 */

export default {
  id: 'batch-clips-viewer',
  name: 'Batch Clips Viewer',
  description: 'Comprehensive interface for managing and previewing generated video clips',
  icon: 'video_library',
  component: 'batch-clips-viewer-interface',
  types: ['json', 'string'],
  group: 'advanced',
  options: [
    {
      field: 'batchId',
      name: 'Batch ID',
      type: 'string',
      meta: {
        width: 'half',
        interface: 'input',
        options: {
          placeholder: 'Enter batch ID or leave empty for all clips'
        }
      }
    },
    {
      field: 'videoId',
      name: 'Video ID',
      type: 'string',
      meta: {
        width: 'half',
        interface: 'input',
        options: {
          placeholder: 'Enter video ID to filter clips for specific video'
        }
      }
    },
    {
      field: 'platforms',
      name: 'Platforms',
      type: 'json',
      meta: {
        width: 'full',
        interface: 'select-multiple-checkbox',
        options: {
          choices: [
            { text: 'TikTok', value: 'tiktok' },
            { text: 'YouTube Shorts', value: 'youtube' },
            { text: 'Instagram Reels', value: 'instagram' },
            { text: 'Twitter/X', value: 'twitter' },
            { text: 'LinkedIn', value: 'linkedin' }
          ]
        }
      }
    },
    {
      field: 'defaultView',
      name: 'Default View',
      type: 'string',
      meta: {
        width: 'half',
        interface: 'select-dropdown',
        options: {
          choices: [
            { text: 'Grid View', value: 'grid' },
            { text: 'List View', value: 'list' },
            { text: 'Gallery View', value: 'gallery' }
          ]
        }
      },
      schema: {
        default_value: 'grid'
      }
    },
    {
      field: 'showAnalytics',
      name: 'Show Analytics',
      type: 'boolean',
      meta: {
        width: 'half',
        interface: 'boolean',
        options: {
          label: 'Display viral scores and analytics'
        }
      },
      schema: {
        default_value: true
      }
    },
    {
      field: 'allowDownload',
      name: 'Allow Download',
      type: 'boolean',
      meta: {
        width: 'half',
        interface: 'boolean',
        options: {
          label: 'Enable download functionality'
        }
      },
      schema: {
        default_value: true
      }
    },
    {
      field: 'autoPlay',
      name: 'Auto Play',
      type: 'boolean',
      meta: {
        width: 'half',
        interface: 'boolean',
        options: {
          label: 'Auto-play clips on hover'
        }
      },
      schema: {
        default_value: false
      }
    }
  ]
};

// Vue component for the clips viewer interface
const BatchClipsViewerInterface = {
  template: `
    <div class="batch-clips-viewer" :class="{ 'loading': loading }">
      <!-- Header Controls -->
      <div class="clips-header">
        <div class="header-info">
          <div class="clips-count">
            <v-icon left color="primary">video_library</v-icon>
            <span class="count-text">
              {{ filteredClips.length }} clips
              <span v-if="selectedClips.length > 0" class="selected-count">
                ({{ selectedClips.length }} selected)
              </span>
            </span>
          </div>
          
          <div class="batch-info" v-if="batchData">
            <v-chip size="small" color="blue" variant="outlined">
              Batch #{{ batchData.id }}
            </v-chip>
            <span class="batch-meta">
              {{ batchData.video_count }} videos • 
              {{ getTotalClipsCount() }} total clips
            </span>
          </div>
        </div>
        
        <div class="header-actions">
          <v-btn-toggle
            v-model="viewMode"
            color="primary"
            variant="outlined"
            density="compact"
          >
            <v-btn value="grid" size="small">
              <v-icon>grid_view</v-icon>
            </v-btn>
            <v-btn value="list" size="small">
              <v-icon>view_list</v-icon>
            </v-btn>
            <v-btn value="gallery" size="small">
              <v-icon>photo_library</v-icon>
            </v-btn>
          </v-btn-toggle>
          
          <v-btn
            v-if="allowDownload && selectedClips.length > 0"
            @click="downloadSelected"
            color="primary"
            :loading="downloading"
          >
            <v-icon left>download</v-icon>
            Download {{ selectedClips.length }}
          </v-btn>
          
          <v-btn
            @click="refreshClips"
            :loading="loading"
            color="grey"
            variant="outlined"
          >
            <v-icon left>refresh</v-icon>
            Refresh
          </v-btn>
        </div>
      </div>

      <!-- Filters Bar -->
      <div class="filters-bar">
        <div class="filter-group">
          <v-select
            v-model="platformFilter"
            :items="platformOptions"
            label="Platform"
            density="compact"
            variant="outlined"
            clearable
            hide-details
            style="min-width: 120px;"
          />
          
          <v-select
            v-model="sortBy"
            :items="sortOptions"
            label="Sort by"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 140px;"
          />
          
          <v-text-field
            v-model="searchQuery"
            label="Search clips"
            density="compact"
            variant="outlined"
            hide-details
            clearable
            prepend-inner-icon="search"
            style="min-width: 200px;"
          />
        </div>
        
        <div class="filter-group" v-if="showAnalytics">
          <v-range-slider
            v-model="viralScoreRange"
            label="Viral Score Range"
            min="0"
            max="100"
            step="5"
            thumb-label
            hide-details
            class="viral-score-slider"
          />
        </div>
      </div>

      <!-- Platform Tabs -->
      <div class="platform-tabs" v-if="platforms && platforms.length > 1">
        <v-tabs
          v-model="activeTab"
          color="primary"
          density="compact"
        >
          <v-tab value="all">
            <v-icon left>select_all</v-icon>
            All Platforms
          </v-tab>
          <v-tab
            v-for="platform in platforms"
            :key="platform"
            :value="platform"
          >
            <v-icon left>{{ getPlatformIcon(platform) }}</v-icon>
            {{ getPlatformName(platform) }}
          </v-tab>
        </v-tabs>
      </div>

      <!-- Clips Content -->
      <div class="clips-content">
        <!-- Grid View -->
        <div v-if="viewMode === 'grid'" class="clips-grid">
          <clip-grid-item
            v-for="clip in paginatedClips"
            :key="clip.id"
            :clip="clip"
            :selected="selectedClips.includes(clip.id)"
            :show-analytics="showAnalytics"
            :auto-play="autoPlay"
            @click="selectClip(clip)"
            @play="playClip(clip)"
            @download="downloadClip(clip)"
            @toggle-select="toggleClipSelection(clip.id)"
          />
        </div>
        
        <!-- List View -->
        <div v-if="viewMode === 'list'" class="clips-list">
          <clip-list-item
            v-for="clip in paginatedClips"
            :key="clip.id"
            :clip="clip"
            :selected="selectedClips.includes(clip.id)"
            :show-analytics="showAnalytics"
            @click="selectClip(clip)"
            @play="playClip(clip)"
            @download="downloadClip(clip)"
            @toggle-select="toggleClipSelection(clip.id)"
          />
        </div>
        
        <!-- Gallery View -->
        <div v-if="viewMode === 'gallery'" class="clips-gallery">
          <clip-gallery-item
            v-for="clip in paginatedClips"
            :key="clip.id"
            :clip="clip"
            :selected="selectedClips.includes(clip.id)"
            :show-analytics="showAnalytics"
            :auto-play="autoPlay"
            @click="selectClip(clip)"
            @play="playClip(clip)"
            @download="downloadClip(clip)"
            @toggle-select="toggleClipSelection(clip.id)"
          />
        </div>
        
        <!-- Empty State -->
        <div v-if="filteredClips.length === 0 && !loading" class="empty-state">
          <v-icon size="64" color="grey lighten-2">video_library</v-icon>
          <h3>No clips found</h3>
          <p v-if="hasActiveFilters">Try adjusting your filters to see more clips</p>
          <p v-else>No clips have been generated yet</p>
          
          <v-btn
            v-if="hasActiveFilters"
            @click="clearFilters"
            color="primary"
            variant="outlined"
          >
            Clear Filters
          </v-btn>
        </div>
      </div>

      <!-- Pagination -->
      <div class="clips-pagination" v-if="totalPages > 1">
        <v-pagination
          v-model="currentPage"
          :length="totalPages"
          :total-visible="7"
          @update:model-value="onPageChange"
        />
        
        <div class="pagination-info">
          <span>
            Showing {{ (currentPage - 1) * itemsPerPage + 1 }}-{{ Math.min(currentPage * itemsPerPage, filteredClips.length) }}
            of {{ filteredClips.length }} clips
          </span>
          
          <v-select
            v-model="itemsPerPage"
            :items="[12, 24, 48, 96]"
            label="Per page"
            density="compact"
            variant="outlined"
            hide-details
            style="width: 100px;"
          />
        </div>
      </div>

      <!-- Clip Player Modal -->
      <clip-player-modal
        v-model="showPlayer"
        :clip="selectedClip"
        :clips="filteredClips"
        :show-analytics="showAnalytics"
        @next="nextClip"
        @previous="previousClip"
        @download="downloadClip"
        @close="closePlayer"
      />

      <!-- Bulk Actions Menu -->
      <v-menu
        v-model="showBulkMenu"
        :close-on-content-click="false"
        location="bottom"
      >
        <template v-slot:activator="{ props }">
          <v-btn
            v-if="selectedClips.length > 1"
            v-bind="props"
            color="primary"
            class="bulk-actions-btn"
          >
            <v-icon left>checklist</v-icon>
            {{ selectedClips.length }} Selected
          </v-btn>
        </template>
        
        <v-card class="bulk-actions-card">
          <v-card-title>Bulk Actions</v-card-title>
          <v-card-text>
            <div class="bulk-action-item" @click="downloadSelected">
              <v-icon left>download</v-icon>
              Download All ({{ selectedClips.length }})
            </div>
            <div class="bulk-action-item" @click="organizePlatforms">
              <v-icon left>folder_open</v-icon>
              Organize by Platform
            </div>
            <div class="bulk-action-item" @click="exportAnalytics">
              <v-icon left>analytics</v-icon>
              Export Analytics
            </div>
            <div class="bulk-action-item" @click="clearSelection">
              <v-icon left>clear</v-icon>
              Clear Selection
            </div>
          </v-card-text>
        </v-card>
      </v-menu>

      <!-- Loading State -->
      <div v-if="loading" class="loading-overlay">
        <v-progress-circular indeterminate size="64" color="primary" />
        <p>Loading clips...</p>
      </div>
    </div>
  `,

  props: {
    value: {
      default: null
    },
    batchId: {
      type: String,
      default: null
    },
    videoId: {
      type: String,
      default: null
    },
    platforms: {
      type: Array,
      default: () => ['tiktok', 'youtube', 'instagram']
    },
    defaultView: {
      type: String,
      default: 'grid'
    },
    showAnalytics: {
      type: Boolean,
      default: true
    },
    allowDownload: {
      type: Boolean,
      default: true
    },
    autoPlay: {
      type: Boolean,
      default: false
    }
  },

  emits: ['input'],

  data() {
    return {
      clips: [],
      batchData: null,
      loading: false,
      downloading: false,
      
      // View state
      viewMode: this.defaultView,
      activeTab: 'all',
      currentPage: 1,
      itemsPerPage: 24,
      
      // Filters
      platformFilter: null,
      sortBy: 'created_at_desc',
      searchQuery: '',
      viralScoreRange: [0, 100],
      
      // Selection
      selectedClips: [],
      selectedClip: null,
      showPlayer: false,
      showBulkMenu: false,
      
      // Options
      platformOptions: [
        { title: 'All Platforms', value: null },
        { title: 'TikTok', value: 'tiktok' },
        { title: 'YouTube Shorts', value: 'youtube' },
        { title: 'Instagram Reels', value: 'instagram' },
        { title: 'Twitter/X', value: 'twitter' },
        { title: 'LinkedIn', value: 'linkedin' }
      ],
      
      sortOptions: [
        { title: 'Newest First', value: 'created_at_desc' },
        { title: 'Oldest First', value: 'created_at_asc' },
        { title: 'Highest Viral Score', value: 'viral_score_desc' },
        { title: 'Lowest Viral Score', value: 'viral_score_asc' },
        { title: 'Duration (Longest)', value: 'duration_desc' },
        { title: 'Duration (Shortest)', value: 'duration_asc' },
        { title: 'Platform (A-Z)', value: 'platform_asc' }
      ]
    };
  },

  computed: {
    filteredClips() {
      let filtered = [...this.clips];
      
      // Platform filter
      if (this.platformFilter) {
        filtered = filtered.filter(clip => clip.platform === this.platformFilter);
      }
      
      // Active tab filter
      if (this.activeTab !== 'all') {
        filtered = filtered.filter(clip => clip.platform === this.activeTab);
      }
      
      // Search filter
      if (this.searchQuery) {
        const query = this.searchQuery.toLowerCase();
        filtered = filtered.filter(clip => 
          (clip.title && clip.title.toLowerCase().includes(query)) ||
          (clip.description && clip.description.toLowerCase().includes(query)) ||
          (clip.tags && clip.tags.some(tag => tag.toLowerCase().includes(query)))
        );
      }
      
      // Viral score range filter
      if (this.showAnalytics) {
        filtered = filtered.filter(clip => {
          const score = (clip.viral_score || 0) * 100;
          return score >= this.viralScoreRange[0] && score <= this.viralScoreRange[1];
        });
      }
      
      // Sort
      filtered.sort((a, b) => {
        switch (this.sortBy) {
          case 'created_at_desc':
            return new Date(b.created_at) - new Date(a.created_at);
          case 'created_at_asc':
            return new Date(a.created_at) - new Date(b.created_at);
          case 'viral_score_desc':
            return (b.viral_score || 0) - (a.viral_score || 0);
          case 'viral_score_asc':
            return (a.viral_score || 0) - (b.viral_score || 0);
          case 'duration_desc':
            return (b.duration || 0) - (a.duration || 0);
          case 'duration_asc':
            return (a.duration || 0) - (b.duration || 0);
          case 'platform_asc':
            return (a.platform || '').localeCompare(b.platform || '');
          default:
            return 0;
        }
      });
      
      return filtered;
    },
    
    paginatedClips() {
      const start = (this.currentPage - 1) * this.itemsPerPage;
      const end = start + this.itemsPerPage;
      return this.filteredClips.slice(start, end);
    },
    
    totalPages() {
      return Math.ceil(this.filteredClips.length / this.itemsPerPage);
    },
    
    hasActiveFilters() {
      return this.platformFilter || 
             this.searchQuery || 
             this.viralScoreRange[0] > 0 || 
             this.viralScoreRange[1] < 100 ||
             this.activeTab !== 'all';
    }
  },

  watch: {
    batchId: {
      handler() {
        this.loadClips();
      },
      immediate: true
    },
    
    videoId() {
      this.loadClips();
    }
  },

  methods: {
    async loadClips() {
      try {
        this.loading = true;
        
        // Build query parameters
        const params = {
          fields: '*,video.*,analysis_results.*',
          sort: '-created_at',
          limit: 1000 // Load all clips for client-side filtering
        };
        
        // Add batch filter if specified
        if (this.batchId) {
          params.filter = { batch_id: { _eq: this.batchId } };
        }
        
        // Add video filter if specified
        if (this.videoId) {
          params.filter = {
            ...params.filter,
            video_id: { _eq: this.videoId }
          };
        }
        
        // Load clips
        const clipsResponse = await this.$api.get('/items/video_clips', { params });
        this.clips = clipsResponse.data.data || [];
        
        // Load batch data if batch ID is provided
        if (this.batchId) {
          const batchResponse = await this.$api.get(`/items/batch_processing_jobs/${this.batchId}`, {
            params: { fields: '*' }
          });
          this.batchData = batchResponse.data.data;
        }
        
        // Emit value for form integration
        this.$emit('input', {
          clips: this.clips.length,
          batch_id: this.batchId,
          video_id: this.videoId,
          last_updated: new Date().toISOString()
        });
        
      } catch (error) {
        console.error('Failed to load clips:', error);
        this.$store.dispatch('notify', {
          type: 'error',
          text: 'Failed to load clips'
        });
      } finally {
        this.loading = false;
      }
    },
    
    refreshClips() {
      this.loadClips();
    },
    
    selectClip(clip) {
      this.selectedClip = clip;
      this.showPlayer = true;
    },
    
    playClip(clip) {
      this.selectClip(clip);
    },
    
    toggleClipSelection(clipId) {
      const index = this.selectedClips.indexOf(clipId);
      if (index > -1) {
        this.selectedClips.splice(index, 1);
      } else {
        this.selectedClips.push(clipId);
      }
    },
    
    clearSelection() {
      this.selectedClips = [];
      this.showBulkMenu = false;
    },
    
    async downloadClip(clip) {
      try {
        const response = await fetch(`/assets/${clip.file_id}?download`);
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${clip.title || 'clip'}_${clip.platform}.mp4`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
      } catch (error) {
        console.error('Download failed:', error);
        this.$store.dispatch('notify', {
          type: 'error',
          text: 'Download failed'
        });
      }
    },
    
    async downloadSelected() {
      try {
        this.downloading = true;
        
        for (const clipId of this.selectedClips) {
          const clip = this.clips.find(c => c.id === clipId);
          if (clip) {
            await this.downloadClip(clip);
            // Add small delay to prevent overwhelming the server
            await new Promise(resolve => setTimeout(resolve, 500));
          }
        }
        
        this.$store.dispatch('notify', {
          type: 'success',
          text: `Downloaded ${this.selectedClips.length} clips`
        });
        
      } catch (error) {
        console.error('Bulk download failed:', error);
        this.$store.dispatch('notify', {
          type: 'error',
          text: 'Bulk download failed'
        });
      } finally {
        this.downloading = false;
      }
    },
    
    organizePlatforms() {
      // Implementation for organizing clips by platform
      console.log('Organize by platform:', this.selectedClips);
      this.showBulkMenu = false;
    },
    
    exportAnalytics() {
      // Implementation for exporting analytics
      console.log('Export analytics:', this.selectedClips);
      this.showBulkMenu = false;
    },
    
    nextClip() {
      const currentIndex = this.filteredClips.findIndex(c => c.id === this.selectedClip.id);
      if (currentIndex < this.filteredClips.length - 1) {
        this.selectedClip = this.filteredClips[currentIndex + 1];
      }
    },
    
    previousClip() {
      const currentIndex = this.filteredClips.findIndex(c => c.id === this.selectedClip.id);
      if (currentIndex > 0) {
        this.selectedClip = this.filteredClips[currentIndex - 1];
      }
    },
    
    closePlayer() {
      this.showPlayer = false;
      this.selectedClip = null;
    },
    
    clearFilters() {
      this.platformFilter = null;
      this.searchQuery = '';
      this.viralScoreRange = [0, 100];
      this.activeTab = 'all';
      this.sortBy = 'created_at_desc';
    },
    
    onPageChange(page) {
      this.currentPage = page;
      // Scroll to top of clips content
      const content = this.$el.querySelector('.clips-content');
      if (content) {
        content.scrollIntoView({ behavior: 'smooth' });
      }
    },
    
    getTotalClipsCount() {
      return this.clips.length;
    },
    
    getPlatformIcon(platform) {
      const icons = {
        'tiktok': 'music_note',
        'youtube': 'smart_display',
        'instagram': 'photo_camera',
        'twitter': 'alternate_email',
        'linkedin': 'business'
      };
      return icons[platform] || 'video_library';
    },
    
    getPlatformName(platform) {
      const names = {
        'tiktok': 'TikTok',
        'youtube': 'YouTube',
        'instagram': 'Instagram',
        'twitter': 'Twitter',
        'linkedin': 'LinkedIn'
      };
      return names[platform] || platform;
    }
  }
};

// Register the component globally for Directus
if (typeof window !== 'undefined' && window.Vue) {
  window.Vue.component('batch-clips-viewer-interface', BatchClipsViewerInterface);
}