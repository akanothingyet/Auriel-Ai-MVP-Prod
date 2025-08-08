// Progressive Video Upload with Real-time Progress
// This example demonstrates chunked video upload with progress tracking

import { createClient } from '@supabase/supabase-js';

interface UploadProgress {
  loaded: number;
  total: number;
  percentage: number;
  speed: number; // bytes per second
  timeRemaining: number; // seconds
}

interface ChunkInfo {
  index: number;
  start: number;
  end: number;
  size: number;
  uploadUrl: string;
  uploaded: boolean;
}

export class ProgressiveVideoUploader {
  private supabase;
  private chunkSize: number = 5 * 1024 * 1024; // 5MB chunks
  private maxConcurrentUploads: number = 3;

  constructor(supabaseUrl: string, supabaseKey: string) {
    this.supabase = createClient(supabaseUrl, supabaseKey);
  }

  /**
   * Upload a video file with progressive chunking and real-time progress
   */
  async uploadVideo(
    file: File,
    metadata: {
      title: string;
      description?: string;
      tags?: string[];
    },
    teamId: string,
    onProgress?: (progress: UploadProgress) => void,
    onChunkComplete?: (chunkIndex: number, totalChunks: number) => void
  ): Promise<{ videoId: string; processingStatus: string }> {
    
    // Step 1: Initialize upload session
    const uploadSession = await this.initializeUploadSession(file, metadata, teamId);
    
    // Step 2: Create chunks
    const chunks = this.createChunks(file, uploadSession.session_id);
    
    // Step 3: Upload chunks with progress tracking
    const startTime = Date.now();
    let uploadedBytes = 0;
    
    const uploadChunk = async (chunk: ChunkInfo): Promise<void> => {
      const chunkData = file.slice(chunk.start, chunk.end);
      
      const formData = new FormData();
      formData.append('file', chunkData);
      
      const response = await fetch(chunk.uploadUrl, {
        method: 'PUT',
        body: chunkData,
        headers: {
          'Content-Type': 'application/octet-stream',
          'Content-Range': `bytes ${chunk.start}-${chunk.end - 1}/${file.size}`,
        },
      });
      
      if (!response.ok) {
        throw new Error(`Failed to upload chunk ${chunk.index}: ${response.statusText}`);
      }
      
      chunk.uploaded = true;
      uploadedBytes += chunk.size;
      
      // Calculate progress
      const elapsed = (Date.now() - startTime) / 1000;
      const speed = uploadedBytes / elapsed;
      const percentage = (uploadedBytes / file.size) * 100;
      const timeRemaining = (file.size - uploadedBytes) / speed;
      
      if (onProgress) {
        onProgress({
          loaded: uploadedBytes,
          total: file.size,
          percentage: Math.round(percentage),
          speed,
          timeRemaining: Math.round(timeRemaining)
        });
      }
      
      if (onChunkComplete) {
        onChunkComplete(chunk.index, chunks.length);
      }
    };
    
    // Upload chunks with concurrency control
    await this.uploadChunksWithConcurrency(chunks, uploadChunk);
    
    // Step 4: Finalize upload and trigger processing
    const result = await this.finalizeUpload(uploadSession.session_id, uploadSession.video_id);
    
    return result;
  }

  /**
   * Initialize upload session with the server
   */
  private async initializeUploadSession(
    file: File,
    metadata: { title: string; description?: string; tags?: string[] },
    teamId: string
  ): Promise<{
    session_id: string;
    video_id: string;
    chunk_urls: Array<{ chunk_index: number; upload_path: string; signed_url: string }>;
  }> {
    
    const response = await this.supabase.functions.invoke('video-upload-handler', {
      body: {
        fileName: file.name,
        fileSize: file.size,
        mimeType: file.type,
        metadata,
        teamId,
        chunkSize: this.chunkSize
      }
    });
    
    if (response.error) {
      throw new Error(`Failed to initialize upload: ${response.error.message}`);
    }
    
    return response.data;
  }

  /**
   * Create chunk information for the file
   */
  private createChunks(file: File, sessionId: string): ChunkInfo[] {
    const chunks: ChunkInfo[] = [];
    const totalChunks = Math.ceil(file.size / this.chunkSize);
    
    for (let i = 0; i < totalChunks; i++) {
      const start = i * this.chunkSize;
      const end = Math.min(start + this.chunkSize, file.size);
      
      chunks.push({
        index: i,
        start,
        end,
        size: end - start,
        uploadUrl: `${this.supabase.supabaseUrl}/storage/v1/object/temp-uploads/${sessionId}/chunk_${i}`,
        uploaded: false
      });
    }
    
    return chunks;
  }

  /**
   * Upload chunks with concurrency control
   */
  private async uploadChunksWithConcurrency(
    chunks: ChunkInfo[],
    uploadFunction: (chunk: ChunkInfo) => Promise<void>
  ): Promise<void> {
    const queue = [...chunks];
    const inProgress: Promise<void>[] = [];
    
    while (queue.length > 0 || inProgress.length > 0) {
      // Start new uploads up to concurrency limit
      while (queue.length > 0 && inProgress.length < this.maxConcurrentUploads) {
        const chunk = queue.shift()!;
        const uploadPromise = uploadFunction(chunk);
        inProgress.push(uploadPromise);
      }
      
      // Wait for at least one upload to complete
      if (inProgress.length > 0) {
        const completed = await Promise.race(inProgress);
        const completedIndex = inProgress.indexOf(completed);
        inProgress.splice(completedIndex, 1);
      }
    }
    
    // Wait for all remaining uploads to complete
    await Promise.all(inProgress);
  }

  /**
   * Finalize upload and trigger video processing
   */
  private async finalizeUpload(
    sessionId: string,
    videoId: string
  ): Promise<{ videoId: string; processingStatus: string }> {
    
    const response = await this.supabase.functions.invoke('video-upload-handler', {
      method: 'PUT',
      body: {
        sessionId,
        videoId,
        status: 'uploaded'
      }
    });
    
    if (response.error) {
      throw new Error(`Failed to finalize upload: ${response.error.message}`);
    }
    
    return response.data;
  }

  /**
   * Resume a failed upload
   */
  async resumeUpload(
    sessionId: string,
    file: File,
    onProgress?: (progress: UploadProgress) => void,
    onChunkComplete?: (chunkIndex: number, totalChunks: number) => void
  ): Promise<{ videoId: string; processingStatus: string }> {
    
    // Get upload session status
    const { data: session } = await this.supabase
      .from('upload_sessions')
      .select('*')
      .eq('id', sessionId)
      .single();
    
    if (!session) {
      throw new Error('Upload session not found');
    }
    
    // Check which chunks are already uploaded
    const chunks = this.createChunks(file, sessionId);
    const uploadedChunks = await this.getUploadedChunks(sessionId);
    
    // Mark uploaded chunks
    chunks.forEach(chunk => {
      chunk.uploaded = uploadedChunks.includes(chunk.index);
    });
    
    // Upload remaining chunks
    const remainingChunks = chunks.filter(chunk => !chunk.uploaded);
    const startTime = Date.now();
    let uploadedBytes = uploadedChunks.length * this.chunkSize;
    
    const uploadChunk = async (chunk: ChunkInfo): Promise<void> => {
      const chunkData = file.slice(chunk.start, chunk.end);
      
      const response = await fetch(chunk.uploadUrl, {
        method: 'PUT',
        body: chunkData,
        headers: {
          'Content-Type': 'application/octet-stream',
          'Content-Range': `bytes ${chunk.start}-${chunk.end - 1}/${file.size}`,
        },
      });
      
      if (!response.ok) {
        throw new Error(`Failed to upload chunk ${chunk.index}: ${response.statusText}`);
      }
      
      chunk.uploaded = true;
      uploadedBytes += chunk.size;
      
      // Calculate progress
      const elapsed = (Date.now() - startTime) / 1000;
      const speed = uploadedBytes / elapsed;
      const percentage = (uploadedBytes / file.size) * 100;
      const timeRemaining = (file.size - uploadedBytes) / speed;
      
      if (onProgress) {
        onProgress({
          loaded: uploadedBytes,
          total: file.size,
          percentage: Math.round(percentage),
          speed,
          timeRemaining: Math.round(timeRemaining)
        });
      }
      
      if (onChunkComplete) {
        onChunkComplete(chunk.index, chunks.length);
      }
    };
    
    await this.uploadChunksWithConcurrency(remainingChunks, uploadChunk);
    
    // Finalize upload
    return this.finalizeUpload(sessionId, session.video_id);
  }

  /**
   * Get list of uploaded chunks for a session
   */
  private async getUploadedChunks(sessionId: string): Promise<number[]> {
    const { data: objects } = await this.supabase.storage
      .from('temp-uploads')
      .list(`${sessionId}/`);
    
    if (!objects) return [];
    
    return objects
      .filter(obj => obj.name.startsWith('chunk_'))
      .map(obj => parseInt(obj.name.replace('chunk_', '')))
      .sort((a, b) => a - b);
  }

  /**
   * Cancel an ongoing upload
   */
  async cancelUpload(sessionId: string): Promise<void> {
    // Delete uploaded chunks
    const { data: objects } = await this.supabase.storage
      .from('temp-uploads')
      .list(`${sessionId}/`);
    
    if (objects && objects.length > 0) {
      const filePaths = objects.map(obj => `${sessionId}/${obj.name}`);
      await this.supabase.storage
        .from('temp-uploads')
        .remove(filePaths);
    }
    
    // Mark session as cancelled
    await this.supabase
      .from('upload_sessions')
      .update({ status: 'cancelled' })
      .eq('id', sessionId);
  }
}

// Usage example
export const progressiveUploadExample = {
  uploadVideo: async () => {
    const uploader = new ProgressiveVideoUploader(
      process.env.SUPABASE_URL!,
      process.env.SUPABASE_ANON_KEY!
    );
    
    const fileInput = document.getElementById('video-upload') as HTMLInputElement;
    const progressBar = document.getElementById('progress-bar') as HTMLProgressElement;
    const progressText = document.getElementById('progress-text') as HTMLElement;
    
    if (fileInput.files && fileInput.files[0]) {
      const file = fileInput.files[0];
      
      try {
        const result = await uploader.uploadVideo(
          file,
          {
            title: 'My Awesome Video',
            description: 'This is a test video upload',
            tags: ['test', 'upload', 'progressive']
          },
          'team-id-here',
          // Progress callback
          (progress) => {
            progressBar.value = progress.percentage;
            progressText.textContent = 
              `${progress.percentage}% - ${formatBytes(progress.speed)}/s - ${formatTime(progress.timeRemaining)} remaining`;
          },
          // Chunk complete callback
          (chunkIndex, totalChunks) => {
            console.log(`Chunk ${chunkIndex + 1}/${totalChunks} completed`);
          }
        );
        
        console.log('Upload completed:', result);
        
      } catch (error) {
        console.error('Upload failed:', error);
      }
    }
  }
};

// Utility functions
function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatTime(seconds: number): string {
  if (seconds < 60) {
    return `${Math.round(seconds)}s`;
  } else if (seconds < 3600) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.round(seconds % 60);
    return `${minutes}m ${remainingSeconds}s`;
  } else {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${hours}h ${minutes}m`;
  }
}

export default ProgressiveVideoUploader;