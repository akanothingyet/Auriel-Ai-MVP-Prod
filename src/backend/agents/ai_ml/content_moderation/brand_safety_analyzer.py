"""
Brand Safety Analysis System
Comprehensive brand safety assessment for content moderation
"""

import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class BrandSafetyResult:
    """Brand safety analysis result"""
    content_id: str
    brand_safe: bool
    safety_score: float  # 0.0 (unsafe) to 1.0 (completely safe)
    risk_level: str  # "minimal", "low", "moderate", "high", "severe"
    
    # Detailed analysis
    risk_categories: Dict[str, float] = field(default_factory=dict)
    violations: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    # Advertiser suitability
    advertiser_friendly: bool = True
    monetization_suitable: bool = True
    premium_brand_safe: bool = True
    
    # Industry-specific assessments
    industry_ratings: Dict[str, str] = field(default_factory=dict)
    
    # Analysis metadata
    processing_time: float = 0.0
    analysis_timestamp: float = field(default_factory=time.time)
    
    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    mitigation_strategies: List[str] = field(default_factory=list)

class BrandSafetyAnalyzer:
    """
    Comprehensive brand safety analysis system
    Evaluates content suitability for brand advertising and partnerships
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._get_default_config()
        
        # Brand safety categories and keywords
        self.risk_categories = self._load_risk_categories()
        self.industry_standards = self._load_industry_standards()
        
        # Performance tracking
        self.stats = {
            "total_analyses": 0,
            "brand_safe_content": 0,
            "high_risk_content": 0,
            "average_processing_time": 0.0
        }
        
        logger.info("BrandSafetyAnalyzer initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Default configuration for brand safety analysis"""
        return {
            "safety_thresholds": {
                "minimal": 0.9,
                "low": 0.7,
                "moderate": 0.5,
                "high": 0.3,
                "severe": 0.1
            },
            "category_weights": {
                "adult_content": 0.25,
                "violence_weapons": 0.2,
                "hate_discrimination": 0.2,
                "illegal_drugs": 0.15,
                "controversial_topics": 0.1,
                "profanity": 0.1
            },
            "industry_categories": [
                "financial_services", "healthcare", "education", "family_brands",
                "luxury_goods", "technology", "automotive", "food_beverage"
            ],
            "advertiser_tiers": {
                "premium": {"threshold": 0.85, "strict": True},
                "standard": {"threshold": 0.7, "strict": False},
                "relaxed": {"threshold": 0.5, "strict": False}
            },
            "monetization_requirements": {
                "youtube": {"min_score": 0.7, "demonetize_below": 0.3},
                "tiktok": {"min_score": 0.8, "restrict_below": 0.4},
                "instagram": {"min_score": 0.75, "hide_below": 0.35}
            }
        }
    
    def _load_risk_categories(self) -> Dict[str, Dict[str, Any]]:
        """Load brand safety risk categories and indicators"""
        return {
            "adult_content": {
                "weight": 0.25,
                "keywords": [
                    "adult", "mature", "nsfw", "explicit", "sexual", "nude", "porn",
                    "erotic", "intimate", "seductive", "provocative", "suggestive"
                ],
                "patterns": [
                    r"\b(sex|sexual|porn|xxx|adult content)\b",
                    r"\b(nude|naked|strip|lingerie)\b"
                ],
                "severity": "high"
            },
            "violence_weapons": {
                "weight": 0.2,
                "keywords": [
                    "violence", "weapon", "gun", "knife", "murder", "kill", "death",
                    "fight", "attack", "assault", "war", "terrorism", "bomb"
                ],
                "patterns": [
                    r"\b(kill|murder|death|dead|violence|violent)\b",
                    r"\b(gun|weapon|knife|bomb|explosive)\b"
                ],
                "severity": "high"
            },
            "hate_discrimination": {
                "weight": 0.2,
                "keywords": [
                    "hate", "racist", "discrimination", "bigotry", "prejudice",
                    "supremacist", "nazi", "fascist", "extremist"
                ],
                "patterns": [
                    r"\b(hate|racist|discrimination|bigot)\b",
                    r"\b(supremacist|extremist|radical)\b"
                ],
                "severity": "severe"
            },
            "illegal_drugs": {
                "weight": 0.15,
                "keywords": [
                    "drugs", "cocaine", "heroin", "meth", "cannabis", "marijuana",
                    "addiction", "overdose", "dealer", "trafficking"
                ],
                "patterns": [
                    r"\b(drug|cocaine|heroin|meth|addiction)\b",
                    r"\b(dealer|trafficking|overdose)\b"
                ],
                "severity": "high"
            },
            "controversial_topics": {
                "weight": 0.1,
                "keywords": [
                    "conspiracy", "scandal", "controversy", "political", "protest",
                    "riot", "election", "corruption", "fraud"
                ],
                "patterns": [
                    r"\b(conspiracy|scandal|controversy)\b",
                    r"\b(protest|riot|corruption)\b"
                ],
                "severity": "moderate"
            },
            "profanity": {
                "weight": 0.1,
                "keywords": [
                    "fuck", "shit", "damn", "hell", "ass", "bitch", "bastard"
                ],
                "patterns": [
                    r"\b(f\*ck|sh\*t|d\*mn|b\*tch)\b",
                    r"\b(fuck|shit|damn|bitch)\b"
                ],
                "severity": "low"
            }
        }
    
    def _load_industry_standards(self) -> Dict[str, Dict[str, Any]]:
        """Load industry-specific brand safety standards"""
        return {
            "financial_services": {
                "strict_categories": ["illegal_drugs", "adult_content", "hate_discrimination"],
                "min_safety_score": 0.85,
                "zero_tolerance": ["hate_discrimination", "illegal_drugs"],
                "reputation_sensitive": True
            },
            "healthcare": {
                "strict_categories": ["illegal_drugs", "violence_weapons", "adult_content"],
                "min_safety_score": 0.8,
                "zero_tolerance": ["illegal_drugs"],
                "medical_misinformation_concern": True
            },
            "education": {
                "strict_categories": ["adult_content", "violence_weapons", "hate_discrimination"],
                "min_safety_score": 0.9,
                "zero_tolerance": ["adult_content", "hate_discrimination"],
                "child_safety_focus": True
            },
            "family_brands": {
                "strict_categories": ["adult_content", "violence_weapons", "profanity", "hate_discrimination"],
                "min_safety_score": 0.95,
                "zero_tolerance": ["adult_content", "violence_weapons"],
                "family_friendly_required": True
            },
            "luxury_goods": {
                "strict_categories": ["controversial_topics", "hate_discrimination"],
                "min_safety_score": 0.75,
                "zero_tolerance": ["hate_discrimination"],
                "image_conscious": True
            },
            "technology": {
                "strict_categories": ["hate_discrimination", "illegal_drugs"],
                "min_safety_score": 0.7,
                "zero_tolerance": ["hate_discrimination"],
                "innovation_focused": True
            }
        }
    
    async def analyze_brand_safety(self, 
                                 content_id: str,
                                 text_content: Optional[str] = None,
                                 image_analysis: Optional[Dict] = None,
                                 video_analysis: Optional[Dict] = None,
                                 target_industries: List[str] = None) -> BrandSafetyResult:
        """
        Comprehensive brand safety analysis
        
        Args:
            content_id: Unique content identifier
            text_content: Text content to analyze
            image_analysis: Results from image analysis
            video_analysis: Results from video analysis
            target_industries: Target industries for assessment
            
        Returns:
            BrandSafetyResult with comprehensive analysis
        """
        start_time = time.time()
        target_industries = target_industries or ["standard"]
        
        try:
            # Initialize result
            result = BrandSafetyResult(
                content_id=content_id,
                brand_safe=True,
                safety_score=1.0,
                risk_level="minimal"
            )
            
            # Analyze text content
            if text_content:
                result = await self._analyze_text_safety(result, text_content)
            
            # Incorporate image analysis
            if image_analysis:
                result = await self._incorporate_image_analysis(result, image_analysis)
            
            # Incorporate video analysis
            if video_analysis:
                result = await self._incorporate_video_analysis(result, video_analysis)
            
            # Calculate overall safety score
            result = await self._calculate_overall_safety_score(result)
            
            # Apply industry-specific assessments
            result = await self._apply_industry_assessments(result, target_industries)
            
            # Determine advertiser suitability
            result = await self._assess_advertiser_suitability(result)
            
            # Generate recommendations
            result = await self._generate_safety_recommendations(result)
            
            # Finalize analysis
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            
            # Update statistics
            self.stats["total_analyses"] += 1
            if result.brand_safe:
                self.stats["brand_safe_content"] += 1
            if result.risk_level in ["high", "severe"]:
                self.stats["high_risk_content"] += 1
            self._update_average_processing_time(processing_time)
            
            logger.info(f"Brand safety analysis completed: {result.risk_level} risk in {processing_time:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Brand safety analysis failed: {e}")
            
            # Return conservative result on error
            return BrandSafetyResult(
                content_id=content_id,
                brand_safe=False,
                safety_score=0.3,
                risk_level="high",
                processing_time=time.time() - start_time,
                violations=["Analysis error - manual review required"],
                recommendations=["Manual brand safety review required"]
            )
    
    async def _analyze_text_safety(self, result: BrandSafetyResult, text_content: str) -> BrandSafetyResult:
        """Analyze text content for brand safety risks"""
        try:
            text_lower = text_content.lower()
            
            # Analyze each risk category
            for category, details in self.risk_categories.items():
                category_score = 0.0
                violations_found = []
                
                # Keyword matching
                for keyword in details["keywords"]:
                    if keyword in text_lower:
                        category_score += 0.2
                        violations_found.append(keyword)
                
                # Pattern matching
                for pattern in details["patterns"]:
                    matches = re.findall(pattern, text_lower)
                    if matches:
                        category_score += len(matches) * 0.3
                        violations_found.extend(matches)
                
                # Limit category score to 1.0
                category_score = min(category_score, 1.0)
                result.risk_categories[category] = category_score
                
                # Add violations if found
                if violations_found:
                    severity = details["severity"]
                    violation_msg = f"{category} ({severity}): {', '.join(set(violations_found))}"
                    result.violations.append(violation_msg)
            
            return result
            
        except Exception as e:
            logger.error(f"Text safety analysis failed: {e}")
            return result
    
    async def _incorporate_image_analysis(self, result: BrandSafetyResult, image_analysis: Dict) -> BrandSafetyResult:
        """Incorporate image analysis results"""
        try:
            # NSFW content
            if image_analysis.get("nsfw_detected", False):
                nsfw_score = image_analysis.get("nsfw_confidence", 0.0)
                result.risk_categories["adult_content"] = max(
                    result.risk_categories.get("adult_content", 0.0),
                    nsfw_score
                )
                if nsfw_score > 0.5:
                    result.violations.append(f"Visual adult content detected (confidence: {nsfw_score:.2f})")
            
            # Violence in images
            if image_analysis.get("violence_detected", False):
                violence_score = image_analysis.get("violence_confidence", 0.0)
                result.risk_categories["violence_weapons"] = max(
                    result.risk_categories.get("violence_weapons", 0.0),
                    violence_score
                )
                if violence_score > 0.5:
                    result.violations.append(f"Visual violence detected (confidence: {violence_score:.2f})")
            
            return result
            
        except Exception as e:
            logger.error(f"Image analysis incorporation failed: {e}")
            return result
    
    async def _incorporate_video_analysis(self, result: BrandSafetyResult, video_analysis: Dict) -> BrandSafetyResult:
        """Incorporate video analysis results"""
        try:
            # Similar to image analysis but for video content
            if video_analysis.get("inappropriate_content", False):
                content_score = video_analysis.get("content_risk_score", 0.0)
                
                # Distribute risk across relevant categories
                if content_score > 0.3:
                    result.risk_categories["adult_content"] = max(
                        result.risk_categories.get("adult_content", 0.0),
                        content_score * 0.7
                    )
                    result.violations.append(f"Video content concerns detected (risk: {content_score:.2f})")
            
            return result
            
        except Exception as e:
            logger.error(f"Video analysis incorporation failed: {e}")
            return result
    
    async def _calculate_overall_safety_score(self, result: BrandSafetyResult) -> BrandSafetyResult:
        """Calculate overall brand safety score"""
        try:
            if not result.risk_categories:
                result.safety_score = 1.0
                result.risk_level = "minimal"
                return result
            
            # Weighted risk calculation
            total_weighted_risk = 0.0
            total_weight = 0.0
            
            category_weights = self.config["category_weights"]
            
            for category, risk_score in result.risk_categories.items():
                weight = category_weights.get(category, 0.1)
                total_weighted_risk += risk_score * weight
                total_weight += weight
            
            # Calculate safety score (inverse of risk)
            if total_weight > 0:
                overall_risk = total_weighted_risk / total_weight
                result.safety_score = max(0.0, 1.0 - overall_risk)
            else:
                result.safety_score = 1.0
            
            # Determine risk level
            result.risk_level = self._determine_risk_level(result.safety_score)
            
            # Determine brand safety
            result.brand_safe = result.safety_score >= self.config["safety_thresholds"]["moderate"]
            
            return result
            
        except Exception as e:
            logger.error(f"Overall safety score calculation failed: {e}")
            return result
    
    def _determine_risk_level(self, safety_score: float) -> str:
        """Determine risk level based on safety score"""
        thresholds = self.config["safety_thresholds"]
        
        if safety_score >= thresholds["minimal"]:
            return "minimal"
        elif safety_score >= thresholds["low"]:
            return "low"
        elif safety_score >= thresholds["moderate"]:
            return "moderate"
        elif safety_score >= thresholds["high"]:
            return "high"
        else:
            return "severe"
    
    async def _apply_industry_assessments(self, result: BrandSafetyResult, target_industries: List[str]) -> BrandSafetyResult:
        """Apply industry-specific brand safety assessments"""
        try:
            for industry in target_industries:
                if industry not in self.industry_standards:
                    result.industry_ratings[industry] = "unknown"
                    continue
                
                standards = self.industry_standards[industry]
                
                # Check minimum safety score
                min_score = standards["min_safety_score"]
                meets_minimum = result.safety_score >= min_score
                
                # Check zero tolerance categories
                zero_tolerance_violated = False
                for category in standards.get("zero_tolerance", []):
                    if result.risk_categories.get(category, 0.0) > 0.1:
                        zero_tolerance_violated = True
                        result.violations.append(f"Zero tolerance violation for {industry}: {category}")
                        break
                
                # Check strict categories
                strict_violations = []
                for category in standards.get("strict_categories", []):
                    if result.risk_categories.get(category, 0.0) > 0.3:
                        strict_violations.append(category)
                
                # Determine industry rating
                if zero_tolerance_violated:
                    rating = "unsuitable"
                elif not meets_minimum:
                    rating = "high_risk"
                elif strict_violations:
                    rating = "moderate_risk"
                else:
                    rating = "suitable"
                
                result.industry_ratings[industry] = rating
                
                # Add industry-specific warnings
                if rating in ["high_risk", "unsuitable"]:
                    result.warnings.append(f"Not suitable for {industry} advertising")
            
            return result
            
        except Exception as e:
            logger.error(f"Industry assessment failed: {e}")
            return result
    
    async def _assess_advertiser_suitability(self, result: BrandSafetyResult) -> BrandSafetyResult:
        """Assess suitability for different advertiser tiers"""
        try:
            advertiser_tiers = self.config["advertiser_tiers"]
            
            # Premium advertisers (most strict)
            premium_threshold = advertiser_tiers["premium"]["threshold"]
            result.premium_brand_safe = result.safety_score >= premium_threshold
            
            # Standard advertisers
            standard_threshold = advertiser_tiers["standard"]["threshold"]
            result.advertiser_friendly = result.safety_score >= standard_threshold
            
            # Monetization suitability
            monetization_reqs = self.config["monetization_requirements"]
            monetization_scores = []
            
            for platform, requirements in monetization_reqs.items():
                min_score = requirements["min_score"]
                platform_suitable = result.safety_score >= min_score
                monetization_scores.append(platform_suitable)
            
            # Overall monetization suitability
            result.monetization_suitable = any(monetization_scores)
            
            return result
            
        except Exception as e:
            logger.error(f"Advertiser suitability assessment failed: {e}")
            return result
    
    async def _generate_safety_recommendations(self, result: BrandSafetyResult) -> BrandSafetyResult:
        """Generate brand safety recommendations"""
        try:
            recommendations = []
            mitigation_strategies = []
            
            # Risk level based recommendations
            if result.risk_level == "severe":
                recommendations.extend([
                    "Content is not brand safe for advertising",
                    "Immediate content review and revision required",
                    "Not suitable for monetization on any platform"
                ])
                mitigation_strategies.extend([
                    "Complete content revision required",
                    "Remove all flagged content elements",
                    "Consider alternative content approach"
                ])
            elif result.risk_level == "high":
                recommendations.extend([
                    "High brand safety risk - advertiser caution advised",
                    "Suitable only for relaxed advertising standards",
                    "Limited monetization opportunities"
                ])
                mitigation_strategies.extend([
                    "Review and modify flagged content sections",
                    "Add content warnings where appropriate",
                    "Target specific advertiser segments"
                ])
            elif result.risk_level == "moderate":
                recommendations.extend([
                    "Moderate brand safety concerns present",
                    "Suitable for standard advertising with review",
                    "Monitor audience response carefully"
                ])
                mitigation_strategies.extend([
                    "Consider minor content adjustments",
                    "Implement content warnings",
                    "Focus on appropriate audience targeting"
                ])
            elif result.risk_level == "low":
                recommendations.extend([
                    "Low brand safety risk",
                    "Suitable for most advertising partnerships",
                    "Monitor for audience sensitivities"
                ])
            else:
                recommendations.append("Content appears brand safe for advertising")
            
            # Industry-specific recommendations
            for industry, rating in result.industry_ratings.items():
                if rating == "unsuitable":
                    recommendations.append(f"Not recommended for {industry} industry advertising")
                elif rating == "high_risk":
                    recommendations.append(f"High risk for {industry} industry - proceed with caution")
            
            # Monetization recommendations
            if not result.monetization_suitable:
                recommendations.append("Content not suitable for platform monetization")
                mitigation_strategies.append("Revise content to meet platform monetization standards")
            elif not result.premium_brand_safe:
                recommendations.append("Not suitable for premium brand partnerships")
                mitigation_strategies.append("Consider content refinements for premium brand alignment")
            
            # Category-specific mitigation
            high_risk_categories = [cat for cat, score in result.risk_categories.items() if score > 0.5]
            for category in high_risk_categories:
                if category == "adult_content":
                    mitigation_strategies.append("Remove or tone down adult content elements")
                elif category == "violence_weapons":
                    mitigation_strategies.append("Remove violent imagery and weapon references")
                elif category == "hate_discrimination":
                    mitigation_strategies.append("Eliminate discriminatory language and hate speech")
                elif category == "profanity":
                    mitigation_strategies.append("Replace profanity with milder alternatives")
            
            result.recommendations = recommendations[:8]  # Top 8 recommendations
            result.mitigation_strategies = mitigation_strategies[:6]  # Top 6 strategies
            
            return result
            
        except Exception as e:
            logger.error(f"Recommendation generation failed: {e}")
            return result
    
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
        total_analyses = self.stats["total_analyses"]
        
        return {
            "brand_safety_stats": {
                "total_analyses": total_analyses,
                "brand_safe_rate": (self.stats["brand_safe_content"] / max(total_analyses, 1)) * 100,
                "high_risk_rate": (self.stats["high_risk_content"] / max(total_analyses, 1)) * 100,
                "average_processing_time": self.stats["average_processing_time"]
            },
            "risk_categories": list(self.risk_categories.keys()),
            "supported_industries": list(self.industry_standards.keys()),
            "advertiser_tiers": list(self.config["advertiser_tiers"].keys())
        }


async def create_brand_safety_analyzer(config: Optional[Dict] = None) -> BrandSafetyAnalyzer:
    """Factory function to create brand safety analyzer"""
    analyzer = BrandSafetyAnalyzer(config=config)
    return analyzer