/**
 * System Status Dashboard for Auriel AI
 * Provides real-time visibility into system health, performance metrics, and AI service status
 */

export default {
  id: 'auriel-system-status',
  name: 'System Status',
  icon: 'dashboard',
  routes: [
    {
      path: '',
      component: {
        template: `
          <div class="system-status-dashboard">
            <v-sheet class="dashboard-header">
              <v-row align="center">
                <v-col>
                  <h1 class="display-1">System Status</h1>
                  <p class="subtitle-1">Real-time system health and performance monitoring</p>
                </v-col>
                <v-col cols="auto">
                  <v-chip :color="overallStatus.color" text-color="white">
                    <v-icon left>{{ overallStatus.icon }}</v-icon>
                    {{ overallStatus.text }}
                  </v-chip>
                  <v-btn icon class="ml-2" @click="refreshStatus">
                    <v-icon>refresh</v-icon>
                  </v-btn>
                </v-col>
              </v-row>
            </v-sheet>

            <v-container fluid>
              <!-- Service Health Grid -->
              <v-row>
                <v-col cols="12">
                  <h2 class="title mb-3">Service Health</h2>
                </v-col>
                <v-col v-for="service in services" :key="service.id" cols="12" sm="6" md="4" lg="3">
                  <v-card 
                    class="service-card" 
                    :color="service.status === 'healthy' ? '' : service.status === 'degraded' ? 'warning' : 'error'"
                    :dark="service.status !== 'healthy'"
                  >
                    <v-card-text>
                      <v-row align="center" no-gutters>
                        <v-col cols="auto">
                          <v-icon :color="getStatusColor(service.status)" size="32">
                            {{ getServiceIcon(service.type) }}
                          </v-icon>
                        </v-col>
                        <v-col class="ml-3">
                          <div class="service-name">{{ service.name }}</div>
                          <div class="service-status">
                            <v-icon x-small :color="getStatusColor(service.status)">
                              {{ getStatusIcon(service.status) }}
                            </v-icon>
                            {{ service.status }}
                          </div>
                        </v-col>
                      </v-row>
                      <v-divider class="my-2" v-if="service.metrics" />
                      <div v-if="service.metrics" class="service-metrics">
                        <div v-for="(value, key) in service.metrics" :key="key" class="metric-item">
                          <span class="metric-label">{{ formatMetricLabel(key) }}:</span>
                          <span class="metric-value">{{ formatMetricValue(key, value) }}</span>
                        </div>
                      </div>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>

              <!-- Performance Metrics -->
              <v-row class="mt-6">
                <v-col cols="12">
                  <h2 class="title mb-3">Performance Metrics</h2>
                </v-col>
                <v-col cols="12" md="8">
                  <v-card>
                    <v-card-title>Processing Performance</v-card-title>
                    <v-card-text>
                      <canvas ref="performanceChart" height="300"></canvas>
                    </v-card-text>
                  </v-card>
                </v-col>
                <v-col cols="12" md="4">
                  <v-card>
                    <v-card-title>Current Load</v-card-title>
                    <v-card-text>
                      <div class="load-metrics">
                        <div class="load-item">
                          <v-progress-circular
                            :value="systemLoad.cpu"
                            :size="80"
                            :width="8"
                            :color="getLoadColor(systemLoad.cpu)"
                          >
                            {{ systemLoad.cpu }}%
                          </v-progress-circular>
                          <div class="load-label">CPU Usage</div>
                        </div>
                        <div class="load-item">
                          <v-progress-circular
                            :value="systemLoad.memory"
                            :size="80"
                            :width="8"
                            :color="getLoadColor(systemLoad.memory)"
                          >
                            {{ systemLoad.memory }}%
                          </v-progress-circular>
                          <div class="load-label">Memory Usage</div>
                        </div>
                        <div class="load-item">
                          <v-progress-circular
                            :value="systemLoad.gpu"
                            :size="80"
                            :width="8"
                            :color="getLoadColor(systemLoad.gpu)"
                          >
                            {{ systemLoad.gpu }}%
                          </v-progress-circular>
                          <div class="load-label">GPU Usage</div>
                        </div>
                      </div>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>

              <!-- AI Models Status -->
              <v-row class="mt-6">
                <v-col cols="12">
                  <h2 class="title mb-3">AI Models Status</h2>
                </v-col>
                <v-col cols="12">
                  <v-card>
                    <v-data-table
                      :headers="modelHeaders"
                      :items="aiModels"
                      :items-per-page="10"
                      class="elevation-0"
                    >
                      <template v-slot:item.status="{ item }">
                        <v-chip 
                          :color="getModelStatusColor(item.status)" 
                          text-color="white"
                          small
                        >
                          {{ item.status }}
                        </v-chip>
                      </template>
                      <template v-slot:item.accuracy="{ item }">
                        <v-progress-linear
                          :value="item.accuracy"
                          :color="item.accuracy > 85 ? 'success' : item.accuracy > 70 ? 'warning' : 'error'"
                          height="20"
                        >
                          <template v-slot:default>
                            <strong>{{ item.accuracy }}%</strong>
                          </template>
                        </v-progress-linear>
                      </template>
                      <template v-slot:item.lastUsed="{ item }">
                        {{ formatTimeAgo(item.lastUsed) }}
                      </template>
                    </v-data-table>
                  </v-card>
                </v-col>
              </v-row>

              <!-- Recent Alerts -->
              <v-row class="mt-6">
                <v-col cols="12">
                  <h2 class="title mb-3">Recent Alerts</h2>
                </v-col>
                <v-col cols="12">
                  <v-card>
                    <v-list>
                      <v-list-item v-for="alert in recentAlerts" :key="alert.id">
                        <v-list-item-icon>
                          <v-icon :color="getAlertColor(alert.severity)">
                            {{ getAlertIcon(alert.severity) }}
                          </v-icon>
                        </v-list-item-icon>
                        <v-list-item-content>
                          <v-list-item-title>{{ alert.title }}</v-list-item-title>
                          <v-list-item-subtitle>
                            {{ alert.message }} - {{ formatTimeAgo(alert.timestamp) }}
                          </v-list-item-subtitle>
                        </v-list-item-content>
                        <v-list-item-action>
                          <v-btn text small @click="dismissAlert(alert.id)">
                            Dismiss
                          </v-btn>
                        </v-list-item-action>
                      </v-list-item>
                    </v-list>
                  </v-card>
                </v-col>
              </v-row>
            </v-container>
          </div>
        `,
        
        data() {
          return {
            services: [],
            systemLoad: {
              cpu: 0,
              memory: 0,
              gpu: 0
            },
            aiModels: [],
            recentAlerts: [],
            overallStatus: {
              text: 'Checking...',
              color: 'grey',
              icon: 'pending'
            },
            modelHeaders: [
              { text: 'Model Name', value: 'name' },
              { text: 'Type', value: 'type' },
              { text: 'Status', value: 'status' },
              { text: 'Accuracy', value: 'accuracy' },
              { text: 'Inference Time', value: 'inferenceTime' },
              { text: 'Last Used', value: 'lastUsed' }
            ],
            performanceChart: null,
            refreshInterval: null
          };
        },

        mounted() {
          this.loadSystemStatus();
          this.initPerformanceChart();
          // Auto-refresh every 30 seconds
          this.refreshInterval = setInterval(() => {
            this.loadSystemStatus();
          }, 30000);
        },

        beforeDestroy() {
          if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
          }
        },

        methods: {
          async loadSystemStatus() {
            try {
              // Simulate loading system status - in production, this would call actual APIs
              await this.loadServices();
              await this.loadSystemMetrics();
              await this.loadAIModels();
              await this.loadAlerts();
              this.updateOverallStatus();
              this.updatePerformanceChart();
            } catch (error) {
              console.error('Error loading system status:', error);
              this.$store.dispatch('notify', {
                title: 'Error loading system status',
                type: 'error'
              });
            }
          },

          async loadServices() {
            // Simulate service status - replace with actual API calls
            this.services = [
              {
                id: 'api',
                name: 'API Server',
                type: 'api',
                status: 'healthy',
                metrics: {
                  uptime: '7d 14h 23m',
                  requests: '1.2M',
                  avgResponseTime: '142ms'
                }
              },
              {
                id: 'ml-inference',
                name: 'ML Inference',
                type: 'ml',
                status: 'healthy',
                metrics: {
                  modelsLoaded: 16,
                  avgInference: '89ms',
                  queueDepth: 3
                }
              },
              {
                id: 'video-processor',
                name: 'Video Processor',
                type: 'video',
                status: 'healthy',
                metrics: {
                  activeJobs: 12,
                  completedToday: 847,
                  avgProcessTime: '3.2 min'
                }
              },
              {
                id: 'database',
                name: 'Database',
                type: 'database',
                status: 'healthy',
                metrics: {
                  connections: '45/100',
                  queryTime: '12ms',
                  size: '124 GB'
                }
              },
              {
                id: 'cache',
                name: 'Redis Cache',
                type: 'cache',
                status: 'healthy',
                metrics: {
                  hitRate: '94%',
                  memory: '2.1 GB',
                  keys: '145K'
                }
              },
              {
                id: 'storage',
                name: 'Storage',
                type: 'storage',
                status: 'degraded',
                metrics: {
                  used: '82%',
                  available: '1.2 TB',
                  iops: '3200'
                }
              }
            ];
          },

          async loadSystemMetrics() {
            // Simulate system metrics
            this.systemLoad = {
              cpu: Math.floor(Math.random() * 30 + 40),
              memory: Math.floor(Math.random() * 20 + 55),
              gpu: Math.floor(Math.random() * 40 + 30)
            };
          },

          async loadAIModels() {
            // Simulate AI model status
            this.aiModels = [
              {
                name: 'Pattern Recognition v2.3',
                type: 'Neural Network',
                status: 'active',
                accuracy: 92.5,
                inferenceTime: '45ms',
                lastUsed: new Date(Date.now() - 5 * 60000)
              },
              {
                name: 'Face Detection v1.8',
                type: 'CNN',
                status: 'active',
                accuracy: 98.2,
                inferenceTime: '23ms',
                lastUsed: new Date(Date.now() - 2 * 60000)
              },
              {
                name: 'Audio Analysis v3.1',
                type: 'Transformer',
                status: 'active',
                accuracy: 87.9,
                inferenceTime: '112ms',
                lastUsed: new Date(Date.now() - 15 * 60000)
              },
              {
                name: 'Caption Generator v2.0',
                type: 'LLM',
                status: 'loading',
                accuracy: 84.3,
                inferenceTime: '320ms',
                lastUsed: new Date(Date.now() - 60 * 60000)
              },
              {
                name: 'Thumbnail Optimizer v1.5',
                type: 'GAN',
                status: 'inactive',
                accuracy: 76.8,
                inferenceTime: '580ms',
                lastUsed: new Date(Date.now() - 24 * 60 * 60000)
              }
            ];
          },

          async loadAlerts() {
            // Simulate recent alerts
            this.recentAlerts = [
              {
                id: 1,
                severity: 'warning',
                title: 'High Storage Usage',
                message: 'Storage usage has exceeded 80% threshold',
                timestamp: new Date(Date.now() - 30 * 60000)
              },
              {
                id: 2,
                severity: 'info',
                title: 'Model Update Available',
                message: 'Pattern Recognition v2.4 is available for deployment',
                timestamp: new Date(Date.now() - 2 * 60 * 60000)
              },
              {
                id: 3,
                severity: 'error',
                title: 'Processing Failure',
                message: '3 video processing jobs failed due to memory constraints',
                timestamp: new Date(Date.now() - 4 * 60 * 60000)
              }
            ];
          },

          initPerformanceChart() {
            // Initialize performance chart using Chart.js
            const ctx = this.$refs.performanceChart;
            if (ctx && window.Chart) {
              this.performanceChart = new window.Chart(ctx, {
                type: 'line',
                data: {
                  labels: this.generateTimeLabels(24),
                  datasets: [
                    {
                      label: 'Videos Processed',
                      data: this.generateRandomData(24, 20, 100),
                      borderColor: '#8B5CF6',
                      backgroundColor: 'rgba(139, 92, 246, 0.1)',
                      tension: 0.4
                    },
                    {
                      label: 'API Requests',
                      data: this.generateRandomData(24, 500, 2000),
                      borderColor: '#10B981',
                      backgroundColor: 'rgba(16, 185, 129, 0.1)',
                      tension: 0.4,
                      yAxisID: 'y1'
                    }
                  ]
                },
                options: {
                  responsive: true,
                  maintainAspectRatio: false,
                  interaction: {
                    mode: 'index',
                    intersect: false
                  },
                  scales: {
                    y: {
                      type: 'linear',
                      display: true,
                      position: 'left',
                      title: {
                        display: true,
                        text: 'Videos Processed'
                      }
                    },
                    y1: {
                      type: 'linear',
                      display: true,
                      position: 'right',
                      title: {
                        display: true,
                        text: 'API Requests'
                      },
                      grid: {
                        drawOnChartArea: false
                      }
                    }
                  }
                }
              });
            }
          },

          updatePerformanceChart() {
            if (this.performanceChart) {
              // Update with new data points
              this.performanceChart.data.datasets[0].data = this.generateRandomData(24, 20, 100);
              this.performanceChart.data.datasets[1].data = this.generateRandomData(24, 500, 2000);
              this.performanceChart.update();
            }
          },

          updateOverallStatus() {
            const unhealthyServices = this.services.filter(s => s.status !== 'healthy').length;
            const criticalAlerts = this.recentAlerts.filter(a => a.severity === 'error').length;
            
            if (unhealthyServices === 0 && criticalAlerts === 0) {
              this.overallStatus = {
                text: 'All Systems Operational',
                color: 'success',
                icon: 'check_circle'
              };
            } else if (unhealthyServices > 2 || criticalAlerts > 0) {
              this.overallStatus = {
                text: 'System Issues Detected',
                color: 'error',
                icon: 'error'
              };
            } else {
              this.overallStatus = {
                text: 'Minor Issues',
                color: 'warning',
                icon: 'warning'
              };
            }
          },

          refreshStatus() {
            this.loadSystemStatus();
          },

          getStatusColor(status) {
            const colors = {
              healthy: 'success',
              degraded: 'warning',
              unhealthy: 'error'
            };
            return colors[status] || 'grey';
          },

          getStatusIcon(status) {
            const icons = {
              healthy: 'check_circle',
              degraded: 'warning',
              unhealthy: 'error'
            };
            return icons[status] || 'help';
          },

          getServiceIcon(type) {
            const icons = {
              api: 'api',
              ml: 'psychology',
              video: 'video_library',
              database: 'storage',
              cache: 'memory',
              storage: 'folder'
            };
            return icons[type] || 'device_hub';
          },

          getLoadColor(value) {
            if (value > 80) return 'error';
            if (value > 60) return 'warning';
            return 'success';
          },

          getModelStatusColor(status) {
            const colors = {
              active: 'success',
              loading: 'info',
              inactive: 'grey'
            };
            return colors[status] || 'grey';
          },

          getAlertColor(severity) {
            const colors = {
              error: 'error',
              warning: 'warning',
              info: 'info'
            };
            return colors[severity] || 'grey';
          },

          getAlertIcon(severity) {
            const icons = {
              error: 'error',
              warning: 'warning',
              info: 'info'
            };
            return icons[severity] || 'notification_important';
          },

          formatMetricLabel(key) {
            const labels = {
              uptime: 'Uptime',
              requests: 'Requests',
              avgResponseTime: 'Avg Response',
              modelsLoaded: 'Models',
              avgInference: 'Avg Inference',
              queueDepth: 'Queue',
              activeJobs: 'Active',
              completedToday: 'Completed',
              avgProcessTime: 'Avg Time',
              connections: 'Connections',
              queryTime: 'Query Time',
              size: 'Size',
              hitRate: 'Hit Rate',
              memory: 'Memory',
              keys: 'Keys',
              used: 'Used',
              available: 'Available',
              iops: 'IOPS'
            };
            return labels[key] || key;
          },

          formatMetricValue(key, value) {
            return value;
          },

          formatTimeAgo(date) {
            const seconds = Math.floor((new Date() - date) / 1000);
            const intervals = {
              year: 31536000,
              month: 2592000,
              week: 604800,
              day: 86400,
              hour: 3600,
              minute: 60
            };

            for (const [unit, secondsInUnit] of Object.entries(intervals)) {
              const interval = Math.floor(seconds / secondsInUnit);
              if (interval >= 1) {
                return `${interval} ${unit}${interval > 1 ? 's' : ''} ago`;
              }
            }
            return 'just now';
          },

          dismissAlert(alertId) {
            this.recentAlerts = this.recentAlerts.filter(a => a.id !== alertId);
          },

          generateTimeLabels(hours) {
            const labels = [];
            for (let i = hours - 1; i >= 0; i--) {
              labels.push(`${i}h`);
            }
            return labels;
          },

          generateRandomData(points, min, max) {
            return Array.from({ length: points }, () => 
              Math.floor(Math.random() * (max - min + 1)) + min
            );
          }
        }
      }
    }
  ]
};