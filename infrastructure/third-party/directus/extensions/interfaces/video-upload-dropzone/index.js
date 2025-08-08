import { defineInterface } from '@directus/extensions-sdk';

export default defineInterface({
    id: 'video-upload-dropzone',
    name: 'Video Upload Dropzone',
    icon: 'cloud_upload',
    description: 'Drag-and-drop video upload with progress tracking',
    component: ({ value, disabled, width, field, collection }) => {
        return {
            template: `
                <div class="video-dropzone" :class="{ 'full-width': width === 'full' }">
                    <div 
                        class="dropzone-area"
                        :class="{ 'dragging': isDragging, 'disabled': disabled }"
                        @drop="handleDrop"
                        @dragover.prevent="isDragging = true"
                        @dragleave.prevent="isDragging = false"
                    >
                        <div v-if="!uploading && !value" class="dropzone-content">
                            <v-icon name="cloud_upload" large />
                            <p class="title">Drag & Drop Video Files</p>
                            <p class="subtitle">or click to browse</p>
                            <p class="formats">Supported: MP4, MOV, AVI, WebM, MKV</p>
                            <input 
                                type="file" 
                                ref="fileInput"
                                @change="handleFileSelect"
                                accept=".mp4,.mov,.avi,.webm,.mkv"
                                multiple
                                style="display: none"
                            />
                            <v-button @click="$refs.fileInput.click()" :disabled="disabled">
                                Choose Files
                            </v-button>
                        </div>
                        
                        <div v-if="uploading" class="upload-progress">
                            <v-progress-circular :value="uploadProgress" />
                            <p>{{ uploadProgress }}% uploaded</p>
                            <p class="filename">{{ currentFileName }}</p>
                        </div>
                        
                        <div v-if="value && !uploading" class="uploaded-file">
                            <v-icon name="check_circle" color="var(--primary)" />
                            <p>Video uploaded successfully!</p>
                            <v-button @click="clearUpload" secondary small>
                                Upload Another
                            </v-button>
                        </div>
                    </div>
                    
                    <div v-if="uploadQueue.length > 0" class="upload-queue">
                        <h4>Upload Queue</h4>
                        <div v-for="file in uploadQueue" :key="file.name" class="queue-item">
                            <v-icon name="movie" />
                            <span>{{ file.name }}</span>
                            <span class="size">{{ formatFileSize(file.size) }}</span>
                        </div>
                    </div>
                </div>
            `,
            props: {
                value: {
                    type: String,
                    default: null
                },
                disabled: {
                    type: Boolean,
                    default: false
                },
                width: {
                    type: String,
                    default: 'full'
                },
                field: {
                    type: Object,
                    required: true
                },
                collection: {
                    type: String,
                    required: true
                }
            },
            data() {
                return {
                    isDragging: false,
                    uploading: false,
                    uploadProgress: 0,
                    currentFileName: '',
                    uploadQueue: []
                };
            },
            methods: {
                handleDrop(e) {
                    e.preventDefault();
                    this.isDragging = false;
                    
                    if (this.disabled) return;
                    
                    const files = Array.from(e.dataTransfer.files);
                    this.processFiles(files);
                },
                
                handleFileSelect(e) {
                    const files = Array.from(e.target.files);
                    this.processFiles(files);
                },
                
                processFiles(files) {
                    const videoFiles = files.filter(file => {
                        const ext = file.name.toLowerCase().split('.').pop();
                        return ['mp4', 'mov', 'avi', 'webm', 'mkv'].includes(ext);
                    });
                    
                    if (videoFiles.length === 0) {
                        this.$notify({
                            title: 'Invalid file type',
                            text: 'Please upload video files only',
                            type: 'warning'
                        });
                        return;
                    }
                    
                    this.uploadQueue = videoFiles;
                    this.uploadNextFile();
                },
                
                async uploadNextFile() {
                    if (this.uploadQueue.length === 0) {
                        return;
                    }
                    
                    const file = this.uploadQueue.shift();
                    this.currentFileName = file.name;
                    this.uploading = true;
                    this.uploadProgress = 0;
                    
                    const formData = new FormData();
                    formData.append('file', file);
                    formData.append('folder', this.collection);
                    
                    try {
                        const response = await this.$api.post('/files', formData, {
                            onUploadProgress: (progressEvent) => {
                                this.uploadProgress = Math.round(
                                    (progressEvent.loaded * 100) / progressEvent.total
                                );
                            }
                        });
                        
                        this.$emit('input', response.data.data.id);
                        
                        // Trigger video processing
                        await this.$api.post('/custom/video-processing-trigger', {
                            video_id: response.data.data.id,
                            collection: this.collection
                        });
                        
                        this.$notify({
                            title: 'Upload successful',
                            text: `${file.name} has been uploaded and queued for processing`,
                            type: 'success'
                        });
                        
                        if (this.uploadQueue.length > 0) {
                            setTimeout(() => this.uploadNextFile(), 1000);
                        } else {
                            this.uploading = false;
                        }
                        
                    } catch (error) {
                        this.uploading = false;
                        this.$notify({
                            title: 'Upload failed',
                            text: error.message,
                            type: 'error'
                        });
                    }
                },
                
                clearUpload() {
                    this.$emit('input', null);
                    this.uploadQueue = [];
                },
                
                formatFileSize(bytes) {
                    if (bytes === 0) return '0 Bytes';
                    const k = 1024;
                    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
                    const i = Math.floor(Math.log(bytes) / Math.log(k));
                    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
                }
            }
        };
    },
    options: [
        {
            field: 'folder',
            name: 'Upload Folder',
            type: 'string',
            meta: {
                width: 'full',
                interface: 'system-folder'
            }
        },
        {
            field: 'maxSize',
            name: 'Max File Size (MB)',
            type: 'integer',
            meta: {
                width: 'half',
                interface: 'input'
            },
            schema: {
                default_value: 5000
            }
        },
        {
            field: 'multiple',
            name: 'Allow Multiple Files',
            type: 'boolean',
            meta: {
                width: 'half',
                interface: 'boolean'
            },
            schema: {
                default_value: true
            }
        }
    ],
    types: ['uuid']
});