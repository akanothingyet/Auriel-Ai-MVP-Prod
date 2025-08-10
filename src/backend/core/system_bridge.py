"""
AI Systems Communication Bridge
==============================

Provides intelligent communication layer between AI systems with:
- Automatic data flow optimization
- Cross-system data sharing
- Scene-aware processing coordination
- Circuit breaker patterns
"""

import asyncio
import logging
import time
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import aiohttp
import json

from .service_config import get_service_config, ServiceConfig

logger = logging.getLogger(__name__)


class ProcessingStage(Enum):
    """Processing stages in optimal order"""
    SCENE_DETECTION = "scene_detection"
    TRANSCRIPTION = "transcription"
    CLIP_EXTRACTION = "clip_extraction"  # Now scene-aware
    SUBTITLE_GENERATION = "subtitle_generation"
    VIDEO_PROCESSING = "video_processing"


@dataclass
class SystemData:
    """Data container for inter-system communication"""
    system_id: str
    stage: ProcessingStage
    video_id: str
    video_path: str
    data: Dict[str, Any]
    metadata: Dict[str, Any] = field(default_factory=dict)
    processing_time: float = 0.0
    timestamp: float = field(default_factory=time.time)


@dataclass
class ProcessingContext:
    """Shared processing context across systems"""
    video_id: str
    video_path: str
    scene_boundaries: List[Dict[str, Any]] = field(default_factory=list)
    transcription_data: Optional[Dict[str, Any]] = None
    clip_candidates: List[Dict[str, Any]] = field(default_factory=list)
    subtitle_chunks: List[Dict[str, Any]] = field(default_factory=list)
    processing_metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_scene_aware_segments(self) -> List[Dict[str, Any]]:
        """Get transcription segments aligned with scene boundaries"""
        if not self.scene_boundaries or not self.transcription_data:
            return self.transcription_data.get('segments', []) if self.transcription_data else []
        
        segments = self.transcription_data.get('segments', [])
        scene_aware_segments = []
        
        for segment in segments:
            # Find which scene this segment belongs to
            segment_start = segment.get('start_time', 0.0)
            segment_end = segment.get('end_time', 0.0)
            
            for scene in self.scene_boundaries:
                scene_start = scene.get('start_time', 0.0)
                scene_end = scene.get('end_time', 0.0)
                
                # Check if segment overlaps with scene
                if (segment_start < scene_end and segment_end > scene_start):
                    enhanced_segment = segment.copy()
                    enhanced_segment.update({
                        'scene_id': scene.get('scene_id', f"scene_{scene_start}"),
                        'scene_confidence': scene.get('confidence', 0.5),
                        'scene_type': scene.get('scene_type', 'unknown'),
                        'scene_content_score': scene.get('content_score', 0.5),
                        'viral_potential_boost': scene.get('content_score', 0.5) * 0.2
                    })
                    scene_aware_segments.append(enhanced_segment)
                    break
            else:
                # Segment doesn't align with any scene, add as-is
                scene_aware_segments.append(segment)
        
        return scene_aware_segments


class CircuitBreaker:
    """Circuit breaker for service resilience"""
    
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 60):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half-open
    
    def can_execute(self) -> bool:
        """Check if execution is allowed"""
        if self.state == "closed":
            return True
        elif self.state == "open":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "half-open"
                return True
            return False
        else:  # half-open
            return True
    
    def on_success(self):
        """Record successful execution"""
        self.failure_count = 0
        self.state = "closed"
    
    def on_failure(self):
        """Record failed execution"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"


class SystemBridge:
    """AI Systems Communication Bridge"""
    
    def __init__(self, service_config: Optional[ServiceConfig] = None):
        self.service_config = service_config or get_service_config()
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.processing_contexts: Dict[str, ProcessingContext] = {}
        self.system_dependencies = {
            ProcessingStage.SCENE_DETECTION: [],
            ProcessingStage.TRANSCRIPTION: [ProcessingStage.SCENE_DETECTION],
            ProcessingStage.CLIP_EXTRACTION: [ProcessingStage.SCENE_DETECTION, ProcessingStage.TRANSCRIPTION],
            ProcessingStage.SUBTITLE_GENERATION: [ProcessingStage.TRANSCRIPTION],
            ProcessingStage.VIDEO_PROCESSING: [ProcessingStage.CLIP_EXTRACTION, ProcessingStage.SUBTITLE_GENERATION]
        }
    
    def get_circuit_breaker(self, service_name: str) -> CircuitBreaker:
        """Get or create circuit breaker for service"""
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker()
        return self.circuit_breakers[service_name]
    
    async def process_video_coordinated(self, video_id: str, video_path: str) -> Dict[str, Any]:
        """Coordinate processing across all AI systems in optimal order"""
        logger.info(f"[BRIDGE] Starting coordinated processing for video {video_id}")
        
        # Initialize processing context
        context = ProcessingContext(
            video_id=video_id,
            video_path=video_path
        )
        self.processing_contexts[video_id] = context
        
        results = {}
        processing_start = time.time()
        
        try:
            # Stage 1: Scene Detection (runs first to inform other systems)
            logger.info("[BRIDGE] Stage 1: Scene Detection")
            scene_result = await self._process_stage(
                ProcessingStage.SCENE_DETECTION, 
                context,
                {"video_path": video_path}
            )
            
            if scene_result.get('success', False):
                context.scene_boundaries = scene_result.get('data', {}).get('scene_boundaries', [])
                results['scene_detection'] = scene_result
                logger.info(f"[BRIDGE] Scene detection completed: {len(context.scene_boundaries)} scenes found")
            
            # Stage 2: Transcription (with scene awareness)
            logger.info("[BRIDGE] Stage 2: Transcription")
            transcription_result = await self._process_stage(
                ProcessingStage.TRANSCRIPTION,
                context,
                {"video_path": video_path, "scene_boundaries": context.scene_boundaries}
            )
            
            if transcription_result.get('success', False):
                context.transcription_data = transcription_result.get('data', {})
                results['transcription'] = transcription_result
                logger.info("[BRIDGE] Transcription completed")
            
            # Stage 3: Clip Extraction (scene-aware and transcription-aware)
            logger.info("[BRIDGE] Stage 3: Scene-Aware Clip Extraction")
            clip_result = await self._process_stage(
                ProcessingStage.CLIP_EXTRACTION,
                context,
                {
                    "video_path": video_path,
                    "segments": context.get_scene_aware_segments(),
                    "scene_boundaries": context.scene_boundaries,
                    "transcription_data": context.transcription_data
                }
            )
            
            if clip_result.get('success', False):
                context.clip_candidates = clip_result.get('data', {}).get('clips', [])
                results['clip_extraction'] = clip_result
                logger.info(f"[BRIDGE] Clip extraction completed: {len(context.clip_candidates)} clips generated")
            
            # Stage 4: Subtitle Generation (with scene timing alignment)
            logger.info("[BRIDGE] Stage 4: Subtitle Generation")
            subtitle_result = await self._process_stage(
                ProcessingStage.SUBTITLE_GENERATION,
                context,
                {
                    "transcription_data": context.transcription_data,
                    "scene_boundaries": context.scene_boundaries,
                    "video_id": video_id
                }
            )
            
            if subtitle_result.get('success', False):
                context.subtitle_chunks = subtitle_result.get('data', {}).get('subtitle_chunks', [])
                results['subtitle_generation'] = subtitle_result
                logger.info("[BRIDGE] Subtitle generation completed")
            
            # Stage 5: Final Video Processing
            logger.info("[BRIDGE] Stage 5: Final Video Processing")
            video_result = await self._process_stage(
                ProcessingStage.VIDEO_PROCESSING,
                context,
                {
                    "video_path": video_path,
                    "clips": context.clip_candidates,
                    "subtitles": context.subtitle_chunks,
                    "scene_boundaries": context.scene_boundaries
                }
            )
            
            if video_result.get('success', False):
                results['video_processing'] = video_result
                logger.info("[BRIDGE] Video processing completed")
            
            # Compile final results
            total_processing_time = time.time() - processing_start
            
            return {
                'success': True,
                'video_id': video_id,
                'video_path': video_path,
                'processing_time': total_processing_time,
                'systems_processed': len([r for r in results.values() if r.get('success', False)]),
                'scene_boundaries_found': len(context.scene_boundaries),
                'clips_generated': len(context.clip_candidates),
                'results': results,
                'processing_context': {
                    'scene_aware_processing': len(context.scene_boundaries) > 0,
                    'transcription_quality': context.transcription_data.get('confidence', 0) if context.transcription_data else 0,
                    'optimal_workflow_used': True
                }
            }
            
        except Exception as e:
            logger.error(f"[BRIDGE] Coordinated processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'video_id': video_id,
                'processing_time': time.time() - processing_start,
                'results': results
            }
        
        finally:
            # Clean up processing context
            if video_id in self.processing_contexts:
                del self.processing_contexts[video_id]
    
    async def _process_stage(self, stage: ProcessingStage, context: ProcessingContext, stage_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a specific stage with circuit breaker protection"""
        service_name = stage.value
        circuit_breaker = self.get_circuit_breaker(service_name)
        
        if not circuit_breaker.can_execute():
            logger.warning(f"[BRIDGE] Circuit breaker open for {service_name}, skipping")
            return {
                'success': False,
                'error': 'Circuit breaker open',
                'stage': stage.value
            }
        
        try:
            start_time = time.time()
            
            # Get service URL
            service_url = self.service_config.get_service_url('ai_orchestrator')
            
            # Prepare request data
            request_data = {
                'video_id': context.video_id,
                'stage': stage.value,
                **stage_data
            }
            
            # Make HTTP request to AI orchestrator
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300)  # 5 minute timeout for AI processing
            ) as session:
                async with session.post(
                    f"{service_url}/process/{stage.value}",
                    json=request_data
                ) as response:
                    
                    if response.status == 200:
                        result_data = await response.json()
                        circuit_breaker.on_success()
                        
                        processing_time = time.time() - start_time
                        return {
                            'success': True,
                            'stage': stage.value,
                            'data': result_data,
                            'processing_time': processing_time
                        }
                    else:
                        error_text = await response.text()
                        circuit_breaker.on_failure()
                        logger.error(f"[BRIDGE] Stage {stage.value} failed with status {response.status}: {error_text}")
                        
                        return {
                            'success': False,
                            'stage': stage.value,
                            'error': f"HTTP {response.status}: {error_text}",
                            'processing_time': time.time() - start_time
                        }
        
        except Exception as e:
            circuit_breaker.on_failure()
            logger.error(f"[BRIDGE] Stage {stage.value} processing error: {e}")
            
            return {
                'success': False,
                'stage': stage.value,
                'error': str(e),
                'processing_time': time.time() - start_time
            }
    
    def get_processing_context(self, video_id: str) -> Optional[ProcessingContext]:
        """Get processing context for video"""
        return self.processing_contexts.get(video_id)
    
    def get_circuit_breaker_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all circuit breakers"""
        return {
            service: {
                'state': cb.state,
                'failure_count': cb.failure_count,
                'last_failure': cb.last_failure_time
            }
            for service, cb in self.circuit_breakers.items()
        }


# Global system bridge instance
_system_bridge: Optional[SystemBridge] = None

def get_system_bridge() -> SystemBridge:
    """Get global system bridge instance"""
    global _system_bridge
    if _system_bridge is None:
        _system_bridge = SystemBridge()
    return _system_bridge