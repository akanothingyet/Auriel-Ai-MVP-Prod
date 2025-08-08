<template>
  <div class="progress-visualization" :class="{ 'compact': compact }">
    <!-- Visualization Type Selector -->
    <div class="viz-header" v-if="!compact">
      <div class="header-info">
        <h3>Progress Visualization</h3>
        <p>Real-time visual representation of batch processing progress</p>
      </div>
      
      <div class="viz-controls">
        <v-btn-toggle
          v-model="visualizationType"
          color="primary"
          variant="outlined"
          divided
        >
          <v-btn value="timeline" size="small">
            <v-icon left size="small">timeline</v-icon>
            Timeline
          </v-btn>
          <v-btn value="heatmap" size="small">
            <v-icon left size="small">grid_on</v-icon>
            Heatmap
          </v-btn>
          <v-btn value="flow" size="small">
            <v-icon left size="small">device_hub</v-icon>
            Flow
          </v-btn>
          <v-btn value="metrics" size="small">
            <v-icon left size="small">analytics</v-icon>
            Metrics
          </v-btn>
        </v-btn-toggle>
        
        <v-select
          v-model="timeRange"
          :items="timeRangeOptions"
          label="Time Range"
          density="compact"
          variant="outlined"
          hide-details
          style="min-width: 120px;"
        />
      </div>
    </div>

    <!-- Progress Timeline View -->
    <div v-if="visualizationType === 'timeline'" class="timeline-view">
      <div class="timeline-container">
        <div class="timeline-header">
          <div class="time-axis">
            <div 
              v-for="tick in timeAxisTicks"
              :key="tick.time"
              class="time-tick"
              :style="{ left: tick.position + '%' }"
            >
              <div class="tick-label">{{ formatTimeLabel(tick.time) }}</div>
            </div>
          </div>
        </div>
        
        <div class="timeline-body">
          <div
            v-for="batch in processedBatches"
            :key="batch.id"
            class="timeline-row"
          >
            <div class="row-header">
              <div class="batch-label">{{ batch.name || `Batch #${batch.id}` }}</div>
              <div class="batch-meta">{{ batch.video_count }} videos</div>
            </div>
            
            <div class="row-timeline">
              <batch-timeline-bar
                :batch="batch"
                :start-time="timelineStartTime"
                :end-time="timelineEndTime"
                @hover="onTimelineHover"
              />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Processing Heatmap View -->
    <div v-if="visualizationType === 'heatmap'" class="heatmap-view">
      <div class="heatmap-container">
        <div class="heatmap-legend">
          <span class="legend-label">AI System Load:</span>
          <div class="legend-scale">
            <div class="legend-item">
              <div class="legend-color" style="background: #e8f5e8;"></div>
              <span>Low</span>
            </div>
            <div class="legend-item">
              <div class="legend-color" style="background: #fff3e0;"></div>
              <span>Medium</span>
            </div>
            <div class="legend-item">
              <div class="legend-color" style="background: #ffebee;"></div>
              <span>High</span>
            </div>
          </div>
        </div>
        
        <div class="heatmap-grid">
          <div class="grid-header">
            <div class="system-labels">
              <div
                v-for="system in aiSystems.slice(0, 10)"
                :key="system.name"
                class="system-label"
              >
                {{ getSystemDisplayName(system.name) }}
              </div>
            </div>
          </div>
          
          <div class="grid-body">
            <div
              v-for="timeSlot in heatmapTimeSlots"
              :key="timeSlot.time"
              class="time-column"
            >
              <div class="time-label">{{ formatHeatmapTime(timeSlot.time) }}</div>
              <div
                v-for="system in aiSystems.slice(0, 10)"
                :key="system.name"
                class="heatmap-cell"
                :class="getHeatmapCellClass(system.name, timeSlot.time)"
                :title="getHeatmapCellTooltip(system.name, timeSlot.time)"
                @click="viewSystemDetails(system.name, timeSlot.time)"
              ></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Processing Flow View -->
    <div v-if="visualizationType === 'flow'" class="flow-view">
      <div class="flow-container">
        <processing-flow-diagram
          :batches="processedBatches"
          :ai-systems="aiSystems"
          :compact="compact"
          @node-click="onFlowNodeClick"
        />
      </div>
    </div>

    <!-- Metrics Dashboard View -->
    <div v-if="visualizationType === 'metrics'" class="metrics-view">
      <div class="metrics-container">
        <div class="metrics-grid">
          <!-- Throughput Chart -->
          <div class="metric-card">
            <div class="metric-header">
              <h4>Processing Throughput</h4>
              <span class="metric-subtitle">Videos per minute</span>
            </div>
            <throughput-chart
              :data="throughputData"
              :time-range="timeRange"
              height="120px"
            />
          </div>
          
          <!-- Resource Utilization -->
          <div class="metric-card">
            <div class="metric-header">
              <h4>Resource Utilization</h4>
              <span class="metric-subtitle">System resources</span>
            </div>
            <resource-utilization-chart
              :data="resourceData"
              height="120px"
            />
          </div>
          
          <!-- Error Rate -->
          <div class="metric-card">
            <div class="metric-header">
              <h4>Error Rate</h4>
              <span class="metric-subtitle">Failed videos %</span>
            </div>
            <error-rate-chart
              :data="errorRateData"
              :time-range="timeRange"
              height="120px"
            />
          </div>
          
          <!-- Queue Depth -->
          <div class="metric-card">
            <div class="metric-header">
              <h4>Queue Depth</h4>
              <span class="metric-subtitle">Pending videos</span>
            </div>
            <queue-depth-chart
              :data="queueDepthData"
              :time-range="timeRange"
              height="120px"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Data Loading State -->
    <div v-if="loading" class="loading-overlay">
      <v-progress-circular indeterminate size="48" color="primary" />
      <p>Loading visualization data...</p>
    </div>
  </div>
</template>

<script>
import { format, subHours, subMinutes, addMinutes } from 'date-fns';

export default {
  name: 'ProgressVisualization',
  
  props: {
    batches: {
      type: Array,
      default: () => []
    },
    aiSystems: {
      type: Array,
      default: () => []
    },
    systemMetrics: {
      type: Object,
      default: () => ({})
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
    'timeline-hover',
    'system-details',
    'flow-node-click'
  ],
  
  data() {
    return {
      visualizationType: 'timeline',
      timeRange: '1h',
      timeRangeOptions: [
        { title: 'Last 15 min', value: '15m' },
        { title: 'Last hour', value: '1h' },
        { title: 'Last 4 hours', value: '4h' },
        { title: 'Last 24 hours', value: '24h' }
      ],
      
      // Timeline data
      timelineStartTime: null,
      timelineEndTime: null,
      timeAxisTicks: [],
      
      // Heatmap data
      heatmapTimeSlots: [],
      
      // Metrics data
      throughputData: [],
      resourceData: {},
      errorRateData: [],
      queueDepthData: []
    };
  },
  
  computed: {
    processedBatches() {
      return this.batches.map(batch => ({
        ...batch,
        startTime: batch.created_at ? new Date(batch.created_at) : null,
        endTime: batch.completed_at ? new Date(batch.completed_at) : null,
        duration: this.calculateBatchDuration(batch)
      }));
    }
  },
  
  watch: {
    batches: {
      handler() {
        this.updateVisualizationData();
      },
      deep: true
    },
    
    timeRange() {
      this.updateVisualizationData();
    },
    
    visualizationType() {
      this.updateVisualizationData();
    }
  },
  
  mounted() {
    this.updateVisualizationData();
  },
  
  methods: {
    updateVisualizationData() {
      this.updateTimeRange();
      
      switch (this.visualizationType) {
        case 'timeline':
          this.updateTimelineData();
          break;
        case 'heatmap':
          this.updateHeatmapData();
          break;
        case 'metrics':
          this.updateMetricsData();
          break;
      }
    },
    
    updateTimeRange() {
      const now = new Date();
      
      switch (this.timeRange) {
        case '15m':
          this.timelineStartTime = subMinutes(now, 15);
          break;
        case '1h':
          this.timelineStartTime = subHours(now, 1);
          break;
        case '4h':
          this.timelineStartTime = subHours(now, 4);
          break;
        case '24h':
          this.timelineStartTime = subHours(now, 24);
          break;
      }
      
      this.timelineEndTime = now;
    },
    
    updateTimelineData() {
      // Generate time axis ticks
      this.timeAxisTicks = [];
      const tickCount = 6;
      const totalTime = this.timelineEndTime.getTime() - this.timelineStartTime.getTime();
      
      for (let i = 0; i <= tickCount; i++) {
        const time = new Date(this.timelineStartTime.getTime() + (totalTime * i / tickCount));
        this.timeAxisTicks.push({
          time: time,
          position: (i / tickCount) * 100
        });
      }
    },
    
    updateHeatmapData() {
      // Generate time slots for heatmap
      this.heatmapTimeSlots = [];
      const slotCount = 12;
      const totalTime = this.timelineEndTime.getTime() - this.timelineStartTime.getTime();
      
      for (let i = 0; i < slotCount; i++) {
        const time = new Date(this.timelineStartTime.getTime() + (totalTime * i / slotCount));
        this.heatmapTimeSlots.push({ time });
      }
    },
    
    updateMetricsData() {
      // Generate sample metrics data
      this.generateSampleMetricsData();
    },
    
    generateSampleMetricsData() {
      const dataPoints = 20;
      const now = new Date();
      
      // Throughput data
      this.throughputData = [];
      for (let i = dataPoints; i >= 0; i--) {
        const time = subMinutes(now, i * 3);
        const value = Math.random() * 10 + 5; // 5-15 videos/min
        this.throughputData.push({ time, value });
      }
      
      // Resource utilization data
      this.resourceData = {
        cpu: Math.random() * 40 + 30, // 30-70%
        memory: Math.random() * 30 + 50, // 50-80%
        gpu: Math.random() * 50 + 20, // 20-70%
        storage: Math.random() * 20 + 10 // 10-30%
      };
      
      // Error rate data
      this.errorRateData = [];
      for (let i = dataPoints; i >= 0; i--) {
        const time = subMinutes(now, i * 3);
        const value = Math.random() * 5; // 0-5% error rate
        this.errorRateData.push({ time, value });
      }
      
      // Queue depth data
      this.queueDepthData = [];
      for (let i = dataPoints; i >= 0; i--) {
        const time = subMinutes(now, i * 3);
        const value = Math.floor(Math.random() * 20); // 0-20 videos
        this.queueDepthData.push({ time, value });
      }
    },
    
    calculateBatchDuration(batch) {
      if (batch.created_at && batch.completed_at) {
        return new Date(batch.completed_at).getTime() - new Date(batch.created_at).getTime();
      }
      return null;
    },
    
    getSystemDisplayName(systemName) {
      const displayNames = {
        'intelligent_intake_system': 'Intake',
        'intelligent_clip_selector': 'Clip Selection',
        'intelligent_face_emotion_system': 'Emotion',
        'viral_prediction_engine': 'Viral Pred.',
        'content_moderation_system': 'Moderation',
        'audio_analysis_system': 'Audio',
        'visual_feature_extractor': 'Visual',
        'temporal_pattern_analyzer': 'Patterns',
        'engagement_predictor': 'Engagement',
        'trend_detector': 'Trends'
      };
      
      return displayNames[systemName] || systemName.substring(0, 8);
    },
    
    getHeatmapCellClass(systemName, timeSlot) {
      // Simulate load levels based on system activity
      const load = this.calculateSystemLoad(systemName, timeSlot);
      
      if (load > 0.7) return 'high-load';
      if (load > 0.4) return 'medium-load';
      return 'low-load';
    },
    
    calculateSystemLoad(systemName, timeSlot) {
      // Simulate system load calculation
      return Math.random();
    },
    
    getHeatmapCellTooltip(systemName, timeSlot) {
      const load = this.calculateSystemLoad(systemName, timeSlot);
      const displayName = this.getSystemDisplayName(systemName);
      const timeStr = format(timeSlot, 'HH:mm');
      
      return `${displayName} at ${timeStr}: ${Math.round(load * 100)}% load`;
    },
    
    formatTimeLabel(time) {
      if (this.timeRange === '24h') {
        return format(time, 'HH:mm');
      } else {
        return format(time, 'HH:mm');
      }
    },
    
    formatHeatmapTime(time) {
      return format(time, 'HH:mm');
    },
    
    onTimelineHover(data) {
      this.$emit('timeline-hover', data);
    },
    
    viewSystemDetails(systemName, timeSlot) {
      this.$emit('system-details', { systemName, timeSlot });
    },
    
    onFlowNodeClick(node) {
      this.$emit('flow-node-click', node);
    }
  }
};
</script>

<style scoped>
.progress-visualization {
  background: var(--background-page);
  border-radius: 8px;
  padding: 20px;
  min-height: 400px;
}

.progress-visualization.compact {
  padding: 12px;
  min-height: 200px;
}

/* Header */
.viz-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-subdued);
}

.header-info h3 {
  margin: 0 0 4px 0;
  font-size: 18px;
  font-weight: 600;
}

.header-info p {
  margin: 0;
  color: var(--foreground-subdued);
  font-size: 14px;
}

.viz-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* Timeline View */
.timeline-view {
  height: 300px;
  overflow: hidden;
}

.timeline-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.timeline-header {
  height: 40px;
  border-bottom: 1px solid var(--border-subdued);
  position: relative;
}

.time-axis {
  position: relative;
  height: 100%;
}

.time-tick {
  position: absolute;
  top: 0;
  height: 100%;
  border-left: 1px solid var(--border-normal);
  display: flex;
  align-items: flex-end;
  padding-bottom: 4px;
}

.tick-label {
  font-size: 11px;
  color: var(--foreground-subdued);
  transform: translateX(-50%);
  white-space: nowrap;
}

.timeline-body {
  flex: 1;
  overflow-y: auto;
}

.timeline-row {
  display: flex;
  height: 60px;
  border-bottom: 1px solid var(--border-subdued);
}

.row-header {
  width: 180px;
  padding: 8px 12px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  border-right: 1px solid var(--border-subdued);
  background: var(--background-subdued);
}

.batch-label {
  font-weight: 500;
  font-size: 13px;
  color: var(--foreground);
}

.batch-meta {
  font-size: 11px;
  color: var(--foreground-subdued);
}

.row-timeline {
  flex: 1;
  position: relative;
  padding: 8px;
}

/* Heatmap View */
.heatmap-view {
  height: 300px;
}

.heatmap-container {
  height: 100%;
  display: flex;
  flex-direction: column;
}

.heatmap-legend {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
  padding: 8px;
  background: var(--background-subdued);
  border-radius: 4px;
}

.legend-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--foreground-subdued);
}

.legend-scale {
  display: flex;
  gap: 12px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--foreground-subdued);
}

.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  border: 1px solid var(--border-normal);
}

.heatmap-grid {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.grid-header {
  width: 120px;
  background: var(--background-subdued);
  border-right: 1px solid var(--border-subdued);
}

.system-labels {
  display: flex;
  flex-direction: column;
}

.system-label {
  height: 24px;
  padding: 4px 8px;
  font-size: 10px;
  color: var(--foreground-subdued);
  border-bottom: 1px solid var(--border-normal);
  display: flex;
  align-items: center;
}

.grid-body {
  flex: 1;
  display: flex;
  overflow-x: auto;
}

.time-column {
  display: flex;
  flex-direction: column;
  min-width: 60px;
  border-right: 1px solid var(--border-normal);
}

.time-label {
  height: 20px;
  font-size: 10px;
  color: var(--foreground-subdued);
  text-align: center;
  border-bottom: 1px solid var(--border-subdued);
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--background-subdued);
}

.heatmap-cell {
  height: 24px;
  border-bottom: 1px solid var(--border-normal);
  cursor: pointer;
  transition: all 0.2s ease;
}

.heatmap-cell:hover {
  transform: scale(1.1);
  z-index: 1;
  border: 2px solid var(--primary);
}

.heatmap-cell.low-load {
  background: #e8f5e8;
}

.heatmap-cell.medium-load {
  background: #fff3e0;
}

.heatmap-cell.high-load {
  background: #ffebee;
}

/* Flow View */
.flow-view {
  height: 400px;
}

.flow-container {
  height: 100%;
  overflow: hidden;
  border: 1px solid var(--border-normal);
  border-radius: 4px;
}

/* Metrics View */
.metrics-view {
  min-height: 300px;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 16px;
}

.metric-card {
  background: var(--background-page);
  border: 1px solid var(--border-normal);
  border-radius: 8px;
  padding: 16px;
}

.metric-header {
  margin-bottom: 12px;
}

.metric-header h4 {
  margin: 0 0 2px 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--foreground);
}

.metric-subtitle {
  font-size: 11px;
  color: var(--foreground-subdued);
}

/* Loading State */
.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.9);
  z-index: 10;
}

.loading-overlay p {
  margin: 16px 0 0 0;
  color: var(--foreground-subdued);
}

/* Responsive */
@media (max-width: 768px) {
  .viz-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }
  
  .viz-controls {
    width: 100%;
    justify-content: space-between;
  }
  
  .timeline-view {
    height: 250px;
  }
  
  .row-header {
    width: 140px;
    padding: 6px 8px;
  }
  
  .metrics-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
}

@media (max-width: 480px) {
  .progress-visualization {
    padding: 12px;
  }
  
  .heatmap-legend {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .grid-header {
    width: 80px;
  }
  
  .system-label {
    font-size: 9px;
    padding: 2px 4px;
  }
}
</style>