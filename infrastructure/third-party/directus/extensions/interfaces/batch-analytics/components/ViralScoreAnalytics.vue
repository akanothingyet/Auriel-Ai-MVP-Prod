<template>
  <div class="viral-score-analytics">
    <div v-if="loading" class="loading-state">
      <div class="spinner"></div>
      <p>Loading viral score analytics...</p>
    </div>
    
    <div v-else class="analytics-content">
      <!-- Score Distribution Chart -->
      <div class="chart-section">
        <div class="chart-header">
          <h4>Viral Score Distribution</h4>
          <div class="chart-controls">
            <select v-model="chartType" @change="updateChart">
              <option value="histogram">Histogram</option>
              <option value="pie">Pie Chart</option>
              <option value="line">Trend Line</option>
            </select>
          </div>
        </div>
        <div class="chart-container">
          <canvas ref="distributionChart"></canvas>
        </div>
      </div>

      <!-- Score Categories -->
      <div class="score-categories">
        <div class="category-header">
          <h4>Score Categories</h4>
          <div class="total-clips">Total: {{ data.totalClips || 0 }} clips</div>
        </div>
        
        <div class="categories-grid">
          <div 
            v-for="category in scoreCategories" 
            :key="category.range"
            class="category-card"
            :class="{ 'highlighted': category.highlighted }"
            @click="drillDownCategory(category)"
          >
            <div class="category-range">{{ category.range }}</div>
            <div class="category-count">{{ category.count }}</div>
            <div class="category-percentage">{{ category.percentage }}%</div>
            <div class="category-label">{{ category.label }}</div>
            
            <div class="category-trend" v-if="category.trend">
              <i :class="category.trend.icon"></i>
              <span>{{ category.trend.change }}%</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Top Performing Content -->
      <div class="top-performers">
        <div class="section-header">
          <h4>Top Viral Content</h4>
          <div class="view-controls">
            <button 
              v-for="view in topPerformersViews" 
              :key="view.key"
              @click="selectedTopView = view.key"
              :class="{ 'active': selectedTopView === view.key }"
              class="view-btn"
            >
              {{ view.label }}
            </button>
          </div>
        </div>
        
        <div class="performers-list">
          <div 
            v-for="(item, index) in topPerformers" 
            :key="item.id"
            class="performer-item"
            @click="viewPerformerDetails(item)"
          >
            <div class="performer-rank">{{ index + 1 }}</div>
            <div class="performer-thumbnail">
              <img :src="item.thumbnail" :alt="item.title" v-if="item.thumbnail">
              <div v-else class="thumbnail-placeholder">
                <i class="icon-video"></i>
              </div>
            </div>
            <div class="performer-details">
              <div class="performer-title">{{ item.title }}</div>
              <div class="performer-meta">
                <span class="platform">{{ item.platform }}</span>
                <span class="duration">{{ formatDuration(item.duration) }}</span>
                <span class="created">{{ formatDate(item.created_at) }}</span>
              </div>
            </div>
            <div class="performer-scores">
              <div class="viral-score">
                <div class="score-value">{{ item.viralScore }}</div>
                <div class="score-label">Viral Score</div>
              </div>
              <div class="engagement-score">
                <div class="score-value">{{ item.engagementScore }}</div>
                <div class="score-label">Engagement</div>
              </div>
            </div>
            <div class="performer-actions">
              <button @click.stop="drillDownPerformer(item)" class="action-btn">
                <i class="icon-analytics"></i>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Viral Factors Analysis -->
      <div class="viral-factors">
        <div class="section-header">
          <h4>Viral Success Factors</h4>
        </div>
        
        <div class="factors-analysis">
          <div class="factor-insights">
            <div 
              v-for="factor in viralFactors" 
              :key="factor.name"
              class="factor-card"
            >
              <div class="factor-icon">
                <i :class="factor.icon"></i>
              </div>
              <div class="factor-content">
                <div class="factor-name">{{ factor.name }}</div>
                <div class="factor-impact">{{ factor.impact }}% impact</div>
                <div class="factor-description">{{ factor.description }}</div>
              </div>
              <div class="factor-trend">
                <div class="trend-chart">
                  <canvas :ref="`factorChart_${factor.name}`"></canvas>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Platform Performance -->
      <div class="platform-performance">
        <div class="section-header">
          <h4>Viral Performance by Platform</h4>
        </div>
        
        <div class="platform-comparison">
          <div 
            v-for="platform in platformPerformance" 
            :key="platform.name"
            class="platform-card"
            @click="drillDownPlatform(platform)"
          >
            <div class="platform-header">
              <div class="platform-icon">
                <i :class="platform.icon"></i>
              </div>
              <div class="platform-name">{{ platform.name }}</div>
            </div>
            
            <div class="platform-metrics">
              <div class="metric">
                <div class="metric-value">{{ platform.avgViralScore }}</div>
                <div class="metric-label">Avg Viral Score</div>
              </div>
              <div class="metric">
                <div class="metric-value">{{ platform.clipCount }}</div>
                <div class="metric-label">Total Clips</div>
              </div>
              <div class="metric">
                <div class="metric-value">{{ platform.successRate }}%</div>
                <div class="metric-label">Success Rate</div>
              </div>
            </div>
            
            <div class="platform-chart">
              <canvas :ref="`platformChart_${platform.name}`"></canvas>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { Chart, registerables } from 'chart.js';
import { format, parseISO } from 'date-fns';

Chart.register(...registerables);

export default {
  name: 'ViralScoreAnalytics',
  
  props: {
    data: {
      type: Object,
      default: () => ({})
    },
    loading: {
      type: Boolean,
      default: false
    }
  },

  data() {
    return {
      chartType: 'histogram',
      selectedTopView: 'all_time',
      distributionChart: null,
      
      topPerformersViews: [
        { key: 'all_time', label: 'All Time' },
        { key: 'last_7d', label: 'Last 7 Days' },
        { key: 'last_30d', label: 'Last 30 Days' }
      ]
    };
  },

  computed: {
    scoreCategories() {
      if (!this.data.scoreDistribution) return [];
      
      return [
        {
          range: '90-100',
          label: 'Extremely Viral',
          count: this.data.scoreDistribution.range_90_100 || 0,
          percentage: this.calculatePercentage(this.data.scoreDistribution.range_90_100),
          highlighted: this.data.scoreDistribution.range_90_100 > 0,
          trend: this.getTrendData('90_100')
        },
        {
          range: '80-89',
          label: 'High Viral',
          count: this.data.scoreDistribution.range_80_89 || 0,
          percentage: this.calculatePercentage(this.data.scoreDistribution.range_80_89),
          highlighted: false,
          trend: this.getTrendData('80_89')
        },
        {
          range: '70-79',
          label: 'Good Viral',
          count: this.data.scoreDistribution.range_70_79 || 0,
          percentage: this.calculatePercentage(this.data.scoreDistribution.range_70_79),
          highlighted: false,
          trend: this.getTrendData('70_79')
        },
        {
          range: '60-69',
          label: 'Moderate Viral',
          count: this.data.scoreDistribution.range_60_69 || 0,
          percentage: this.calculatePercentage(this.data.scoreDistribution.range_60_69),
          highlighted: false,
          trend: this.getTrendData('60_69')
        },
        {
          range: '0-59',
          label: 'Low Viral',
          count: this.data.scoreDistribution.range_0_59 || 0,
          percentage: this.calculatePercentage(this.data.scoreDistribution.range_0_59),
          highlighted: false,
          trend: this.getTrendData('0_59')
        }
      ];
    },

    topPerformers() {
      return this.data.topPerformers?.[this.selectedTopView] || [];
    },

    viralFactors() {
      return this.data.viralFactors || [
        {
          name: 'Duration',
          icon: 'icon-clock',
          impact: 35,
          description: 'Optimal video length for viral content'
        },
        {
          name: 'Trending Topics',
          icon: 'icon-trending-up',
          impact: 28,
          description: 'Alignment with current trending topics'
        },
        {
          name: 'Emotional Impact',
          icon: 'icon-heart',
          impact: 22,
          description: 'Emotional engagement and reaction potential'
        },
        {
          name: 'Visual Quality',
          icon: 'icon-image',
          impact: 15,
          description: 'Video quality and visual appeal'
        }
      ];
    },

    platformPerformance() {
      return this.data.platformPerformance || [];
    }
  },

  watch: {
    data: {
      handler() {
        this.$nextTick(() => {
          this.updateChart();
          this.updateFactorCharts();
          this.updatePlatformCharts();
        });
      },
      deep: true
    }
  },

  mounted() {
    this.$nextTick(() => {
      this.initializeCharts();
    });
  },

  beforeDestroy() {
    this.destroyCharts();
  },

  methods: {
    initializeCharts() {
      this.updateChart();
      this.updateFactorCharts();
      this.updatePlatformCharts();
    },

    updateChart() {
      if (this.distributionChart) {
        this.distributionChart.destroy();
      }

      const ctx = this.$refs.distributionChart?.getContext('2d');
      if (!ctx) return;

      const chartData = this.getChartData();
      
      this.distributionChart = new Chart(ctx, {
        type: this.chartType === 'pie' ? 'doughnut' : this.chartType === 'line' ? 'line' : 'bar',
        data: chartData,
        options: this.getChartOptions()
      });
    },

    getChartData() {
      const categories = this.scoreCategories;
      
      if (this.chartType === 'line') {
        return {
          labels: this.data.timeSeriesData?.labels || [],
          datasets: [{
            label: 'Average Viral Score',
            data: this.data.timeSeriesData?.values || [],
            borderColor: '#3b82f6',
            backgroundColor: 'rgba(59, 130, 246, 0.1)',
            tension: 0.4
          }]
        };
      }

      return {
        labels: categories.map(c => c.range),
        datasets: [{
          label: 'Clips Count',
          data: categories.map(c => c.count),
          backgroundColor: [
            '#ef4444', // Red for extremely viral
            '#f97316', // Orange for high viral
            '#eab308', // Yellow for good viral
            '#22c55e', // Green for moderate viral
            '#6b7280'  // Gray for low viral
          ],
          borderColor: [
            '#dc2626',
            '#ea580c', 
            '#ca8a04',
            '#16a34a',
            '#4b5563'
          ],
          borderWidth: 1
        }]
      };
    },

    getChartOptions() {
      const baseOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            display: this.chartType === 'pie'
          }
        }
      };

      if (this.chartType === 'line') {
        return {
          ...baseOptions,
          scales: {
            y: {
              beginAtZero: true,
              max: 100,
              title: {
                display: true,
                text: 'Viral Score'
              }
            },
            x: {
              title: {
                display: true,
                text: 'Time'
              }
            }
          }
        };
      }

      if (this.chartType === 'bar') {
        return {
          ...baseOptions,
          scales: {
            y: {
              beginAtZero: true,
              title: {
                display: true,
                text: 'Number of Clips'
              }
            },
            x: {
              title: {
                display: true,
                text: 'Viral Score Range'
              }
            }
          }
        };
      }

      return baseOptions;
    },

    updateFactorCharts() {
      this.viralFactors.forEach(factor => {
        const canvas = this.$refs[`factorChart_${factor.name}`]?.[0];
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        
        new Chart(ctx, {
          type: 'line',
          data: {
            labels: ['Week 1', 'Week 2', 'Week 3', 'Week 4'],
            datasets: [{
              data: this.generateTrendData(factor.impact),
              borderColor: '#3b82f6',
              backgroundColor: 'rgba(59, 130, 246, 0.1)',
              tension: 0.4,
              pointRadius: 2
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { display: false }
            },
            scales: {
              x: { display: false },
              y: { 
                display: false,
                beginAtZero: true
              }
            }
          }
        });
      });
    },

    updatePlatformCharts() {
      this.platformPerformance.forEach(platform => {
        const canvas = this.$refs[`platformChart_${platform.name}`]?.[0];
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        
        new Chart(ctx, {
          type: 'doughnut',
          data: {
            labels: ['High Viral (80+)', 'Medium Viral (60-79)', 'Low Viral (0-59)'],
            datasets: [{
              data: [
                platform.highViralCount || 0,
                platform.mediumViralCount || 0,
                platform.lowViralCount || 0
              ],
              backgroundColor: ['#ef4444', '#eab308', '#6b7280'],
              borderWidth: 0
            }]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
              legend: { display: false }
            }
          }
        });
      });
    },

    destroyCharts() {
      if (this.distributionChart) {
        this.distributionChart.destroy();
      }
    },

    calculatePercentage(count) {
      const total = this.data.totalClips || 1;
      return Math.round((count / total) * 100);
    },

    getTrendData(range) {
      const trends = this.data.trends || {};
      const trend = trends[range];
      
      if (!trend) return null;
      
      return {
        change: trend.change || 0,
        icon: trend.change > 0 ? 'icon-trending-up' : trend.change < 0 ? 'icon-trending-down' : 'icon-minus'
      };
    },

    generateTrendData(baseValue) {
      // Generate sample trend data based on impact value
      const variation = baseValue * 0.2;
      return Array.from({ length: 4 }, () => 
        baseValue + (Math.random() - 0.5) * variation
      );
    },

    formatDuration(seconds) {
      if (!seconds) return '0s';
      
      const minutes = Math.floor(seconds / 60);
      const remainingSeconds = seconds % 60;
      
      return minutes > 0 ? `${minutes}m ${remainingSeconds}s` : `${remainingSeconds}s`;
    },

    formatDate(dateString) {
      if (!dateString) return '';
      
      try {
        return format(parseISO(dateString), 'MMM dd, yyyy');
      } catch (error) {
        return dateString;
      }
    },

    // Event handlers
    drillDownCategory(category) {
      this.$emit('drill-down', {
        type: 'category',
        category: category,
        title: `${category.label} Content Analysis`
      });
    },

    viewPerformerDetails(item) {
      console.log('View performer details:', item);
    },

    drillDownPerformer(item) {
      this.$emit('drill-down', {
        type: 'performer',
        performer: item,
        title: `Detailed Analysis: ${item.title}`
      });
    },

    drillDownPlatform(platform) {
      this.$emit('drill-down', {
        type: 'platform',
        platform: platform,
        title: `${platform.name} Platform Analysis`
      });
    }
  }
};
</script>

<style scoped>
.viral-score-analytics {
  padding: 20px;
}

.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 200px;
  color: #6b7280;
}

.spinner {
  width: 40px;
  height: 40px;
  border: 4px solid #f3f4f6;
  border-top: 4px solid #3b82f6;
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 16px;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.analytics-content > div {
  margin-bottom: 30px;
}

.chart-section {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.chart-header h4 {
  margin: 0;
  color: #1f2937;
}

.chart-controls select {
  padding: 8px 12px;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  background: white;
}

.chart-container {
  position: relative;
  height: 300px;
}

.score-categories {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.category-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.category-header h4 {
  margin: 0;
  color: #1f2937;
}

.total-clips {
  color: #6b7280;
  font-size: 14px;
}

.categories-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
}

.category-card {
  background: #f9fafb;
  border: 2px solid #e5e7eb;
  border-radius: 8px;
  padding: 16px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
}

.category-card:hover {
  border-color: #3b82f6;
  transform: translateY(-2px);
}

.category-card.highlighted {
  border-color: #ef4444;
  background: #fef2f2;
}

.category-range {
  font-size: 18px;
  font-weight: bold;
  color: #1f2937;
  margin-bottom: 4px;
}

.category-count {
  font-size: 24px;
  font-weight: bold;
  color: #3b82f6;
  margin-bottom: 4px;
}

.category-percentage {
  color: #6b7280;
  font-size: 14px;
  margin-bottom: 8px;
}

.category-label {
  color: #374151;
  font-weight: 500;
}

.category-trend {
  position: absolute;
  top: 8px;
  right: 8px;
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #059669;
}

.top-performers {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h4 {
  margin: 0;
  color: #1f2937;
}

.view-controls {
  display: flex;
  gap: 8px;
}

.view-btn {
  padding: 6px 12px;
  border: 1px solid #d1d5db;
  background: white;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.view-btn:hover {
  border-color: #3b82f6;
}

.view-btn.active {
  background: #3b82f6;
  color: white;
  border-color: #3b82f6;
}

.performers-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.performer-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.performer-item:hover {
  border-color: #3b82f6;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.performer-rank {
  font-size: 18px;
  font-weight: bold;
  color: #6b7280;
  min-width: 30px;
}

.performer-thumbnail {
  width: 60px;
  height: 40px;
  border-radius: 4px;
  overflow: hidden;
  flex-shrink: 0;
}

.performer-thumbnail img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.thumbnail-placeholder {
  width: 100%;
  height: 100%;
  background: #f3f4f6;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #9ca3af;
}

.performer-details {
  flex: 1;
}

.performer-title {
  font-weight: 500;
  color: #1f2937;
  margin-bottom: 4px;
}

.performer-meta {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #6b7280;
}

.performer-scores {
  display: flex;
  gap: 20px;
}

.viral-score, .engagement-score {
  text-align: center;
}

.score-value {
  font-size: 18px;
  font-weight: bold;
  color: #3b82f6;
}

.score-label {
  font-size: 12px;
  color: #6b7280;
}

.performer-actions {
  display: flex;
  gap: 8px;
}

.action-btn {
  padding: 8px;
  border: 1px solid #d1d5db;
  background: white;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.action-btn:hover {
  border-color: #3b82f6;
  color: #3b82f6;
}

.viral-factors {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.factors-analysis {
  display: grid;
  gap: 16px;
}

.factor-insights {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 16px;
}

.factor-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
}

.factor-icon {
  width: 40px;
  height: 40px;
  background: #eff6ff;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #3b82f6;
  flex-shrink: 0;
}

.factor-content {
  flex: 1;
}

.factor-name {
  font-weight: 500;
  color: #1f2937;
  margin-bottom: 4px;
}

.factor-impact {
  color: #3b82f6;
  font-weight: 500;
  font-size: 14px;
  margin-bottom: 4px;
}

.factor-description {
  color: #6b7280;
  font-size: 12px;
}

.factor-trend {
  width: 80px;
  height: 40px;
}

.trend-chart {
  width: 100%;
  height: 100%;
}

.platform-performance {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.platform-comparison {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 16px;
}

.platform-card {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.platform-card:hover {
  border-color: #3b82f6;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.platform-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.platform-icon {
  width: 32px;
  height: 32px;
  background: #eff6ff;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #3b82f6;
}

.platform-name {
  font-weight: 500;
  color: #1f2937;
}

.platform-metrics {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.metric {
  text-align: center;
}

.metric-value {
  font-size: 18px;
  font-weight: bold;
  color: #3b82f6;
}

.metric-label {
  font-size: 12px;
  color: #6b7280;
}

.platform-chart {
  height: 120px;
}
</style>