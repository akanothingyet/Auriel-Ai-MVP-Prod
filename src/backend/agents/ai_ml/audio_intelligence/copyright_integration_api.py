"""
Copyright Integration API System - Checkpoint 3.3
Comprehensive API system for Phase 4 (transcription intelligence) integration.
"""

import os
import json
import sqlite3
import asyncio
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union, Callable
from dataclasses import dataclass, asdict
from pathlib import Path
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed

# Import our copyright system components
from .copyright_fingerprinting_engine import (
    AudioFingerprintEngine, AudioFingerprint, CopyrightMatch
)
from .copyright_database_manager import (
    CopyrightDatabaseManager, MusicTrack, CopyrightRiskProfile
)
from .music_alternative_engine import (
    MusicAlternativeEngine, AlternativeRecommendation, MusicSimilarityScore
)
from .fair_use_analyzer import (
    FairUseAnalyzer, FairUseAnalysis, LegalComplianceReport
)

@dataclass
class CopyrightAnalysisRequest:
    """Copyright analysis request structure"""
    request_id: str
    audio_file_path: Optional[str] = None
    audio_fingerprint: Optional[str] = None
    content_metadata: Dict[str, Any] = None
    usage_context: Dict[str, Any] = None
    target_platforms: List[str] = None
    analysis_options: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.content_metadata is None:
            self.content_metadata = {}
        if self.usage_context is None:
            self.usage_context = {}
        if self.target_platforms is None:
            self.target_platforms = ["youtube", "tiktok", "instagram"]
        if self.analysis_options is None:
            self.analysis_options = {
                "include_alternatives": True,
                "include_fair_use": True,
                "include_compliance": True,
                "similarity_threshold": 0.7
            }

@dataclass
class CopyrightAnalysisResponse:
    """Comprehensive copyright analysis response"""
    request_id: str
    analysis_status: str  # "success", "warning", "error"
    processing_time: float
    
    # Core analysis results
    fingerprint_analysis: Optional[Dict[str, Any]] = None
    copyright_match: Optional[CopyrightMatch] = None
    risk_assessment: Optional[CopyrightRiskProfile] = None
    
    # Alternative suggestions
    alternatives: List[AlternativeRecommendation] = None
    
    # Legal analysis
    fair_use_analysis: Optional[FairUseAnalysis] = None
    compliance_report: Optional[LegalComplianceReport] = None
    
    # Summary and recommendations
    overall_risk_level: str = "unknown"
    recommended_action: str = "manual_review"
    action_confidence: float = 0.0
    
    # Detailed recommendations
    immediate_actions: List[str] = None
    long_term_recommendations: List[str] = None
    monitoring_requirements: List[str] = None
    
    # Integration data for Phase 4
    transcription_metadata: Dict[str, Any] = None
    platform_specific_guidance: Dict[str, Dict[str, Any]] = None
    
    timestamp: str = None
    
    def __post_init__(self):
        if self.alternatives is None:
            self.alternatives = []
        if self.immediate_actions is None:
            self.immediate_actions = []
        if self.long_term_recommendations is None:
            self.long_term_recommendations = []
        if self.monitoring_requirements is None:
            self.monitoring_requirements = []
        if self.transcription_metadata is None:
            self.transcription_metadata = {}
        if self.platform_specific_guidance is None:
            self.platform_specific_guidance = {}
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

class CopyrightIntegrationAPI:
    """
    Comprehensive copyright integration API for Phase 4 transcription intelligence system.
    Provides unified interface to all copyright protection capabilities.
    """
    
    def __init__(self, db_path: str = "data/copyright_database.db"):
        self.db_path = db_path
        self.logger = self._setup_logging()
        
        # Initialize core components
        self.fingerprint_engine = AudioFingerprintEngine(db_path)
        self.database_manager = CopyrightDatabaseManager(db_path)
        self.alternative_engine = MusicAlternativeEngine(db_path)
        self.fair_use_analyzer = FairUseAnalyzer(db_path)
        
        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # API rate limiting and caching
        self.request_cache = {}
        self.cache_expiry = timedelta(hours=1)
        
        # Integration callbacks for Phase 4
        self.transcription_callbacks: List[Callable] = []
        
        # Performance tracking
        self.performance_metrics = {
            "total_requests": 0,
            "successful_analyses": 0,
            "cache_hits": 0,
            "average_processing_time": 0.0
        }
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for copyright integration API"""
        logger = logging.getLogger("CopyrightIntegrationAPI")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    # ===== PRIMARY API METHODS FOR PHASE 4 INTEGRATION =====
    
    async def analyze_copyright_comprehensive(self, request: CopyrightAnalysisRequest) -> CopyrightAnalysisResponse:
        """
        Main API method for comprehensive copyright analysis.
        Used by Phase 4 transcription intelligence for audio copyright checking.
        """
        start_time = datetime.now()
        self.performance_metrics["total_requests"] += 1
        
        try:
            # Check cache first
            cache_key = self._generate_cache_key(request)
            cached_result = self._get_cached_result(cache_key)
            if cached_result:
                self.performance_metrics["cache_hits"] += 1
                return cached_result
            
            self.logger.info(f"Starting comprehensive copyright analysis: {request.request_id}")
            
            # Initialize response
            response = CopyrightAnalysisResponse(
                request_id=request.request_id,
                analysis_status="processing",
                processing_time=0.0
            )
            
            # Run parallel analysis tasks
            analysis_tasks = []
            
            # 1. Audio fingerprinting and copyright matching
            if request.audio_file_path:
                analysis_tasks.append(self._analyze_audio_fingerprint(request))
            elif request.audio_fingerprint:
                analysis_tasks.append(self._analyze_existing_fingerprint(request))
            
            # 2. Risk assessment
            analysis_tasks.append(self._assess_copyright_risk(request))
            
            # 3. Alternative recommendations (if requested)
            if request.analysis_options.get("include_alternatives", True):
                analysis_tasks.append(self._find_safe_alternatives(request))
            
            # 4. Fair use analysis (if requested)
            if request.analysis_options.get("include_fair_use", True):
                analysis_tasks.append(self._analyze_fair_use_comprehensive(request))
            
            # 5. Legal compliance assessment (if requested) 
            if request.analysis_options.get("include_compliance", True):
                analysis_tasks.append(self._assess_legal_compliance(request))
            
            # Execute all analyses in parallel
            analysis_results = await asyncio.gather(*analysis_tasks, return_exceptions=True)
            
            # Process results
            await self._process_analysis_results(response, analysis_results, request)
            
            # Generate final recommendations
            await self._generate_comprehensive_recommendations(response, request)
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            response.processing_time = processing_time
            response.analysis_status = "success"
            
            # Update performance metrics
            self.performance_metrics["successful_analyses"] += 1
            self._update_average_processing_time(processing_time)
            
            # Cache result
            self._cache_result(cache_key, response)
            
            # Trigger Phase 4 callbacks
            await self._trigger_transcription_callbacks(request, response)
            
            self.logger.info(f"Copyright analysis completed: {request.request_id} ({processing_time:.2f}s)")
            
            return response
            
        except Exception as e:
            self.logger.error(f"Copyright analysis failed: {str(e)}")
            return self._create_error_response(request, str(e))
    
    async def quick_copyright_check(self, audio_file_path: str, 
                                  platforms: List[str] = None) -> Dict[str, Any]:
        """
        Quick copyright check for Phase 4 real-time processing.
        Returns simplified risk assessment for immediate use.
        """
        try:
            if platforms is None:
                platforms = ["youtube", "tiktok", "instagram"]
            
            # Generate fingerprint
            fingerprint = await self.fingerprint_engine.generate_fingerprint(audio_file_path)
            if not fingerprint:
                return {
                    "status": "error",
                    "risk_level": "unknown",
                    "message": "Could not generate audio fingerprint",
                    "safe_to_use": False
                }
            
            # Check against database
            copyright_match = await self.fingerprint_engine.check_copyright(fingerprint)
            
            # Simple risk determination
            if copyright_match.risk_level == "low":
                safe_to_use = True
                message = "Low copyright risk detected"
            elif copyright_match.risk_level == "medium":
                safe_to_use = False
                message = "Medium copyright risk - review recommended"
            else:
                safe_to_use = False
                message = f"High copyright risk - {copyright_match.risk_level.upper()}"
            
            return {
                "status": "success",
                "risk_level": copyright_match.risk_level,
                "similarity_score": copyright_match.similarity_score,
                "matched_title": copyright_match.title,
                "safe_to_use": safe_to_use,
                "message": message,
                "platforms": {platform: {"safe": safe_to_use} for platform in platforms}
            }
            
        except Exception as e:
            self.logger.error(f"Quick copyright check failed: {str(e)}")
            return {
                "status": "error",
                "risk_level": "unknown",
                "message": f"Analysis failed: {str(e)}",
                "safe_to_use": False
            }
    
    async def get_safe_music_alternatives(self, query_criteria: Dict[str, Any],
                                        limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get safe music alternatives for Phase 4 transcription systems.
        Used when copyrighted audio is detected and alternatives are needed.
        """
        try:
            # Convert criteria to alternative engine format
            alternatives = await self.alternative_engine.find_alternatives(
                query_track=query_criteria,
                num_alternatives=limit,
                require_safe=True,
                min_similarity=query_criteria.get("min_similarity", 0.3)
            )
            
            # Convert to simple format for Phase 4
            result = []
            for alt in alternatives:
                result.append({
                    "track_id": alt.track_id,
                    "title": alt.title,
                    "artist": alt.artist,
                    "similarity_score": alt.similarity_score.overall_similarity,
                    "license_type": alt.license_type,
                    "source": alt.source,
                    "reason": alt.recommendation_reason,
                    "safe_to_use": alt.copyright_status == "safe"
                })
            
            return result
            
        except Exception as e:
            self.logger.error(f"Safe alternatives lookup failed: {str(e)}")
            return []
    
    async def register_transcription_callback(self, callback: Callable):
        """Register callback for Phase 4 transcription integration"""
        self.transcription_callbacks.append(callback)
        self.logger.info("Transcription callback registered")
    
    async def batch_copyright_analysis(self, audio_files: List[str],
                                     batch_options: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Batch copyright analysis for Phase 4 bulk processing.
        Optimized for processing multiple audio files efficiently.
        """
        if batch_options is None:
            batch_options = {"parallel_limit": 4, "include_alternatives": False}
        
        try:
            # Process in parallel batches
            parallel_limit = batch_options.get("parallel_limit", 4)
            results = []
            
            for i in range(0, len(audio_files), parallel_limit):
                batch = audio_files[i:i + parallel_limit]
                batch_tasks = [
                    self.quick_copyright_check(audio_file)
                    for audio_file in batch
                ]
                
                batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                
                for audio_file, result in zip(batch, batch_results):
                    if isinstance(result, Exception):
                        results.append({
                            "audio_file": audio_file,
                            "status": "error",
                            "message": str(result)
                        })
                    else:
                        result["audio_file"] = audio_file
                        results.append(result)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Batch copyright analysis failed: {str(e)}")
            return [{"status": "error", "message": str(e)} for _ in audio_files]
    
    # ===== CORE ANALYSIS METHODS =====
    
    async def _analyze_audio_fingerprint(self, request: CopyrightAnalysisRequest) -> Dict[str, Any]:
        """Analyze audio fingerprint and find matches"""
        try:
            fingerprint = await self.fingerprint_engine.generate_fingerprint(request.audio_file_path)
            if not fingerprint:
                return {"type": "fingerprint", "status": "error", "message": "Could not generate fingerprint"}
            
            copyright_match = await self.fingerprint_engine.check_copyright(fingerprint)
            
            return {
                "type": "fingerprint",
                "status": "success",
                "fingerprint": fingerprint,
                "copyright_match": copyright_match
            }
            
        except Exception as e:
            return {"type": "fingerprint", "status": "error", "message": str(e)}
    
    async def _analyze_existing_fingerprint(self, request: CopyrightAnalysisRequest) -> Dict[str, Any]:
        """Analyze existing fingerprint"""
        try:
            # Create fingerprint object from existing data
            fingerprint = AudioFingerprint(
                track_id=request.request_id,
                fingerprint=request.audio_fingerprint,
                duration=request.content_metadata.get("duration", 0),
                sample_rate=11025,
                source="external"
            )
            
            copyright_match = await self.fingerprint_engine.check_copyright(fingerprint)
            
            return {
                "type": "fingerprint",
                "status": "success",
                "fingerprint": fingerprint,
                "copyright_match": copyright_match
            }
            
        except Exception as e:
            return {"type": "fingerprint", "status": "error", "message": str(e)}
    
    async def _assess_copyright_risk(self, request: CopyrightAnalysisRequest) -> Dict[str, Any]:
        """Assess copyright risk profile"""
        try:
            # Create mock track for risk assessment
            track = MusicTrack(
                track_id=request.request_id,
                title=request.content_metadata.get("title", "Unknown"),
                artist=request.content_metadata.get("artist", "Unknown"),
                genre=request.content_metadata.get("genre", "unknown"),
                copyright_status=request.content_metadata.get("copyright_status", "unknown"),
                license_type=request.content_metadata.get("license_type", "unknown"),
                source=request.content_metadata.get("source", "unknown")
            )
            
            await self.database_manager.add_music_track(track)
            risk_profile = await self.database_manager._assess_track_risk(track.track_id)
            
            return {
                "type": "risk_assessment",
                "status": "success",
                "risk_profile": risk_profile
            }
            
        except Exception as e:
            return {"type": "risk_assessment", "status": "error", "message": str(e)}
    
    async def _find_safe_alternatives(self, request: CopyrightAnalysisRequest) -> Dict[str, Any]:
        """Find safe alternatives"""
        try:
            query_track = {
                "title": request.content_metadata.get("title", ""),
                "artist": request.content_metadata.get("artist", ""),
                "genre": request.content_metadata.get("genre", ""),
                "mood": request.content_metadata.get("mood", ""),
                "energy_level": request.content_metadata.get("energy_level", ""),
                "tags": request.content_metadata.get("tags", [])
            }
            
            alternatives = await self.alternative_engine.find_alternatives(
                query_track=query_track,
                num_alternatives=request.analysis_options.get("max_alternatives", 10),
                min_similarity=request.analysis_options.get("similarity_threshold", 0.3)
            )
            
            return {
                "type": "alternatives",
                "status": "success",
                "alternatives": alternatives
            }
            
        except Exception as e:
            return {"type": "alternatives", "status": "error", "message": str(e)}
    
    async def _analyze_fair_use_comprehensive(self, request: CopyrightAnalysisRequest) -> Dict[str, Any]:
        """Comprehensive fair use analysis"""
        try:
            fair_use_analysis = await self.fair_use_analyzer.analyze_fair_use(
                content_metadata=request.content_metadata,
                usage_context=request.usage_context
            )
            
            return {
                "type": "fair_use",
                "status": "success",
                "analysis": fair_use_analysis
            }
            
        except Exception as e:
            return {"type": "fair_use", "status": "error", "message": str(e)}
    
    async def _assess_legal_compliance(self, request: CopyrightAnalysisRequest) -> Dict[str, Any]:
        """Assess legal compliance"""
        try:
            compliance_report = await self.fair_use_analyzer.generate_compliance_report(
                content_metadata=request.content_metadata,
                target_platforms=request.target_platforms
            )
            
            return {
                "type": "compliance",
                "status": "success",
                "report": compliance_report
            }
            
        except Exception as e:
            return {"type": "compliance", "status": "error", "message": str(e)}
    
    # ===== RESULT PROCESSING =====
    
    async def _process_analysis_results(self, response: CopyrightAnalysisResponse,
                                      results: List[Any], request: CopyrightAnalysisRequest):
        """Process analysis results into response"""
        for result in results:
            if isinstance(result, Exception):
                self.logger.warning(f"Analysis task failed: {str(result)}")
                continue
            
            if not isinstance(result, dict) or result.get("status") != "success":
                continue
            
            result_type = result.get("type")
            
            if result_type == "fingerprint":
                response.fingerprint_analysis = {
                    "fingerprint": asdict(result["fingerprint"]),
                    "has_match": result["copyright_match"].similarity_score > 0
                }
                response.copyright_match = result["copyright_match"]
            
            elif result_type == "risk_assessment":
                response.risk_assessment = result["risk_profile"]
            
            elif result_type == "alternatives":
                response.alternatives = result["alternatives"]
            
            elif result_type == "fair_use":
                response.fair_use_analysis = result["analysis"]
            
            elif result_type == "compliance":
                response.compliance_report = result["report"]
    
    async def _generate_comprehensive_recommendations(self, response: CopyrightAnalysisResponse,
                                                    request: CopyrightAnalysisRequest):
        """Generate comprehensive recommendations based on all analyses"""
        immediate_actions = []
        long_term_recommendations = []
        monitoring_requirements = []
        
        # Determine overall risk level
        risk_factors = []
        
        if response.copyright_match:
            risk_factors.append(response.copyright_match.risk_level)
        
        if response.risk_assessment:
            risk_factors.append(response.risk_assessment.risk_level)
        
        if response.compliance_report:
            compliance_risk = self._compliance_level_to_risk(response.compliance_report.compliance_level)
            risk_factors.append(compliance_risk)
        
        # Determine overall risk (take highest)
        risk_priority = {"low": 1, "medium": 2, "high": 3, "critical": 4}
        if risk_factors:
            response.overall_risk_level = max(risk_factors, key=lambda x: risk_priority.get(x, 0))
        else:
            response.overall_risk_level = "unknown"
        
        # Generate action recommendations
        if response.overall_risk_level == "critical":
            response.recommended_action = "do_not_use"
            response.action_confidence = 0.9
            immediate_actions.extend([
                "🚨 DO NOT USE: Critical copyright risk detected",
                "Replace with confirmed royalty-free alternative immediately",
                "Remove any existing published content using this audio"
            ])
        
        elif response.overall_risk_level == "high":
            response.recommended_action = "use_alternative"
            response.action_confidence = 0.8
            immediate_actions.extend([
                "⚠️ HIGH RISK: Strongly recommend using alternative",
                "If proceeding, implement comprehensive legal protection",
                "Monitor closely for copyright claims"
            ])
        
        elif response.overall_risk_level == "medium":
            response.recommended_action = "proceed_with_caution"
            response.action_confidence = 0.6
            immediate_actions.extend([
                "⚡ MEDIUM RISK: Proceed with enhanced monitoring",
                "Consider fair use documentation if applicable",
                "Have takedown response plan ready"
            ])
        
        else:  # low or unknown
            response.recommended_action = "proceed_normally"
            response.action_confidence = 0.7
            immediate_actions.append("✅ Proceed with standard copyright monitoring")
        
        # Add specific recommendations from sub-analyses
        if response.fair_use_analysis:
            immediate_actions.extend(response.fair_use_analysis.recommendations[:3])
            long_term_recommendations.extend(response.fair_use_analysis.risk_mitigation)
        
        if response.compliance_report:
            immediate_actions.extend(response.compliance_report.required_actions)
            long_term_recommendations.extend(response.compliance_report.recommended_actions)
            monitoring_requirements.extend(response.compliance_report.monitoring_requirements)
        
        # Platform-specific guidance
        platform_guidance = {}
        for platform in request.target_platforms:
            guidance = self._generate_platform_specific_guidance(platform, response.overall_risk_level)
            platform_guidance[platform] = guidance
        
        # Transcription-specific metadata for Phase 4
        transcription_metadata = {
            "copyright_safe": response.overall_risk_level in ["low", "unknown"],
            "requires_monitoring": response.overall_risk_level in ["medium", "high"],
            "blocked_platforms": [p for p, g in platform_guidance.items() if not g.get("safe_to_use", True)],
            "alternative_count": len(response.alternatives) if response.alternatives else 0,
            "fair_use_applicable": response.fair_use_analysis.likelihood in ["high", "very_high"] if response.fair_use_analysis else False
        }
        
        # Update response
        response.immediate_actions = immediate_actions
        response.long_term_recommendations = long_term_recommendations
        response.monitoring_requirements = monitoring_requirements
        response.platform_specific_guidance = platform_guidance
        response.transcription_metadata = transcription_metadata
    
    def _compliance_level_to_risk(self, compliance_level: str) -> str:
        """Convert compliance level to risk level"""
        mapping = {
            "fully_compliant": "low",
            "compliant": "low",
            "moderate": "medium",
            "risky": "high",
            "non_compliant": "critical"
        }
        return mapping.get(compliance_level, "medium")
    
    def _generate_platform_specific_guidance(self, platform: str, risk_level: str) -> Dict[str, Any]:
        """Generate platform-specific guidance"""
        platform_info = self.fingerprint_engine._platform_guidelines.get(platform, {})
        
        guidance = {
            "platform": platform,
            "safe_to_use": risk_level == "low",
            "monitoring_required": risk_level in ["medium", "high", "critical"],
            "recommendations": []
        }
        
        if platform_info.get("content_id_system") and risk_level != "low":
            guidance["recommendations"].append(f"{platform}: High probability of automated detection")
        
        if not platform_info.get("fair_use_protection") and risk_level != "low":
            guidance["recommendations"].append(f"{platform}: Limited fair use protection")
            guidance["safe_to_use"] = False
        
        return guidance
    
    # ===== UTILITY METHODS =====
    
    def _generate_cache_key(self, request: CopyrightAnalysisRequest) -> str:
        """Generate cache key for request"""
        key_data = {
            "audio_fingerprint": request.audio_fingerprint,
            "content_metadata": request.content_metadata,
            "usage_context": request.usage_context,
            "analysis_options": request.analysis_options
        }
        return hashlib.md5(json.dumps(key_data, sort_keys=True).encode()).hexdigest()
    
    def _get_cached_result(self, cache_key: str) -> Optional[CopyrightAnalysisResponse]:
        """Get cached result if still valid"""
        if cache_key in self.request_cache:
            cached_data, timestamp = self.request_cache[cache_key]
            if datetime.now() - timestamp < self.cache_expiry:
                return cached_data
            else:
                del self.request_cache[cache_key]
        return None
    
    def _cache_result(self, cache_key: str, response: CopyrightAnalysisResponse):
        """Cache analysis result"""
        self.request_cache[cache_key] = (response, datetime.now())
        
        # Clean old cache entries
        current_time = datetime.now()
        expired_keys = [
            key for key, (_, timestamp) in self.request_cache.items()
            if current_time - timestamp > self.cache_expiry
        ]
        for key in expired_keys:
            del self.request_cache[key]
    
    def _update_average_processing_time(self, processing_time: float):
        """Update average processing time metric"""
        current_avg = self.performance_metrics["average_processing_time"]
        total_requests = self.performance_metrics["successful_analyses"]
        
        if total_requests == 1:
            self.performance_metrics["average_processing_time"] = processing_time
        else:
            new_avg = ((current_avg * (total_requests - 1)) + processing_time) / total_requests
            self.performance_metrics["average_processing_time"] = new_avg
    
    async def _trigger_transcription_callbacks(self, request: CopyrightAnalysisRequest, 
                                             response: CopyrightAnalysisResponse):
        """Trigger registered callbacks for Phase 4 integration"""
        for callback in self.transcription_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(request, response)
                else:
                    callback(request, response)
            except Exception as e:
                self.logger.error(f"Transcription callback failed: {str(e)}")
    
    def _create_error_response(self, request: CopyrightAnalysisRequest, 
                             error_message: str) -> CopyrightAnalysisResponse:
        """Create error response"""
        return CopyrightAnalysisResponse(
            request_id=request.request_id,
            analysis_status="error",
            processing_time=0.0,
            overall_risk_level="unknown",
            recommended_action="manual_review",
            action_confidence=0.0,
            immediate_actions=[f"Analysis failed: {error_message}"],
            long_term_recommendations=["Retry analysis or seek manual review"],
            transcription_metadata={"copyright_safe": False, "requires_manual_review": True}
        )
    
    # ===== SYSTEM MONITORING AND ANALYTICS =====
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status for monitoring"""
        try:
            # Get component status
            fingerprint_status = await self.fingerprint_engine.get_copyright_analytics()
            database_status = await self.database_manager.get_database_statistics()
            alternative_status = await self.alternative_engine.get_recommendation_analytics()
            legal_status = await self.fair_use_analyzer.get_legal_analytics()
            
            return {
                "overall_status": "operational",
                "components": {
                    "fingerprint_engine": fingerprint_status,
                    "database_manager": database_status,
                    "alternative_engine": alternative_status,
                    "legal_analyzer": legal_status
                },
                "api_performance": self.performance_metrics,
                "cache_status": {
                    "cached_results": len(self.request_cache),
                    "cache_hit_rate": (
                        self.performance_metrics["cache_hits"] / 
                        max(self.performance_metrics["total_requests"], 1)
                    )
                },
                "integration_status": {
                    "registered_callbacks": len(self.transcription_callbacks),
                    "phase_4_ready": True
                },
                "last_updated": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"System status check failed: {str(e)}")
            return {
                "overall_status": "error",
                "error_message": str(e),
                "last_updated": datetime.now().isoformat()
            }
    
    def __del__(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)