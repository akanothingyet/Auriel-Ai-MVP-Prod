"""
Chunked Video Processing System - Checkpoint 12.2.1
===================================================

Memory-efficient video processing system that splits large video files into manageable chunks,
processes them in parallel, and aggregates results with progress tracking and error handling.
"""

import asyncio
import logging
import os
import tempfile
import time
import uuid
import json
import hashlib
from typing import Dict, Any, Optional, List, Tuple, Callable, Union
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum
import concurrent.futures
from pathlib import Path

try:
    import cv2
    import numpy as np
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    cv2 = None
    np = None

try:
    import ffmpeg
    FFMPEG_AVAILABLE = True
except ImportError:
    FFMPEG_AVAILABLE = False
    ffmpeg = None

logger = logging.getLogger(__name__)


class ChunkStatus(Enum):
    """Chunk processing status."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    RETRYING = "retrying"


class ProcessingStrategy(Enum):
    """Video processing strategies."""
    TEMPORAL_CHUNKS = "temporal_chunks"  # Split by time segments
    FRAME_CHUNKS = "frame_chunks"       # Split by frame count
    SIZE_CHUNKS = "size_chunks"         # Split by file size
    SCENE_CHUNKS = "scene_chunks"       # Split by scene detection
    ADAPTIVE = "adaptive"               # Adaptive based on content


@dataclass
class VideoChunk:
    """Represents a video chunk for processing."""
    chunk_id: str
    video_id: str
    chunk_index: int
    total_chunks: int
    start_time_seconds: float
    end_time_seconds: float
    duration_seconds: float
    start_frame: int
    end_frame: int
    frame_count: int
    file_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    resolution: Optional[Tuple[int, int]] = None  # (width, height)
    fps: Optional[float] = None
    status: ChunkStatus = ChunkStatus.PENDING
    created_at: str = None
    processed_at: Optional[str] = None
    processing_time_ms: Optional[int] = None
    retry_count: int = 0
    max_retries: int = 3
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat()
        if not self.chunk_id:
            self.chunk_id = f"{self.video_id}_chunk_{self.chunk_index}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = asdict(self)
        result['status'] = self.status.value
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VideoChunk':
        """Create from dictionary."""
        if 'status' in data:
            data['status'] = ChunkStatus(data['status'])
        return cls(**data)


@dataclass
class ChunkProcessingResult:
    """Result of processing a video chunk."""
    chunk_id: str
    success: bool
    result_data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    processing_time_ms: Optional[int] = None
    memory_usage_mb: Optional[float] = None
    gpu_utilization: Optional[float] = None
    output_files: Optional[List[str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class ProcessingJob:
    """Video processing job with chunks."""
    job_id: str
    video_id: str
    video_path: str
    total_chunks: int
    chunks: List[VideoChunk]
    strategy: ProcessingStrategy
    processing_function: Optional[Callable] = None
    progress: float = 0.0
    status: str = "pending"
    created_at: str = None
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    results: List[ChunkProcessingResult] = None
    aggregated_result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow().isoformat()
        if self.results is None:
            self.results = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = asdict(self)
        result['strategy'] = self.strategy.value
        result['chunks'] = [chunk.to_dict() for chunk in self.chunks]
        result['results'] = [r.to_dict() for r in self.results]
        result.pop('processing_function', None)  # Remove non-serializable function
        return result


class VideoAnalyzer:
    """Analyzes video files to determine optimal chunking strategy."""
    
    def __init__(self):
        self.temp_dir = tempfile.mkdtemp(prefix="video_analysis_")
    
    async def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze video file and return metadata."""
        try:
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"Video file not found: {video_path}")
            
            analysis = {
                'file_path': video_path,
                'file_size_bytes': os.path.getsize(video_path),
                'duration_seconds': 0,
                'fps': 0,
                'frame_count': 0,
                'resolution': (0, 0),
                'bitrate': 0,
                'codec': 'unknown',
                'has_audio': False,
                'complexity_score': 0.0,
                'recommended_strategy': ProcessingStrategy.TEMPORAL_CHUNKS
            }
            
            # Use CV2 for basic analysis
            if CV2_AVAILABLE:
                cap = cv2.VideoCapture(video_path)
                if cap.isOpened():
                    analysis['fps'] = cap.get(cv2.CAP_PROP_FPS)
                    analysis['frame_count'] = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                    analysis['resolution'] = (
                        int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                        int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    )
                    
                    if analysis['fps'] > 0:
                        analysis['duration_seconds'] = analysis['frame_count'] / analysis['fps']
                    
                    cap.release()
            
            # Use FFmpeg for detailed analysis if available
            if FFMPEG_AVAILABLE:
                try:
                    probe = ffmpeg.probe(video_path)
                    
                    for stream in probe['streams']:
                        if stream['codec_type'] == 'video':
                            analysis['codec'] = stream.get('codec_name', 'unknown')
                            analysis['bitrate'] = int(stream.get('bit_rate', 0))
                            
                            if 'duration' in stream:
                                analysis['duration_seconds'] = float(stream['duration'])
                            
                        elif stream['codec_type'] == 'audio':
                            analysis['has_audio'] = True
                
                except Exception as e:
                    logger.warning(f"FFmpeg analysis failed: {e}")
            
            # Calculate complexity score for strategy recommendation
            analysis['complexity_score'] = self._calculate_complexity_score(analysis)
            analysis['recommended_strategy'] = self._recommend_strategy(analysis)
            
            logger.info(f"Video analysis complete: {analysis['duration_seconds']:.1f}s, "
                       f"{analysis['frame_count']} frames, complexity: {analysis['complexity_score']:.2f}")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing video {video_path}: {e}")
            raise
    
    def _calculate_complexity_score(self, analysis: Dict[str, Any]) -> float:
        """Calculate video complexity score (0.0 - 1.0)."""
        score = 0.0
        
        # Resolution factor
        width, height = analysis['resolution']
        pixel_count = width * height
        
        if pixel_count > 3840 * 2160:  # 4K+
            score += 0.4
        elif pixel_count > 1920 * 1080:  # 1080p+
            score += 0.3
        elif pixel_count > 1280 * 720:   # 720p+
            score += 0.2
        else:
            score += 0.1
        
        # Duration factor
        duration = analysis['duration_seconds']
        if duration > 1800:  # 30+ minutes
            score += 0.3
        elif duration > 600:  # 10+ minutes
            score += 0.2
        elif duration > 60:   # 1+ minute
            score += 0.1
        
        # FPS factor
        fps = analysis['fps']
        if fps > 60:
            score += 0.2
        elif fps > 30:
            score += 0.1
        
        # File size factor
        size_mb = analysis['file_size_bytes'] / (1024 * 1024)
        if size_mb > 1000:  # 1GB+
            score += 0.1
        
        return min(score, 1.0)
    
    def _recommend_strategy(self, analysis: Dict[str, Any]) -> ProcessingStrategy:
        """Recommend optimal processing strategy based on analysis."""
        complexity = analysis['complexity_score']
        duration = analysis['duration_seconds']
        size_mb = analysis['file_size_bytes'] / (1024 * 1024)
        
        # Large files benefit from size-based chunking
        if size_mb > 2000:  # 2GB+
            return ProcessingStrategy.SIZE_CHUNKS
        
        # High complexity videos benefit from adaptive chunking
        if complexity > 0.7:
            return ProcessingStrategy.ADAPTIVE
        
        # Long videos benefit from temporal chunking
        if duration > 600:  # 10+ minutes
            return ProcessingStrategy.TEMPORAL_CHUNKS
        
        # Default to temporal chunks
        return ProcessingStrategy.TEMPORAL_CHUNKS


class ChunkGenerator:
    """Generates video chunks based on different strategies."""
    
    def __init__(self, temp_dir: Optional[str] = None):
        self.temp_dir = temp_dir or tempfile.mkdtemp(prefix="video_chunks_")
        os.makedirs(self.temp_dir, exist_ok=True)
    
    async def generate_chunks(self, 
                            video_id: str,
                            video_path: str,
                            strategy: ProcessingStrategy,
                            analysis: Dict[str, Any],
                            target_chunk_duration: float = 30.0,
                            max_chunks: int = 50,
                            min_chunk_duration: float = 5.0) -> List[VideoChunk]:
        """Generate video chunks based on strategy."""
        
        if strategy == ProcessingStrategy.TEMPORAL_CHUNKS:
            return await self._generate_temporal_chunks(
                video_id, video_path, analysis, target_chunk_duration, 
                max_chunks, min_chunk_duration
            )
        elif strategy == ProcessingStrategy.FRAME_CHUNKS:
            return await self._generate_frame_chunks(
                video_id, video_path, analysis, max_chunks
            )
        elif strategy == ProcessingStrategy.SIZE_CHUNKS:
            return await self._generate_size_chunks(
                video_id, video_path, analysis, max_chunks
            )
        elif strategy == ProcessingStrategy.SCENE_CHUNKS:
            return await self._generate_scene_chunks(
                video_id, video_path, analysis, max_chunks
            )
        elif strategy == ProcessingStrategy.ADAPTIVE:
            return await self._generate_adaptive_chunks(
                video_id, video_path, analysis, target_chunk_duration, max_chunks
            )
        else:
            raise ValueError(f"Unsupported chunking strategy: {strategy}")
    
    async def _generate_temporal_chunks(self,
                                      video_id: str,
                                      video_path: str,
                                      analysis: Dict[str, Any],
                                      target_duration: float,
                                      max_chunks: int,
                                      min_duration: float) -> List[VideoChunk]:
        """Generate chunks based on time intervals."""
        chunks = []
        
        total_duration = analysis['duration_seconds']
        fps = analysis['fps']
        resolution = analysis['resolution']
        
        # Calculate optimal chunk count
        chunk_count = min(max_chunks, max(1, int(total_duration / target_duration)))
        actual_chunk_duration = total_duration / chunk_count
        
        # Ensure minimum duration
        if actual_chunk_duration < min_duration:
            chunk_count = max(1, int(total_duration / min_duration))
            actual_chunk_duration = total_duration / chunk_count
        
        logger.info(f"Generating {chunk_count} temporal chunks of {actual_chunk_duration:.1f}s each")
        
        for i in range(chunk_count):
            start_time = i * actual_chunk_duration
            end_time = min((i + 1) * actual_chunk_duration, total_duration)
            duration = end_time - start_time
            
            start_frame = int(start_time * fps)
            end_frame = int(end_time * fps)
            frame_count = end_frame - start_frame
            
            chunk = VideoChunk(
                chunk_id=f"{video_id}_temporal_{i}",
                video_id=video_id,
                chunk_index=i,
                total_chunks=chunk_count,
                start_time_seconds=start_time,
                end_time_seconds=end_time,
                duration_seconds=duration,
                start_frame=start_frame,
                end_frame=end_frame,
                frame_count=frame_count,
                resolution=resolution,
                fps=fps,
                metadata={
                    'strategy': 'temporal',
                    'target_duration': target_duration
                }
            )
            
            chunks.append(chunk)
        
        return chunks
    
    async def _generate_frame_chunks(self,
                                   video_id: str,
                                   video_path: str,
                                   analysis: Dict[str, Any],
                                   max_chunks: int) -> List[VideoChunk]:
        """Generate chunks based on frame count."""
        chunks = []
        
        total_frames = analysis['frame_count']
        fps = analysis['fps']
        resolution = analysis['resolution']
        
        frames_per_chunk = max(1, total_frames // max_chunks)
        chunk_count = min(max_chunks, (total_frames + frames_per_chunk - 1) // frames_per_chunk)
        
        logger.info(f"Generating {chunk_count} frame-based chunks of {frames_per_chunk} frames each")
        
        for i in range(chunk_count):
            start_frame = i * frames_per_chunk
            end_frame = min((i + 1) * frames_per_chunk, total_frames)
            frame_count = end_frame - start_frame
            
            start_time = start_frame / fps if fps > 0 else 0
            end_time = end_frame / fps if fps > 0 else 0
            duration = end_time - start_time
            
            chunk = VideoChunk(
                chunk_id=f"{video_id}_frame_{i}",
                video_id=video_id,
                chunk_index=i,
                total_chunks=chunk_count,
                start_time_seconds=start_time,
                end_time_seconds=end_time,
                duration_seconds=duration,
                start_frame=start_frame,
                end_frame=end_frame,
                frame_count=frame_count,
                resolution=resolution,
                fps=fps,
                metadata={
                    'strategy': 'frame',
                    'frames_per_chunk': frames_per_chunk
                }
            )
            
            chunks.append(chunk)
        
        return chunks
    
    async def _generate_size_chunks(self,
                                  video_id: str,
                                  video_path: str,
                                  analysis: Dict[str, Any],
                                  max_chunks: int) -> List[VideoChunk]:
        """Generate chunks based on file size (approximate)."""
        # This is a simplified implementation that uses temporal chunks
        # but calculates based on estimated size per second
        
        total_size = analysis['file_size_bytes']
        duration = analysis['duration_seconds']
        
        if duration == 0:
            return await self._generate_temporal_chunks(
                video_id, video_path, analysis, 30.0, max_chunks, 5.0
            )
        
        bytes_per_second = total_size / duration
        target_chunk_size = max(10 * 1024 * 1024, total_size / max_chunks)  # Min 10MB
        target_duration = target_chunk_size / bytes_per_second
        
        logger.info(f"Generating size-based chunks targeting {target_chunk_size / (1024*1024):.1f}MB each")
        
        return await self._generate_temporal_chunks(
            video_id, video_path, analysis, target_duration, max_chunks, 1.0
        )
    
    async def _generate_scene_chunks(self,
                                   video_id: str,
                                   video_path: str,
                                   analysis: Dict[str, Any],
                                   max_chunks: int) -> List[VideoChunk]:
        """Generate chunks based on scene detection."""
        # Placeholder implementation - would use scene detection algorithms
        # For now, fall back to temporal chunking
        
        logger.info("Scene-based chunking not yet implemented, using temporal fallback")
        return await self._generate_temporal_chunks(
            video_id, video_path, analysis, 45.0, max_chunks, 10.0
        )
    
    async def _generate_adaptive_chunks(self,
                                      video_id: str,
                                      video_path: str,
                                      analysis: Dict[str, Any],
                                      target_duration: float,
                                      max_chunks: int) -> List[VideoChunk]:
        """Generate chunks using adaptive strategy."""
        complexity = analysis['complexity_score']
        duration = analysis['duration_seconds']
        
        # Adjust parameters based on complexity
        if complexity > 0.8:
            # High complexity: smaller chunks
            adjusted_duration = target_duration * 0.6
            adjusted_max_chunks = min(max_chunks, int(max_chunks * 1.5))
        elif complexity > 0.5:
            # Medium complexity: standard chunks
            adjusted_duration = target_duration
            adjusted_max_chunks = max_chunks
        else:
            # Low complexity: larger chunks
            adjusted_duration = target_duration * 1.5
            adjusted_max_chunks = max(1, int(max_chunks * 0.7))
        
        logger.info(f"Adaptive chunking: complexity={complexity:.2f}, "
                   f"target_duration={adjusted_duration:.1f}s, max_chunks={adjusted_max_chunks}")
        
        return await self._generate_temporal_chunks(
            video_id, video_path, analysis, adjusted_duration, adjusted_max_chunks, 2.0
        )
    
    async def extract_chunk_file(self, chunk: VideoChunk, source_video: str) -> str:
        """Extract a chunk to a separate file."""
        if not FFMPEG_AVAILABLE:
            logger.warning("FFmpeg not available, cannot extract chunk files")
            return source_video
        
        output_path = os.path.join(self.temp_dir, f"{chunk.chunk_id}.mp4")
        
        try:
            # Use FFmpeg to extract chunk
            (
                ffmpeg
                .input(source_video, ss=chunk.start_time_seconds, t=chunk.duration_seconds)
                .output(output_path, vcodec='copy', acodec='copy')
                .overwrite_output()
                .run(quiet=True)
            )
            
            chunk.file_path = output_path
            chunk.file_size_bytes = os.path.getsize(output_path) if os.path.exists(output_path) else 0
            
            logger.debug(f"Extracted chunk {chunk.chunk_id} to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to extract chunk {chunk.chunk_id}: {e}")
            return source_video  # Fallback to original file
    
    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
                logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            logger.error(f"Failed to cleanup temporary directory: {e}")


class ChunkedVideoProcessor:
    """Main processor for chunked video processing."""
    
    def __init__(self, 
                 max_concurrent_chunks: int = 4,
                 temp_dir: Optional[str] = None,
                 enable_gpu: bool = True):
        self.max_concurrent_chunks = max_concurrent_chunks
        self.temp_dir = temp_dir or tempfile.mkdtemp(prefix="chunked_processor_")
        self.enable_gpu = enable_gpu
        
        self.analyzer = VideoAnalyzer()
        self.chunk_generator = ChunkGenerator(self.temp_dir)
        
        # Processing statistics
        self.stats = {
            'jobs_processed': 0,
            'total_chunks_processed': 0,
            'failed_chunks': 0,
            'total_processing_time_ms': 0,
            'average_chunk_time_ms': 0
        }
        
        logger.info(f"Chunked Video Processor initialized with {max_concurrent_chunks} concurrent chunks")
    
    async def process_video(self,
                          video_id: str,
                          video_path: str,
                          processing_function: Callable,
                          strategy: Optional[ProcessingStrategy] = None,
                          progress_callback: Optional[Callable] = None,
                          **processing_kwargs) -> Dict[str, Any]:
        """Process a video using chunked processing."""
        
        job_id = str(uuid.uuid4())
        start_time = time.time()
        
        try:
            logger.info(f"Starting chunked processing for video {video_id} (job {job_id})")
            
            # Analyze video
            if progress_callback:
                await progress_callback(0.1, "Analyzing video file")
            
            analysis = await self.analyzer.analyze_video(video_path)
            
            # Determine strategy
            if strategy is None:
                strategy = analysis['recommended_strategy']
            
            logger.info(f"Using processing strategy: {strategy.value}")
            
            # Generate chunks
            if progress_callback:
                await progress_callback(0.2, "Generating video chunks")
            
            chunks = await self.chunk_generator.generate_chunks(
                video_id, video_path, strategy, analysis
            )
            
            # Create processing job
            job = ProcessingJob(
                job_id=job_id,
                video_id=video_id,
                video_path=video_path,
                total_chunks=len(chunks),
                chunks=chunks,
                strategy=strategy,
                processing_function=processing_function,
                started_at=datetime.utcnow().isoformat()
            )
            
            logger.info(f"Generated {len(chunks)} chunks for processing")
            
            # Process chunks
            if progress_callback:
                await progress_callback(0.3, f"Processing {len(chunks)} chunks")
            
            results = await self._process_chunks_parallel(
                job, processing_function, progress_callback, **processing_kwargs
            )
            
            # Aggregate results
            if progress_callback:
                await progress_callback(0.9, "Aggregating chunk results")
            
            aggregated_result = await self._aggregate_results(job, results)
            
            # Update job
            job.results = results
            job.aggregated_result = aggregated_result
            job.status = "completed"
            job.completed_at = datetime.utcnow().isoformat()
            job.progress = 1.0
            
            # Update statistics
            processing_time = int((time.time() - start_time) * 1000)
            self.stats['jobs_processed'] += 1
            self.stats['total_chunks_processed'] += len(chunks)
            self.stats['total_processing_time_ms'] += processing_time
            self.stats['average_chunk_time_ms'] = (
                self.stats['total_processing_time_ms'] / 
                max(1, self.stats['total_chunks_processed'])
            )
            
            if progress_callback:
                await progress_callback(1.0, "Processing completed")
            
            logger.info(f"Chunked processing completed for video {video_id} in {processing_time}ms")
            
            return {
                'job_id': job_id,
                'video_id': video_id,
                'success': True,
                'total_chunks': len(chunks),
                'successful_chunks': len([r for r in results if r.success]),
                'failed_chunks': len([r for r in results if not r.success]),
                'processing_time_ms': processing_time,
                'strategy': strategy.value,
                'aggregated_result': aggregated_result,
                'chunk_results': [r.to_dict() for r in results],
                'analysis': analysis
            }
            
        except Exception as e:
            logger.error(f"Chunked processing failed for video {video_id}: {e}")
            
            if progress_callback:
                await progress_callback(1.0, f"Processing failed: {str(e)}")
            
            return {
                'job_id': job_id,
                'video_id': video_id,
                'success': False,
                'error': str(e),
                'processing_time_ms': int((time.time() - start_time) * 1000)
            }
    
    async def _process_chunks_parallel(self,
                                     job: ProcessingJob,
                                     processing_function: Callable,
                                     progress_callback: Optional[Callable],
                                     **processing_kwargs) -> List[ChunkProcessingResult]:
        """Process chunks in parallel with concurrency control."""
        
        semaphore = asyncio.Semaphore(self.max_concurrent_chunks)
        results = []
        completed_chunks = 0
        
        async def process_single_chunk(chunk: VideoChunk) -> ChunkProcessingResult:
            async with semaphore:
                return await self._process_chunk(
                    chunk, job.video_path, processing_function, **processing_kwargs
                )
        
        # Create tasks for all chunks
        tasks = [process_single_chunk(chunk) for chunk in job.chunks]
        
        # Process with progress updates
        for task in asyncio.as_completed(tasks):
            try:
                result = await task
                results.append(result)
                completed_chunks += 1
                
                # Update progress
                progress = 0.3 + (completed_chunks / len(job.chunks)) * 0.6  # 30-90%
                job.progress = progress
                
                if progress_callback:
                    await progress_callback(
                        progress, 
                        f"Processed chunk {completed_chunks}/{len(job.chunks)}"
                    )
                
                # Update failed chunks counter
                if not result.success:
                    self.stats['failed_chunks'] += 1
                
            except Exception as e:
                logger.error(f"Error processing chunk: {e}")
                # Create error result
                error_result = ChunkProcessingResult(
                    chunk_id="unknown",
                    success=False,
                    error=str(e)
                )
                results.append(error_result)
                completed_chunks += 1
                self.stats['failed_chunks'] += 1
        
        return results
    
    async def _process_chunk(self,
                           chunk: VideoChunk,
                           source_video: str,
                           processing_function: Callable,
                           **processing_kwargs) -> ChunkProcessingResult:
        """Process a single video chunk."""
        
        start_time = time.time()
        
        try:
            logger.debug(f"Processing chunk {chunk.chunk_id} "
                        f"({chunk.start_time_seconds:.1f}-{chunk.end_time_seconds:.1f}s)")
            
            chunk.status = ChunkStatus.PROCESSING
            
            # Extract chunk file if needed
            chunk_file = source_video
            if processing_kwargs.get('extract_chunks', False):
                chunk_file = await self.chunk_generator.extract_chunk_file(chunk, source_video)
            
            # Prepare chunk-specific processing parameters
            chunk_params = {
                **processing_kwargs,
                'chunk_info': chunk.to_dict(),
                'start_time': chunk.start_time_seconds,
                'end_time': chunk.end_time_seconds,
                'duration': chunk.duration_seconds,
                'video_file': chunk_file
            }
            
            # Execute processing function
            if asyncio.iscoroutinefunction(processing_function):
                result_data = await processing_function(**chunk_params)
            else:
                # Run in thread pool for sync functions
                loop = asyncio.get_event_loop()
                result_data = await loop.run_in_executor(
                    None, lambda: processing_function(**chunk_params)
                )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            chunk.status = ChunkStatus.COMPLETED
            chunk.processed_at = datetime.utcnow().isoformat()
            chunk.processing_time_ms = processing_time
            
            result = ChunkProcessingResult(
                chunk_id=chunk.chunk_id,
                success=True,
                result_data=result_data,
                processing_time_ms=processing_time
            )
            
            logger.debug(f"Chunk {chunk.chunk_id} processed successfully in {processing_time}ms")
            return result
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            chunk.status = ChunkStatus.FAILED
            chunk.retry_count += 1
            
            logger.error(f"Chunk {chunk.chunk_id} processing failed: {e}")
            
            # Check if we should retry
            if chunk.retry_count < chunk.max_retries:
                logger.info(f"Retrying chunk {chunk.chunk_id} (attempt {chunk.retry_count + 1})")
                chunk.status = ChunkStatus.RETRYING
                # Recursive retry
                return await self._process_chunk(
                    chunk, source_video, processing_function, **processing_kwargs
                )
            
            return ChunkProcessingResult(
                chunk_id=chunk.chunk_id,
                success=False,
                error=str(e),
                processing_time_ms=processing_time
            )
    
    async def _aggregate_results(self,
                               job: ProcessingJob,
                               results: List[ChunkProcessingResult]) -> Dict[str, Any]:
        """Aggregate chunk results into final result."""
        
        successful_results = [r for r in results if r.success and r.result_data]
        
        if not successful_results:
            return {
                'success': False,
                'error': 'No successful chunk results to aggregate',
                'total_chunks': len(results),
                'failed_chunks': len([r for r in results if not r.success])
            }
        
        # Basic aggregation - combine all result data
        aggregated = {
            'success': True,
            'video_id': job.video_id,
            'total_chunks': len(results),
            'successful_chunks': len(successful_results),
            'failed_chunks': len([r for r in results if not r.success]),
            'processing_strategy': job.strategy.value,
            'total_processing_time_ms': sum(r.processing_time_ms or 0 for r in results),
            'chunk_results': []
        }
        
        # Combine chunk-level results
        for result in successful_results:
            if result.result_data:
                aggregated['chunk_results'].append({
                    'chunk_id': result.chunk_id,
                    'data': result.result_data,
                    'processing_time_ms': result.processing_time_ms
                })
        
        # Strategy-specific aggregation
        if job.strategy in [ProcessingStrategy.TEMPORAL_CHUNKS, ProcessingStrategy.ADAPTIVE]:
            aggregated = await self._aggregate_temporal_results(aggregated, successful_results)
        
        return aggregated
    
    async def _aggregate_temporal_results(self,
                                        base_result: Dict[str, Any],
                                        chunk_results: List[ChunkProcessingResult]) -> Dict[str, Any]:
        """Aggregate results from temporal chunks."""
        
        # This is a placeholder for more sophisticated aggregation
        # In practice, this would intelligently combine AI analysis results
        
        combined_data = []
        total_confidence = 0.0
        confidence_count = 0
        
        for result in chunk_results:
            if result.result_data:
                combined_data.append(result.result_data)
                
                # Aggregate confidence scores if present
                if 'confidence' in result.result_data:
                    total_confidence += result.result_data['confidence']
                    confidence_count += 1
        
        base_result['combined_analysis'] = combined_data
        
        if confidence_count > 0:
            base_result['average_confidence'] = total_confidence / confidence_count
        
        return base_result
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return self.stats.copy()
    
    def cleanup(self):
        """Clean up temporary files and resources."""
        try:
            self.chunk_generator.cleanup()
            
            if hasattr(self.analyzer, 'cleanup'):
                self.analyzer.cleanup()
            
            import shutil
            if os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)
            
            logger.info("Chunked processor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


# Utility functions
async def process_large_video(video_path: str,
                            ai_processing_function: Callable,
                            strategy: Optional[ProcessingStrategy] = None,
                            progress_callback: Optional[Callable] = None,
                            **kwargs) -> Dict[str, Any]:
    """
    Convenience function to process a large video file with chunking.
    
    Args:
        video_path: Path to the video file
        ai_processing_function: Function to process each chunk
        strategy: Processing strategy (auto-detected if None)
        progress_callback: Progress callback function
        **kwargs: Additional arguments for processing function
    
    Returns:
        Processing result dictionary
    """
    
    processor = ChunkedVideoProcessor()
    
    try:
        video_id = hashlib.md5(video_path.encode()).hexdigest()[:16]
        
        result = await processor.process_video(
            video_id=video_id,
            video_path=video_path,
            processing_function=ai_processing_function,
            strategy=strategy,
            progress_callback=progress_callback,
            **kwargs
        )
        
        return result
        
    finally:
        processor.cleanup()