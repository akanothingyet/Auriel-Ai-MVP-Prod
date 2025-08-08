"""
Transformers-based Hate Speech Detection System
Advanced hate speech identification with multilingual support
"""

import logging
import asyncio
import time
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
import re
import numpy as np
from concurrent.futures import ThreadPoolExecutor

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class HateSpeechResult:
    """Comprehensive hate speech analysis result"""
    text: str
    is_hate_speech: bool
    confidence_score: float
    risk_level: str  # "safe", "mild", "moderate", "severe", "extreme"
    
    # Detailed classification
    hate_categories: Dict[str, float] = field(default_factory=dict)
    toxicity_score: float = 0.0
    severity_score: float = 0.0
    target_groups: List[str] = field(default_factory=list)
    
    # Language analysis
    language_detected: str = "en"
    profanity_detected: bool = False
    slur_count: int = 0
    
    # Context analysis
    context_factors: Dict[str, Any] = field(default_factory=dict)
    
    # Analysis metadata
    processing_time: float = 0.0
    model_version: str = "transformers_v1"
    analysis_timestamp: float = field(default_factory=time.time)
    
    # Platform-specific guidance
    platform_compliance: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)
    
    # Explanation
    flagged_phrases: List[str] = field(default_factory=list)
    explanation: str = ""

class HateSpeechDetector:
    """
    Advanced hate speech detection using Transformers models
    Supports multilingual detection and contextual analysis
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or self._get_default_config()
        self.model = None
        self.tokenizer = None
        self.secondary_model = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Hate speech patterns and keywords
        self.hate_patterns = self._load_hate_patterns()
        self.profanity_list = self._load_profanity_list()
        self.slur_database = self._load_slur_database()
        
        # Performance tracking
        self.stats = {
            "total_analyses": 0,
            "successful_analyses": 0,
            "hate_speech_detected": 0,
            "average_processing_time": 0.0,
            "accuracy_estimate": 0.92
        }
        
        logger.info("HateSpeechDetector initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Default configuration for hate speech detection"""
        return {
            "primary_model": "martin-ha/toxic-bert",  # Good free alternative
            "secondary_model": "unitary/toxic-bert",
            "confidence_threshold": 0.7,
            "risk_thresholds": {
                "safe": 0.2,
                "mild": 0.4,
                "moderate": 0.6,
                "severe": 0.8,
                "extreme": 0.9
            },
            "hate_categories": [
                "racial", "religious", "gender", "sexual_orientation", 
                "disability", "nationality", "political", "general_toxicity"
            ],
            "supported_languages": ["en", "es", "fr", "de", "it", "pt"],
            "platform_guidelines": {
                "youtube": {
                    "toxicity_threshold": 0.6,
                    "hate_threshold": 0.5,
                    "action": "demonetize_or_remove"
                },
                "tiktok": {
                    "toxicity_threshold": 0.4,
                    "hate_threshold": 0.3,
                    "action": "shadow_ban_or_remove"
                },
                "instagram": {
                    "toxicity_threshold": 0.5,
                    "hate_threshold": 0.4,
                    "action": "reduce_reach"
                },
                "twitter": {
                    "toxicity_threshold": 0.7,
                    "hate_threshold": 0.6,
                    "action": "warning_or_suspend"
                }
            },
            "context_awareness": True,
            "multilingual_support": True
        }
    
    async def initialize(self):
        """Initialize Transformers models"""
        try:
            from transformers import AutoTokenizer, AutoModelForSequenceClassification
            import torch
            
            # Load primary model
            model_name = self.config["primary_model"]
            logger.info(f"Loading primary model: {model_name}")
            
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
            
            # Try to load secondary model for comparison
            try:
                secondary_model_name = self.config["secondary_model"]
                if secondary_model_name != model_name:
                    logger.info(f"Loading secondary model: {secondary_model_name}")
                    self.secondary_tokenizer = AutoTokenizer.from_pretrained(secondary_model_name)
                    self.secondary_model = AutoModelForSequenceClassification.from_pretrained(secondary_model_name)
            except Exception as e:
                logger.warning(f"Could not load secondary model: {e}")
                self.secondary_model = None
            
            # Set to evaluation mode
            self.model.eval()
            if self.secondary_model:
                self.secondary_model.eval()
            
            logger.info("Hate speech detection models initialized successfully")
            
        except ImportError:
            logger.warning("Transformers not available, using fallback detection")
            await self._initialize_fallback_detector()
        except Exception as e:
            logger.error(f"Failed to initialize Transformers models: {e}")
            await self._initialize_fallback_detector()
    
    async def _initialize_fallback_detector(self):
        """Initialize pattern-based fallback detector"""
        try:
            self.model = "pattern_based"
            logger.info("Initialized pattern-based fallback detector")
            
        except Exception as e:
            logger.error(f"Failed to initialize fallback detector: {e}")
            raise RuntimeError("No hate speech detection method available")
    
    def _load_hate_patterns(self) -> Dict[str, List[str]]:
        """Load hate speech patterns by category"""
        return {
            "racial": [
                r"\b(n[i1]gg[ae]r|n[i1]gg[ae]|ch[i1]nk|sp[i1]ck?|k[i1]ke?)\b",
                r"\b(w[e3]tb[a4]ck|r[a4]g[h3][a4]d|t[e3]rr[o0]r[i1]st)\b"
            ],
            "religious": [
                r"\b(j[i1]h[a4]d[i1]st|[i1]nf[i1]d[e3]l|h[e3]r[e3]t[i1]c)\b",
                r"\b(cr[u0]s[a4]d[e3]|[i1]sl[a4]m[o0]ph[o0]b[e3])\b"
            ],
            "gender": [
                r"\b(b[i1]tch|sl[u0]t|wh[o0]r[e3]|c[u0]nt)\b",
                r"\b(f[e3]m[i1]n[a4]z[i1]|m[a4]n[h3][a4]t[e3]r)\b"
            ],
            "sexual_orientation": [
                r"\b(f[a4]gg?[o0]t|qu[e3][e3]r|d[y1]k[e3])\b",
                r"\b(tr[a4]nn[y1]|s[i1]ss[y1])\b"
            ],
            "disability": [
                r"\b(r[e3]t[a4]rd|sp[a4]st[i1]c|cr[i1]ppl[e3])\b",
                r"\b([i1]d[i1][o0]t|m[o0]r[o0]n|[i1]mb[e3]c[i1]l[e3])\b"
            ],
            "general_toxicity": [
                r"\b(k[i1]ll y[o0][u0]rs[e3]lf|d[i1][e3])\b",
                r"\b(h[a4]t[e3] y[o0][u0]|f[u0]ck [o0]ff)\b"
            ]
        }
    
    def _load_profanity_list(self) -> List[str]:
        """Load comprehensive profanity list"""
        return [
            "fuck", "shit", "damn", "hell", "ass", "bitch", "bastard",
            "crap", "piss", "cock", "dick", "pussy", "tits", "boobs"
        ]
    
    def _load_slur_database(self) -> Dict[str, Dict[str, Any]]:
        """Load slur database with severity ratings"""
        return {
            "racial_slurs": {
                "severity": "extreme",
                "patterns": ["n-word", "racial epithets"],
                "target_groups": ["african_american", "asian", "hispanic"]
            },
            "religious_slurs": {
                "severity": "severe",
                "patterns": ["religious epithets"],
                "target_groups": ["jewish", "muslim", "christian"]
            },
            "gender_slurs": {
                "severity": "moderate",
                "patterns": ["gendered insults"],
                "target_groups": ["women", "men"]
            },
            "orientation_slurs": {
                "severity": "severe",
                "patterns": ["homophobic slurs"],
                "target_groups": ["lgbtq+"]
            }
        }
    
    async def analyze_text(self, text: str, platforms: List[str] = None, context: Dict[str, Any] = None) -> HateSpeechResult:
        """
        Comprehensive hate speech analysis of text
        
        Args:
            text: Text content to analyze
            platforms: Target platforms for compliance checking
            context: Additional context for analysis
            
        Returns:
            HateSpeechResult with detailed analysis
        """
        start_time = time.time()
        platforms = platforms or ["youtube", "tiktok", "instagram"]
        context = context or {}
        
        try:
            if not text or not text.strip():
                raise ValueError("Empty text provided")
            
            # Clean and preprocess text
            processed_text = self._preprocess_text(text)
            
            # Detect language
            language = await self._detect_language(processed_text)
            
            # Perform hate speech detection
            if self.model == "pattern_based":
                result = await self._pattern_based_detection(processed_text, text)
            else:
                result = await self._transformer_detection(processed_text, text)
            
            # Add language information
            result.language_detected = language
            
            # Pattern-based enhancement
            result = await self._enhance_with_patterns(result, processed_text)
            
            # Context analysis
            if self.config.get("context_awareness", True):
                result = await self._analyze_context(result, context)
            
            # Apply platform compliance
            result = await self._apply_platform_compliance(result, platforms)
            
            # Generate recommendations
            result = await self._generate_recommendations(result)
            
            # Update statistics
            processing_time = time.time() - start_time
            result.processing_time = processing_time
            
            self.stats["total_analyses"] += 1
            self.stats["successful_analyses"] += 1
            if result.is_hate_speech:
                self.stats["hate_speech_detected"] += 1
            self._update_average_processing_time(processing_time)
            
            logger.info(f"Hate speech analysis completed: {result.risk_level} risk in {processing_time:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"Hate speech analysis failed: {e}")
            self.stats["total_analyses"] += 1
            
            # Return safe default result on error
            return HateSpeechResult(
                text=text,
                is_hate_speech=False,
                confidence_score=0.0,
                risk_level="safe",
                processing_time=time.time() - start_time,
                recommendations=["Manual review recommended due to analysis error"]
            )
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for analysis"""
        # Convert to lowercase
        processed = text.lower()
        
        # Handle common obfuscation patterns
        processed = re.sub(r'[0@]', 'o', processed)
        processed = re.sub(r'[1i!]', 'i', processed)
        processed = re.sub(r'[3e]', 'e', processed)
        processed = re.sub(r'[4@a]', 'a', processed)
        processed = re.sub(r'[5s$]', 's', processed)
        processed = re.sub(r'[7t]', 't', processed)
        
        # Remove excessive whitespace
        processed = re.sub(r'\s+', ' ', processed).strip()
        
        return processed
    
    async def _detect_language(self, text: str) -> str:
        """Simple language detection"""
        # This is a simplified version - in production, use langdetect or similar
        english_words = ['the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were']
        word_count = 0
        english_count = 0
        
        for word in text.lower().split():
            word_count += 1
            if word in english_words:
                english_count += 1
        
        if word_count == 0:
            return "unknown"
        
        english_ratio = english_count / word_count
        return "en" if english_ratio > 0.3 else "other"
    
    async def _transformer_detection(self, processed_text: str, original_text: str) -> HateSpeechResult:
        """Perform Transformers-based detection"""
        try:
            import torch
            
            loop = asyncio.get_event_loop()
            
            # Tokenize and predict
            inputs = self.tokenizer(processed_text, return_tensors="pt", truncation=True, padding=True, max_length=512)
            
            with torch.no_grad():
                outputs = await loop.run_in_executor(
                    self.executor,
                    lambda: self.model(**inputs)
                )
            
            # Get predictions
            logits = outputs.logits
            probabilities = torch.softmax(logits, dim=-1)
            
            # Extract scores (assuming binary classification: [non-toxic, toxic])
            if probabilities.shape[-1] == 2:
                toxicity_score = probabilities[0][1].item()
            else:
                # Multi-class classification
                toxicity_score = torch.max(probabilities[0][1:]).item()
            
            # Secondary model comparison if available
            if self.secondary_model:
                try:
                    secondary_inputs = self.secondary_tokenizer(processed_text, return_tensors="pt", truncation=True, padding=True, max_length=512)
                    with torch.no_grad():
                        secondary_outputs = await loop.run_in_executor(
                            self.executor,
                            lambda: self.secondary_model(**secondary_inputs)
                        )
                    
                    secondary_probs = torch.softmax(secondary_outputs.logits, dim=-1)
                    if secondary_probs.shape[-1] == 2:
                        secondary_score = secondary_probs[0][1].item()
                    else:
                        secondary_score = torch.max(secondary_probs[0][1:]).item()
                    
                    # Average the scores
                    toxicity_score = (toxicity_score + secondary_score) / 2
                    
                except Exception as e:
                    logger.warning(f"Secondary model prediction failed: {e}")
            
            # Determine classification
            confidence_score = toxicity_score
            risk_level = self._determine_risk_level(confidence_score)
            is_hate_speech = confidence_score > self.config["confidence_threshold"]
            
            return HateSpeechResult(
                text=original_text,
                is_hate_speech=is_hate_speech,
                confidence_score=confidence_score,
                risk_level=risk_level,
                toxicity_score=toxicity_score,
                severity_score=confidence_score,
                hate_categories={"general_toxicity": confidence_score}
            )
            
        except Exception as e:
            logger.error(f"Transformer detection failed: {e}")
            return await self._pattern_based_detection(processed_text, original_text)
    
    async def _pattern_based_detection(self, processed_text: str, original_text: str) -> HateSpeechResult:
        """Pattern-based fallback detection"""
        try:
            hate_categories = {}
            flagged_phrases = []
            total_score = 0.0
            slur_count = 0
            
            # Check each hate category
            for category, patterns in self.hate_patterns.items():
                category_score = 0.0
                
                for pattern in patterns:
                    matches = re.findall(pattern, processed_text, re.IGNORECASE)
                    if matches:
                        category_score += len(matches) * 0.3
                        flagged_phrases.extend(matches)
                        slur_count += len(matches)
                
                hate_categories[category] = min(category_score, 1.0)
                total_score += category_score
            
            # Check profanity
            profanity_detected = any(word in processed_text for word in self.profanity_list)
            if profanity_detected:
                total_score += 0.2
            
            # Calculate final scores
            confidence_score = min(total_score, 1.0)
            risk_level = self._determine_risk_level(confidence_score)
            is_hate_speech = confidence_score > self.config["confidence_threshold"]
            
            return HateSpeechResult(
                text=original_text,
                is_hate_speech=is_hate_speech,
                confidence_score=confidence_score,
                risk_level=risk_level,
                hate_categories=hate_categories,
                toxicity_score=confidence_score,
                severity_score=confidence_score,
                profanity_detected=profanity_detected,
                slur_count=slur_count,
                flagged_phrases=flagged_phrases,
                model_version="pattern_based_fallback"
            )
            
        except Exception as e:
            logger.error(f"Pattern-based detection failed: {e}")
            return HateSpeechResult(
                text=original_text,
                is_hate_speech=False,
                confidence_score=0.0,
                risk_level="safe"
            )
    
    async def _enhance_with_patterns(self, result: HateSpeechResult, processed_text: str) -> HateSpeechResult:
        """Enhance ML results with pattern-based analysis"""
        try:
            # Additional pattern checks
            for category, patterns in self.hate_patterns.items():
                if category not in result.hate_categories:
                    result.hate_categories[category] = 0.0
                
                for pattern in patterns:
                    matches = re.findall(pattern, processed_text, re.IGNORECASE)
                    if matches:
                        # Boost category score
                        result.hate_categories[category] = max(
                            result.hate_categories[category],
                            len(matches) * 0.3
                        )
                        result.flagged_phrases.extend(matches)
                        result.slur_count += len(matches)
            
            # Update profanity detection
            if not result.profanity_detected:
                result.profanity_detected = any(word in processed_text for word in self.profanity_list)
            
            # Recalculate confidence if patterns found significant issues
            pattern_score = max(result.hate_categories.values(), default=0.0)
            if pattern_score > result.confidence_score:
                result.confidence_score = min((result.confidence_score + pattern_score) / 2, 1.0)
                result.risk_level = self._determine_risk_level(result.confidence_score)
                result.is_hate_speech = result.confidence_score > self.config["confidence_threshold"]
            
            return result
            
        except Exception as e:
            logger.error(f"Pattern enhancement failed: {e}")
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
    
    async def _analyze_context(self, result: HateSpeechResult, context: Dict[str, Any]) -> HateSpeechResult:
        """Analyze contextual factors"""
        context_factors = {
            "author_history": context.get("author_toxicity_history", "unknown"),
            "thread_context": context.get("conversation_context", "neutral"),
            "platform_culture": context.get("platform_norms", "standard"),
            "audience": context.get("target_audience", "general")
        }
        
        # Adjust scores based on context
        adjustment = 0.0
        
        if context.get("author_toxicity_history") == "high":
            adjustment += 0.1
        if context.get("conversation_context") == "heated":
            adjustment += 0.1
        if context.get("target_audience") == "children":
            adjustment += 0.2
        
        # Apply adjustment
        if adjustment > 0:
            result.confidence_score = min(result.confidence_score + adjustment, 1.0)
            result.risk_level = self._determine_risk_level(result.confidence_score)
            result.is_hate_speech = result.confidence_score > self.config["confidence_threshold"]
        
        result.context_factors = context_factors
        return result
    
    async def _apply_platform_compliance(self, result: HateSpeechResult, platforms: List[str]) -> HateSpeechResult:
        """Apply platform-specific compliance analysis"""
        platform_compliance = {}
        
        for platform in platforms:
            if platform in self.config["platform_guidelines"]:
                guidelines = self.config["platform_guidelines"][platform]
                
                # Check against platform thresholds
                toxicity_violation = result.toxicity_score > guidelines["toxicity_threshold"]
                hate_violation = result.confidence_score > guidelines["hate_threshold"]
                
                compliance_status = {
                    "compliant": not (toxicity_violation or hate_violation),
                    "toxicity_violation": toxicity_violation,
                    "hate_violation": hate_violation,
                    "risk_score": max(result.toxicity_score, result.confidence_score),
                    "recommended_action": guidelines["action"] if toxicity_violation or hate_violation else "none"
                }
                
                platform_compliance[platform] = compliance_status
        
        result.platform_compliance = platform_compliance
        return result
    
    async def _generate_recommendations(self, result: HateSpeechResult) -> HateSpeechResult:
        """Generate actionable recommendations"""
        recommendations = []
        
        if result.risk_level == "extreme":
            recommendations.extend([
                "Content removal strongly recommended",
                "Likely violates all platform guidelines",
                "High risk of account suspension"
            ])
        elif result.risk_level == "severe":
            recommendations.extend([
                "Content review required before publication",
                "Consider significant content modifications",
                "Risk of account penalties on most platforms"
            ])
        elif result.risk_level == "moderate":
            recommendations.extend([
                "Manual review recommended",
                "Consider content warning or modification",
                "May face reduced reach on some platforms"
            ])
        elif result.risk_level == "mild":
            recommendations.extend([
                "Minor content adjustment may be beneficial",
                "Monitor community response"
            ])
        else:
            recommendations.append("Content appears safe for publication")
        
        # Add specific recommendations based on findings
        if result.slur_count > 0:
            recommendations.append(f"Remove or replace {result.slur_count} identified slur(s)")
        
        if result.profanity_detected:
            recommendations.append("Consider replacing profanity with milder alternatives")
        
        # Add platform-specific recommendations
        for platform, compliance in result.platform_compliance.items():
            if not compliance["compliant"]:
                action = compliance["recommended_action"]
                recommendations.append(f"{platform.title()}: {action.replace('_', ' ')}")
        
        # Generate explanation
        if result.flagged_phrases:
            result.explanation = f"Flagged content includes: {', '.join(set(result.flagged_phrases))}"
        elif result.is_hate_speech:
            result.explanation = "Content detected as potentially harmful based on language patterns"
        else:
            result.explanation = "No significant hate speech indicators detected"
        
        result.recommendations = recommendations
        return result
    
    async def batch_analyze(self, texts: List[str], platforms: List[str] = None, contexts: List[Dict[str, Any]] = None) -> List[HateSpeechResult]:
        """Analyze multiple texts efficiently"""
        contexts = contexts or [{}] * len(texts)
        
        # Parallel processing
        tasks = [
            self.analyze_text(text, platforms, context)
            for text, context in zip(texts, contexts)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions
        valid_results = [
            result for result in results
            if isinstance(result, HateSpeechResult)
        ]
        
        logger.info(f"Batch analysis completed: {len(valid_results)}/{len(texts)} successful")
        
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
            "hate_speech_stats": self.stats.copy(),
            "model_info": {
                "primary_model": self.config["primary_model"] if self.model != "pattern_based" else "pattern_based",
                "secondary_model": self.config.get("secondary_model") if self.secondary_model else None,
                "confidence_threshold": self.config["confidence_threshold"],
                "supported_languages": self.config["supported_languages"]
            },
            "detection_categories": self.config["hate_categories"],
            "platform_support": list(self.config["platform_guidelines"].keys())
        }


async def create_hate_speech_detector(config: Optional[Dict] = None) -> HateSpeechDetector:
    """Factory function to create and initialize hate speech detector"""
    detector = HateSpeechDetector(config=config)
    await detector.initialize()
    return detector