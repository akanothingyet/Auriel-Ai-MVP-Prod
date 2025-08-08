/**
 * Processing Jobs Module for Directus
 * Manages video processing queue, job monitoring, and batch operations
 */

export default {
  id: 'auriel-processing-jobs',
  name: 'Processing Jobs',
  icon: 'queue_play_next',
  routes: [
    {
      path: '',
      component: {
        template: `
          <div class="processing-jobs">
            <v-sheet class="jobs-header">
              <v-row align="center">
                <v-col>
                  <h1 class="display-1">Processing Jobs</h1>
                  <p class="subtitle-1">Monitor and manage video processing queue</p>
                </v-col>
                <v-col cols="auto">
                  <v-btn color="primary" @click="showBatchDialog = true">
                    <v-icon left>playlist_add</v-icon>
                    Batch Process
                  </v-btn>
                </v-col>
              </v-row>
            </v-sheet>
            
            <v-container fluid>
              <!-- Queue Overview -->
              <v-row>
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">
                        <v-icon small color="grey">hourglass_empty</v-icon>
                        Queued
                      </div>
                      <div class="stat-value">{{ stats.queued }}</div>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">
                        <v-icon small color="primary">play_circle</v-icon>
                        Processing
                      </div>
                      <div class="stat-value">{{ stats.processing }}</div>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">
                        <v-icon small color="success">check_circle</v-icon>
                        Completed
                      </div>
                      <div class="stat-value">{{ stats.completed }}</div>
                    </v-card-text>
                  </v-card>
                </v-col>
                
                <v-col cols="12" sm="6" md="3">
                  <v-card class="stat-card">
                    <v-card-text>
                      <div class="stat-title">
                        <v-icon small color="error">error</v-icon>
                        Failed
                      </div>
                      <div class="stat-value">{{ stats.failed }}</div>
                    </v-card-text>
                  </v-card>
                </v-col>
              </v-row>
              
              <!-- Filters and Search -->
              <v-card class="mt-4 mb-4">
                <v-card-text>
                  <v-row>
                    <v-col cols="12" md="3">
                      <v-text-field
                        v-model="filters.search"
                        prepend-icon="search"
                        label="Search jobs"
                        clearable
                      />
                    </v-col>
                    <v-col cols="12" md="2">
                      <v-select
                        v-model="filters.status"
                        :items="statusOptions"
                        label="Status"
                        clearable
                      />
                    </v-col>
                    <v-col cols="12" md="2">
                      <v-select
                        v-model="filters.priority"
                        :items="priorityOptions"
                        label="Priority"
                        clearable
                      />
                    </v-col>
                    <v-col cols="12" md="2">
                      <v-select
                        v-model="filters.jobType"
                        :items="jobTypeOptions"
                        label="Job Type"
                        clearable
                      />
                    </v-col>
                    <v-col cols="12" md="3">
                      <v-menu
                        v-model="dateMenu"
                        :close-on-content-click="false"
                        transition="scale-transition"
                        offset-y
                        min-width="290px"
                      >
                        <template v-slot:activator="{ on, attrs }">
                          <v-text-field
                            v-model="dateRangeText"
                            label="Date Range"
                            prepend-icon="event"
                            readonly
                            v-bind="attrs"
                            v-on="on"
                            clearable
                            @click:clear="clearDateRange"
                          />
                        </template>
                        <v-date-picker
                          v-model="filters.dateRange"
                          range
                          @change="dateMenu = false"
                        />
                      </v-menu>
                    </v-col>
                  </v-row>
                </v-card-text>
              </v-card>
              
              <!-- Jobs Table -->
              <v-card>
                <v-data-table
                  :headers="headers"
                  :items="filteredJobs"
                  :loading="loading"
                  :options.sync="tableOptions"
                  :server-items-length="totalJobs"
                  class="jobs-table"
                  show-select
                  v-model="selectedJobs"
                >
                  <!-- Status Column -->
                  <template v-slot:item.status="{ item }">
                    <v-chip 
                      :color="getStatusColor(item.status)"
                      small
                      text-color="white"
                    >
                      <v-icon left x-small>{{ getStatusIcon(item.status) }}</v-icon>
                      {{ item.status }}
                    </v-chip>
                  </template>
                  
                  <!-- Priority Column -->
                  <template v-slot:item.priority="{ item }">
                    <v-chip 
                      :color="getPriorityColor(item.priority)"
                      small
                      outlined
                    >
                      {{ item.priority }}
                    </v-chip>
                  </template>
                  
                  <!-- Progress Column -->
                  <template v-slot:item.progress_percentage="{ item }">
                    <v-progress-linear
                      :value="item.progress_percentage"
                      height="20"
                      :color="getProgressColor(item.status)"
                    >
                      <template v-slot:default="{ value }">
                        <strong>{{ Math.ceil(value) }}%</strong>
                      </template>
                    </v-progress-linear>
                  </template>
                  
                  <!-- Video Title Column -->
                  <template v-slot:item.video_project.title="{ item }">
                    <div class="d-flex align-center">
                      <v-avatar size="32" class="mr-2">
                        <v-img :src="getVideoThumbnail(item.video_project)" />
                      </v-avatar>
                      <div>
                        <div class="font-weight-medium">{{ item.video_project.title }}</div>
                        <div class="text-caption">{{ formatDuration(item.video_project.duration_ms) }}</div>
                      </div>
                    </div>
                  </template>
                  
                  <!-- Processing Time Column -->
                  <template v-slot:item.processing_time="{ item }">
                    {{ getProcessingTime(item) }}
                  </template>
                  
                  <!-- Actions Column -->
                  <template v-slot:item.actions="{ item }">
                    <v-btn 
                      icon 
                      small 
                      @click="viewJobDetails(item)"
                      title="View Details"
                    >
                      <v-icon small>visibility</v-icon>
                    </v-btn>
                    <v-btn 
                      icon 
                      small 
                      @click="retryJob(item)"
                      :disabled="!canRetry(item)"
                      title="Retry Job"
                    >
                      <v-icon small>refresh</v-icon>
                    </v-btn>
                    <v-btn 
                      icon 
                      small 
                      @click="cancelJob(item)"
                      :disabled="!canCancel(item)"
                      title="Cancel Job"
                    >
                      <v-icon small>cancel</v-icon>
                    </v-btn>
                  </template>
                </v-data-table>
                
                <!-- Bulk Actions -->
                <v-toolbar v-if="selectedJobs.length > 0" dense color="grey lighten-4">
                  <v-toolbar-title class="text-body-2">
                    {{ selectedJobs.length }} selected
                  </v-toolbar-title>
                  <v-spacer></v-spacer>
                  <v-btn text small @click="bulkRetry" :disabled="!canBulkRetry">
                    <v-icon left small>refresh</v-icon>
                    Retry
                  </v-btn>
                  <v-btn text small @click="bulkCancel" :disabled="!canBulkCancel">
                    <v-icon left small>cancel</v-icon>
                    Cancel
                  </v-btn>
                  <v-btn text small @click="bulkDelete" color="error">
                    <v-icon left small>delete</v-icon>
                    Delete
                  </v-btn>
                </v-toolbar>
              </v-card>
              
              <!-- Job Details Dialog -->
              <v-dialog v-model="showDetailsDialog" max-width="800">
                <v-card v-if="selectedJob">
                  <v-card-title>
                    Job Details
                    <v-spacer></v-spacer>
                    <v-btn icon @click="showDetailsDialog = false">
                      <v-icon>close</v-icon>
                    </v-btn>
                  </v-card-title>
                  
                  <v-card-text>
                    <v-row>
                      <v-col cols="12" md="6">
                        <v-simple-table dense>
                          <tbody>
                            <tr>
                              <td class="font-weight-bold">Job ID</td>
                              <td>{{ selectedJob.id }}</td>
                            </tr>
                            <tr>
                              <td class="font-weight-bold">Type</td>
                              <td>{{ selectedJob.job_type }}</td>
                            </tr>
                            <tr>
                              <td class="font-weight-bold">Status</td>
                              <td>
                                <v-chip 
                                  :color="getStatusColor(selectedJob.status)"
                                  small
                                  text-color="white"
                                >
                                  {{ selectedJob.status }}
                                </v-chip>
                              </td>
                            </tr>
                            <tr>
                              <td class="font-weight-bold">Priority</td>
                              <td>{{ selectedJob.priority }}</td>
                            </tr>
                            <tr>
                              <td class="font-weight-bold">Created</td>
                              <td>{{ formatDateTime(selectedJob.created_at) }}</td>
                            </tr>
                            <tr>
                              <td class="font-weight-bold">Started</td>
                              <td>{{ formatDateTime(selectedJob.started_at) || '-' }}</td>
                            </tr>
                            <tr>
                              <td class="font-weight-bold">Completed</td>
                              <td>{{ formatDateTime(selectedJob.completed_at) || '-' }}</td>
                            </tr>
                          </tbody>
                        </v-simple-table>
                      </v-col>
                      
                      <v-col cols="12" md="6">
                        <h4 class="mb-2">Configuration</h4>
                        <v-treeview
                          :items="getConfigTree(selectedJob.configuration)"
                          dense
                          rounded
                          hoverable
                        />
                      </v-col>
                    </v-row>
                    
                    <v-row v-if="selectedJob.error_message" class="mt-4">
                      <v-col cols="12">
                        <v-alert type="error" outlined>
                          <h4>Error Details</h4>
                          <pre class="mt-2">{{ selectedJob.error_message }}</pre>
                        </v-alert>
                      </v-col>
                    </v-row>
                    
                    <v-row class="mt-4">
                      <v-col cols="12">
                        <h4 class="mb-2">Processing Log</h4>
                        <v-timeline dense>
                          <v-timeline-item
                            v-for="(log, index) in jobLogs"
                            :key="index"
                            :color="log.level === 'error' ? 'error' : 'primary'"
                            small
                          >
                            <template v-slot:opposite>
                              <span class="text-caption">{{ formatTime(log.timestamp) }}</span>
                            </template>
                            <div>
                              <div class="font-weight-bold">{{ log.message }}</div>
                              <div class="text-caption" v-if="log.details">{{ log.details }}</div>
                            </div>
                          </v-timeline-item>
                        </v-timeline>
                      </v-col>
                    </v-row>
                  </v-card-text>
                  
                  <v-card-actions>
                    <v-spacer></v-spacer>
                    <v-btn 
                      text 
                      color="primary" 
                      @click="retryJob(selectedJob)"
                      :disabled="!canRetry(selectedJob)"
                    >
                      Retry Job
                    </v-btn>
                  </v-card-actions>
                </v-card>
              </v-dialog>
              
              <!-- Batch Process Dialog -->
              <v-dialog v-model="showBatchDialog" max-width="600">
                <v-card>
                  <v-card-title>
                    Batch Process Videos
                  </v-card-title>
                  
                  <v-card-text>
                    <v-form ref="batchForm">
                      <v-row>
                        <v-col cols="12">
                          <v-autocomplete
                            v-model="batchForm.videos"
                            :items="availableVideos"
                            :loading="loadingVideos"
                            item-text="title"
                            item-value="id"
                            label="Select Videos"
                            multiple
                            chips
                            small-chips
                            deletable-chips
                            :rules="[v => v.length > 0 || 'Select at least one video']"
                          >
                            <template v-slot:selection="{ item, index }">
                              <v-chip v-if="index < 3" small>
                                {{ item.title }}
                              </v-chip>
                              <span v-if="index === 3" class="text-caption">
                                (+{{ batchForm.videos.length - 3 }} more)
                              </span>
                            </template>
                          </v-autocomplete>
                        </v-col>
                      </v-row>
                      
                      <v-row>
                        <v-col cols="12">
                          <div class="text-subtitle-2 mb-2">Processing Options</div>
                          <v-checkbox
                            v-model="batchForm.sceneDetection"
                            label="Scene Detection"
                            hide-details
                          />
                          <v-checkbox
                            v-model="batchForm.patternRecognition"
                            label="Pattern Recognition"
                            hide-details
                          />
                          <v-checkbox
                            v-model="batchForm.audioAnalysis"
                            label="Audio Analysis"
                            hide-details
                          />
                          <v-checkbox
                            v-model="batchForm.contentModeration"
                            label="Content Moderation"
                            hide-details
                          />
                        </v-col>
                      </v-row>
                      
                      <v-row>
                        <v-col cols="12" sm="6">
                          <v-select
                            v-model="batchForm.priority"
                            :items="priorityOptions"
                            label="Priority"
                          />
                        </v-col>
                        <v-col cols="12" sm="6">
                          <v-text-field
                            v-model.number="batchForm.maxClips"
                            label="Max Clips per Video"
                            type="number"
                            min="1"
                            max="50"
                          />
                        </v-col>
                      </v-row>
                    </v-form>
                  </v-card-text>
                  
                  <v-card-actions>
                    <v-spacer></v-spacer>
                    <v-btn text @click="showBatchDialog = false">Cancel</v-btn>
                    <v-btn color="primary" @click="startBatchProcess">
                      Start Processing
                    </v-btn>
                  </v-card-actions>
                </v-card>
              </v-dialog>
            </v-container>
          </div>
        `,
        
        data() {
          return {
            jobs: [],
            selectedJobs: [],
            loading: false,
            totalJobs: 0,
            stats: {
              queued: 0,
              processing: 0,
              completed: 0,
              failed: 0
            },
            filters: {
              search: '',
              status: null,
              priority: null,
              jobType: null,
              dateRange: []
            },
            tableOptions: {
              page: 1,
              itemsPerPage: 10,
              sortBy: ['created_at'],
              sortDesc: [true]
            },
            headers: [
              { text: 'Video', value: 'video_project.title', width: '25%' },
              { text: 'Type', value: 'job_type', width: '10%' },
              { text: 'Status', value: 'status', width: '10%' },
              { text: 'Priority', value: 'priority', width: '10%' },
              { text: 'Progress', value: 'progress_percentage', width: '15%' },
              { text: 'Processing Time', value: 'processing_time', width: '15%' },
              { text: 'Created', value: 'created_at', width: '10%' },
              { text: 'Actions', value: 'actions', sortable: false, width: '10%' }
            ],
            statusOptions: [
              { text: 'Queued', value: 'queued' },
              { text: 'Processing', value: 'processing' },
              { text: 'Completed', value: 'completed' },
              { text: 'Failed', value: 'failed' },
              { text: 'Cancelled', value: 'cancelled' }
            ],
            priorityOptions: [
              { text: 'Low', value: 'low' },
              { text: 'Normal', value: 'normal' },
              { text: 'High', value: 'high' }
            ],
            jobTypeOptions: [
              { text: 'AI Processing', value: 'ai_processing' },
              { text: 'Video Upload', value: 'upload' },
              { text: 'Clip Generation', value: 'clip_generation' },
              { text: 'Export', value: 'export' }
            ],
            showDetailsDialog: false,
            selectedJob: null,
            jobLogs: [],
            showBatchDialog: false,
            batchForm: {
              videos: [],
              sceneDetection: true,
              patternRecognition: true,
              audioAnalysis: true,
              contentModeration: true,
              priority: 'normal',
              maxClips: 10
            },
            availableVideos: [],
            loadingVideos: false,
            dateMenu: false,
            refreshInterval: null
          };
        },
        
        computed: {
          filteredJobs() {
            return this.jobs;
          },
          
          dateRangeText() {
            if (this.filters.dateRange.length === 0) return '';
            if (this.filters.dateRange.length === 1) return this.filters.dateRange[0];
            return `${this.filters.dateRange[0]} - ${this.filters.dateRange[1]}`;
          },
          
          canBulkRetry() {
            return this.selectedJobs.some(j => this.canRetry(j));
          },
          
          canBulkCancel() {
            return this.selectedJobs.some(j => this.canCancel(j));
          }
        },
        
        watch: {
          tableOptions: {
            handler() {
              this.loadJobs();
            },
            deep: true
          },
          filters: {
            handler() {
              this.loadJobs();
            },
            deep: true
          }
        },
        
        async mounted() {
          await this.loadJobs();
          await this.loadStats();
          await this.loadAvailableVideos();
          this.startAutoRefresh();
        },
        
        beforeDestroy() {
          if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
          }
        },
        
        methods: {
          async loadJobs() {
            this.loading = true;
            try {
              const params = {
                fields: '*,video_project.*,user.*',
                limit: this.tableOptions.itemsPerPage,
                offset: (this.tableOptions.page - 1) * this.tableOptions.itemsPerPage,
                sort: this.tableOptions.sortBy.map((field, i) => 
                  (this.tableOptions.sortDesc[i] ? '-' : '') + field
                ).join(','),
                filter: {}
              };
              
              // Apply filters
              if (this.filters.search) {
                params.filter['video_project.title'] = { _contains: this.filters.search };
              }
              if (this.filters.status) {
                params.filter.status = { _eq: this.filters.status };
              }
              if (this.filters.priority) {
                params.filter.priority = { _eq: this.filters.priority };
              }
              if (this.filters.jobType) {
                params.filter.job_type = { _eq: this.filters.jobType };
              }
              if (this.filters.dateRange.length === 2) {
                params.filter.created_at = {
                  _between: [this.filters.dateRange[0], this.filters.dateRange[1]]
                };
              }
              
              const response = await this.$api.get('/items/processing_jobs', { params });
              
              this.jobs = response.data.data || [];
              this.totalJobs = response.data.meta?.filter_count || 0;
            } catch (error) {
              console.error('Failed to load jobs:', error);
              this.$notify({
                title: 'Error',
                text: 'Failed to load processing jobs',
                type: 'error'
              });
            } finally {
              this.loading = false;
            }
          },
          
          async loadStats() {
            try {
              const response = await this.$api.get('/items/processing_jobs', {
                params: {
                  aggregate: {
                    count: 'id'
                  },
                  groupBy: ['status']
                }
              });
              
              const statsByStatus = {};
              response.data.data.forEach(item => {
                statsByStatus[item.status] = item.count.id;
              });
              
              this.stats = {
                queued: statsByStatus.queued || 0,
                processing: statsByStatus.processing || 0,
                completed: statsByStatus.completed || 0,
                failed: statsByStatus.failed || 0
              };
            } catch (error) {
              console.error('Failed to load stats:', error);
            }
          },
          
          async loadAvailableVideos() {
            this.loadingVideos = true;
            try {
              const response = await this.$api.get('/items/video_projects', {
                params: {
                  fields: 'id,title',
                  filter: {
                    status: { _neq: 'deleted' }
                  },
                  limit: -1
                }
              });
              
              this.availableVideos = response.data.data || [];
            } catch (error) {
              console.error('Failed to load videos:', error);
            } finally {
              this.loadingVideos = false;
            }
          },
          
          async viewJobDetails(job) {
            this.selectedJob = job;
            this.showDetailsDialog = true;
            await this.loadJobLogs(job.id);
          },
          
          async loadJobLogs(jobId) {
            // Mock logs - would load from actual log storage
            this.jobLogs = [
              {
                timestamp: new Date(),
                level: 'info',
                message: 'Job created',
                details: 'Processing job queued for video analysis'
              },
              {
                timestamp: new Date(Date.now() - 60000),
                level: 'info',
                message: 'Processing started',
                details: 'AI analysis initiated'
              },
              {
                timestamp: new Date(Date.now() - 30000),
                level: 'info',
                message: 'Scene detection completed',
                details: '24 scenes detected'
              }
            ];
          },
          
          async retryJob(job) {
            try {
              await this.$api.patch(`/items/processing_jobs/${job.id}`, {
                status: 'queued',
                error_message: null,
                progress_percentage: 0
              });
              
              this.$notify({
                title: 'Success',
                text: 'Job queued for retry',
                type: 'success'
              });
              
              await this.loadJobs();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to retry job',
                type: 'error'
              });
            }
          },
          
          async cancelJob(job) {
            try {
              await this.$api.patch(`/items/processing_jobs/${job.id}`, {
                status: 'cancelled'
              });
              
              this.$notify({
                title: 'Success',
                text: 'Job cancelled',
                type: 'success'
              });
              
              await this.loadJobs();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to cancel job',
                type: 'error'
              });
            }
          },
          
          async startBatchProcess() {
            if (!this.$refs.batchForm.validate()) return;
            
            try {
              const processingTypes = [];
              if (this.batchForm.sceneDetection) processingTypes.push('scene_detection');
              if (this.batchForm.patternRecognition) processingTypes.push('pattern_recognition');
              if (this.batchForm.audioAnalysis) processingTypes.push('audio_analysis');
              if (this.batchForm.contentModeration) processingTypes.push('content_moderation');
              
              // Create jobs for each selected video
              const promises = this.batchForm.videos.map(videoId =>
                this.$api.post('/items/processing_jobs', {
                  video_project_id: videoId,
                  job_type: 'ai_processing',
                  priority: this.batchForm.priority,
                  status: 'queued',
                  configuration: {
                    processing_types: processingTypes,
                    max_clips: this.batchForm.maxClips
                  }
                })
              );
              
              await Promise.all(promises);
              
              this.$notify({
                title: 'Success',
                text: `${this.batchForm.videos.length} jobs queued successfully`,
                type: 'success'
              });
              
              this.showBatchDialog = false;
              this.resetBatchForm();
              await this.loadJobs();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to create batch jobs',
                type: 'error'
              });
            }
          },
          
          resetBatchForm() {
            this.batchForm = {
              videos: [],
              sceneDetection: true,
              patternRecognition: true,
              audioAnalysis: true,
              contentModeration: true,
              priority: 'normal',
              maxClips: 10
            };
            if (this.$refs.batchForm) {
              this.$refs.batchForm.resetValidation();
            }
          },
          
          async bulkRetry() {
            const retryableJobs = this.selectedJobs.filter(j => this.canRetry(j));
            
            try {
              await Promise.all(
                retryableJobs.map(job => this.retryJob(job))
              );
              
              this.selectedJobs = [];
              await this.loadJobs();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to retry some jobs',
                type: 'error'
              });
            }
          },
          
          async bulkCancel() {
            const cancellableJobs = this.selectedJobs.filter(j => this.canCancel(j));
            
            try {
              await Promise.all(
                cancellableJobs.map(job => this.cancelJob(job))
              );
              
              this.selectedJobs = [];
              await this.loadJobs();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to cancel some jobs',
                type: 'error'
              });
            }
          },
          
          async bulkDelete() {
            if (!confirm(`Delete ${this.selectedJobs.length} jobs?`)) return;
            
            try {
              await Promise.all(
                this.selectedJobs.map(job =>
                  this.$api.delete(`/items/processing_jobs/${job.id}`)
                )
              );
              
              this.$notify({
                title: 'Success',
                text: `${this.selectedJobs.length} jobs deleted`,
                type: 'success'
              });
              
              this.selectedJobs = [];
              await this.loadJobs();
            } catch (error) {
              this.$notify({
                title: 'Error',
                text: 'Failed to delete some jobs',
                type: 'error'
              });
            }
          },
          
          startAutoRefresh() {
            this.refreshInterval = setInterval(() => {
              this.loadJobs();
              this.loadStats();
            }, 10000); // Refresh every 10 seconds
          },
          
          canRetry(job) {
            return ['failed', 'cancelled'].includes(job.status);
          },
          
          canCancel(job) {
            return ['queued', 'processing'].includes(job.status);
          },
          
          getStatusColor(status) {
            const colors = {
              queued: 'grey',
              processing: 'primary',
              completed: 'success',
              failed: 'error',
              cancelled: 'warning'
            };
            return colors[status] || 'grey';
          },
          
          getStatusIcon(status) {
            const icons = {
              queued: 'hourglass_empty',
              processing: 'play_circle',
              completed: 'check_circle',
              failed: 'error',
              cancelled: 'cancel'
            };
            return icons[status] || 'help';
          },
          
          getPriorityColor(priority) {
            const colors = {
              low: 'grey',
              normal: 'primary',
              high: 'error'
            };
            return colors[priority] || 'grey';
          },
          
          getProgressColor(status) {
            if (status === 'completed') return 'success';
            if (status === 'failed') return 'error';
            if (status === 'processing') return 'primary';
            return 'grey';
          },
          
          getVideoThumbnail(video) {
            return video.thumbnail_file ? 
              `/assets/${video.thumbnail_file}` : 
              '/img/video-placeholder.png';
          },
          
          getProcessingTime(job) {
            if (!job.started_at) return '-';
            
            const start = new Date(job.started_at);
            const end = job.completed_at ? new Date(job.completed_at) : new Date();
            const diff = end - start;
            
            const hours = Math.floor(diff / 3600000);
            const minutes = Math.floor((diff % 3600000) / 60000);
            const seconds = Math.floor((diff % 60000) / 1000);
            
            if (hours > 0) {
              return `${hours}h ${minutes}m`;
            } else if (minutes > 0) {
              return `${minutes}m ${seconds}s`;
            }
            return `${seconds}s`;
          },
          
          getConfigTree(config) {
            if (!config) return [];
            
            return Object.entries(config).map(([key, value]) => ({
              name: key,
              children: typeof value === 'object' && value !== null ?
                this.getConfigTree(value) : [{
                  name: String(value)
                }]
            }));
          },
          
          formatDateTime(date) {
            if (!date) return null;
            return new Date(date).toLocaleString();
          },
          
          formatTime(date) {
            if (!date) return null;
            return new Date(date).toLocaleTimeString();
          },
          
          formatDuration(ms) {
            const seconds = Math.floor(ms / 1000);
            const minutes = Math.floor(seconds / 60);
            const hours = Math.floor(minutes / 60);
            
            if (hours > 0) {
              return `${hours}:${(minutes % 60).toString().padStart(2, '0')}:${(seconds % 60).toString().padStart(2, '0')}`;
            }
            return `${minutes}:${(seconds % 60).toString().padStart(2, '0')}`;
          },
          
          clearDateRange() {
            this.filters.dateRange = [];
          }
        }
      }
    }
  ]
};