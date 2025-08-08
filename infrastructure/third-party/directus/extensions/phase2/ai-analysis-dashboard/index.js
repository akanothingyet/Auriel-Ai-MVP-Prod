/**
 * AI Analysis Dashboard Module for Directus
 * Provides comprehensive view of AI analysis results across all 52 intelligence systems
 */

export default {
  id: 'auriel-ai-dashboard',
  name: 'AI Analysis Dashboard',
  icon: 'dashboard',
  routes: [
    {
      path: '',
      component: {
        template: `
          <div class="auriel-ai-dashboard">
            <v-sheet class="dashboard-header">
              <h1 class="display-1">AI Analysis Dashboard</h1>
              <p class="subtitle-1">Real-time insights from Auriel AI's 52 intelligence systems</p>
            </v-sheet>
            
            <v-container fluid>
              <!-- Overview Cards -->
              <v-row>
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">Videos Analyzed</div>
                      <div class="stat-value">{{ stats.totalVideos }}</div>
                      <div class="stat-change">
                        <v-icon small :color="stats.videosTrend > 0 ? 'success' : 'error'">
                          {{ stats.videosTrend > 0 ? 'trending_up' : 'trending_down' }}
                        </v-icon>
                        {{ Math.abs(stats.videosTrend) }}% this week
                      </div>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">Patterns Detected</div>
                      <div class="stat-value">{{ stats.patternsDetected }}</div>
                      <div class="stat-subtitle">
                        {{ stats.uniquePatterns }} unique patterns
                      </div>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">Avg Viral Score</div>
                      <div class="stat-value">{{ stats.avgViralScore.toFixed(2) }}</div>
                      <v-progress-linear
                        :value="stats.avgViralScore * 100"
                        :color="getViralScoreColor(stats.avgViralScore)"
                        height="8"
                        rounded
                      ></v-progress-linear>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">AI Models Active</div>
                      <div class="stat-value">{{ stats.activeModels }} / 52</div>
                      <v-chip small :color="stats.systemHealth > 0.9 ? 'success' : 'warning'">
                        {{ (stats.systemHealth * 100).toFixed(0) }}% Healthy
                      </v-chip>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Pattern Performance Chart -->
              <v-row class="mt-4">
                <v-col cols="12" md="8">
                  <v-card>
                    <v-card-title>
                      Pattern Performance
                      <v-spacer></v-spacer>
                      <v-btn-toggle v-model="patternTimeframe" mandatory dense>
                        <v-btn value="day">Day</v-btn>
                        <v-btn value="week">Week</v-btn>
                        <v-btn value="month">Month</v-btn>
                      </v-btn-toggle>
                    </v-card-title>
                    <v-card-text>
                      <canvas ref="patternChart" height="300"></canvas>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" md="4">
                  <v-card>
                    <v-card-title>Top Performing Patterns</v-card-title>
                    <v-card-text>
                      <v-list dense>
                        <v-list-item 
                          v-for="pattern in topPatterns" 
                          :key="pattern.id"
                          @click="viewPattern(pattern)"
                        >
                          <v-list-item-avatar>
                            <v-chip small :color="getPatternColor(pattern.success_rate)">
                              {{ pattern.usage_count }}
                            </v-chip>
                          </v-list-item-avatar>
                          <v-list-item-content>
                            <v-list-item-title>{{ pattern.pattern_name }}</v-list-item-title>
                            <v-list-item-subtitle>
                              Success: {{ (pattern.success_rate * 100).toFixed(1) }}%
                            </v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                      </v-list>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Intelligence Systems Status -->
              <v-row class="mt-4">
                <v-col cols="12">
                  <v-card>
                    <v-card-title>
                      Intelligence Systems Status
                      <v-spacer></v-spacer>
                      <v-text-field
                        v-model="systemSearch"
                        append-icon="search"
                        label="Search systems"
                        single-line
                        hide-details
                        dense
                        style="max-width: 300px"
                      ></v-text-field>
                    </v-card-title>
                    <v-card-text>
                      <v-data-table
                        :headers="systemHeaders"
                        :items="filteredSystems"
                        :search="systemSearch"
                        dense
                      >
                        <template v-slot:item.status="{ item }">
                          <v-chip 
                            small 
                            :color="getStatusColor(item.status)"
                            text-color="white"
                          >
                            {{ item.status }}
                          </v-chip>
                        </template>
                        
                        <template v-slot:item.performance="{ item }">
                          <v-sparkline
                            :value="item.performance_history"
                            :line-width="2"
                            :padding="8"
                            :stroke-linecap="'round'"
                            :gradient="['#f72047', '#ffd200', '#1feaea']"
                            :auto-draw="true"
                            :show-labels="false"
                            height="40"
                          ></v-sparkline>
                        </template>
                        
                        <template v-slot:item.actions="{ item }">
                          <v-btn icon small @click="viewSystemDetails(item)">
                            <v-icon small>visibility</v-icon>
                          </v-btn>
                          <v-btn icon small @click="restartSystem(item)" :disabled="item.status === 'active'">
                            <v-icon small>refresh</v-icon>
                          </v-btn>
                        </template>
                      </v-data-table>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Recent Analysis Results -->
              <v-row class="mt-4">
                <v-col cols="12">
                  <v-card>
                    <v-card-title>Recent Analysis Results</v-card-title>
                    <v-card-text>
                      <v-timeline dense>
                        <v-timeline-item
                          v-for="analysis in recentAnalyses"
                          :key="analysis.id"
                          :color="getAnalysisColor(analysis.confidence_score)"
                          small
                        >
                          <template v-slot:opposite>
                            <span class="text-caption">{{ formatTime(analysis.created_at) }}</span>
                          </template>
                          
                          <v-card class="elevation-2">
                            <v-card-title class="text-h6">
                              {{ analysis.analysis_type }}
                              <v-chip small class="ml-2">
                                {{ (analysis.confidence_score * 100).toFixed(0) }}%
                              </v-chip>
                            </v-card-title>
                            <v-card-text>
                              <div>Video: {{ analysis.video_project.title }}</div>
                              <div>Processing Time: {{ analysis.processing_time_ms }}ms</div>
                              <v-chip-group v-if="analysis.detected_patterns">
                                <v-chip 
                                  v-for="pattern in analysis.detected_patterns.slice(0, 3)" 
                                  :key="pattern"
                                  small
                                  outlined
                                >
                                  {{ pattern }}
                                </v-chip>
                                <v-chip v-if="analysis.detected_patterns.length > 3" small>
                                  +{{ analysis.detected_patterns.length - 3 }} more
                                </v-chip>
                              </v-chip-group>
                            </v-card-text>
                          </v-card>
                        </v-timeline-item>
                      </v-timeline>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
            </v-container>
            
            <!-- System Details Dialog -->
            <v-dialog v-model="systemDialog" max-width="800">
              <v-card v-if="selectedSystem">
                <v-card-title>
                  {{ selectedSystem.name }}
                  <v-spacer></v-spacer>
                  <v-btn icon @click="systemDialog = false">
                    <v-icon>close</v-icon>
                  </v-btn>
                </v-card-title>
                <v-card-text>
                  <v-row>
                    <v-col cols="12" sm="6">
                      <div class="text-overline">Model Information</div>
                      <v-list dense>
                        <v-list-item>
                          <v-list-item-content>
                            <v-list-item-title>Version</v-list-item-title>
                            <v-list-item-subtitle>{{ selectedSystem.version }}</v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                        <v-list-item>
                          <v-list-item-content>
                            <v-list-item-title>Architecture</v-list-item-title>
                            <v-list-item-subtitle>{{ selectedSystem.architecture }}</v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                      </v-list>
                    </v-col>
                    <v-col cols="12" sm="6">
                      <div class="text-overline">Performance Metrics</div>
                      <v-list dense>
                        <v-list-item>
                          <v-list-item-content>
                            <v-list-item-title>Accuracy</v-list-item-title>
                            <v-list-item-subtitle>
                              <v-progress-linear 
                                :value="selectedSystem.accuracy * 100" 
                                color="success"
                              ></v-progress-linear>
                            </v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                        <v-list-item>
                          <v-list-item-content>
                            <v-list-item-title>Latency</v-list-item-title>
                            <v-list-item-subtitle>{{ selectedSystem.avg_latency }}ms</v-list-item-subtitle>
                          </v-list-item-content>
                        </v-list-item>
                      </v-list>
                    </v-col>
                  </v-row>
                </v-card-text>
              </v-card>
            </v-dialog>
          </div>
        `,
        
        data() {
          return {
            stats: {
              totalVideos: 0,
              videosTrend: 0,
              patternsDetected: 0,
              uniquePatterns: 0,
              avgViralScore: 0,
              activeModels: 0,
              systemHealth: 0
            },
            patternTimeframe: 'week',
            topPatterns: [],
            intelligenceSystems: [],
            systemSearch: '',
            systemHeaders: [
              { text: 'System', value: 'name' },
              { text: 'Status', value: 'status' },
              { text: 'Version', value: 'version' },
              { text: 'Accuracy', value: 'accuracy' },
              { text: 'Performance', value: 'performance' },
              { text: 'Actions', value: 'actions', sortable: false }
            ],
            recentAnalyses: [],
            systemDialog: false,
            selectedSystem: null,
            refreshInterval: null
          };
        },
        
        computed: {
          filteredSystems() {
            return this.intelligenceSystems;
          }
        },
        
        async mounted() {
          await this.loadDashboardData();
          this.initializeCharts();
          this.startAutoRefresh();
        },
        
        beforeDestroy() {
          if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
          }
        },
        
        methods: {
          async loadDashboardData() {
            try {
              // Load statistics
              await this.loadStats();
              await this.loadTopPatterns();
              await this.loadIntelligenceSystems();
              await this.loadRecentAnalyses();
            } catch (error) {
              console.error('Failed to load dashboard data:', error);
              this.$notify({
                title: 'Error',
                text: 'Failed to load dashboard data',
                type: 'error'
              });
            }
          },
          
          async loadStats() {
            // Load video stats
            const videoStats = await this.$api.get('/items/video_projects', {
              params: {
                aggregate: {
                  count: 'id'
                }
              }
            });
            
            // Load pattern stats
            const patternStats = await this.$api.get('/items/pattern_detections', {
              params: {
                aggregate: {
                  count: 'id',
                  countDistinct: 'pattern_id'
                }
              }
            });
            
            // Load viral score average
            const viralStats = await this.$api.get('/items/generated_clips', {
              params: {
                aggregate: {
                  avg: 'viral_score'
                }
              }
            });
            
            // Load active models
            const modelStats = await this.$api.get('/items/ml_models', {
              params: {
                filter: {
                  status: { _eq: 'production' },
                  is_active: { _eq: true }
                },
                aggregate: {
                  count: 'id'
                }
              }
            });
            
            this.stats = {
              totalVideos: videoStats.data.data[0]?.count?.id || 0,
              videosTrend: 12.5, // Calculate from historical data
              patternsDetected: patternStats.data.data[0]?.count?.id || 0,
              uniquePatterns: patternStats.data.data[0]?.countDistinct?.pattern_id || 0,
              avgViralScore: viralStats.data.data[0]?.avg?.viral_score || 0,
              activeModels: modelStats.data.data[0]?.count?.id || 0,
              systemHealth: 0.94 // Calculate from health metrics
            };
          },
          
          async loadTopPatterns() {
            const response = await this.$api.get('/items/pattern_library', {
              params: {
                filter: {
                  is_active: { _eq: true }
                },
                sort: '-success_rate',
                limit: 5
              }
            });
            this.topPatterns = response.data.data || [];
          },
          
          async loadIntelligenceSystems() {
            const response = await this.$api.get('/items/ml_models', {
              params: {
                filter: {
                  is_active: { _eq: true }
                },
                fields: '*,versions.*'
              }
            });
            
            this.intelligenceSystems = (response.data.data || []).map(model => ({
              id: model.id,
              name: model.model_name,
              status: model.status === 'production' ? 'active' : model.status,
              version: model.version,
              accuracy: 0.92, // From performance metrics
              avg_latency: 45, // From performance metrics
              architecture: model.architecture,
              performance_history: [85, 88, 92, 89, 91, 93, 92] // Mock data
            }));
          },
          
          async loadRecentAnalyses() {
            const response = await this.$api.get('/items/ai_analysis', {
              params: {
                sort: '-created_at',
                limit: 5,
                fields: '*,video_project.title'
              }
            });
            this.recentAnalyses = response.data.data || [];
          },
          
          initializeCharts() {
            this.drawPatternChart();
          },
          
          drawPatternChart() {
            const ctx = this.$refs.patternChart?.getContext('2d');
            if (!ctx) return;
            
            // Mock chart implementation
            // In production, use Chart.js or similar
          },
          
          startAutoRefresh() {
            this.refreshInterval = setInterval(() => {
              this.loadDashboardData();
            }, 30000); // Refresh every 30 seconds
          },
          
          getViralScoreColor(score) {
            if (score >= 0.8) return 'success';
            if (score >= 0.6) return 'warning';
            return 'error';
          },
          
          getPatternColor(successRate) {
            if (successRate >= 0.8) return 'success';
            if (successRate >= 0.6) return 'primary';
            return 'warning';
          },
          
          getStatusColor(status) {
            const colors = {
              active: 'success',
              production: 'success',
              staging: 'info',
              testing: 'warning',
              development: 'grey',
              error: 'error'
            };
            return colors[status] || 'grey';
          },
          
          getAnalysisColor(confidence) {
            if (confidence >= 0.9) return 'success';
            if (confidence >= 0.7) return 'primary';
            if (confidence >= 0.5) return 'warning';
            return 'error';
          },
          
          formatTime(timestamp) {
            const date = new Date(timestamp);
            const now = new Date();
            const diff = now - date;
            
            if (diff < 60000) return 'Just now';
            if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
            if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
            return date.toLocaleDateString();
          },
          
          viewPattern(pattern) {
            this.$router.push(`/admin/content/pattern_library/${pattern.id}`);
          },
          
          viewSystemDetails(system) {
            this.selectedSystem = system;
            this.systemDialog = true;
          },
          
          async restartSystem(system) {
            try {
              // Implement system restart logic
              this.$notify({
                title: 'System Restart',
                text: `Restarting ${system.name}...`,
                type: 'info'
              });
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to restart system',
                type: 'error'
              });
            }
          }
        }
      }
    }
  ]
};