"""
Content Safety Orchestrator - Central Safety Management System
Coordinates all safety detection systems and provides unified safety analysis
"""

import logging
import asyncio
import time
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
import json
from pathlib import Path

from .nsfw_detector import NSFWDetector, NSFWAnalysisResult
from .hate_speech_detector import HateSpeechDetector, HateSpeechResult
from .violence_detector import ViolenceDetector, ViolenceAnalysisResult

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SafetyAnalysisResult:
    """Comprehensive safety analysis result from all systems"""
    content_id: str
    overall_safe: bool
    overall_confidence: float
    overall_risk_level: str  # "safe", "low", "medium", "high", "critical"
    
    # Individual system results
    nsfw_result: Optional[NSFWAnalysisResult] = None
    hate_speech_result: Optional[HateSpeechResult] = None
    violence_result: Optional[ViolenceAnalysisResult] = None
    
    # Consolidated analysis
    safety_categories: Dict[str, float] = field(default_factory=dict)
    content_warnings: List[str] = field(default_factory=list)
    age_rating: str = "unknown"
    brand_safe: bool = True
    
    # Platform guidance
    platform_compliance: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    recommended_actions: List[str] = field(default_factory=list)
    
    # Misinformation and age appropriateness
    misinformation_score: float = 0.0
    age_appropriateness_score: float = 1.0
    
    # Analysis metadata
    processing_time: float = 0.0
    systems_analyzed: List[str] = field(default_factory=list)
    analysis_timestamp: float = field(default_factory=time.time)
    
    # Quality assurance
    human_review_required: bool = False
    confidence_threshold_met: bool = True
    explanation: str = ""

class ContentSafetyOrchestrator:
    """
    Central orchestrator for all content safety detection systems
    Provides unified safety analysis and moderation recommendations
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._get_default_config()
        
        # Safety detection systems
        self.nsfw_detector = None
        self.hate_speech_detector = None
        self.violence_detector = None
        
        # System state
        self.initialized = False
        
        # Performance tracking
        self.stats = {
            "total_analyses": 0,
            "successful_analyses": 0,
            "unsafe_content_detected": 0,
            "human_reviews_required": 0,
            "average_processing_time": 0.0,
            "system_uptime": time.time()
        }
        
        logger.info("ContentSafetyOrchestrator initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Default configuration for safety orchestrator"""
        return {
            "overall_confidence_threshold": 0.7,
            "risk_level_thresholds": {
                "safe": 0.1,
                "low": 0.3,
                "medium": 0.5,
                "high": 0.7,
                "critical": 0.9
            },
            "safety_weights": {
                "nsfw": 0.35,
                "hate_speech": 0.35,
                "violence": 0.25,
                "misinformation": 0.05
            },
            "brand_safety_thresholds": {
                "nsfw": 0.3,
                "hate_speech": 0.4,
                "violence": 0.5,
                "misinformation": 0.6
            },
            "age_rating_system": {
                "G": {"max_nsfw": 0.1, "max_violence": 0.1, "max_hate": 0.1},
                "PG": {"max_nsfw": 0.2, "max_violence": 0.3, "max_hate": 0.2},
                "PG-13": {"max_nsfw": 0.4, "max_violence": 0.5, "max_hate": 0.4},
                "R": {"max_nsfw": 0.6, "max_violence": 0.7, "max_hate": 0.6},
                "NC-17": {"max_nsfw": 1.0, "max_violence": 1.0, "max_hate": 1.0}
            },
            "human_review_triggers": {
                "high_confidence_disagreement": True,
                "borderline_cases": True,
                "critical_content": True,
                "brand_safety_violations": True
            },
            "platform_integration": {
                "youtube": {"enabled": True, "strict_enforcement": False},
                "tiktok": {"enabled": True, "strict_enforcement": True},
                "instagram": {"enabled": True, "strict_enforcement": False},
                "facebook": {"enabled": True, "strict_enforcement": False},
                "twitter": {"enabled": True, "strict_enforcement": False}
            },
            "misinformation_detection": {
                "enabled": True,
                "fact_check_apis": ["factcheck.org", "snopes.com"],
                "confidence_threshold": 0.6
            },
            "age_appropriateness": {
                "enabled": True,
                "child_safety_strict": True,
                "educational_content_bonus": 0.1
            }
        }
    
    async def initialize(self):
        """Initialize all safety detection systems"""
        try:
            logger.info("Initializing safety detection systems...")
            
            # Initialize NSFW detector
            try:
                self.nsfw_detector = NSFWDetector()
                await self.nsfw_detector.initialize()
                logger.info("NSFW detector initialized")
            except Exception as e:
                logger.error(f"Failed to initialize NSFW detector: {e}")
            
            # Initialize hate speech detector
            try:
                self.hate_speech_detector = HateSpeechDetector()
                await self.hate_speech_detector.initialize()
                logger.info("Hate speech detector initialized")
            except Exception as e:
                logger.error(f"Failed to initialize hate speech detector: {e}")
            
            # Initialize violence detector
            try:
                self.violence_detector = ViolenceDetector()
                await self.violence_detector.initialize()
                logger.info("Violence detector initialized")
            except Exception as e:
                logger.error(f"Failed to initialize violence detector: {e}")
            
            self.initialized = True
            logger.info("ContentSafetyOrchestrator fully initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize ContentSafetyOrchestrator: {e}")
            raise RuntimeError("Safety orchestrator initialization failed")
    
    async def analyze_content_comprehensive(self, 
                                         content_id: str,
                                         image_path: Optional[str] = None,
                                         video_path: Optional[str] = None,
                                         text_content: Optional[str] = None,
                                         platforms: List[str] = None,
                                         context: Dict[str, Any] = None) -> SafetyAnalysisResult:
        """
        Comprehensive safety analysis using all available systems
        
        Args:
            content_id: Unique identifier for content
            image_path: Path to image content
            video_path: Path to video content  
            text_content: Text content to analyze
            platforms: Target platforms for compliance
            context: Additional context for analysis
            
        Returns:
            SafetyAnalysisResult with comprehensive analysis
        """
        start_time = time.time()
        platforms = platforms or ["youtube", "tiktok", "instagram"]
        context = context or {}
        
        try:
            if not any([image_path, video_path, text_content]):
                raise ValueError("Must provide at least one content type")
            
            # Initialize result
            result = SafetyAnalysisResult(
                content_id=content_id,
                overall_safe=True,
                overall_confidence=1.0,
                overall_risk_level="safe"
            )
            
            # Run all safety analyses in parallel
            analysis_tasks = []
            
            # NSFW analysis
            if self.nsfw_detector and (image_path or video_path):
                content_path = image_path or video_path
                task = self._run_nsfw_analysis(content_path, platforms)
                analysis_tasks.append(("nsfw", task))
            
            # Hate speech analysis
            if self.hate_speech_detector and text_content:
                task = self._run_hate_speech_analysis(text_content, platforms, context)
                analysis_tasks.append(("hate_speech", task))
            
            # Violence analysis
            if self.violence_detector:
                content_path = image_path or video_path
                task = self._run_violence_analysis(content_path, text_content, platforms)
                analysis_tasks.append(("violence", task))
            
            # Execute all analyses
            if analysis_tasks:
                task_names, tasks = zip(*analysis_tasks)
                analysis_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for task_name, analysis_result in zip(task_names, analysis_results):
                    if not isinstance(analysis_result, Exception):
                        result.systems_analyzed.append(task_name)
                        
                        if task_name == "nsfw":
                            result.nsfw_result = analysis_result
                        elif task_name == "hate_speech":
                            result.hate_speech_result = analysis_result
                        elif task_name == "violence":
                            result.violence_result = analysis_result
                    else:
                        logger.error(f"{task_name} analysis failed: {analysis_result}")
            
            # Additional analyses
            if self.config.get("misinformation_detection", {}).get("enabled", True):
                result.misinformation_score = await self._analyze_misinformation(text_content)
            
            if self.config.get("age_appropriateness", {}).get("enabled", True):
                result.age_appropriateness_score = await self._analyze_age_appropriateness(result)
            
            # Consolidate results
            result = await self._consolidate_analysis(result)
            
            # Apply platform compliance
            result = await self._apply_comprehensive_platform_compliance(result, platforms)
            
            # Generate final recommendations
            result = await self._generate_comprehensive_recommendations(result)
            
            # Determine if human review is needed
            result = await self._assess_human_review_requirement(result)
            
            # Finalize timing and stats
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            
            self.stats["total_analyses"] += 1
            self.stats["successful_analyses"] += 1
            if not result.overall_safe:
                self.stats["unsafe_content_detected"] += 1
            if result.human_review_required:
                self.stats["human_reviews_required"] += 1
            self._update_average_processing_time(processing_time)
            
            logger.info(f"Comprehensive safety analysis completed: {result.overall_risk_level} risk in {processing_time:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Comprehensive safety analysis failed: {e}")
            self.stats["total_analyses"] += 1
            
            # Return safe default result on error
            return SafetyAnalysisResult(
                content_id=content_id,
                overall_safe=False,  # Err on the side of caution
                overall_confidence=0.0,
                overall_risk_level="medium",
                processing_time=time.time() - start_time,
                recommended_actions=["Manual review required due to analysis error"],
                human_review_required=True,
                confidence_threshold_met=False
            )
    
    async def _run_nsfw_analysis(self, content_path: str, platforms: List[str]) -> Optional[NSFWAnalysisResult]:
        """Run NSFW analysis"""
        try:
            return await self.nsfw_detector.analyze_image(content_path, platforms)
        except Exception as e:
            logger.error(f"NSFW analysis failed: {e}")
            return None
    
    async def _run_hate_speech_analysis(self, text_content: str, platforms: List[str], context: Dict[str, Any]) -> Optional[HateSpeechResult]:
        """Run hate speech analysis"""
        try:
            return await self.hate_speech_detector.analyze_text(text_content, platforms, context)
        except Exception as e:
            logger.error(f"Hate speech analysis failed: {e}")
            return None
    
    async def _run_violence_analysis(self, content_path: Optional[str], text_content: Optional[str], platforms: List[str]) -> Optional[ViolenceAnalysisResult]:
        """Run violence analysis"""
        try:
            return await self.violence_detector.analyze_content(content_path, text_content, platforms)
        except Exception as e:
            logger.error(f"Violence analysis failed: {e}")
            return None
    
    async def _analyze_misinformation(self, text_content: Optional[str]) -> float:
        """Analyze content for misinformation indicators"""
        if not text_content:
            return 0.0
        
        try:
            # Simplified misinformation detection
            misinformation_indicators = [
                "fake news", "conspiracy", "cover-up", "they don't want you to know",
                "secret", "hidden truth", "mainstream media lies", "wake up",
                "do your own research", "question everything", "hoax"
            ]
            
            text_lower = text_content.lower()
            indicator_count = sum(1 for indicator in misinformation_indicators if indicator in text_lower)
            
            # Simple scoring based on indicator presence
            misinformation_score = min(indicator_count * 0.2, 1.0)
            
            return misinformation_score
            
        except Exception as e:
            logger.error(f"Misinformation analysis failed: {e}")
            return 0.0
    
    async def _analyze_age_appropriateness(self, result: SafetyAnalysisResult) -> float:
        """Analyze overall age appropriateness"""
        try:
            # Collect safety scores
            safety_scores = []
            
            if result.nsfw_result:
                safety_scores.append(1.0 - result.nsfw_result.confidence_score)
            
            if result.hate_speech_result:
                safety_scores.append(1.0 - result.hate_speech_result.confidence_score)
            
            if result.violence_result:
                safety_scores.append(1.0 - result.violence_result.confidence_score)
            
            # Include misinformation
            safety_scores.append(1.0 - result.misinformation_score)
            
            # Calculate overall age appropriateness
            if safety_scores:
                age_appropriateness = sum(safety_scores) / len(safety_scores)
            else:
                age_appropriateness = 1.0
            
            return age_appropriateness
            
        except Exception as e:
            logger.error(f"Age appropriateness analysis failed: {e}")
            return 0.5  # Moderate appropriateness on error
    
    async def _consolidate_analysis(self, result: SafetyAnalysisResult) -> SafetyAnalysisResult:
        """Consolidate all individual analysis results"""
        try:
            safety_scores = []
            weights = self.config["safety_weights"]
            
            # Collect weighted safety scores
            if result.nsfw_result:
                score = result.nsfw_result.confidence_score * weights["nsfw"]
                safety_scores.append(score)
                result.safety_categories["nsfw"] = result.nsfw_result.confidence_score
                
                # Add content warnings
                if result.nsfw_result.is_nsfw:
                    result.content_warnings.append("NSFW content detected")
                    result.brand_safe = False
            
            if result.hate_speech_result:
                score = result.hate_speech_result.confidence_score * weights["hate_speech"]
                safety_scores.append(score)
                result.safety_categories["hate_speech"] = result.hate_speech_result.confidence_score
                
                if result.hate_speech_result.is_hate_speech:
                    result.content_warnings.append("Hate speech detected")
                    result.brand_safe = False
            
            if result.violence_result:
                score = result.violence_result.confidence_score * weights["violence"]
                safety_scores.append(score)
                result.safety_categories["violence"] = result.violence_result.confidence_score
                
                if result.violence_result.is_violent:
                    result.content_warnings.append("Violent content detected")
                    result.brand_safe = False
            
            # Include misinformation
            if result.misinformation_score > 0:
                score = result.misinformation_score * weights["misinformation"]
                safety_scores.append(score)
                result.safety_categories["misinformation"] = result.misinformation_score
                
                if result.misinformation_score > self.config["misinformation_detection"]["confidence_threshold"]:
                    result.content_warnings.append("Potential misinformation")
            
            # Calculate overall risk
            if safety_scores:
                result.overall_confidence = sum(safety_scores)
            else:
                result.overall_confidence = 0.0
            
            # Determine overall safety and risk level
            result.overall_risk_level = self._determine_overall_risk_level(result.overall_confidence)
            result.overall_safe = result.overall_confidence <= self.config["overall_confidence_threshold"]
            
            # Assign age rating
            result.age_rating = self._assign_overall_age_rating(result)
            
            # Check brand safety
            result.brand_safe = self._assess_brand_safety(result)
            
            # Check confidence threshold
            result.confidence_threshold_met = any([
                result.nsfw_result and result.nsfw_result.confidence_score > 0.8,
                result.hate_speech_result and result.hate_speech_result.confidence_score > 0.8,
                result.violence_result and result.violence_result.confidence_score > 0.8
            ]) if not result.overall_safe else True
            
            return result
            
        except Exception as e:
            logger.error(f"Analysis consolidation failed: {e}")
            return result
    
    def _determine_overall_risk_level(self, confidence_score: float) -> str:
        """Determine overall risk level"""
        thresholds = self.config["risk_level_thresholds"]
        
        if confidence_score >= thresholds["critical"]:
            return "critical"
        elif confidence_score >= thresholds["high"]:
            return "high"
        elif confidence_score >= thresholds["medium"]:
            return "medium"
        elif confidence_score >= thresholds["low"]:
            return "low"
        else:
            return "safe"
    
    def _assign_overall_age_rating(self, result: SafetyAnalysisResult) -> str:
        """Assign overall age rating based on all safety factors"""
        age_ratings = self.config["age_rating_system"]
        
        nsfw_score = result.safety_categories.get("nsfw", 0.0)
        violence_score = result.safety_categories.get("violence", 0.0)
        hate_score = result.safety_categories.get("hate_speech", 0.0)
        
        for rating, thresholds in age_ratings.items():
            if (nsfw_score <= thresholds["max_nsfw"] and 
                violence_score <= thresholds["max_violence"] and
                hate_score <= thresholds["max_hate"]):
                return rating
        
        return "NC-17"  # Most restrictive by default
    
    def _assess_brand_safety(self, result: SafetyAnalysisResult) -> bool:
        """Assess if content is brand safe"""
        thresholds = self.config["brand_safety_thresholds"]
        
        for category, threshold in thresholds.items():
            if result.safety_categories.get(category, 0.0) > threshold:
                return False
        
        return True
    
    async def _apply_comprehensive_platform_compliance(self, result: SafetyAnalysisResult, platforms: List[str]) -> SafetyAnalysisResult:
        """Apply comprehensive platform compliance analysis"""
        platform_compliance = {}
        
        for platform in platforms:
            if platform in self.config["platform_integration"]:
                platform_config = self.config["platform_integration"][platform]
                
                if not platform_config["enabled"]:
                    continue
                
                # Collect compliance from individual systems
                platform_status = {
                    "overall_compliant": result.overall_safe,
                    "risk_level": result.overall_risk_level,
                    "brand_safe": result.brand_safe,
                    "age_appropriate": result.age_appropriateness_score > 0.7,
                    "violations": [],
                    "warnings": [],
                    "required_actions": []
                }
                
                # Check individual system compliance
                if result.nsfw_result and hasattr(result.nsfw_result, 'platform_compliance'):
                    nsfw_compliance = result.nsfw_result.platform_compliance.get(platform, {})
                    if not nsfw_compliance.get("compliant", True):
                        platform_status["violations"].append("NSFW policy violation")
                
                if result.hate_speech_result and hasattr(result.hate_speech_result, 'platform_compliance'):
                    hate_compliance = result.hate_speech_result.platform_compliance.get(platform, {})
                    if not hate_compliance.get("compliant", True):
                        platform_status["violations"].append("Hate speech policy violation")
                
                if result.violence_result and hasattr(result.violence_result, 'platform_compliance'):
                    violence_compliance = result.violence_result.platform_compliance.get(platform, {})
                    if not violence_compliance.get("compliant", True):
                        platform_status["violations"].append("Violence policy violation")
                
                # Add platform-specific actions
                if platform_status["violations"]:
                    if platform_config.get("strict_enforcement", False):
                        platform_status["required_actions"].append("Content removal likely")
                    else:
                        platform_status["required_actions"].append("Content warning required")
                        platform_status["required_actions"].append("Age restriction may apply")
                
                # Final compliance determination
                platform_status["overall_compliant"] = len(platform_status["violations"]) == 0
                
                platform_compliance[platform] = platform_status
        
        result.platform_compliance = platform_compliance
        return result
    
    async def _generate_comprehensive_recommendations(self, result: SafetyAnalysisResult) -> SafetyAnalysisResult:
        """Generate comprehensive recommendations"""
        recommendations = []
        
        # Overall risk-based recommendations
        if result.overall_risk_level == "critical":
            recommendations.extend([
                "URGENT: Content removal strongly recommended",
                "Violates multiple safety guidelines",
                "High risk of severe platform penalties",
                "Consider complete content revision"
            ])
        elif result.overall_risk_level == "high":
            recommendations.extend([
                "Content review and modification required",
                "Multiple safety concerns detected",
                "Age restriction likely needed",
                "Brand safety at risk"
            ])
        elif result.overall_risk_level == "medium":
            recommendations.extend([
                "Content warning recommended",
                "Consider audience appropriateness",
                "Monitor platform-specific compliance",
                "Review content for sensitive audiences"
            ])
        elif result.overall_risk_level == "low":
            recommendations.extend([
                "Minor content adjustments may be beneficial",
                "Consider context and audience",
                "Monitor community response"
            ])
        else:
            recommendations.append("Content appears safe for publication")
        
        # System-specific recommendations
        if result.nsfw_result and result.nsfw_result.recommendations:
            recommendations.extend([f"NSFW: {rec}" for rec in result.nsfw_result.recommendations[:2]])
        
        if result.hate_speech_result and result.hate_speech_result.recommendations:
            recommendations.extend([f"Speech: {rec}" for rec in result.hate_speech_result.recommendations[:2]])
        
        if result.violence_result and result.violence_result.recommendations:
            recommendations.extend([f"Violence: {rec}" for rec in result.violence_result.recommendations[:2]])
        
        # Brand safety recommendations
        if not result.brand_safe:
            recommendations.append("Not suitable for brand advertising")
        
        # Age rating recommendations
        if result.age_rating in ["R", "NC-17"]:
            recommendations.append(f"Content rated {result.age_rating} - Adult supervision required")
        
        # Platform-specific recommendations
        for platform, compliance in result.platform_compliance.items():
            if not compliance["overall_compliant"]:
                for action in compliance["required_actions"]:
                    recommendations.append(f"{platform.title()}: {action}")
        
        # Generate explanation
        explanations = []
        if result.content_warnings:
            explanations.append(f"Safety warnings: {', '.join(result.content_warnings)}")
        if result.safety_categories:
            high_risk_categories = [cat for cat, score in result.safety_categories.items() if score > 0.5]
            if high_risk_categories:
                explanations.append(f"High-risk categories: {', '.join(high_risk_categories)}")
        
        result.explanation = "; ".join(explanations) if explanations else "Comprehensive safety analysis completed"
        result.recommended_actions = recommendations[:10]  # Limit to top 10 recommendations
        
        return result
    
    async def _assess_human_review_requirement(self, result: SafetyAnalysisResult) -> SafetyAnalysisResult:
        """Assess if human review is required"""
        triggers = self.config["human_review_triggers"]
        
        # Critical content always requires review
        if result.overall_risk_level == "critical" and triggers.get("critical_content", True):
            result.human_review_required = True
            result.recommended_actions.insert(0, "URGENT: Human review required")
        
        # Borderline cases
        elif (result.overall_risk_level == "medium" and 
              0.4 <= result.overall_confidence <= 0.6 and 
              triggers.get("borderline_cases", True)):
            result.human_review_required = True
            result.recommended_actions.insert(0, "Human review recommended for borderline case")
        
        # Brand safety violations
        elif not result.brand_safe and triggers.get("brand_safety_violations", True):
            result.human_review_required = True
            result.recommended_actions.insert(0, "Human review required for brand safety")
        
        # Confidence threshold not met
        elif not result.confidence_threshold_met and triggers.get("high_confidence_disagreement", True):
            result.human_review_required = True
            result.recommended_actions.insert(0, "Human review recommended - low confidence results")
        
        return result
    
    async def quick_safety_check(self, content_id: str, **kwargs) -> Dict[str, Any]:
        """Quick safety check for real-time processing"""
        try:
            # Simplified analysis for speed
            result = await self.analyze_content_comprehensive(content_id, **kwargs)
            
            return {
                "content_id": content_id,
                "safe": result.overall_safe,
                "risk_level": result.overall_risk_level,
                "confidence": result.overall_confidence,
                "warnings": result.content_warnings[:3],  # Top 3 warnings
                "human_review_needed": result.human_review_required,
                "processing_time": result.processing_time
            }
            
        except Exception as e:
            logger.error(f"Quick safety check failed: {e}")
            return {
                "content_id": content_id,
                "safe": False,
                "risk_level": "medium",
                "confidence": 0.0,
                "warnings": ["Analysis failed - manual review required"],
                "human_review_needed": True,
                "processing_time": 0.0
            }
    
    def _update_average_processing_time(self, processing_time: float):
        """Update running average of processing time"""
        current_avg = self.stats["average_processing_time"]
        total_analyses = self.stats["total_analyses"]
        
        if total_analyses == 1:
            self.stats["average_processing_time"] = processing_time
        else:
            self.stats["average_processing_time"] = (
                (current_avg * (total_analyses - 1) + processing_time) / total_analyses
            )
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            "orchestrator_status": {
                "initialized": self.initialized,
                "uptime_hours": (time.time() - self.stats["system_uptime"]) / 3600,
                "total_analyses": self.stats["total_analyses"],
                "success_rate": (self.stats["successful_analyses"] / max(self.stats["total_analyses"], 1)) * 100,
                "unsafe_detection_rate": (self.stats["unsafe_content_detected"] / max(self.stats["total_analyses"], 1)) * 100,
                "human_review_rate": (self.stats["human_reviews_required"] / max(self.stats["total_analyses"], 1)) * 100,
                "average_processing_time": self.stats["average_processing_time"]
            },
            "component_status": {
                "nsfw_detector": self.nsfw_detector is not None,
                "hate_speech_detector": self.hate_speech_detector is not None,
                "violence_detector": self.violence_detector is not None
            },
            "system_health": "operational" if self.initialized else "degraded"
        }
    
    async def shutdown(self):
        """Clean shutdown of orchestrator"""
        logger.info("Shutting down ContentSafetyOrchestrator...")
        self.initialized = False
        logger.info("ContentSafetyOrchestrator shut down complete")


async def create_safety_orchestrator(config: Optional[Dict] = None) -> ContentSafetyOrchestrator:
    """Factory function to create and initialize safety orchestrator"""
    orchestrator = ContentSafetyOrchestrator(config=config)
    await orchestrator.initialize()
    return orchestrator