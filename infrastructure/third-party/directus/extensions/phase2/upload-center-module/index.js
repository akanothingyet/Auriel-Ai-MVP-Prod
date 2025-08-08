/**
 * Upload Center Module for Auriel AI
 * Comprehensive video upload interface with drag-and-drop, batch upload, and AI analysis
 */

export default {
  id: 'auriel-upload-center',
  name: 'Upload Center',
  icon: 'file_upload',
  routes: [
    {
      path: '',
      component: {
        template: `
          <div class="upload-center">
            <v-sheet class="upload-header">
              <v-row align="center">
                <v-col>
                  <h1 class="display-1">Upload Center</h1>
                  <p class="subtitle-1">Upload videos for AI-powered processing and optimization</p>
                </v-col>
                <v-col cols="auto">
                  <v-chip color="primary" text-color="white">
                    <v-icon left>storage</v-icon>
                    {{ formatBytes(storageUsed) }} / {{ formatBytes(storageLimit) }}
                  </v-chip>
                </v-col>
              </v-row>
            </v-sheet>

            <v-container fluid>
              <!-- Upload Tabs -->
              <v-tabs v-model="activeTab" color="primary">
                <v-tab>
                  <v-icon left>upload_file</v-icon>
                  Single Upload
                </v-tab>
                <v-tab>
                  <v-icon left>queue</v-icon>
                  Batch Upload
                </v-tab>
                <v-tab>
                  <v-icon left>link</v-icon>
                  URL Import
                </v-tab>
                <v-tab>
                  <v-icon left>history</v-icon>
                  Recent Uploads
                </v-tab>
              </v-tabs>

              <v-tabs-items v-model="activeTab">
                <!-- Single Upload Tab -->
                <v-tab-item>
                  <v-card class="mt-4">
                    <v-card-text>
                      <div 
                        class="upload-dropzone"
                        :class="{ 
                          'dragging': isDragging,
                          'has-file': selectedFile !== null
                        }"
                        @drop="handleDrop"
                        @dragover.prevent="isDragging = true"
                        @dragleave="isDragging = false"
                        @click="$refs.fileInput.click()"
                      >
                        <input
                          ref="fileInput"
                          type="file"
                          accept="video/*"
                          style="display: none"
                          @change="handleFileSelect"
                        />
                        
                        <div v-if="!selectedFile" class="upload-content">
                          <v-icon size="80" color="primary">cloud_upload</v-icon>
                          <h2 class="mt-4">Drag & Drop Video Here</h2>
                          <p class="text--secondary">or click to browse files</p>
                          <v-chip-group class="mt-4">
                            <v-chip small>MP4</v-chip>
                            <v-chip small>MOV</v-chip>
                            <v-chip small>AVI</v-chip>
                            <v-chip small>MKV</v-chip>
                            <v-chip small>WebM</v-chip>
                          </v-chip-group>
                          <p class="text-caption mt-2">Maximum file size: 5GB</p>
                        </div>
                        
                        <div v-else class="file-preview">
                          <video 
                            v-if="videoPreviewUrl"
                            :src="videoPreviewUrl"
                            controls
                            style="max-width: 100%; max-height: 300px;"
                            @loadedmetadata="extractVideoMetadata"
                          />
                          <div class="file-info mt-3">
                            <h3>{{ selectedFile.name }}</h3>
                            <p>{{ formatBytes(selectedFile.size) }}</p>
                          </div>
                        </div>
                      </div>

                      <!-- Upload Options -->
                      <div v-if="selectedFile" class="upload-options mt-4">
                        <v-row>
                          <v-col cols="12" md="6">
                            <v-text-field
                              v-model="uploadData.title"
                              label="Video Title"
                              required
                              :rules="[v => !!v || 'Title is required']"
                            />
                          </v-col>
                          <v-col cols="12" md="6">
                            <v-select
                              v-model="uploadData.priority"
                              :items="priorityOptions"
                              label="Processing Priority"
                            />
                          </v-col>
                        </v-row>
                        
                        <v-row>
                          <v-col cols="12">
                            <v-textarea
                              v-model="uploadData.description"
                              label="Description (optional)"
                              rows="2"
                            />
                          </v-col>
                        </v-row>

                        <v-row>
                          <v-col cols="12">
                            <p class="subtitle-2 mb-2">Target Platforms</p>
                            <v-chip-group
                              v-model="uploadData.platforms"
                              multiple
                              active-class="primary--text"
                            >
                              <v-chip
                                v-for="platform in platforms"
                                :key="platform.id"
                                :value="platform.id"
                                filter
                              >
                                <v-icon left small>{{ platform.icon }}</v-icon>
                                {{ platform.name }}
                              </v-chip>
                            </v-chip-group>
                          </v-col>
                        </v-row>

                        <v-row>
                          <v-col cols="12">
                            <p class="subtitle-2 mb-2">AI Analysis Options</p>
                            <v-checkbox
                              v-model="uploadData.aiOptions.autoClip"
                              label="Auto-generate clips"
                              hide-details
                            />
                            <v-checkbox
                              v-model="uploadData.aiOptions.faceDetection"
                              label="Enable face detection"
                              hide-details
                            />
                            <v-checkbox
                              v-model="uploadData.aiOptions.transcription"
                              label="Generate transcription"
                              hide-details
                            />
                            <v-checkbox
                              v-model="uploadData.aiOptions.patternAnalysis"
                              label="Analyze viral patterns"
                              hide-details
                            />
                          </v-col>
                        </v-row>
                      </div>
                    </v-card-text>
                    
                    <v-card-actions v-if="selectedFile">
                      <v-spacer />
                      <v-btn text @click="clearSelection">Clear</v-btn>
                      <v-btn 
                        color="primary" 
                        @click="startUpload"
                        :loading="isUploading"
                      >
                        <v-icon left>cloud_upload</v-icon>
                        Start Upload
                      </v-btn>
                    </v-card-actions>
                  </v-card>

                  <!-- Upload Progress -->
                  <v-card v-if="isUploading" class="mt-4">
                    <v-card-title>Upload Progress</v-card-title>
                    <v-card-text>
                      <v-progress-linear
                        :value="uploadProgress"
                        height="30"
                        color="primary"
                        striped
                      >
                        <template v-slot:default>
                          <strong>{{ uploadProgress }}%</strong>
                        </template>
                      </v-progress-linear>
                      <div class="mt-3 d-flex justify-space-between">
                        <span>{{ uploadSpeed }}</span>
                        <span>{{ uploadTimeRemaining }}</span>
                      </div>
                    </v-card-text>
                  </v-card>
                </v-tab-item>

                <!-- Enhanced Batch Upload Tab -->
                <v-tab-item>
                  <v-card class="mt-4">
                    <v-card-text>
                      <div 
                        class="batch-dropzone enhanced"
                        :class="{ 
                          'dragging': isBatchDragging,
                          'has-files': batchQueue.length > 0
                        }"
                        @drop="handleBatchDrop"
                        @dragover.prevent="isBatchDragging = true"
                        @dragleave="isBatchDragging = false"
                      >
                        <div v-if="batchQueue.length === 0" class="batch-empty-state">
                          <v-icon size="80" color="primary">video_library</v-icon>
                          <h2 class="mt-4">Drop Multiple Videos Here</h2>
                          <p class="text--secondary">Upload and process multiple videos simultaneously</p>
                          <v-btn color="primary" class="mt-3" @click="$refs.batchInput.click()">
                            <v-icon left>add</v-icon>
                            Select Multiple Videos
                          </v-btn>
                          <input
                            ref="batchInput"
                            type="file"
                            accept="video/*"
                            multiple
                            style="display: none"
                            @change="handleBatchSelect"
                          />
                          <div class="mt-4">
                            <v-chip-group class="justify-center">
                              <v-chip small color="info">
                                <v-icon left small>timer</v-icon>
                                Concurrent Processing
                              </v-chip>
                              <v-chip small color="success">
                                <v-icon left small>smart_toy</v-icon>
                                AI-Powered Analysis
                              </v-chip>
                              <v-chip small color="primary">
                                <v-icon left small>download</v-icon>
                                Batch Export
                              </v-chip>
                            </v-chip-group>
                          </div>
                        </div>
                        
                        <div v-else class="batch-active-state">
                          <v-row>
                            <v-col cols="12" md="8">
                              <h3>Batch Queue ({{ batchQueue.length }} videos)</h3>
                              <p class="text--secondary">Total size: {{ getTotalBatchSize() }}</p>
                            </v-col>
                            <v-col cols="12" md="4" class="text-right">
                              <v-btn 
                                color="primary" 
                                outlined 
                                small
                                @click="$refs.batchInput.click()"
                              >
                                <v-icon left small>add</v-icon>
                                Add More
                              </v-btn>
                              <v-btn 
                                color="error" 
                                outlined 
                                small 
                                class="ml-2"
                                @click="clearBatchQueue"
                              >
                                <v-icon left small>clear_all</v-icon>
                                Clear All
                              </v-btn>
                            </v-col>
                          </v-row>
                        </div>
                      </div>

                      <!-- Batch Queue -->
                      <div v-if="batchQueue.length > 0" class="batch-queue mt-4">
                        <h3 class="mb-3">Batch Queue ({{ batchQueue.length }} videos)</h3>
                        <v-data-table
                          :headers="enhancedBatchHeaders"
                          :items="batchQueue"
                          :items-per-page="10"
                          class="batch-table"
                        >
                          <template v-slot:item.thumbnail="{ item }">
                            <div class="video-thumbnail">
                              <v-img
                                v-if="item.thumbnail"
                                :src="item.thumbnail"
                                width="80"
                                height="45"
                                class="rounded"
                              >
                                <template v-slot:placeholder>
                                  <v-icon color="grey lighten-2">movie</v-icon>
                                </template>
                              </v-img>
                              <v-icon v-else size="40" color="grey lighten-2">movie</v-icon>
                            </div>
                          </template>
                          <template v-slot:item.name="{ item }">
                            <div class="video-info">
                              <div class="font-weight-medium">{{ item.name }}</div>
                              <div class="text-caption text--secondary">
                                {{ item.duration || 'Loading duration...' }}
                              </div>
                            </div>
                          </template>
                          <template v-slot:item.size="{ item }">
                            <v-chip small outlined>
                              {{ formatBytes(item.size) }}
                            </v-chip>
                          </template>
                          <template v-slot:item.status="{ item }">
                            <v-chip :color="getStatusColor(item.status)" small>
                              <v-icon left small v-if="item.status === 'processing'">autorenew</v-icon>
                              <v-icon left small v-if="item.status === 'completed'">check_circle</v-icon>
                              <v-icon left small v-if="item.status === 'failed'">error</v-icon>
                              {{ item.status }}
                            </v-chip>
                          </template>
                          <template v-slot:item.progress="{ item }">
                            <div v-if="item.status === 'processing'" class="progress-container">
                              <v-progress-linear
                                :value="item.progress || 0"
                                height="8"
                                rounded
                                color="primary"
                              />
                              <span class="text-caption">{{ item.progress || 0 }}%</span>
                            </div>
                            <div v-else-if="item.status === 'completed'" class="text-success">
                              <v-icon small color="success">check_circle</v-icon>
                              Complete
                            </div>
                            <div v-else-if="item.status === 'failed'" class="text-error">
                              <v-icon small color="error">error</v-icon>
                              Failed
                            </div>
                            <div v-else class="text--secondary">
                              Pending
                            </div>
                          </template>
                          <template v-slot:item.actions="{ item }">
                            <v-tooltip bottom>
                              <template v-slot:activator="{ on }">
                                <v-btn 
                                  icon 
                                  small 
                                  @click="viewBatchItemDetails(item)"
                                  v-on="on"
                                  :disabled="item.status === 'pending'"
                                >
                                  <v-icon>visibility</v-icon>
                                </v-btn>
                              </template>
                              <span>View Details</span>
                            </v-tooltip>
                            <v-tooltip bottom>
                              <template v-slot:activator="{ on }">
                                <v-btn 
                                  icon 
                                  small 
                                  @click="removeFromBatch(item.id)"
                                  v-on="on"
                                  :disabled="item.status === 'processing'"
                                >
                                  <v-icon>delete</v-icon>
                                </v-btn>
                              </template>
                              <span>Remove from Batch</span>
                            </v-tooltip>
                          </template>
                        </v-data-table>
                        
                        <!-- Enhanced Batch Settings -->
                        <v-expansion-panels class="mt-4">
                          <v-expansion-panel>
                            <v-expansion-panel-header>
                              <div>
                                <v-icon left>settings</v-icon>
                                Batch Processing Settings
                              </div>
                            </v-expansion-panel-header>
                            <v-expansion-panel-content>
                              <v-row>
                                <v-col cols="12" md="6">
                                  <v-select
                                    v-model="batchSettings.priority"
                                    :items="priorityOptions"
                                    label="Processing Priority"
                                    hint="Higher priority batches process first"
                                    persistent-hint
                                  >
                                    <template v-slot:item="{ item }">
                                      <v-list-item-content>
                                        <v-list-item-title>{{ item.text }}</v-list-item-title>
                                        <v-list-item-subtitle>{{ item.description }}</v-list-item-subtitle>
                                      </v-list-item-content>
                                    </template>
                                  </v-select>
                                </v-col>
                                <v-col cols="12" md="6">
                                  <v-select
                                    v-model="batchSettings.platforms"
                                    :items="platforms"
                                    label="Target Platforms"
                                    multiple
                                    item-text="name"
                                    item-value="id"
                                    hint="Generate clips optimized for selected platforms"
                                    persistent-hint
                                  >
                                    <template v-slot:selection="{ item, index }">
                                      <v-chip v-if="index < 2" small>
                                        <v-icon left small>{{ item.icon }}</v-icon>
                                        {{ item.name }}
                                      </v-chip>
                                      <span v-if="index === 2" class="grey--text text-caption">
                                        (+{{ batchSettings.platforms.length - 2 }} others)
                                      </span>
                                    </template>
                                  </v-select>
                                </v-col>
                              </v-row>
                              
                              <v-row>
                                <v-col cols="12">
                                  <p class="subtitle-2 mb-2">AI Processing Options</p>
                                  <v-row>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.autoClip"
                                        label="Auto-generate clips"
                                        hide-details
                                      />
                                    </v-col>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.faceDetection"
                                        label="Face & emotion analysis"
                                        hide-details
                                      />
                                    </v-col>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.transcription"
                                        label="Generate transcription"
                                        hide-details
                                      />
                                    </v-col>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.patternAnalysis"
                                        label="Viral pattern analysis"
                                        hide-details
                                      />
                                    </v-col>
                                  </v-row>
                                  <v-row>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.audioIntelligence"
                                        label="Audio intelligence"
                                        hide-details
                                      />
                                    </v-col>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.qualityPrediction"
                                        label="Quality prediction"
                                        hide-details
                                      />
                                    </v-col>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.platformOptimization"
                                        label="Platform optimization"
                                        hide-details
                                      />
                                    </v-col>
                                    <v-col cols="12" sm="6" md="3">
                                      <v-checkbox
                                        v-model="batchSettings.aiOptions.viralIntelligence"
                                        label="Viral intelligence"
                                        hide-details
                                      />
                                    </v-col>
                                  </v-row>
                                </v-col>
                              </v-row>
                              
                              <v-row>
                                <v-col cols="12" md="6">
                                  <v-slider
                                    v-model="batchSettings.concurrentLimit"
                                    label="Concurrent Processing"
                                    min="1"
                                    max="5"
                                    step="1"
                                    thumb-label
                                    ticks
                                    hint="Number of videos to process simultaneously"
                                    persistent-hint
                                  />
                                </v-col>
                                <v-col cols="12" md="6">
                                  <v-switch
                                    v-model="batchSettings.enableRealTimeUpdates"
                                    label="Real-time Progress Updates"
                                    hint="Receive live updates during processing"
                                    persistent-hint
                                  />
                                </v-col>
                              </v-row>
                            </v-expansion-panel-content>
                          </v-expansion-panel>
                        </v-expansion-panels>
                        
                        <!-- Enhanced Processing Button -->
                        <div class="mt-4">
                          <v-btn 
                            color="primary" 
                            block 
                            x-large
                            @click="startBatchProcessing"
                            :loading="isBatchProcessing"
                            :disabled="batchQueue.length === 0"
                          >
                            <v-icon left>smart_toy</v-icon>
                            Start AI Processing ({{ batchQueue.length }} videos, {{ getTotalBatchSize() }})
                          </v-btn>
                          
                          <div v-if="batchProcessingStatus.isActive" class="batch-processing-status mt-3">
                            <v-card outlined>
                              <v-card-text>
                                <div class="d-flex align-center mb-2">
                                  <v-icon color="primary" class="mr-2">autorenew</v-icon>
                                  <span class="subtitle-1">Processing {{ batchProcessingStatus.activeCount }} of {{ batchQueue.length }} videos</span>
                                  <v-spacer />
                                  <v-chip small color="info">
                                    {{ Math.round(batchProcessingStatus.overallProgress) }}% Complete
                                  </v-chip>
                                </div>
                                <v-progress-linear
                                  :value="batchProcessingStatus.overallProgress"
                                  height="12"
                                  rounded
                                  color="primary"
                                  striped
                                />
                                <div class="text-caption text--secondary mt-1">
                                  ETA: {{ batchProcessingStatus.estimatedTimeRemaining }} | 
                                  AI Systems: {{ batchProcessingStatus.activeAISystems }}/52 active
                                </div>
                              </v-card-text>
                            </v-card>
                          </div>
                        </div>
                      </div>
                    </v-card-text>
                  </v-card>
                </v-tab-item>

                <!-- URL Import Tab -->
                <v-tab-item>
                  <v-card class="mt-4">
                    <v-card-title>Import from URL</v-card-title>
                    <v-card-text>
                      <v-text-field
                        v-model="urlImport"
                        label="Video URL"
                        placeholder="https://example.com/video.mp4"
                        prepend-icon="link"
                        :rules="[v => isValidUrl(v) || 'Please enter a valid URL']"
                      />
                      <v-alert type="info" text class="mt-3">
                        Supported: Direct video links, YouTube, Vimeo, and other major platforms
                      </v-alert>
                      <v-row class="mt-4">
                        <v-col cols="12" md="6">
                          <v-text-field
                            v-model="urlImportData.title"
                            label="Video Title"
                          />
                        </v-col>
                        <v-col cols="12" md="6">
                          <v-select
                            v-model="urlImportData.priority"
                            :items="priorityOptions"
                            label="Processing Priority"
                          />
                        </v-col>
                      </v-row>
                    </v-card-text>
                    <v-card-actions>
                      <v-spacer />
                      <v-btn 
                        color="primary"
                        @click="importFromUrl"
                        :loading="isImporting"
                        :disabled="!isValidUrl(urlImport)"
                      >
                        <v-icon left>download</v-icon>
                        Import Video
                      </v-btn>
                    </v-card-actions>
                  </v-card>
                </v-tab-item>

                <!-- Recent Uploads Tab -->
                <v-tab-item>
                  <v-card class="mt-4">
                    <v-card-title>
                      Recent Uploads
                      <v-spacer />
                      <v-text-field
                        v-model="recentSearch"
                        append-icon="search"
                        label="Search"
                        single-line
                        hide-details
                      />
                    </v-card-title>
                    <v-card-text>
                      <v-data-table
                        :headers="recentHeaders"
                        :items="recentUploads"
                        :search="recentSearch"
                        :items-per-page="10"
                      >
                        <template v-slot:item.thumbnail="{ item }">
                          <v-img
                            :src="item.thumbnail"
                            width="120"
                            height="68"
                            class="rounded"
                          />
                        </template>
                        <template v-slot:item.uploadedAt="{ item }">
                          {{ formatDate(item.uploadedAt) }}
                        </template>
                        <template v-slot:item.status="{ item }">
                          <v-chip :color="getStatusColor(item.status)" small>
                            {{ item.status }}
                          </v-chip>
                        </template>
                        <template v-slot:item.actions="{ item }">
                          <v-btn icon small @click="viewUpload(item)">
                            <v-icon>visibility</v-icon>
                          </v-btn>
                          <v-btn icon small @click="reprocessUpload(item)">
                            <v-icon>refresh</v-icon>
                          </v-btn>
                        </template>
                      </v-data-table>
                    </v-card-text>
                  </v-card>
                </v-tab-item>
              </v-tabs-items>
            </v-container>
          </div>
        `,

        data() {
          return {
            activeTab: 0,
            isDragging: false,
            isBatchDragging: false,
            selectedFile: null,
            videoPreviewUrl: null,
            isUploading: false,
            uploadProgress: 0,
            uploadSpeed: '0 MB/s',
            uploadTimeRemaining: 'Calculating...',
            storageUsed: 2147483648, // 2GB in bytes
            storageLimit: 10737418240, // 10GB in bytes
            
            uploadData: {
              title: '',
              description: '',
              priority: 'normal',
              platforms: [],
              aiOptions: {
                autoClip: true,
                faceDetection: true,
                transcription: true,
                patternAnalysis: true
              }
            },
            
            // Enhanced Batch Processing
            batchQueue: [],
            batchSettings: {
              priority: 'normal',
              platforms: ['tiktok', 'youtube', 'instagram'], // Default platforms
              concurrentLimit: 3,
              enableRealTimeUpdates: true,
              aiOptions: {
                autoClip: true,
                faceDetection: true,
                transcription: true,
                patternAnalysis: true,
                audioIntelligence: true,
                qualityPrediction: true,
                platformOptimization: true,
                viralIntelligence: true
              }
            },
            isBatchProcessing: false,
            batchProcessingStatus: {
              isActive: false,
              activeCount: 0,
              overallProgress: 0,
              estimatedTimeRemaining: '0m 0s',
              activeAISystems: 0
            },
            
            urlImport: '',
            urlImportData: {
              title: '',
              priority: 'normal'
            },
            isImporting: false,
            
            recentSearch: '',
            recentUploads: [],
            
            // Batch processing tracking
            currentBatchJobId: null,
            batchProgressInterval: null,
            
            priorityOptions: [
              { 
                text: 'Low', 
                value: 'low', 
                description: 'Process when resources are available' 
              },
              { 
                text: 'Normal', 
                value: 'normal', 
                description: 'Standard processing priority' 
              },
              { 
                text: 'High', 
                value: 'high', 
                description: 'Process ahead of normal priority' 
              },
              { 
                text: 'Critical', 
                value: 'critical', 
                description: 'Immediate processing with dedicated resources' 
              }
            ],
            
            platforms: [
              { id: 'tiktok', name: 'TikTok', icon: 'music_note' },
              { id: 'youtube', name: 'YouTube', icon: 'play_circle' },
              { id: 'instagram', name: 'Instagram', icon: 'photo_camera' },
              { id: 'twitter', name: 'Twitter', icon: 'tag' }
            ],
            
            enhancedBatchHeaders: [
              { text: 'Preview', value: 'thumbnail', sortable: false, width: '100px' },
              { text: 'Video', value: 'name', width: '200px' },
              { text: 'Size', value: 'size', width: '100px' },
              { text: 'Status', value: 'status', width: '120px' },
              { text: 'Progress', value: 'progress', sortable: false, width: '150px' },
              { text: 'Actions', value: 'actions', sortable: false, width: '100px' }
            ],
            
            recentHeaders: [
              { text: 'Thumbnail', value: 'thumbnail', sortable: false },
              { text: 'Title', value: 'title' },
              { text: 'Uploaded', value: 'uploadedAt' },
              { text: 'Size', value: 'size' },
              { text: 'Status', value: 'status' },
              { text: 'Actions', value: 'actions', sortable: false }
            ]
          };
        },

        mounted() {
          this.loadRecentUploads();
        },

        methods: {
          handleDrop(e) {
            e.preventDefault();
            this.isDragging = false;
            const files = e.dataTransfer.files;
            if (files.length > 0 && this.isVideoFile(files[0])) {
              this.selectedFile = files[0];
              this.createVideoPreview();
            }
          },

          handleFileSelect(e) {
            const file = e.target.files[0];
            if (file && this.isVideoFile(file)) {
              this.selectedFile = file;
              this.createVideoPreview();
            }
          },

          handleBatchDrop(e) {
            e.preventDefault();
            this.isBatchDragging = false;
            const files = Array.from(e.dataTransfer.files).filter(f => this.isVideoFile(f));
            this.addToBatchQueue(files);
          },

          handleBatchSelect(e) {
            const files = Array.from(e.target.files).filter(f => this.isVideoFile(f));
            this.addToBatchQueue(files);
          },

          addToBatchQueue(files) {
            files.forEach(file => {
              const batchItem = {
                id: Date.now() + Math.random(),
                name: file.name,
                size: file.size,
                file: file,
                status: 'pending',
                duration: 'Loading...',
                progress: 0,
                thumbnail: null,
                processingDetails: {
                  jobId: null,
                  requestId: null,
                  startTime: null,
                  aiSystemsUsed: [],
                  viralScore: null,
                  generatedClips: []
                }
              };
              
              this.batchQueue.push(batchItem);
              
              // Generate thumbnail preview
              this.generateVideoThumbnail(file, batchItem);
              
              // Extract duration
              this.extractVideoDuration(file, batchItem);
            });
          },

          async generateVideoThumbnail(file, batchItem) {
            try {
              const video = document.createElement('video');
              video.src = URL.createObjectURL(file);
              video.currentTime = 1; // Seek to 1 second for thumbnail
              
              video.addEventListener('loadeddata', () => {
                const canvas = document.createElement('canvas');
                canvas.width = 160;
                canvas.height = 90;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
                
                batchItem.thumbnail = canvas.toDataURL('image/jpeg', 0.8);
                URL.revokeObjectURL(video.src);
                this.$forceUpdate();
              });
            } catch (error) {
              console.error('Error generating thumbnail:', error);
            }
          },

          async extractVideoDuration(file, batchItem) {
            try {
              const video = document.createElement('video');
              video.src = URL.createObjectURL(file);
              
              video.addEventListener('loadedmetadata', () => {
                const duration = video.duration;
                const minutes = Math.floor(duration / 60);
                const seconds = Math.floor(duration % 60);
                batchItem.duration = `${minutes}:${seconds.toString().padStart(2, '0')}`;
                
                URL.revokeObjectURL(video.src);
                this.$forceUpdate();
              });
            } catch (error) {
              console.error('Error extracting duration:', error);
              batchItem.duration = 'Unknown';
            }
          },

          createVideoPreview() {
            if (this.selectedFile) {
              this.videoPreviewUrl = URL.createObjectURL(this.selectedFile);
              // Auto-fill title from filename
              this.uploadData.title = this.selectedFile.name.replace(/\.[^/.]+$/, '');
            }
          },

          extractVideoMetadata(e) {
            const video = e.target;
            // Update metadata with video information
            console.log('Video metadata:', {
              duration: video.duration,
              width: video.videoWidth,
              height: video.videoHeight
            });
          },

          async startUpload() {
            this.isUploading = true;
            this.uploadProgress = 0;
            
            // Simulate upload progress
            const interval = setInterval(() => {
              this.uploadProgress += Math.random() * 15;
              if (this.uploadProgress >= 100) {
                this.uploadProgress = 100;
                clearInterval(interval);
                this.completeUpload();
              }
              this.updateUploadStats();
            }, 500);
          },

          updateUploadStats() {
            // Simulate upload speed
            const speed = 2 + Math.random() * 3;
            this.uploadSpeed = `${speed.toFixed(1)} MB/s`;
            
            // Calculate time remaining
            const remaining = (100 - this.uploadProgress) / speed;
            this.uploadTimeRemaining = remaining > 60 
              ? `${Math.floor(remaining / 60)}m ${Math.floor(remaining % 60)}s`
              : `${Math.floor(remaining)}s`;
          },

          completeUpload() {
            this.isUploading = false;
            this.$store.dispatch('notify', {
              title: 'Upload Complete',
              text: `${this.uploadData.title} has been uploaded successfully`,
              type: 'success'
            });
            this.clearSelection();
            this.loadRecentUploads();
          },

          clearSelection() {
            this.selectedFile = null;
            this.videoPreviewUrl = null;
            this.uploadData = {
              title: '',
              description: '',
              priority: 'normal',
              platforms: [],
              aiOptions: {
                autoClip: true,
                faceDetection: true,
                transcription: true,
                patternAnalysis: true
              }
            };
          },

          // Enhanced Batch Processing with AI Integration
          async startBatchProcessing() {
            this.isBatchProcessing = true;
            this.batchProcessingStatus.isActive = true;
            this.batchProcessingStatus.activeCount = Math.min(this.batchSettings.concurrentLimit, this.batchQueue.length);
            
            try {
              // Import batch integration bridge
              const { default: BatchIntegrationBridge } = await import('./batch-integration.js');
              const batchBridge = new BatchIntegrationBridge(this.$api, null);
              
              // Upload files first and prepare video data
              const uploadedVideos = await this.uploadBatchFiles();
              
              // Process through integrated batch system
              const batchResult = await batchBridge.processBatchUpload(
                uploadedVideos, 
                this.batchSettings, 
                this.$store.state.user?.id
              );
              
              if (batchResult.success) {
                // Store batch job ID for monitoring
                this.currentBatchJobId = batchResult.batchJobId;
                
                // Set up progress monitoring
                this.setupBatchProgressMonitoring(batchResult.batchJobId);
                
                this.$store.dispatch('notify', {
                  title: 'Batch Processing Started',
                  text: `AI processing started for ${batchResult.totalVideos} videos`,
                  type: 'success'
                });
                
                // Navigate to batch monitoring after a short delay
                setTimeout(() => {
                  this.navigateToBatchMonitoring(batchResult.batchJobId);
                }, 2000);
                
              } else {
                throw new Error(batchResult.error || 'Batch processing initialization failed');
              }
              
            } catch (error) {
              console.error('Batch processing error:', error);
              this.$store.dispatch('notify', {
                title: 'Batch Processing Error',
                text: error.message,
                type: 'error'
              });
            } finally {
              this.isBatchProcessing = false;
              this.batchProcessingStatus.isActive = false;
            }
          },

          async createBatchJob() {
            // Create batch processing job using existing database schema
            const response = await this.$api.post('/items/batch_processing_jobs', {
              batch_name: `Batch_${new Date().toISOString().slice(0, 19).replace(/[-:]/g, '')}`,
              total_videos: this.batchQueue.length,
              batch_status: 'queued',
              settings: this.batchSettings
            });
            return response.data;
          },

          async uploadBatchFiles() {
            const uploadedVideos = [];
            
            for (let index = 0; index < this.batchQueue.length; index++) {
              const item = this.batchQueue[index];
              
              try {
                item.status = 'uploading';
                
                // Upload to Directus storage (integrates with existing system)
                const formData = new FormData();
                formData.append('file', item.file);
                formData.append('title', item.name);
                formData.append('folder', 'batch_uploads');
                
                const uploadResponse = await this.$api.post('/files', formData, {
                  headers: { 'Content-Type': 'multipart/form-data' },
                  onUploadProgress: (progressEvent) => {
                    item.progress = Math.round((progressEvent.loaded * 100) / progressEvent.total);
                    this.updateBatchProgress();
                  }
                });
                
                // Create video record in videos table
                const videoRecord = await this.$api.post('/items/videos', {
                  title: item.name,
                  file_id: uploadResponse.data.data.id,
                  filename_download: uploadResponse.data.data.filename_download,
                  source_type: 'file_upload',
                  upload_user: this.$store.state.user?.id,
                  processing_status: 'uploaded',
                  file_size: item.file.size,
                  duration_seconds: this.parseDuration(item.duration),
                  created_at: new Date().toISOString()
                });
                
                // Prepare video data for batch processing
                const videoData = {
                  id: videoRecord.data.data.id,
                  file_id: uploadResponse.data.data.id,
                  title: item.name,
                  filename_download: uploadResponse.data.data.filename_download,
                  file_path: `/uploads/${uploadResponse.data.data.filename_download}`,
                  name: item.name,
                  size: item.file.size,
                  duration: item.duration,
                  thumbnail: item.thumbnail,
                  processing_order: index + 1
                };
                
                uploadedVideos.push(videoData);
                
                item.processingDetails.jobId = videoRecord.data.data.id;
                item.status = 'uploaded';
                
              } catch (error) {
                console.error(`Upload failed for ${item.name}:`, error);
                item.status = 'upload_failed';
                throw error;
              }
            }
            
            return uploadedVideos;
          },

          async processBatchConcurrently() {
            const concurrentLimit = this.batchSettings.concurrentLimit;
            const batches = [];
            
            // Split into concurrent batches
            for (let i = 0; i < this.batchQueue.length; i += concurrentLimit) {
              batches.push(this.batchQueue.slice(i, i + concurrentLimit));
            }
            
            // Process each batch concurrently
            for (const batch of batches) {
              const processingPromises = batch.map(item => this.processVideoWithAI(item));
              await Promise.all(processingPromises);
            }
          },

          async processVideoWithAI(item) {
            try {
              item.status = 'processing';
              item.processingDetails.startTime = new Date().toISOString();
              
              // Integrate with existing Supabase Edge Function (process-video)
              const supabaseUrl = process.env.SUPABASE_URL || 'YOUR_SUPABASE_URL';
              const supabaseKey = process.env.SUPABASE_ANON_KEY || 'YOUR_SUPABASE_KEY';
              
              const processingRequest = {
                video_id: item.processingDetails.jobId,
                video_path: `/uploads/${item.name}`,
                platform_target: this.batchSettings.platforms[0] || 'youtube',
                priority: this.batchSettings.priority,
                systems_required: this.getRequiredAISystems(),
                user_preferences: this.batchSettings.aiOptions,
                processing_config: {
                  enable_progress_tracking: this.batchSettings.enableRealTimeUpdates,
                  platforms: this.batchSettings.platforms
                }
              };
              
              // Call existing Supabase Edge Function
              const response = await fetch(`${supabaseUrl}/functions/v1/process-video`, {
                method: 'POST',
                headers: {
                  'Authorization': `Bearer ${supabaseKey}`,
                  'Content-Type': 'application/json'
                },
                body: JSON.stringify(processingRequest)
              });
              
              if (!response.ok) {
                throw new Error(`Processing failed: ${response.statusText}`);
              }
              
              const result = await response.json();
              
              // Update item with AI results
              item.processingDetails.requestId = result.job_id;
              item.processingDetails.aiSystemsUsed = result.systems_used || [];
              item.processingDetails.viralScore = result.ai_results?.overall_viral_score || 0;
              item.processingDetails.generatedClips = result.ai_results?.system_results?.clip_recommendations?.clips || [];
              
              item.progress = 100;
              item.status = 'completed';
              
              // Store results in existing database schema
              await this.storeProcessingResults(item, result);
              
            } catch (error) {
              console.error(`Processing failed for ${item.name}:`, error);
              item.status = 'failed';
              item.processingDetails.error = error.message;
            }
            
            this.updateBatchProgress();
          },

          getRequiredAISystems() {
            const systems = [];
            if (this.batchSettings.aiOptions.autoClip) systems.push('clip_selection');
            if (this.batchSettings.aiOptions.faceDetection) systems.push('face_emotion');
            if (this.batchSettings.aiOptions.transcription) systems.push('transcription');
            if (this.batchSettings.aiOptions.patternAnalysis) systems.push('pattern_recognition');
            if (this.batchSettings.aiOptions.audioIntelligence) systems.push('audio_intelligence');
            if (this.batchSettings.aiOptions.qualityPrediction) systems.push('quality_prediction');
            if (this.batchSettings.aiOptions.platformOptimization) systems.push('platform_intelligence');
            if (this.batchSettings.aiOptions.viralIntelligence) systems.push('viral_intelligence');
            return systems;
          },

          async storeProcessingResults(item, aiResults) {
            // Store results in existing video_analysis collections
            try {
              if (aiResults.ai_results?.system_results?.clip_recommendations?.clips) {
                await this.$api.post('/items/video_clips', {
                  video_project_id: item.processingDetails.jobId,
                  clips_data: aiResults.ai_results.system_results.clip_recommendations.clips,
                  processing_metadata: aiResults.processing_tracking
                });
              }
              
              if (aiResults.ai_results?.overall_viral_score) {
                await this.$api.post('/items/viral_analysis', {
                  video_project_id: item.processingDetails.jobId,
                  viral_score: aiResults.ai_results.overall_viral_score,
                  platform_scores: aiResults.ai_results.platform_scores,
                  analysis_results: aiResults.ai_results.system_results
                });
              }
            } catch (error) {
              console.error('Error storing results:', error);
            }
          },

          updateBatchProgress() {
            const completedItems = this.batchQueue.filter(item => 
              item.status === 'completed' || item.status === 'failed'
            );
            const processingItems = this.batchQueue.filter(item => item.status === 'processing');
            
            this.batchProcessingStatus.overallProgress = 
              (completedItems.length / this.batchQueue.length) * 100;
            this.batchProcessingStatus.activeCount = processingItems.length;
            this.batchProcessingStatus.activeAISystems = processingItems.length * 8; // Avg systems per video
            
            // Calculate ETA
            const remainingItems = this.batchQueue.length - completedItems.length;
            const avgProcessingTime = 5; // minutes per video
            const eta = Math.ceil(remainingItems * avgProcessingTime / this.batchSettings.concurrentLimit);
            this.batchProcessingStatus.estimatedTimeRemaining = `${eta}m 0s`;
          },

          async uploadBatchItem(item) {
            // Simulate individual upload
            return new Promise(resolve => {
              setTimeout(resolve, 2000);
            });
          },

          removeFromBatch(id) {
            this.batchQueue = this.batchQueue.filter(item => item.id !== id);
            this.updateBatchProgress();
          },

          clearBatchQueue() {
            this.batchQueue = [];
            this.batchProcessingStatus = {
              isActive: false,
              activeCount: 0,
              overallProgress: 0,
              estimatedTimeRemaining: '0m 0s',
              activeAISystems: 0
            };
          },

          viewBatchItemDetails(item) {
            // Navigate to video details with processing results
            const route = {
              name: 'video-details',
              params: { 
                id: item.processingDetails.jobId,
                tab: 'processing-results'
              }
            };
            this.$router.push(route);
          },

          getTotalBatchSize() {
            const total = this.batchQueue.reduce((sum, item) => sum + item.size, 0);
            return this.formatBytes(total);
          },

          async importFromUrl() {
            this.isImporting = true;
            // Simulate URL import
            setTimeout(() => {
              this.isImporting = false;
              this.$store.dispatch('notify', {
                title: 'Import Started',
                text: 'Video import has been queued for processing',
                type: 'success'
              });
              this.urlImport = '';
              this.urlImportData = {
                title: '',
                priority: 'normal'
              };
            }, 2000);
          },

          async loadRecentUploads() {
            // Load recent uploads - simulate with dummy data
            this.recentUploads = [
              {
                id: 1,
                title: 'Product Demo Video',
                thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIwIiBoZWlnaHQ9IjY4IiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPjxyZWN0IHdpZHRoPSIxMjAiIGhlaWdodD0iNjgiIGZpbGw9IiM4QjVDRjYiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGR5PSIuM2VtIj5WaWRlbzwvdGV4dD48L3N2Zz4=',
                uploadedAt: new Date(Date.now() - 3600000),
                size: '124.5 MB',
                status: 'completed'
              },
              {
                id: 2,
                title: 'Tutorial Series Part 1',
                thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIwIiBoZWlnaHQ9IjY4IiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPjxyZWN0IHdpZHRoPSIxMjAiIGhlaWdodD0iNjgiIGZpbGw9IiM4QjVDRjYiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGR5PSIuM2VtIj5WaWRlbzwvdGV4dD48L3N2Zz4=',
                uploadedAt: new Date(Date.now() - 7200000),
                size: '256.8 MB',
                status: 'processing'
              },
              {
                id: 3,
                title: 'Social Media Clip',
                thumbnail: 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIwIiBoZWlnaHQ9IjY4IiB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciPjxyZWN0IHdpZHRoPSIxMjAiIGhlaWdodD0iNjgiIGZpbGw9IiM4QjVDRjYiLz48dGV4dCB4PSI1MCUiIHk9IjUwJSIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiIGR5PSIuM2VtIj5WaWRlbzwvdGV4dD48L3N2Zz4=',
                uploadedAt: new Date(Date.now() - 86400000),
                size: '45.2 MB',
                status: 'completed'
              }
            ];
          },

          viewUpload(item) {
            // Navigate to upload details
            console.log('View upload:', item);
          },

          reprocessUpload(item) {
            // Trigger reprocessing
            console.log('Reprocess upload:', item);
          },

          isVideoFile(file) {
            const videoTypes = ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/x-matroska', 'video/webm'];
            return videoTypes.includes(file.type);
          },

          isValidUrl(url) {
            try {
              new URL(url);
              return true;
            } catch {
              return false;
            }
          },

          formatBytes(bytes) {
            if (!bytes) return '0 B';
            const k = 1024;
            const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
            const i = Math.floor(Math.log(bytes) / Math.log(k));
            return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
          },

          formatDate(date) {
            return new Intl.DateTimeFormat('en-US', {
              dateStyle: 'medium',
              timeStyle: 'short'
            }).format(date);
          },

          getStatusColor(status) {
            const colors = {
              pending: 'grey',
              uploading: 'info',
              processing: 'warning',
              completed: 'success',
              failed: 'error'
            };
            return colors[status] || 'grey';
          },

          // Helper method to parse duration string to seconds
          parseDuration(durationString) {
            if (!durationString || durationString === 'Loading...' || durationString === 'Unknown') {
              return null;
            }
            
            const parts = durationString.split(':');
            if (parts.length === 2) {
              return parseInt(parts[0]) * 60 + parseInt(parts[1]);
            }
            return null;
          },

          // Set up batch progress monitoring
          setupBatchProgressMonitoring(batchJobId) {
            if (this.batchProgressInterval) {
              clearInterval(this.batchProgressInterval);
            }
            
            this.batchProgressInterval = setInterval(async () => {
              try {
                const response = await this.$api.get(`/items/batch_processing_jobs/${batchJobId}`);
                const batchData = response.data.data;
                
                // Update batch processing status
                this.batchProcessingStatus.overallProgress = batchData.current_progress_percent || 0;
                this.batchProcessingStatus.activeCount = batchData.processed_videos || 0;
                this.batchProcessingStatus.estimatedTimeRemaining = this.calculateTimeRemaining(batchData);
                
                // Stop monitoring if batch is complete
                if (batchData.batch_status === 'completed' || batchData.batch_status === 'failed') {
                  clearInterval(this.batchProgressInterval);
                  this.batchProcessingStatus.isActive = false;
                  
                  this.$store.dispatch('notify', {
                    title: 'Batch Processing Complete',
                    text: `Processing completed for ${batchData.total_videos} videos`,
                    type: batchData.batch_status === 'completed' ? 'success' : 'warning'
                  });
                }
                
              } catch (error) {
                console.error('Progress monitoring error:', error);
              }
            }, 5000); // Check every 5 seconds
          },

          // Calculate estimated time remaining
          calculateTimeRemaining(batchData) {
            if (!batchData.processed_videos || batchData.processed_videos === 0) {
              return 'Calculating...';
            }
            
            const startTime = new Date(batchData.created_at);
            const currentTime = new Date();
            const elapsedMinutes = (currentTime - startTime) / (1000 * 60);
            
            const avgTimePerVideo = elapsedMinutes / batchData.processed_videos;
            const remainingVideos = batchData.total_videos - batchData.processed_videos - (batchData.failed_videos || 0);
            const estimatedMinutes = Math.ceil(remainingVideos * avgTimePerVideo);
            
            if (estimatedMinutes < 60) {
              return `${estimatedMinutes}m`;
            } else {
              const hours = Math.floor(estimatedMinutes / 60);
              const minutes = estimatedMinutes % 60;
              return `${hours}h ${minutes}m`;
            }
          },

          // Navigate to batch monitoring interface
          navigateToBatchMonitoring(batchJobId) {
            // This would navigate to the batch monitoring dashboard
            // For now, just switch to the recent uploads tab and show a message
            this.activeTab = 3; // Recent uploads tab
            
            this.$store.dispatch('notify', {
              title: 'Batch Processing Active',
              text: `Monitor progress in the Recent Uploads tab. Batch ID: ${batchJobId}`,
              type: 'info'
            });
            
            // Future implementation: navigate to dedicated batch monitoring interface
            // this.$router.push({ name: 'batch-monitor', params: { batchId: batchJobId } });
          }
        }
      }
    }
  ]
};