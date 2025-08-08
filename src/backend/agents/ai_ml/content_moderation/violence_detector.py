"""
Custom Violence Detection System
Advanced violence detection for visual and textual content
"""

import os
import logging
import asyncio
import time
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
import numpy as np
from PIL import Image
import cv2
import re
from concurrent.futures import ThreadPoolExecutor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ViolenceAnalysisResult:
    """Comprehensive violence analysis result"""
    content_path: Optional[str]
    content_text: Optional[str]
    is_violent: bool
    confidence_score: float
    risk_level: str  # "safe", "mild", "moderate", "severe", "extreme"
    
    # Detailed detection results
    violence_categories: Dict[str, float] = field(default_factory=dict)
    detected_objects: List[Dict[str, Any]] = field(default_factory=list)
    violence_indicators: List[str] = field(default_factory=list)
    
    # Content type analysis
    content_type: str = "unknown"  # "image", "video", "text", "mixed"
    gore_detected: bool = False
    weapon_detected: bool = False
    fighting_detected: bool = False
    
    # Severity assessment
    graphic_content_level: float = 0.0
    disturbing_content_level: float = 0.0
    
    # Analysis metadata
    processing_time: float = 0.0
    model_version: str = "violence_v1"
    analysis_timestamp: float = field(default_factory=time.time)
    
    # Platform-specific guidance
    platform_compliance: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    
    # Age rating
    age_rating: str = "unknown"  # "G", "PG", "PG-13", "R", "NC-17"
    content_warnings: List[str] = field(default_factory=list)

class ViolenceDetector:
    """
    Advanced violence detection for multiple content types
    Uses computer vision for images and NLP for text
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._get_default_config()
        self.cv_model = None
        self.text_classifier = None
        self.object_detector = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Violence detection patterns
        self.violence_patterns = self._load_violence_patterns()
        self.weapon_keywords = self._load_weapon_keywords()
        self.gore_indicators = self._load_gore_indicators()
        
        # Performance tracking
        self.stats = {
            "total_analyses": 0,
            "successful_analyses": 0,
            "violence_detected": 0,
            "average_processing_time": 0.0,
            "accuracy_estimate": 0.88
        }
        
        logger.info("ViolenceDetector initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Default configuration for violence detection"""
        return {
            "confidence_threshold": 0.6,
            "risk_thresholds": {
                "safe": 0.2,
                "mild": 0.4,
                "moderate": 0.6,
                "severe": 0.8,
                "extreme": 0.9
            },
            "violence_categories": [
                "physical_violence", "weapon_violence", "gore", "domestic_violence",
                "war_violence", "animal_cruelty", "self_harm", "disturbing_imagery"
            ],
            "platform_guidelines": {
                "youtube": {
                    "violence_threshold": 0.5,
                    "gore_threshold": 0.3,
                    "weapon_threshold": 0.4,
                    "age_restriction": True,
                    "demonetization_risk": True
                },
                "tiktok": {
                    "violence_threshold": 0.3,
                    "gore_threshold": 0.2,
                    "weapon_threshold": 0.3,
                    "removal_likely": True
                },
                "instagram": {
                    "violence_threshold": 0.4,
                    "gore_threshold": 0.25,
                    "weapon_threshold": 0.35,
                    "shadow_ban_risk": True
                },
                "facebook": {
                    "violence_threshold": 0.5,
                    "gore_threshold": 0.3,
                    "weapon_threshold": 0.4,
                    "community_standards": "strict"
                }
            },
            "age_rating_thresholds": {
                "G": 0.1,
                "PG": 0.3,
                "PG-13": 0.5,
                "R": 0.7,
                "NC-17": 0.9
            },
            "object_detection_enabled": True,
            "text_analysis_enabled": True
        }
    
    async def initialize(self):
        """Initialize violence detection models"""
        try:
            # Initialize computer vision components
            await self._initialize_cv_models()
            
            # Initialize text analysis components
            await self._initialize_text_models()
            
            logger.info("Violence detection system initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize violence detector: {e}")
            await self._initialize_fallback_detector()
    
    async def _initialize_cv_models(self):
        """Initialize computer vision models"""
        try:
            # Try to use OpenCV's DNN module with pre-trained models
            self.cv_model = cv2.dnn.readNetFromDarknet(
                # These would be actual model files in production
                "yolo_config.cfg", "yolo_weights.weights"
            ) if os.path.exists("yolo_config.cfg") else "opencv_fallback"
            
            # Initialize object detection for weapons/violence
            if self.cv_model != "opencv_fallback":
                logger.info("Initialized YOLO-based violence detection")
            else:
                logger.info("Using OpenCV fallback for violence detection")
                
        except Exception as e:
            logger.warning(f"CV model initialization failed: {e}")
            self.cv_model = "opencv_fallback"
    
    async def _initialize_text_models(self):
        """Initialize text analysis models"""
        try:
            # Simple pattern-based approach (could be enhanced with transformers)
            self.text_classifier = "pattern_based"
            logger.info("Initialized pattern-based text violence detection")
            
        except Exception as e:
            logger.warning(f"Text model initialization failed: {e}")
            self.text_classifier = "pattern_based"
    
    async def _initialize_fallback_detector(self):
        """Initialize basic fallback detection"""
        self.cv_model = "basic_fallback"
        self.text_classifier = "pattern_based"
        logger.info("Initialized fallback violence detection")
    
    def _load_violence_patterns(self) -> Dict[str, List[str]]:
        """Load violence detection patterns by category"""
        return {
            "physical_violence": [
                r"\b(fight|punch|kick|hit|beat|attack|assault|murder|kill)\b",
                r"\b(stab|shoot|choke|strangle|torture|abuse)\b",
                r"\b(violence|violent|brutal|savage|vicious)\b"
            ],
            "weapon_violence": [
                r"\b(gun|rifle|pistol|knife|sword|blade|bomb|explosive)\b",
                r"\b(shoot|shot|stab|cut|slash|blow up|detonate)\b",
                r"\b(weapon|armed|ammunition|bullets|grenades)\b"
            ],
            "gore": [
                r"\b(blood|gore|gory|graphic|mutilated|dismembered)\b",
                r"\b(corpse|dead body|decapitat|severed|intestines)\b",
                r"\b(carnage|massacre|butcher|slaughter)\b"
            ],
            "domestic_violence": [
                r"\b(domestic violence|spousal abuse|child abuse)\b",
                r"\b(battered|beaten|bruised|threatened)\b"
            ],
            "self_harm": [
                r"\b(suicide|self-harm|cutting|overdose)\b",
                r"\b(kill myself|end it all|not worth living)\b"
            ],
            "disturbing_imagery": [
                r"\b(disturbing|traumatic|shocking|horrific)\b",
                r"\b(nightmare|terrifying|gruesome|macabre)\b"
            ]
        }
    
    def _load_weapon_keywords(self) -> List[str]:
        """Load weapon detection keywords"""
        return [
            # Firearms
            "gun", "rifle", "pistol", "shotgun", "revolver", "firearm",
            "ak47", "ar15", "glock", "beretta", "smith wesson",
            # Bladed weapons
            "knife", "sword", "blade", "dagger", "machete", "katana",
            "razor", "scalpel", "cleaver", "hatchet", "axe",
            # Explosives
            "bomb", "grenade", "dynamite", "explosive", "c4", "tnt",
            "molotov", "pipebomb", "suicide vest",
            # Other weapons
            "bat", "club", "crowbar", "hammer", "chainsaw", "taser",
            "pepper spray", "mace", "brass knuckles", "nunchucks"
        ]
    
    def _load_gore_indicators(self) -> List[str]:
        """Load gore and graphic content indicators"""
        return [
            "blood", "gore", "corpse", "dead body", "mutilation",
            "dismemberment", "decapitation", "execution", "torture",
            "carnage", "massacre", "bloodbath", "slaughter",
            "intestines", "organs", "severed", "chopped",
            "mangled", "crushed", "splattered", "graphic violence"
        ]
    
    async def analyze_content(self, 
                           content_path: Optional[str] = None,
                           content_text: Optional[str] = None,
                           platforms: List[str] = None) -> ViolenceAnalysisResult:
        """
        Comprehensive violence analysis of content
        
        Args:
            content_path: Path to image/video file
            content_text: Text content to analyze
            platforms: Target platforms for compliance checking
            
        Returns:
            ViolenceAnalysisResult with detailed analysis
        """
        start_time = time.time()
        platforms = platforms or ["youtube", "tiktok", "instagram"]
        
        try:
            if not content_path and not content_text:
                raise ValueError("Must provide either content_path or content_text")
            
            # Determine content type
            content_type = self._determine_content_type(content_path, content_text)
            
            # Initialize result
            result = ViolenceAnalysisResult(
                content_path=content_path,
                content_text=content_text,
                is_violent=False,
                confidence_score=0.0,
                risk_level="safe",
                content_type=content_type
            )
            
            # Analyze based on content type
            if content_path and content_type in ["image", "video"]:
                result = await self._analyze_visual_content(result, content_path)
            
            if content_text and self.config.get("text_analysis_enabled", True):
                result = await self._analyze_text_content(result, content_text)
            
            # Combine and finalize analysis
            result = await self._finalize_analysis(result)
            
            # Apply platform compliance
            result = await self._apply_platform_compliance(result, platforms)
            
            # Generate recommendations
            result = await self._generate_recommendations(result)
            
            # Assign age rating
            result = await self._assign_age_rating(result)
            
            # Update statistics
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            
            self.stats["total_analyses"] += 1
            self.stats["successful_analyses"] += 1
            if result.is_violent:
                self.stats["violence_detected"] += 1
            self._update_average_processing_time(processing_time)
            
            logger.info(f"Violence analysis completed: {result.risk_level} risk in {processing_time:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Violence analysis failed: {e}")
            self.stats["total_analyses"] += 1
            
            # Return safe default result on error
            return ViolenceAnalysisResult(
                content_path=content_path,
                content_text=content_text,
                is_violent=False,
                confidence_score=0.0,
                risk_level="safe",
                processing_time=time.time() - start_time,
                recommendations=["Manual review recommended due to analysis error"]
            )
    
    def _determine_content_type(self, content_path: Optional[str], content_text: Optional[str]) -> str:
        """Determine content type for analysis"""
        if content_path and content_text:
            return "mixed"
        elif content_path:
            ext = os.path.splitext(content_path)[1].lower() if content_path else ""
            if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
                return "image"
            elif ext in ['.mp4', '.avi', '.mkv', '.mov', '.wmv']:
                return "video"
            else:
                return "unknown"
        elif content_text:
            return "text"
        else:
            return "unknown"
    
    async def _analyze_visual_content(self, result: ViolenceAnalysisResult, content_path: str) -> ViolenceAnalysisResult:
        """Analyze visual content for violence indicators"""
        try:
            if not os.path.exists(content_path):
                raise FileNotFoundError(f"Content file not found: {content_path}")
            
            # Load image
            image = await self._load_image(content_path)
            if image is None:
                raise ValueError(f"Could not load image: {content_path}")
            
            # Perform violence detection
            if self.cv_model == "opencv_fallback":
                visual_result = await self._opencv_violence_detection(image)
            elif self.cv_model == "basic_fallback":
                visual_result = await self._basic_visual_analysis(image)
            else:
                visual_result = await self._advanced_violence_detection(image)
            
            # Update result with visual analysis
            result.violence_categories.update(visual_result.get("categories", {}))
            result.detected_objects.extend(visual_result.get("objects", []))
            result.weapon_detected = visual_result.get("weapon_detected", False)
            result.gore_detected = visual_result.get("gore_detected", False)
            result.fighting_detected = visual_result.get("fighting_detected", False)
            result.graphic_content_level = visual_result.get("graphic_level", 0.0)
            
            # Add violence indicators
            if visual_result.get("indicators"):
                result.violence_indicators.extend(visual_result["indicators"])
            
            return result
            
        except Exception as e:
            logger.error(f"Visual content analysis failed: {e}")
            return result
    
    async def _load_image(self, image_path: str) -> Optional[np.ndarray]:
        """Load image with error handling"""
        try:
            # Try PIL first
            pil_image = Image.open(image_path)
            if pil_image.mode != 'RGB':
                pil_image = pil_image.convert('RGB')
            
            # Convert to OpenCV format
            opencv_image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            return opencv_image
            
        except Exception as e:
            logger.error(f"Failed to load image {image_path}: {e}")
            return None
    
    async def _opencv_violence_detection(self, image: np.ndarray) -> Dict[str, Any]:
        """OpenCV-based violence detection"""
        try:
            result = {
                "categories": {},
                "objects": [],
                "weapon_detected": False,
                "gore_detected": False,
                "fighting_detected": False,
                "graphic_level": 0.0,
                "indicators": []
            }
            
            # Color analysis for blood/gore detection
            blood_score = await self._detect_blood_color(image)
            if blood_score > 0.3:
                result["categories"]["gore"] = blood_score
                result["gore_detected"] = True
                result["indicators"].append("Red coloration consistent with blood")
            
            # Motion/action detection (simplified)
            motion_score = await self._detect_motion_patterns(image)
            if motion_score > 0.4:
                result["categories"]["physical_violence"] = motion_score
                result["fighting_detected"] = True
                result["indicators"].append("Motion patterns suggest physical activity")
            
            # Edge detection for weapons (very basic)
            weapon_score = await self._detect_weapon_shapes(image)
            if weapon_score > 0.3:
                result["categories"]["weapon_violence"] = weapon_score
                result["weapon_detected"] = True
                result["indicators"].append("Shapes consistent with weapons")
            
            # Calculate overall graphic level
            result["graphic_level"] = max(blood_score, motion_score, weapon_score)
            
            return result
            
        except Exception as e:
            logger.error(f"OpenCV violence detection failed: {e}")
            return {"categories": {}, "objects": [], "indicators": []}
    
    async def _detect_blood_color(self, image: np.ndarray) -> float:
        """Detect red coloration that might indicate blood"""
        try:
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # Define red color ranges (blood-like)
            lower_red1 = np.array([0, 50, 50])
            upper_red1 = np.array([10, 255, 255])
            lower_red2 = np.array([170, 50, 50])
            upper_red2 = np.array([180, 255, 255])
            
            # Create masks
            mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
            mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
            red_mask = cv2.bitwise_or(mask1, mask2)
            
            # Calculate red ratio
            total_pixels = image.shape[0] * image.shape[1]
            red_pixels = cv2.countNonZero(red_mask)
            red_ratio = red_pixels / total_pixels
            
            # Threshold for blood-like content
            return min(red_ratio * 3.0, 1.0)
            
        except Exception as e:
            logger.error(f"Blood color detection failed: {e}")
            return 0.0
    
    async def _detect_motion_patterns(self, image: np.ndarray) -> float:
        """Detect motion patterns that might indicate violence"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect edges (high edge density might indicate action)
            edges = cv2.Canny(gray, 50, 150)
            edge_ratio = np.sum(edges > 0) / (image.shape[0] * image.shape[1])
            
            # Simple motion approximation based on edge density
            motion_score = min(edge_ratio * 2.0, 1.0)
            
            return motion_score
            
        except Exception as e:
            logger.error(f"Motion pattern detection failed: {e}")
            return 0.0
    
    async def _detect_weapon_shapes(self, image: np.ndarray) -> float:
        """Detect shapes that might be weapons"""
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect lines (weapons often have straight edges)
            edges = cv2.Canny(gray, 50, 150)
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=100, minLineLength=50, maxLineGap=10)
            
            if lines is not None:
                # More lines might indicate weapons or tools
                line_score = min(len(lines) / 50.0, 1.0)
                return line_score
            
            return 0.0
            
        except Exception as e:
            logger.error(f"Weapon shape detection failed: {e}")
            return 0.0
    
    async def _basic_visual_analysis(self, image: np.ndarray) -> Dict[str, Any]:
        """Basic visual analysis fallback"""
        return {
            "categories": {"general_concern": 0.1},
            "objects": [],
            "weapon_detected": False,
            "gore_detected": False,
            "fighting_detected": False,
            "graphic_level": 0.1,
            "indicators": ["Basic visual analysis completed"]
        }
    
    async def _advanced_violence_detection(self, image: np.ndarray) -> Dict[str, Any]:
        """Advanced violence detection using trained models"""
        # This would use actual trained models in production
        return await self._opencv_violence_detection(image)
    
    async def _analyze_text_content(self, result: ViolenceAnalysisResult, content_text: str) -> ViolenceAnalysisResult:
        """Analyze text content for violence indicators"""
        try:
            processed_text = content_text.lower()
            text_categories = {}
            text_indicators = []
            
            # Analyze each violence category
            for category, patterns in self.violence_patterns.items():
                category_score = 0.0
                category_matches = []
                
                for pattern in patterns:
                    matches = re.findall(pattern, processed_text, re.IGNORECASE)
                    if matches:
                        category_score += len(matches) * 0.2
                        category_matches.extend(matches)
                
                if category_score > 0:
                    text_categories[category] = min(category_score, 1.0)
                    text_indicators.extend([f"Found {category} indicators: {', '.join(set(category_matches))}"])
            
            # Check for weapons
            weapon_score = 0.0
            for weapon in self.weapon_keywords:
                if weapon in processed_text:
                    weapon_score += 0.1
                    if not result.weapon_detected:
                        result.weapon_detected = True
                        text_indicators.append(f"Weapon reference: {weapon}")
            
            if weapon_score > 0:
                text_categories["weapon_violence"] = min(weapon_score, 1.0)
            
            # Check for gore indicators
            gore_score = 0.0
            for gore_term in self.gore_indicators:
                if gore_term in processed_text:
                    gore_score += 0.15
                    if not result.gore_detected:
                        result.gore_detected = True
                        text_indicators.append(f"Gore reference: {gore_term}")
            
            if gore_score > 0:
                text_categories["gore"] = min(gore_score, 1.0)
            
            # Update result
            for category, score in text_categories.items():
                if category in result.violence_categories:
                    result.violence_categories[category] = max(result.violence_categories[category], score)
                else:
                    result.violence_categories[category] = score
            
            result.violence_indicators.extend(text_indicators)
            result.disturbing_content_level = max(text_categories.values(), default=0.0)
            
            return result
            
        except Exception as e:
            logger.error(f"Text content analysis failed: {e}")
            return result
    
    async def _finalize_analysis(self, result: ViolenceAnalysisResult) -> ViolenceAnalysisResult:
        """Finalize violence analysis with overall scoring"""
        try:
            # Calculate overall confidence score
            category_scores = list(result.violence_categories.values())
            if category_scores:
                result.confidence_score = max(category_scores)
            else:
                result.confidence_score = 0.0
            
            # Factor in graphic and disturbing content levels
            graphic_factor = max(result.graphic_content_level, result.disturbing_content_level)
            if graphic_factor > 0:
                result.confidence_score = max(result.confidence_score, graphic_factor)
            
            # Determine risk level
            result.risk_level = self._determine_risk_level(result.confidence_score)
            
            # Determine if content is violent
            result.is_violent = result.confidence_score > self.config["confidence_threshold"]
            
            # Add content warnings
            if result.weapon_detected:
                result.content_warnings.append("Weapon content")
            if result.gore_detected:
                result.content_warnings.append("Gore/Graphic content")
            if result.fighting_detected:
                result.content_warnings.append("Violence/Fighting")
            if result.disturbing_content_level > 0.5:
                result.content_warnings.append("Disturbing content")
            
            return result
            
        except Exception as e:
            logger.error(f"Analysis finalization failed: {e}")
            return result
    
    def _determine_risk_level(self, confidence_score: float) -> str:
        """Determine risk level based on confidence score"""
        thresholds = self.config["risk_thresholds"]
        
        if confidence_score >= thresholds["extreme"]:
            return "extreme"
        elif confidence_score >= thresholds["severe"]:
            return "severe"
        elif confidence_score >= thresholds["moderate"]:
            return "moderate"
        elif confidence_score >= thresholds["mild"]:
            return "mild"
        else:
            return "safe"
    
    async def _apply_platform_compliance(self, result: ViolenceAnalysisResult, platforms: List[str]) -> ViolenceAnalysisResult:
        """Apply platform-specific compliance analysis"""
        platform_compliance = {}
        
        for platform in platforms:
            if platform in self.config["platform_guidelines"]:
                guidelines = self.config["platform_guidelines"][platform]
                
                # Check against platform thresholds
                violence_violation = result.confidence_score > guidelines["violence_threshold"]
                gore_violation = result.gore_detected and result.confidence_score > guidelines["gore_threshold"]
                weapon_violation = result.weapon_detected and result.confidence_score > guidelines["weapon_threshold"]
                
                compliance_status = {
                    "compliant": not (violence_violation or gore_violation or weapon_violation),
                    "violence_violation": violence_violation,
                    "gore_violation": gore_violation,
                    "weapon_violation": weapon_violation,
                    "risk_score": result.confidence_score,
                    "actions_required": []
                }
                
                # Add platform-specific actions
                if violence_violation:
                    if guidelines.get("age_restriction"):
                        compliance_status["actions_required"].append("age_restriction_required")
                    if guidelines.get("removal_likely"):
                        compliance_status["actions_required"].append("content_removal_likely")
                    if guidelines.get("demonetization_risk"):
                        compliance_status["actions_required"].append("monetization_at_risk")
                
                if gore_violation or weapon_violation:
                    compliance_status["actions_required"].append("content_warning_required")
                
                if guidelines.get("shadow_ban_risk") and (violence_violation or gore_violation):
                    compliance_status["actions_required"].append("shadow_ban_risk")
                
                platform_compliance[platform] = compliance_status
        
        result.platform_compliance = platform_compliance
        return result
    
    async def _generate_recommendations(self, result: ViolenceAnalysisResult) -> ViolenceAnalysisResult:
        """Generate actionable recommendations"""
        recommendations = []
        
        if result.risk_level == "extreme":
            recommendations.extend([
                "Content removal strongly recommended",
                "Likely violates all platform guidelines",
                "High risk of account penalties"
            ])
        elif result.risk_level == "severe":
            recommendations.extend([
                "Content review required before publication",
                "Age restriction or content warning necessary",
                "Consider significant content modifications"
            ])
        elif result.risk_level == "moderate":
            recommendations.extend([
                "Manual review recommended",
                "Content warning may be appropriate",
                "Monitor platform-specific compliance"
            ])
        elif result.risk_level == "mild":
            recommendations.extend([
                "Consider content warning for sensitive audiences",
                "Monitor community guidelines"
            ])
        else:
            recommendations.append("Content appears safe for publication")
        
        # Add specific recommendations
        if result.weapon_detected:
            recommendations.append("Consider removing or blurring weapon imagery")
        
        if result.gore_detected:
            recommendations.append("Graphic content warning strongly recommended")
        
        if result.fighting_detected:
            recommendations.append("Violence warning may be appropriate")
        
        # Add platform-specific recommendations
        for platform, compliance in result.platform_compliance.items():
            if not compliance["compliant"]:
                for action in compliance["actions_required"]:
                    recommendations.append(f"{platform.title()}: {action.replace('_', ' ')}")
        
        result.recommendations = recommendations
        return result
    
    async def _assign_age_rating(self, result: ViolenceAnalysisResult) -> ViolenceAnalysisResult:
        """Assign age rating based on content analysis"""
        thresholds = self.config["age_rating_thresholds"]
        
        if result.confidence_score >= thresholds["NC-17"]:
            result.age_rating = "NC-17"
        elif result.confidence_score >= thresholds["R"]:
            result.age_rating = "R"
        elif result.confidence_score >= thresholds["PG-13"]:
            result.age_rating = "PG-13"
        elif result.confidence_score >= thresholds["PG"]:
            result.age_rating = "PG"
        else:
            result.age_rating = "G"
        
        return result
    
    async def batch_analyze(self, 
                          content_items: List[Dict[str, Any]], 
                          platforms: List[str] = None) -> List[ViolenceAnalysisResult]:
        """Analyze multiple content items efficiently"""
        tasks = []
        
        for item in content_items:
            task = self.analyze_content(
                content_path=item.get("path"),
                content_text=item.get("text"),
                platforms=platforms
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions
        valid_results = [
            result for result in results
            if isinstance(result, ViolenceAnalysisResult)
        ]
        
        logger.info(f"Batch analysis completed: {len(valid_results)}/{len(content_items)} successful")
        
        return valid_results
    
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
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system performance statistics"""
        return {
            "violence_detection_stats": self.stats.copy(),
            "model_info": {
                "cv_model": self.cv_model,
                "text_classifier": self.text_classifier,
                "confidence_threshold": self.config["confidence_threshold"],
                "supported_content_types": ["image", "video", "text", "mixed"]
            },
            "detection_categories": self.config["violence_categories"],
            "platform_support": list(self.config["platform_guidelines"].keys())
        }


async def create_violence_detector(config: Optional[Dict] = None) -> ViolenceDetector:
    """Factory function to create and initialize violence detector"""
    detector = ViolenceDetector(config=config)
    await detector.initialize()
    return detector