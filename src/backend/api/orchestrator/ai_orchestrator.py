"""
AI Orchestrator for coordinating all Auriel AI systems
Provides unified interface for video processing through all 52 AI systems
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from backend.core.database.postgres_config import get_database
import httpx
import os
from backend.agents.ai_ml.clip_selection.intelligent_clip_selector import IntelligentClipSelector
from backend.agents.ai_ml.video_processing.intelligent_intake_system import IntelligentIntakeSystem
from backend.agents.ai_ml.face_emotion.intelligent_face_emotion_system import IntelligentFaceEmotionSystem
from backend.core.startup.startup_orchestrator import StartupOrchestrator

logger = logging.getLogger(__name__)


class ProcessingStage(Enum):
    """Video processing stages"""
    INTAKE = "intake"
    ANALYSIS = "analysis"
    CLIP_SELECTION = "clip_selection"
    OPTIMIZATION = "optimization"
    EXPORT = "export"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ProcessingJob:
    """Processing job tracking"""
    job_id: str
    video_id: str
    user_id: str
    stage: ProcessingStage
    progress: float
    start_time: datetime
    estimated_completion: Optional[datetime] = None
    error_message: Optional[str] = None
    results: Dict[str, Any] = None


class AIOrchestrator:
    """
    Main AI orchestrator that coordinates all Auriel AI systems
    for comprehensive video processing
    """
    
    def __init__(self):
        """Initialize AI orchestrator"""
        self.logger = logging.getLogger(__name__)
        self.database = get_database()
        self.startup_orchestrator = StartupOrchestrator()
        
        # AI Systems
        self.clip_selector = None
        self.intake_system = None
        self.face_emotion_system = None
        
        # Job tracking
        self.active_jobs: Dict[str, ProcessingJob] = {}
        self.system_status = {
            'initialized': False,
            'systems_loaded': 0,
            'total_systems': 52,
            'ready': False
        }
    
    async def initialize(self) -> Dict[str, Any]:
        """Initialize all AI systems"""
        try:
            self.logger.info("🚀 Initializing AI Orchestrator...")
            
            # Initialize startup orchestrator
            startup_result = await self.startup_orchestrator.startup()
            if not startup_result.get('success', False):
                raise Exception(f"Startup failed: {startup_result.get('error', 'Unknown error')}")
            
            # Initialize AI systems with database integration
            self.logger.info("🤖 Initializing AI systems...")
            
            # Clip selector
            self.clip_selector = IntelligentClipSelector(
                config_path="config/ai/ai_config.json",
                database=self.database
            )
            self.system_status['systems_loaded'] += 1
            
            # Intake system
            self.intake_system = IntelligentIntakeSystem(
                database=self.database
            )
            self.system_status['systems_loaded'] += 1
            
            # Face emotion system
            self.face_emotion_system = IntelligentFaceEmotionSystem(
                database=self.database
            )
            self.system_status['systems_loaded'] += 1
            
            self.system_status['initialized'] = True
            self.system_status['ready'] = True
            
            self.logger.info(f"✅ AI Orchestrator initialized with {self.system_status['systems_loaded']} systems")
            
            return {
                'success': True,
                'message': 'AI Orchestrator initialized successfully',
                'systems_loaded': self.system_status['systems_loaded'],
                'ready': self.system_status['ready']
            }
            
        except Exception as e:
            self.logger.error(f"❌ AI Orchestrator initialization failed: {e}")
            self.system_status['ready'] = False
            return {
                'success': False,
                'error': str(e),
                'systems_loaded': self.system_status['systems_loaded']
            }
    
    async def process_video_full_pipeline(
        self, 
        video_id: str,
        video_path: str,
        user_id: str,
        target_platform: Optional[str] = None,
        target_duration: Optional[float] = None,
        processing_options: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Process video through full AI pipeline
        Returns job_id for tracking progress
        """
        if not self.system_status['ready']:
            raise Exception("AI Orchestrator not ready - call initialize() first")
        
        # Create processing job
        job_id = f"job_{video_id}_{int(datetime.now().timestamp())}"
        
        processing_job = ProcessingJob(
            job_id=job_id,
            video_id=video_id,
            user_id=user_id,
            stage=ProcessingStage.INTAKE,
            progress=0.0,
            start_time=datetime.now(),
            estimated_completion=datetime.now() + timedelta(minutes=30),
            results={}
        )
        
        self.active_jobs[job_id] = processing_job
        
        # Create database processing job record via Supabase
        await self._create_database_job(
            job_id=job_id,
            video_id=video_id,
            video_path=video_path,
            user_id=user_id,
            target_platform=target_platform,
            target_duration=target_duration,
            processing_options=processing_options
        )
        
        # Start processing in background
        asyncio.create_task(self._process_video_pipeline(
            processing_job, video_path, target_platform, target_duration, processing_options
        ))
        
        self.logger.info(f"🚀 Started video processing job {job_id} for video {video_id}")
        
        return job_id
    
    async def _process_video_pipeline(
        self,
        job: ProcessingJob,
        video_path: str,
        target_platform: Optional[str],
        target_duration: Optional[float],
        processing_options: Optional[Dict[str, Any]]
    ):
        """Internal method to process video through full pipeline"""
        try:
            # Stage 1: Video Intake Analysis
            job.stage = ProcessingStage.INTAKE
            job.progress = 10.0
            
            self.logger.info(f"📥 Processing intake for job {job.job_id}")
            
            intake_result = await self.intake_system.analyze_video_async(
                video_path=video_path,
                user_id=job.user_id,
                metadata={
                    'target_platform': target_platform,
                    'target_duration': target_duration
                }
            )
            
            job.results['intake'] = intake_result
            job.progress = 25.0
            
            # Update database progress
            await self._update_database_job(
                job.job_id,
                status='processing',
                stage='intake',
                progress=25.0
            )
            
            # Stage 2: Face/Emotion Analysis
            job.stage = ProcessingStage.ANALYSIS
            job.progress = 30.0
            
            self.logger.info(f"😊 Processing face emotion analysis for job {job.job_id}")
            
            emotion_result = await self.face_emotion_system.analyze_emotions_async(
                video_path=video_path,
                user_id=job.user_id,
                analysis_options=processing_options or {}
            )
            
            job.results['face_emotion'] = emotion_result
            job.progress = 50.0
            
            # Update database progress
            await self._update_database_job(
                job.job_id,
                status='processing',
                stage='analysis',
                progress=50.0
            )
            
            # Stage 3: Clip Selection
            job.stage = ProcessingStage.CLIP_SELECTION
            job.progress = 60.0
            
            self.logger.info(f"✂️ Processing clip selection for job {job.job_id}")
            
            # Use face emotion data in clip selection
            clip_selection_config = {
                'target_platform': target_platform,
                'target_duration': target_duration,
                'emotion_data': emotion_result,
                'intake_data': intake_result
            }
            
            clip_result = await self.clip_selector.select_clips_async(
                video_path=video_path,
                config=clip_selection_config,
                user_id=job.user_id
            )
            
            job.results['clips'] = clip_result
            job.progress = 85.0
            
            # Update database progress
            await self._update_database_job(
                job.job_id,
                status='processing',
                stage='clip_selection',
                progress=85.0
            )
            
            # Stage 4: Export/Optimization
            job.stage = ProcessingStage.OPTIMIZATION
            job.progress = 90.0
            
            # Generate final recommendations
            final_result = self._generate_final_recommendations(
                intake_result, emotion_result, clip_result, target_platform
            )
            
            job.results['final_recommendations'] = final_result
            job.progress = 100.0
            job.stage = ProcessingStage.COMPLETED
            
            # Save clips to database
            await self._save_clips_to_database(
                job.video_id,
                job.user_id,
                clip_result,
                final_result
            )
            
            # Update database via Supabase
            await self._update_database_job(
                job.job_id,
                status='completed',
                stage=job.stage.value,
                progress=100.0,
                results=job.results,
                processing_time=(datetime.now() - job.start_time).total_seconds()
            )
            
            self.logger.info(f"✅ Completed video processing job {job.job_id}")
            
        except Exception as e:
            job.stage = ProcessingStage.FAILED
            job.error_message = str(e)
            
            # Update database via Supabase
            await self._update_database_job(
                job.job_id,
                status='failed',
                stage=job.stage.value,
                progress=job.progress,
                error_message=str(e)
            )
            
            self.logger.error(f"❌ Failed video processing job {job.job_id}: {e}")
    
    def _generate_final_recommendations(
        self,
        intake_result: Dict[str, Any],
        emotion_result: Dict[str, Any],
        clip_result: Dict[str, Any],
        target_platform: Optional[str]
    ) -> Dict[str, Any]:
        """Generate final processing recommendations"""
        
        recommendations = {
            'platform_optimization': {},
            'content_suggestions': [],
            'technical_improvements': [],
            'viral_potential_score': 0.0,
            'confidence_score': 0.0
        }
        
        # Platform-specific recommendations
        if target_platform:
            platform_config = {
                'tiktok': {
                    'optimal_duration': 15.0,
                    'hook_importance': 0.8,
                    'quick_cuts': True
                },
                'youtube_shorts': {
                    'optimal_duration': 30.0,
                    'story_arc': True,
                    'clear_audio': True
                },
                'instagram_reels': {
                    'optimal_duration': 20.0,
                    'visual_appeal': True,
                    'music_sync': True
                }
            }
            
            if target_platform in platform_config:
                recommendations['platform_optimization'] = platform_config[target_platform]
        
        # Content suggestions based on emotion analysis
        if emotion_result and 'dominant_emotions' in emotion_result:
            dominant_emotions = emotion_result['dominant_emotions']
            
            if 'happy' in dominant_emotions:
                recommendations['content_suggestions'].append("Emphasize joyful moments for higher engagement")
            
            if 'surprise' in dominant_emotions:
                recommendations['content_suggestions'].append("Use surprise elements as hook points")
        
        # Technical improvements from intake analysis
        if intake_result and 'technical_analysis' in intake_result:
            tech_analysis = intake_result['technical_analysis']
            
            if tech_analysis.get('audio_quality', 0) < 0.7:
                recommendations['technical_improvements'].append("Consider audio enhancement")
            
            if tech_analysis.get('video_quality', 0) < 0.7:
                recommendations['technical_improvements'].append("Consider video quality improvement")
        
        # Calculate overall scores
        clip_scores = [clip.get('overall_score', 0) for clip in clip_result.get('selected_clips', [])]
        if clip_scores:
            recommendations['viral_potential_score'] = sum(clip_scores) / len(clip_scores)
            recommendations['confidence_score'] = min(clip_scores)  # Most conservative estimate
        
        return recommendations
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get processing job status"""
        if job_id not in self.active_jobs:
            return None
        
        job = self.active_jobs[job_id]
        
        return {
            'job_id': job.job_id,
            'video_id': job.video_id,
            'user_id': job.user_id,
            'stage': job.stage.value,
            'progress': job.progress,
            'start_time': job.start_time.isoformat(),
            'estimated_completion': job.estimated_completion.isoformat() if job.estimated_completion else None,
            'error_message': job.error_message,
            'results_available': bool(job.results),
            'current_stage_description': self._get_stage_description(job.stage)
        }
    
    def _get_stage_description(self, stage: ProcessingStage) -> str:
        """Get human-readable stage description"""
        descriptions = {
            ProcessingStage.INTAKE: "Analyzing video metadata and quality",
            ProcessingStage.ANALYSIS: "Running AI analysis on video content", 
            ProcessingStage.CLIP_SELECTION: "Selecting optimal clips for viral potential",
            ProcessingStage.OPTIMIZATION: "Generating recommendations and optimizations",
            ProcessingStage.EXPORT: "Preparing final results",
            ProcessingStage.COMPLETED: "Processing completed successfully",
            ProcessingStage.FAILED: "Processing failed - check error message"
        }
        
        return descriptions.get(stage, "Unknown stage")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        return {
            'system_ready': self.system_status['ready'],
            'systems_loaded': self.system_status['systems_loaded'],
            'total_systems_target': self.system_status['total_systems'],
            'active_jobs': len(self.active_jobs),
            'database_connected': self.database is not None,
            'components': {
                'clip_selector': self.clip_selector is not None,
                'intake_system': self.intake_system is not None,
                'face_emotion_system': self.face_emotion_system is not None
            }
        }
    
    async def _create_database_job(self, job_id: str, video_id: str, video_path: str,
                                 user_id: str, target_platform: Optional[str],
                                 target_duration: Optional[float],
                                 processing_options: Optional[Dict[str, Any]]):
        """Create job record in Supabase database"""
        try:
            supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
            supabase_key = os.getenv("SUPABASE_ANON_KEY", "")
            
            async with httpx.AsyncClient() as client:
                headers = {
                    "apikey": supabase_key,
                    "Authorization": f"Bearer {supabase_key}",
                    "Content-Type": "application/json"
                }
                
                response = await client.post(
                    f"{supabase_url}/rest/v1/processing_jobs",
                    headers=headers,
                    json={
                        "upload_id": video_id,
                        "job_id": job_id,
                        "user_id": user_id,
                        "storage_path": video_path,
                        "status": "processing",
                        "stage": "intake",
                        "progress": 0.0,
                        "metadata": {
                            "target_platform": target_platform,
                            "target_duration": target_duration,
                            "processing_options": processing_options or {}
                        }
                    }
                )
                
                if response.status_code not in [200, 201]:
                    self.logger.warning(f"Failed to create database job: {response.status_code}")
                    
        except Exception as e:
            self.logger.error(f"Error creating database job: {e}")
    
    async def _update_database_job(self, job_id: str, status: str, stage: str,
                                 progress: float, results: Optional[Dict[str, Any]] = None,
                                 error_message: Optional[str] = None,
                                 processing_time: Optional[float] = None):
        """Update job record in Supabase database"""
        try:
            supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
            supabase_key = os.getenv("SUPABASE_ANON_KEY", "")
            
            async with httpx.AsyncClient() as client:
                headers = {
                    "apikey": supabase_key,
                    "Authorization": f"Bearer {supabase_key}",
                    "Content-Type": "application/json"
                }
                
                update_data = {
                    "status": status,
                    "stage": stage,
                    "progress": progress
                }
                
                if results:
                    update_data["results"] = results
                    
                if error_message:
                    update_data["error_message"] = error_message
                    
                if processing_time:
                    update_data["processing_time_seconds"] = processing_time
                    
                if status == "completed":
                    update_data["completed_at"] = datetime.now().isoformat()
                
                response = await client.patch(
                    f"{supabase_url}/rest/v1/processing_jobs?job_id=eq.{job_id}",
                    headers=headers,
                    json=update_data
                )
                
                if response.status_code not in [200, 204]:
                    self.logger.warning(f"Failed to update database job: {response.status_code}")
                    
        except Exception as e:
            self.logger.error(f"Error updating database job: {e}")
    
    async def _save_clips_to_database(
        self,
        video_id: str,
        user_id: str,
        clip_result: Dict[str, Any],
        final_result: Dict[str, Any]
    ):
        """Save generated clips to video_clips table in database"""
        try:
            supabase_url = os.getenv("SUPABASE_URL", "http://localhost:54321")
            supabase_key = os.getenv("SUPABASE_ANON_KEY", "")
            
            async with httpx.AsyncClient() as client:
                headers = {
                    "apikey": supabase_key,
                    "Authorization": f"Bearer {supabase_key}",
                    "Content-Type": "application/json"
                }
                
                # Extract clips from result
                clips = clip_result.get('selected_clips', [])
                
                for i, clip in enumerate(clips):
                    # Generate clip data for database
                    clip_data = {
                        "video_id": video_id,
                        "start_time": float(clip.get('start_time', 0)),
                        "end_time": float(clip.get('end_time', 0)),
                        "title": f"AI Clip {i+1}",
                        "description": clip.get('description', ''),
                        "ai_generated": True,
                        "ai_confidence_score": float(clip.get('confidence', 0.0)),
                        "viral_score": float(clip.get('overall_score', 0.0)),
                        "engagement_prediction": {
                            "views": clip.get('predicted_views', 0),
                            "likes": clip.get('predicted_likes', 0),
                            "shares": clip.get('predicted_shares', 0),
                            "comments": clip.get('predicted_comments', 0),
                            "viral_potential": clip.get('viral_potential', 0.0),
                            "platform_scores": clip.get('platform_scores', {}),
                            "ai_insights": {
                                "hook_strength": clip.get('hook_strength', 0.0),
                                "emotional_impact": clip.get('emotional_impact', 0.0),
                                "trend_alignment": clip.get('trend_alignment', 0.0),
                                "audio_quality": clip.get('audio_quality', 0.0),
                                "visual_appeal": clip.get('visual_appeal', 0.0),
                                "pacing_score": clip.get('pacing_score', 0.0)
                            }
                        },
                        "tags": clip.get('tags', ['ai-generated']),
                        "created_by": user_id
                    }
                    
                    # Add platform-specific optimization data
                    if 'platform_optimization' in final_result:
                        clip_data["engagement_prediction"]["platform_optimization"] = final_result['platform_optimization']
                    
                    # Add content suggestions as tags
                    if 'content_suggestions' in final_result:
                        clip_data["tags"].extend([s.replace(' ', '_').lower() for s in final_result['content_suggestions'][:3]])
                    
                    response = await client.post(
                        f"{supabase_url}/rest/v1/video_clips",
                        headers=headers,
                        json=clip_data
                    )
                    
                    if response.status_code not in [200, 201]:
                        self.logger.warning(f"Failed to save clip {i+1} to database: {response.status_code}")
                        self.logger.debug(f"Response: {response.text}")
                    else:
                        self.logger.info(f"✅ Saved clip {i+1} to database for video {video_id}")
                        
        except Exception as e:
            self.logger.error(f"Error saving clips to database: {e}")
    
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check"""
        health_status = {
            'overall_health': 'healthy',
            'components': {},
            'database': False,
            'processing_capability': False
        }
        
        try:
            # Check database connection
            health_status['database'] = self.database is not None
            
            # Check AI systems
            health_status['components']['clip_selector'] = self.clip_selector is not None
            health_status['components']['intake_system'] = self.intake_system is not None  
            health_status['components']['face_emotion_system'] = self.face_emotion_system is not None
            
            # Check processing capability
            all_systems_ready = all(health_status['components'].values())
            health_status['processing_capability'] = all_systems_ready and health_status['database']
            
            if not health_status['processing_capability']:
                health_status['overall_health'] = 'unhealthy'
            
        except Exception as e:
            health_status['overall_health'] = 'unhealthy'
            health_status['error'] = str(e)
        
        return health_status


# Global orchestrator instance
_orchestrator_instance = None

def get_ai_orchestrator() -> AIOrchestrator:
    """Get global AI orchestrator instance"""
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = AIOrchestrator()
    return _orchestrator_instance