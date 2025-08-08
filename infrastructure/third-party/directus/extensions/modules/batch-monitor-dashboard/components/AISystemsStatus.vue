<template>
  <div class="ai-systems-status" :class="{ 'compact': compact }">
    <!-- Header -->
    <div class="status-header" v-if="!compact">
      <div class="header-info">
        <v-icon size="large" color="primary">smart_toy</v-icon>
        <div class="header-text">
          <h3>AI Systems Status</h3>
          <p>Real-time status of all {{ aiSystems.length }} AI processing systems</p>
        </div>
      </div>
      
      <div class="header-controls">
        <v-select
          v-model="statusFilter"
          :items="statusFilterOptions"
          label="Filter by Status"
          density="compact"
          variant="outlined"
          hide-details
          @update:model-value="filterSystems"
        />
        
        <v-btn
          @click="refreshSystemStatus"
          :loading="loading"
          color="primary"
          variant="outlined"
        >
          <v-icon left>refresh</v-icon>
          Refresh
        </v-btn>
      </div>
    </div>

    <!-- Status Overview -->
    <div class="status-overview" v-if="!compact">
      <div class="overview-stats">
        <div class="stat-card active">
          <div class="stat-icon">
            <v-icon color="orange">play_circle</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ getSystemCount('processing') }}</div>
            <div class="stat-label">Active</div>
          </div>
        </div>
        
        <div class="stat-card idle">
          <div class="stat-icon">
            <v-icon color="green">check_circle</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ getSystemCount('idle') }}</div>
            <div class="stat-label">Idle</div>
          </div>
        </div>
        
        <div class="stat-card waiting">
          <div class="stat-icon">
            <v-icon color="blue">schedule</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ getSystemCount('resource_waiting') }}</div>
            <div class="stat-label">Waiting</div>
          </div>
        </div>
        
        <div class="stat-card error">
          <div class="stat-icon">
            <v-icon color="red">error</v-icon>
          </div>
          <div class="stat-content">
            <div class="stat-number">{{ getSystemCount('failed') }}</div>
            <div class="stat-label">Error</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Systems Grid -->
    <div class="systems-grid" :class="{ 'compact-grid': compact }">
      <ai-system-card
        v-for="system in filteredSystems"
        :key="system.name"
        :system="system"
        :compact="compact"
        @click="viewSystemDetails(system)"
        @restart="restartSystem(system)"
        @pause="pauseSystem(system)"
        @resume="resumeSystem(system)"
      />
    </div>

    <!-- Empty State -->
    <div v-if="filteredSystems.length === 0" class="empty-state">
      <v-icon size="64" color="grey lighten-2">smart_toy</v-icon>
      <h3>No AI systems match your filter</h3>
      <p>Try adjusting your filter or refresh the status</p>
    </div>

    <!-- Loading State -->
    <div v-if="loading && aiSystems.length === 0" class="loading-state">
      <v-progress-circular indeterminate size="64" color="primary" />
      <p>Loading AI systems status...</p>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AISystemsStatus',
  
  props: {
    aiSystems: {
      type: Array,
      default: () => []
    },
    compact: {
      type: Boolean,
      default: false
    },
    loading: {
      type: Boolean,
      default: false
    }
  },
  
  emits: [
    'refresh',
    'system-details',
    'restart-system',
    'pause-system',
    'resume-system'
  ],
  
  data() {
    return {
      statusFilter: null,
      filteredSystems: [],
      statusFilterOptions: [
        { title: 'All Systems', value: null },
        { title: 'Active', value: 'processing' },
        { title: 'Idle', value: 'idle' },
        { title: 'Waiting for Resources', value: 'resource_waiting' },
        { title: 'Initializing', value: 'initializing' },
        { title: 'Failed', value: 'failed' }
      ]
    };
  },
  
  watch: {
    aiSystems: {
      handler() {
        this.filterSystems();
      },
      immediate: true
    }
  },
  
  methods: {
    filterSystems() {
      if (!this.statusFilter) {
        this.filteredSystems = [...this.aiSystems];
      } else {
        this.filteredSystems = this.aiSystems.filter(
          system => system.status === this.statusFilter
        );
      }
    },
    
    getSystemCount(status) {
      return this.aiSystems.filter(system => system.status === status).length;
    },
    
    refreshSystemStatus() {
      this.$emit('refresh');
    },
    
    viewSystemDetails(system) {
      this.$emit('system-details', system);
    },
    
    restartSystem(system) {
      this.$emit('restart-system', system);
    },
    
    pauseSystem(system) {
      this.$emit('pause-system', system);
    },
    
    resumeSystem(system) {
      this.$emit('resume-system', system);
    }
  }
};
</script>

<style scoped>
.ai-systems-status {
  background: var(--background-page);
  border-radius: 8px;
  padding: 20px;
}

.ai-systems-status.compact {
  padding: 12px;
}

/* Header */
.status-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-subdued);
}

.header-info {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-text h3 {
  margin: 0 0 4px 0;
  font-size: 20px;
  font-weight: 600;
}

.header-text p {
  margin: 0;
  color: var(--foreground-subdued);
  font-size: 14px;
}

.header-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* Status Overview */
.status-overview {
  margin-bottom: 24px;
}

.overview-stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 16px;
}

.stat-card {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 8px;
  padding: 16px;
  display: flex;
  align-items: center;
  gap: 12px;
  transition: all 0.2s ease;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.stat-card.active {
  border-color: #ff9800;
  background: linear-gradient(135deg, #fff3e0 0%, #ffffff 100%);
}

.stat-card.idle {
  border-color: #4caf50;
  background: linear-gradient(135deg, #e8f5e8 0%, #ffffff 100%);
}

.stat-card.waiting {
  border-color: #2196f3;
  background: linear-gradient(135deg, #e3f2fd 0%, #ffffff 100%);
}

.stat-card.error {
  border-color: #f44336;
  background: linear-gradient(135deg, #ffebee 0%, #ffffff 100%);
}

.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.8);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.stat-content {
  flex: 1;
}

.stat-number {
  font-size: 20px;
  font-weight: 700;
  color: var(--foreground);
  line-height: 1;
}

.stat-label {
  font-size: 11px;
  color: var(--foreground-subdued);
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-top: 4px;
}

/* Systems Grid */
.systems-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.systems-grid.compact-grid {
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
}

/* States */
.loading-state,
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}

.loading-state p,
.empty-state p {
  margin: 16px 0 0 0;
  color: var(--foreground-subdued);
}

.empty-state h3 {
  margin: 16px 0 8px 0;
  color: var(--foreground);
}

/* Responsive */
@media (max-width: 768px) {
  .status-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  
  .header-controls {
    width: 100%;
    justify-content: flex-end;
  }
  
  .overview-stats {
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: 12px;
  }
  
  .systems-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}

@media (max-width: 480px) {
  .overview-stats {
    grid-template-columns: repeat(2, 1fr);
  }
  
  .stat-card {
    padding: 12px;
  }
  
  .stat-number {
    font-size: 18px;
  }
}
</style>