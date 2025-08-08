/**
 * Real-time Monitoring Module for Directus
 * Provides live updates on video processing pipeline status
 */

export default {
  id: 'auriel-realtime-monitoring',
  name: 'Real-time Monitoring',
  icon: 'speed',
  routes: [
    {
      path: '',
      component: {
        template: `
          <div class="realtime-monitoring">
            <v-sheet class="monitoring-header">
              <h1 class="display-1">Real-time Processing Monitor</h1>
              <p class="subtitle-1">Live updates from the Auriel AI video processing pipeline</p>
              <v-chip 
                :color="connectionStatus === 'connected' ? 'success' : 'error'" 
                small
                class="ml-4"
              >
                <v-icon small left>{{ connectionStatus === 'connected' ? 'wifi' : 'wifi_off' }}</v-icon>
                {{ connectionStatus === 'connected' ? 'Connected' : 'Disconnected' }}
              </v-chip>
            </v-sheet>
            
            <v-container fluid>
              <!-- Processing Queue Overview -->
              <v-row>
                <v-col cols="12" md="8">
                  <v-card>
                    <v-card-title>
                      Processing Queue
                      <v-spacer></v-spacer>
                      <v-btn icon small @click="refreshQueue">
                        <v-icon>refresh</v-icon>
                      </v-btn>
                    </v-card-title>
                    <v-card-text>
                      <v-data-table
                        :headers="queueHeaders"
                        :items="processingQueue"
                        :item-class="getRowClass"
                        dense
                      >
                        <template v-slot:item.status="{ item }">
                          <v-chip 
                            :color="getStatusColor(item.status)" 
                            small
                            text-color="white"
                          >
                            <v-icon small left v-if="item.status === 'processing'">
                              <v-progress-circular
                                indeterminate
                                size="12"
                                width="2"
                                color="white"
                              ></v-progress-circular>
                            </v-icon>
                            {{ item.status }}
                          </v-chip>
                        </template>
                        
                        <template v-slot:item.progress="{ item }">
                          <v-progress-linear
                            :value="item.progress"
                            :color="item.status === 'processing' ? 'primary' : 'grey'"
                            height="20"
                            rounded
                          >
                            <template v-slot:default="{ value }">
                              <strong>{{ Math.ceil(value) }}%</strong>
                            </template>
                          </v-progress-linear>
                        </template>
                        
                        <template v-slot:item.actions="{ item }">
                          <v-btn 
                            icon 
                            small 
                            @click="viewDetails(item)"
                            :disabled="item.status === 'queued'"
                          >
                            <v-icon small>visibility</v-icon>
                          </v-btn>
                          <v-btn 
                            icon 
                            small 
                            @click="cancelJob(item)"
                            :disabled="item.status !== 'processing'"
                          >
                            <v-icon small>cancel</v-icon>
                          </v-btn>
                        </template>
                      </v-data-table>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <!-- System Metrics -->
                <v-col cols="12" md="4">
                  <v-card>
                    <v-card-title>System Metrics</v-card-title>
                    <v-card-text>
                      <v-list dense>
                        <v-list-item>
                          <v-list-item-icon>
                            <v-icon>memory</v-icon>
                          </v-list-item-icon>
                          <v-list-item-content>
                            <v-list-item-title>CPU Usage</v-list-item-title>
                            <v-progress-linear
                              :value="systemMetrics.cpu"
                              :color="getMetricColor(systemMetrics.cpu)"
                              height="25"
                              rounded
                            >
                              <template v-slot:default="{ value }">
                                <strong>{{ value }}%</strong>
                              </template>
                            </v-progress-linear>
                          </v-list-item-content>
                        </v-list-item>
                        
                        <v-list-item>
                          <v-list-item-icon>
                            <v-icon>storage</v-icon>
                          </v-list-item-icon>
                          <v-list-item-content>
                            <v-list-item-title>Memory Usage</v-list-item-title>
                            <v-progress-linear
                              :value="systemMetrics.memory"
                              :color="getMetricColor(systemMetrics.memory)"
                              height="25"
                              rounded
                            >
                              <template v-slot:default="{ value }">
                                <strong>{{ value }}%</strong>
                              </template>
                            </v-progress-linear>
                          </v-list-item-content>
                        </v-list-item>
                        
                        <v-list-item>
                          <v-list-item-icon>
                            <v-icon>speed</v-icon>
                          </v-list-item-icon>
                          <v-list-item-content>
                            <v-list-item-title>GPU Usage</v-list-item-title>
                            <v-progress-linear
                              :value="systemMetrics.gpu"
                              :color="getMetricColor(systemMetrics.gpu)"
                              height="25"
                              rounded
                            >
                              <template v-slot:default="{ value }">
                                <strong>{{ value }}%</strong>
                              </template>
                            </v-progress-linear>
                          </v-list-item-content>
                        </v-list-item>
                        
                        <v-list-item>
                          <v-list-item-icon>
                            <v-icon>timer</v-icon>
                          </v-list-item-icon>
                          <v-list-item-content>
                            <v-list-item-title>Queue Size</v-list-item-title>
                            <v-list-item-subtitle>
                              {{ systemMetrics.queueSize }} jobs waiting
                            </v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                        
                        <v-list-item>
                          <v-list-item-icon>
                            <v-icon>trending_up</v-icon>
                          </v-list-item-icon>
                          <v-list-item-content>
                            <v-list-item-title>Avg Processing Time</v-list-item-title>
                            <v-list-item-subtitle>
                              {{ formatDuration(systemMetrics.avgProcessingTime) }}
                            </v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                      </v-list>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Live Activity Feed -->
              <v-row class="mt-4">
                <v-col cols="12">
                  <v-card>
                    <v-card-title>
                      Live Activity Feed
                      <v-spacer></v-spacer>
                      <v-switch
                        v-model="autoScroll"
                        label="Auto-scroll"
                        dense
                      ></v-switch>
                    </v-card-title>
                    <v-card-text>
                      <v-virtual-scroll
                        :items="activityFeed"
                        :height="400"
                        item-height="60"
                        ref="activityScroll"
                      >
                        <template v-slot:default="{ item }">
                          <v-list-item :key="item.id">
                            <v-list-item-avatar>
                              <v-icon 
                                :color="getActivityColor(item.type)"
                                size="28"
                              >
                                {{ getActivityIcon(item.type) }}
                              </v-icon>
                            </v-list-item-avatar>
                            <v-list-item-content>
                              <v-list-item-title>{{ item.message }}</v-list-item-title>
                              <v-list-item-subtitle>
                                {{ formatTimestamp(item.timestamp) }}
                                <span v-if="item.metadata" class="ml-2">
                                  • {{ item.metadata }}
                                </span>
                              </v-list-item-subtitle>
                            </v-list-item-content>
                          </v-list-item>
                        </template>
                      </v-virtual-scroll>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Processing Details Dialog -->
              <v-dialog v-model="detailsDialog" max-width="800">
                <v-card v-if="selectedJob">
                  <v-card-title>
                    Processing Details: {{ selectedJob.title }}
                    <v-spacer></v-spacer>
                    <v-btn icon @click="detailsDialog = false">
                      <v-icon>close</v-icon>
                    </v-btn>
                  </v-card-title>
                  <v-card-text>
                    <v-tabs v-model="detailsTab">
                      <v-tab>Overview</v-tab>
                      <v-tab>AI Analysis</v-tab>
                      <v-tab>Logs</v-tab>
                    </v-tabs>
                    
                    <v-tabs-items v-model="detailsTab">
                      <v-tab-item>
                        <v-list dense class="mt-4">
                          <v-list-item>
                            <v-list-item-content>
                              <v-list-item-title>Status</v-list-item-title>
                              <v-list-item-subtitle>{{ selectedJob.status }}</v-list-item-subtitle>
                            </v-list-item-content>
                          </v-list-item>
                          <v-list-item>
                            <v-list-item-content>
                              <v-list-item-title>Started</v-list-item-title>
                              <v-list-item-subtitle>{{ formatTimestamp(selectedJob.started_at) }}</v-list-item-subtitle>
                            </v-list-item-content>
                          </v-list-item>
                          <v-list-item>
                            <v-list-item-content>
                              <v-list-item-title>Duration</v-list-item-title>
                              <v-list-item-subtitle>{{ formatDuration(selectedJob.duration) }}</v-list-item-subtitle>
                            </v-list-item-content>
                          </v-list-item>
                          <v-list-item>
                            <v-list-item-content>
                              <v-list-item-title>File Size</v-list-item-title>
                              <v-list-item-subtitle>{{ formatBytes(selectedJob.file_size) }}</v-list-item-subtitle>
                            </v-list-item-content>
                          </v-list-item>
                        </v-list>
                      </v-tab-item>
                      
                      <v-tab-item>
                        <div class="mt-4">
                          <h4>Active AI Models</h4>
                          <v-chip-group>
                            <v-chip 
                              v-for="model in selectedJob.ai_models" 
                              :key="model"
                              small
                              outlined
                            >
                              {{ model }}
                            </v-chip>
                          </v-chip-group>
                          
                          <h4 class="mt-4">Analysis Progress</h4>
                          <v-list dense>
                            <v-list-item v-for="analysis in selectedJob.analysis_steps" :key="analysis.name">
                              <v-list-item-icon>
                                <v-icon :color="analysis.completed ? 'success' : 'grey'">
                                  {{ analysis.completed ? 'check_circle' : 'radio_button_unchecked' }}
                                </v-icon>
                              </v-list-item-icon>
                              <v-list-item-content>
                                <v-list-item-title>{{ analysis.name }}</v-list-item-title>
                                <v-list-item-subtitle>{{ analysis.status }}</v-list-item-subtitle>
                              </v-list-item-content>
                            </v-list-item>
                          </v-list>
                        </div>
                      </v-tab-item>
                      
                      <v-tab-item>
                        <v-sheet 
                          class="mt-4 pa-3" 
                          color="grey darken-3" 
                          dark 
                          rounded
                          style="font-family: monospace; font-size: 12px; max-height: 400px; overflow-y: auto;"
                        >
                          <div v-for="log in selectedJob.logs" :key="log.id">
                            <span :style="{ color: getLogColor(log.level) }">
                              [{{ formatLogTime(log.timestamp) }}] {{ log.level }}: {{ log.message }}
                            </span>
                          </div>
                        </v-sheet>
                      </v-tab-item>
                    </v-tabs-items>
                  </v-card-text>
                </v-card>
              </v-dialog>
            </v-container>
          </div>
        `,
        
        data() {
          return {
            connectionStatus: 'disconnected',
            ws: null,
            processingQueue: [],
            queueHeaders: [
              { text: 'Title', value: 'title' },
              { text: 'User', value: 'user_name' },
              { text: 'Status', value: 'status' },
              { text: 'Progress', value: 'progress' },
              { text: 'Duration', value: 'duration' },
              { text: 'Actions', value: 'actions', sortable: false }
            ],
            systemMetrics: {
              cpu: 0,
              memory: 0,
              gpu: 0,
              queueSize: 0,
              avgProcessingTime: 0
            },
            activityFeed: [],
            autoScroll: true,
            detailsDialog: false,
            selectedJob: null,
            detailsTab: 0,
            refreshInterval: null
          };
        },
        
        async mounted() {
          await this.initializeWebSocket();
          await this.loadInitialData();
          this.startMetricsPolling();
        },
        
        beforeDestroy() {
          if (this.ws) {
            this.ws.close();
          }
          if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
          }
        },
        
        methods: {
          async initializeWebSocket() {
            try {
              // For now, we'll use polling instead of WebSocket
              // In production, this would connect to a WebSocket server
              this.connectionStatus = 'connected';
              this.simulateRealtimeUpdates();
            } catch (error) {
              console.error('Failed to initialize WebSocket:', error);
              this.connectionStatus = 'disconnected';
            }
          },
          
          async loadInitialData() {
            try {
              // Load current processing queue
              const response = await this.$api.get('/items/processing_jobs', {
                params: {
                  filter: {
                    status: { _in: ['queued', 'processing', 'analyzing'] }
                  },
                  sort: '-created_at',
                  fields: '*,video_project.*'
                }
              });
              
              this.processingQueue = (response.data.data || []).map(job => ({
                id: job.id,
                title: job.video_project?.title || 'Untitled',
                user_name: job.video_project?.user_created || 'Unknown',
                status: job.status,
                progress: this.calculateProgress(job),
                duration: job.started_at ? Date.now() - new Date(job.started_at).getTime() : 0,
                started_at: job.started_at,
                file_size: job.video_project?.file_size || 0,
                ai_models: job.ai_models || [],
                analysis_steps: this.getAnalysisSteps(job),
                logs: []
              }));
              
              // Load recent activity
              await this.loadRecentActivity();
            } catch (error) {
              console.error('Failed to load initial data:', error);
            }
          },
          
          async loadRecentActivity() {
            try {
              const response = await this.$api.get('/items/system_activity_logs', {
                params: {
                  sort: '-created_at',
                  limit: 50
                }
              });
              
              this.activityFeed = (response.data.data || []).map(activity => ({
                id: activity.id,
                type: activity.activity_type,
                message: activity.message,
                timestamp: activity.created_at,
                metadata: activity.metadata
              }));
            } catch (error) {
              console.error('Failed to load activity:', error);
            }
          },
          
          startMetricsPolling() {
            this.updateSystemMetrics();
            this.refreshInterval = setInterval(() => {
              this.updateSystemMetrics();
              this.updateProcessingQueue();
            }, 5000); // Poll every 5 seconds
          },
          
          async updateSystemMetrics() {
            // In production, this would fetch from a metrics endpoint
            // For now, simulate metrics
            this.systemMetrics = {
              cpu: Math.floor(Math.random() * 30 + 40),
              memory: Math.floor(Math.random() * 20 + 60),
              gpu: Math.floor(Math.random() * 40 + 30),
              queueSize: this.processingQueue.filter(j => j.status === 'queued').length,
              avgProcessingTime: 180000 // 3 minutes
            };
          },
          
          async updateProcessingQueue() {
            // Update progress for processing jobs
            this.processingQueue = this.processingQueue.map(job => {
              if (job.status === 'processing' && job.progress < 100) {
                job.progress = Math.min(job.progress + Math.random() * 5, 100);
                job.duration = Date.now() - new Date(job.started_at).getTime();
              }
              return job;
            });
          },
          
          simulateRealtimeUpdates() {
            // Simulate real-time updates for demo
            setInterval(() => {
              if (Math.random() > 0.7) {
                const newActivity = {
                  id: Date.now(),
                  type: ['upload', 'processing', 'completed', 'error'][Math.floor(Math.random() * 4)],
                  message: this.generateActivityMessage(),
                  timestamp: new Date().toISOString(),
                  metadata: null
                };
                
                this.activityFeed.unshift(newActivity);
                if (this.activityFeed.length > 100) {
                  this.activityFeed.pop();
                }
                
                if (this.autoScroll && this.$refs.activityScroll) {
                  this.$nextTick(() => {
                    this.$refs.activityScroll.scrollToIndex(0);
                  });
                }
              }
            }, 3000);
          },
          
          generateActivityMessage() {
            const messages = [
              'New video uploaded for processing',
              'AI analysis completed for clip',
              'Pattern detection finished',
              'Video processing started',
              'Transcription completed',
              'Face emotion analysis done',
              'Viral score calculated',
              'Processing job queued'
            ];
            return messages[Math.floor(Math.random() * messages.length)];
          },
          
          calculateProgress(job) {
            if (job.status === 'queued') return 0;
            if (job.status === 'completed') return 100;
            if (job.status === 'processing') return Math.floor(Math.random() * 60 + 20);
            return 50;
          },
          
          getAnalysisSteps(job) {
            return [
              { name: 'Video Ingestion', completed: true, status: 'Complete' },
              { name: 'Scene Detection', completed: true, status: 'Complete' },
              { name: 'Audio Analysis', completed: job.progress > 30, status: job.progress > 30 ? 'Complete' : 'Processing' },
              { name: 'Face Detection', completed: job.progress > 50, status: job.progress > 50 ? 'Complete' : 'Pending' },
              { name: 'Pattern Recognition', completed: job.progress > 70, status: job.progress > 70 ? 'Complete' : 'Pending' },
              { name: 'Viral Score Calculation', completed: job.progress > 90, status: job.progress > 90 ? 'Complete' : 'Pending' }
            ];
          },
          
          getStatusColor(status) {
            const colors = {
              queued: 'grey',
              processing: 'primary',
              analyzing: 'info',
              completed: 'success',
              error: 'error',
              cancelled: 'warning'
            };
            return colors[status] || 'grey';
          },
          
          getMetricColor(value) {
            if (value > 80) return 'error';
            if (value > 60) return 'warning';
            return 'success';
          },
          
          getActivityIcon(type) {
            const icons = {
              upload: 'cloud_upload',
              processing: 'settings',
              completed: 'check_circle',
              error: 'error',
              pattern: 'pattern',
              analysis: 'analytics'
            };
            return icons[type] || 'info';
          },
          
          getActivityColor(type) {
            const colors = {
              upload: 'primary',
              processing: 'info',
              completed: 'success',
              error: 'error',
              pattern: 'purple',
              analysis: 'blue'
            };
            return colors[type] || 'grey';
          },
          
          getLogColor(level) {
            const colors = {
              ERROR: '#ff5252',
              WARN: '#ffc107',
              INFO: '#2196f3',
              DEBUG: '#9e9e9e'
            };
            return colors[level] || '#ffffff';
          },
          
          getRowClass(item) {
            if (item.status === 'error') return 'error--text';
            if (item.status === 'processing') return 'primary--text';
            return '';
          },
          
          formatTimestamp(timestamp) {
            if (!timestamp) return 'N/A';
            const date = new Date(timestamp);
            const now = new Date();
            const diff = now - date;
            
            if (diff < 60000) return 'Just now';
            if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
            if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
            return date.toLocaleString();
          },
          
          formatLogTime(timestamp) {
            const date = new Date(timestamp);
            return date.toTimeString().split(' ')[0];
          },
          
          formatDuration(ms) {
            if (!ms) return '0s';
            const seconds = Math.floor(ms / 1000);
            const minutes = Math.floor(seconds / 60);
            const hours = Math.floor(minutes / 60);
            
            if (hours > 0) {
              return `${hours}h ${minutes % 60}m`;
            }
            if (minutes > 0) {
              return `${minutes}m ${seconds % 60}s`;
            }
            return `${seconds}s`;
          },
          
          formatBytes(bytes) {
            if (!bytes) return '0 Bytes';
            const k = 1024;
            const sizes = ['Bytes', 'KB', 'MB', 'GB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
          },
          
          async refreshQueue() {
            await this.loadInitialData();
            this.$notify({
              title: 'Queue Refreshed',
              type: 'success'
            });
          },
          
          viewDetails(job) {
            this.selectedJob = job;
            this.detailsDialog = true;
            this.loadJobLogs(job.id);
          },
          
          async loadJobLogs(jobId) {
            // In production, fetch actual logs from API
            this.selectedJob.logs = [
              { id: 1, timestamp: new Date(), level: 'INFO', message: 'Processing started' },
              { id: 2, timestamp: new Date(), level: 'INFO', message: 'Video loaded successfully' },
              { id: 3, timestamp: new Date(), level: 'DEBUG', message: 'Frame extraction: 1500/3000' },
              { id: 4, timestamp: new Date(), level: 'INFO', message: 'Scene detection completed' },
              { id: 5, timestamp: new Date(), level: 'WARN', message: 'GPU memory usage high (85%)' }
            ];
          },
          
          async cancelJob(job) {
            try {
              const confirm = await this.$dialog.confirm({
                title: 'Cancel Processing',
                text: `Are you sure you want to cancel processing for "${job.title}"?`,
                actions: {
                  false: 'No',
                  true: 'Yes, Cancel'
                }
              });
              
              if (confirm) {
                await this.$api.patch(`/items/processing_jobs/${job.id}`, {
                  status: 'cancelled'
                });
                
                job.status = 'cancelled';
                
                this.$notify({
                  title: 'Job Cancelled',
                  text: `Processing cancelled for "${job.title}"`,
                  type: 'warning'
                });
              }
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to cancel job',
                type: 'error'
              });
            }
          }
        }
      }
    }
  ]
};