"""
Fair Use Analysis & Legal Compliance System - Checkpoint 3.3
Advanced legal analysis for copyright fair use determination and compliance recommendations.
"""

import os
import json
import sqlite3
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum

class FairUseFactorScore(Enum):
    """Fair use factor scoring"""
    STRONGLY_FAVORS = 2
    FAVORS = 1
    NEUTRAL = 0
    OPPOSES = -1
    STRONGLY_OPPOSES = -2

@dataclass
class FairUseAnalysis:
    """Fair use analysis result"""
    content_id: str
    overall_score: float  # -8.0 to 8.0
    likelihood: str  # "very_low", "low", "moderate", "high", "very_high"
    confidence: float  # 0.0 to 1.0
    
    # Four factors analysis
    purpose_and_character: Dict[str, Any]
    nature_of_work: Dict[str, Any]
    amount_and_substantiality: Dict[str, Any]
    market_effect: Dict[str, Any]
    
    # Recommendations
    recommendations: List[str]
    risk_mitigation: List[str]
    legal_disclaimers: List[str]
    
    # Additional context
    jurisdiction: str = "US"
    content_type: str = "audio"
    analysis_date: str = None
    
    def __post_init__(self):
        if self.analysis_date is None:
            self.analysis_date = datetime.now().isoformat()

@dataclass
class LegalComplianceReport:
    """Legal compliance assessment report"""
    content_id: str
    compliance_score: float  # 0.0 to 1.0
    compliance_level: str  # "non_compliant", "risky", "moderate", "compliant", "fully_compliant"
    
    # Specific compliance areas
    copyright_compliance: Dict[str, Any]
    platform_compliance: Dict[str, Any]
    international_compliance: Dict[str, Any]
    
    # Action items
    required_actions: List[str]
    recommended_actions: List[str]
    monitoring_requirements: List[str]
    
    # Risk assessment
    legal_risks: List[Dict[str, Any]]
    financial_risks: List[Dict[str, Any]]
    
    report_date: str = None
    
    def __post_init__(self):
        if self.report_date is None:
            self.report_date = datetime.now().isoformat()

class FairUseAnalyzer:
    """
    Advanced fair use analysis and legal compliance system.
    Provides comprehensive legal guidance for copyright usage.
    """
    
    def __init__(self, db_path: str = "data/copyright_database.db"):
        self.db_path = db_path
        self.logger = self._setup_logging()
        
        # Initialize legal compliance database
        self._init_legal_database()
        
        # Fair use scoring weights (all factors weighted equally per US law)
        self.fair_use_weights = {
            "purpose_and_character": 0.25,
            "nature_of_work": 0.25,
            "amount_and_substantiality": 0.25,
            "market_effect": 0.25
        }
        
        # Platform-specific guidelines
        self.platform_guidelines = self._load_platform_guidelines()
        
        # Legal precedents and cases (simplified for implementation)
        self.legal_precedents = self._load_legal_precedents()
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for fair use analyzer"""
        logger = logging.getLogger("FairUseAnalyzer")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _init_legal_database(self):
        """Initialize legal compliance database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Fair use analyses table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fair_use_analyses (
                content_id TEXT PRIMARY KEY,
                overall_score REAL NOT NULL,
                likelihood TEXT NOT NULL,
                confidence REAL NOT NULL,
                factor_scores TEXT NOT NULL,  -- JSON
                recommendations TEXT NOT NULL,  -- JSON
                analysis_date TEXT NOT NULL,
                jurisdiction TEXT DEFAULT 'US'
            )
        ''')
        
        # Legal compliance reports table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS compliance_reports (
                content_id TEXT PRIMARY KEY,
                compliance_score REAL NOT NULL,
                compliance_level TEXT NOT NULL,
                compliance_details TEXT NOT NULL,  -- JSON
                required_actions TEXT NOT NULL,  -- JSON
                legal_risks TEXT NOT NULL,  -- JSON
                report_date TEXT NOT NULL
            )
        ''')
        
        # Legal precedents table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS legal_precedents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_name TEXT NOT NULL,
                court TEXT NOT NULL,
                year INTEGER NOT NULL,
                content_type TEXT NOT NULL,
                fair_use_outcome TEXT NOT NULL,
                key_factors TEXT NOT NULL,  -- JSON
                relevance_score REAL DEFAULT 0.5
            )
        ''')
        
        # Platform guidelines table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS platform_guidelines (
                platform TEXT PRIMARY KEY,
                copyright_policy TEXT NOT NULL,
                fair_use_policy TEXT NOT NULL,
                automated_detection TEXT NOT NULL,
                appeal_process TEXT NOT NULL,
                updated_date TEXT NOT NULL
            )
        ''')
        
        conn.commit()
        conn.close()
        self.logger.info("Legal compliance database initialized")
    
    def _load_platform_guidelines(self) -> Dict[str, Dict[str, Any]]:
        """Load platform-specific copyright guidelines"""
        return {
            "youtube": {
                "name": "YouTube",
                "content_id_system": True,
                "automated_detection": "extensive",
                "fair_use_protection": "limited",
                "appeal_process": "available",
                "safe_harbor": True,
                "monetization_impact": "high",
                "strike_system": True,
                "guidelines_url": "https://support.google.com/youtube/answer/2797466"
            },
            "tiktok": {
                "name": "TikTok", 
                "content_id_system": True,
                "automated_detection": "moderate",
                "fair_use_protection": "very_limited",
                "appeal_process": "limited",
                "safe_harbor": True,
                "monetization_impact": "moderate",
                "strike_system": True,
                "guidelines_url": "https://www.tiktok.com/community-guidelines/"
            },
            "instagram": {
                "name": "Instagram",
                "content_id_system": True,
                "automated_detection": "extensive",
                "fair_use_protection": "limited",
                "appeal_process": "available",
                "safe_harbor": True,
                "monetization_impact": "high",
                "strike_system": True,
                "guidelines_url": "https://help.instagram.com/126382350847838"
            },
            "facebook": {
                "name": "Facebook",
                "content_id_system": True,
                "automated_detection": "extensive", 
                "fair_use_protection": "limited",
                "appeal_process": "available",
                "safe_harbor": True,
                "monetization_impact": "high",
                "strike_system": True,
                "guidelines_url": "https://www.facebook.com/help/190239717739371"
            }
        }
    
    def _load_legal_precedents(self) -> List[Dict[str, Any]]:
        """Load simplified legal precedents for analysis"""
        return [
            {
                "case_name": "Campbell v. Acuff-Rose Music",
                "court": "US Supreme Court",
                "year": 1994,
                "content_type": "audio",
                "fair_use_outcome": "favorable",
                "key_factors": {
                    "transformative": True,
                    "commercial": True,
                    "parody": True,
                    "substantial_portion": True
                },
                "relevance_score": 0.9
            },
            {
                "case_name": "Harper & Row v. Nation Enterprises",
                "court": "US Supreme Court", 
                "year": 1985,
                "content_type": "text",
                "fair_use_outcome": "unfavorable",
                "key_factors": {
                    "unpublished_work": True,
                    "commercial": True,
                    "news_reporting": True,
                    "market_harm": True
                },
                "relevance_score": 0.7
            },
            {
                "case_name": "Sony Corp. v. Universal City Studios",
                "court": "US Supreme Court",
                "year": 1984,
                "content_type": "video",
                "fair_use_outcome": "favorable",
                "key_factors": {
                    "time_shifting": True,
                    "non_commercial": True,
                    "entire_work": True,
                    "no_market_harm": True
                },
                "relevance_score": 0.8
            }
        ]
    
    async def analyze_fair_use(self, content_metadata: Dict[str, Any],
                              usage_context: Dict[str, Any]) -> FairUseAnalysis:
        """
        Comprehensive fair use analysis based on four factors
        """
        try:
            content_id = content_metadata.get("content_id", "unknown")
            
            # Analyze each of the four fair use factors
            purpose_analysis = await self._analyze_purpose_and_character(usage_context)
            nature_analysis = await self._analyze_nature_of_work(content_metadata)
            amount_analysis = await self._analyze_amount_substantiality(content_metadata, usage_context)
            market_analysis = await self._analyze_market_effect(content_metadata, usage_context)
            
            # Calculate overall score
            overall_score = (
                purpose_analysis["score"] * self.fair_use_weights["purpose_and_character"] +
                nature_analysis["score"] * self.fair_use_weights["nature_of_work"] +
                amount_analysis["score"] * self.fair_use_weights["amount_and_substantiality"] +
                market_analysis["score"] * self.fair_use_weights["market_effect"]
            )
            
            # Determine likelihood
            likelihood = self._score_to_likelihood(overall_score)
            
            # Calculate confidence based on factor certainty
            confidence = self._calculate_analysis_confidence([
                purpose_analysis, nature_analysis, amount_analysis, market_analysis
            ])
            
            # Generate recommendations
            recommendations = await self._generate_fair_use_recommendations(
                overall_score, [purpose_analysis, nature_analysis, amount_analysis, market_analysis]
            )
            
            # Generate risk mitigation strategies
            risk_mitigation = await self._generate_risk_mitigation(overall_score, likelihood)
            
            # Generate legal disclaimers
            legal_disclaimers = self._generate_legal_disclaimers(likelihood)
            
            analysis = FairUseAnalysis(
                content_id=content_id,
                overall_score=overall_score,
                likelihood=likelihood,
                confidence=confidence,
                purpose_and_character=purpose_analysis,
                nature_of_work=nature_analysis,
                amount_and_substantiality=amount_analysis,
                market_effect=market_analysis,
                recommendations=recommendations,
                risk_mitigation=risk_mitigation,
                legal_disclaimers=legal_disclaimers
            )
            
            # Save analysis to database
            await self._save_fair_use_analysis(analysis)
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Fair use analysis failed: {str(e)}")
            return self._create_error_analysis(content_metadata.get("content_id", "unknown"))
    
    async def _analyze_purpose_and_character(self, usage_context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze first factor: Purpose and character of use"""
        score = 0
        factors = {}
        
        # Transformative use (heavily favors fair use)
        if usage_context.get("transformative", False):
            score += 2
            factors["transformative"] = "Highly transformative use detected"
        elif usage_context.get("commentary", False) or usage_context.get("criticism", False):
            score += 1
            factors["commentary"] = "Commentary or criticism use"
        
        # Educational use (favors fair use)
        if usage_context.get("educational", False):
            score += 1
            factors["educational"] = "Educational context"
        
        # Non-commercial use (favors fair use)
        if not usage_context.get("commercial", True):
            score += 1
            factors["non_commercial"] = "Non-commercial use"
        else:
            score -= 1
            factors["commercial"] = "Commercial use (disfavors fair use)"
        
        # Parody (strongly favors fair use)
        if usage_context.get("parody", False):
            score += 2
            factors["parody"] = "Parody use (strongly protected)"
        
        # News reporting (favors fair use)
        if usage_context.get("news_reporting", False):
            score += 1
            factors["news_reporting"] = "News reporting context"
        
        return {
            "score": max(-2, min(2, score)),  # Cap at -2 to 2
            "factors": factors,
            "analysis": f"Purpose and character analysis: {score}"
        }
    
    async def _analyze_nature_of_work(self, content_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze second factor: Nature of copyrighted work"""
        score = 0
        factors = {}
        
        # Published vs unpublished
        if content_metadata.get("published", True):
            score += 1
            factors["published"] = "Work is published (favors fair use)"
        else:
            score -= 1
            factors["unpublished"] = "Unpublished work (disfavors fair use)"
        
        # Factual vs creative
        if content_metadata.get("factual", False):
            score += 1
            factors["factual"] = "Factual work (favors fair use)"
        else:
            score -= 1
            factors["creative"] = "Creative work (disfavors fair use)"
        
        # Commercial vs non-commercial original work
        if content_metadata.get("original_commercial", True):
            # Commercial works are less protected than artistic works
            factors["commercial_original"] = "Commercial original work"
        else:
            score -= 1
            factors["artistic_original"] = "Artistic/non-commercial original (more protected)"
        
        return {
            "score": max(-2, min(2, score)),
            "factors": factors,
            "analysis": f"Nature of work analysis: {score}"
        }
    
    async def _analyze_amount_substantiality(self, content_metadata: Dict[str, Any], 
                                           usage_context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze third factor: Amount and substantiality"""
        score = 0
        factors = {}
        
        # Duration analysis for audio
        duration_used = usage_context.get("duration_used", 0)
        total_duration = content_metadata.get("total_duration", 1)
        percentage_used = (duration_used / total_duration) * 100 if total_duration > 0 else 100
        
        if percentage_used <= 10:
            score += 2
            factors["minimal_use"] = f"Minimal use: {percentage_used:.1f}% of original"
        elif percentage_used <= 30:
            score += 1
            factors["moderate_use"] = f"Moderate use: {percentage_used:.1f}% of original"
        elif percentage_used <= 50:
            factors["substantial_use"] = f"Substantial use: {percentage_used:.1f}% of original"
        else:
            score -= 2
            factors["excessive_use"] = f"Excessive use: {percentage_used:.1f}% of original"
        
        # Heart of the work analysis
        if usage_context.get("uses_hook", False) or usage_context.get("uses_chorus", False):
            score -= 1
            factors["heart_of_work"] = "Uses most recognizable/valuable part"
        
        # Absolute duration consideration
        if duration_used <= 15:  # 15 seconds or less
            score += 1
            factors["short_duration"] = "Very short duration used"
        elif duration_used <= 30:  # 30 seconds or less
            factors["reasonable_duration"] = "Reasonable duration used"
        else:
            score -= 1
            factors["long_duration"] = "Extended duration used"
        
        return {
            "score": max(-2, min(2, score)),
            "factors": factors,
            "analysis": f"Amount and substantiality analysis: {score}",
            "percentage_used": percentage_used
        }
    
    async def _analyze_market_effect(self, content_metadata: Dict[str, Any],
                                   usage_context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze fourth factor: Effect on market value"""
        score = 0
        factors = {}
        
        # Different market/audience
        if usage_context.get("different_market", False):
            score += 1
            factors["different_market"] = "Targets different market/audience"
        
        # Substitution effect
        if usage_context.get("substitute_for_original", False):
            score -= 2
            factors["substitution"] = "Could substitute for original work"
        else:
            score += 1
            factors["non_substitute"] = "Unlikely to substitute for original"
        
        # Market harm evidence
        if content_metadata.get("proven_market_harm", False):
            score -= 2
            factors["proven_harm"] = "Documented market harm"
        elif content_metadata.get("potential_market_harm", False):
            score -= 1
            factors["potential_harm"] = "Potential market harm"
        else:
            factors["no_evident_harm"] = "No evident market harm"
        
        # Licensing availability
        if content_metadata.get("licensing_available", False):
            score -= 1
            factors["licensing_available"] = "Licensing readily available"
        else:
            factors["no_licensing"] = "Licensing not readily available"
        
        # Transformative effect on market
        if usage_context.get("transformative", False):
            score += 1
            factors["transformative_market"] = "Transformative use less likely to harm market"
        
        return {
            "score": max(-2, min(2, score)),
            "factors": factors,
            "analysis": f"Market effect analysis: {score}"
        }
    
    def _score_to_likelihood(self, score: float) -> str:
        """Convert numerical score to likelihood string"""
        if score >= 1.5:
            return "very_high"
        elif score >= 0.5:
            return "high"
        elif score >= -0.5:
            return "moderate"
        elif score >= -1.5:
            return "low"
        else:
            return "very_low"
    
    def _calculate_analysis_confidence(self, factor_analyses: List[Dict[str, Any]]) -> float:
        """Calculate confidence in the overall analysis"""
        base_confidence = 0.7
        
        # Higher confidence when factors are more definitive
        factor_certainty = 0
        for analysis in factor_analyses:
            if abs(analysis["score"]) >= 1:
                factor_certainty += 0.1
        
        # Higher confidence when more factors are analyzed
        factor_coverage = len([a for a in factor_analyses if a["factors"]]) / len(factor_analyses)
        
        return min(base_confidence + factor_certainty + (factor_coverage * 0.2), 1.0)
    
    async def _generate_fair_use_recommendations(self, overall_score: float,
                                               factor_analyses: List[Dict[str, Any]]) -> List[str]:
        """Generate specific recommendations based on analysis"""
        recommendations = []
        
        if overall_score >= 1.0:
            recommendations.extend([
                "✅ Strong fair use case - proceed with reasonable confidence",
                "Document transformative nature and purpose",
                "Monitor for any claims and prepare fair use defense"
            ])
        elif overall_score >= 0:
            recommendations.extend([
                "⚠️ Moderate fair use case - proceed with caution",
                "Consider reducing amount used or increasing transformative elements",
                "Prepare detailed fair use justification",
                "Consider seeking legal counsel for high-stakes use"
            ])
        else:
            recommendations.extend([
                "🚨 Weak fair use case - high risk of infringement",
                "Strongly recommend seeking permission or license",
                "Consider using royalty-free alternatives",
                "If proceeding, seek legal counsel immediately"
            ])
        
        # Factor-specific recommendations
        for analysis in factor_analyses:
            if analysis["score"] < 0:
                if "commercial" in analysis["factors"]:
                    recommendations.append("Consider non-commercial use to strengthen case")
                if "excessive_use" in analysis["factors"]:
                    recommendations.append("Reduce amount of copyrighted work used")
                if "substitution" in analysis["factors"]:
                    recommendations.append("Ensure use doesn't substitute for original market")
        
        return recommendations
    
    async def _generate_risk_mitigation(self, score: float, likelihood: str) -> List[str]:
        """Generate risk mitigation strategies"""
        strategies = []
        
        if likelihood in ["very_low", "low"]:
            strategies.extend([
                "🛡️ Implement robust fair use documentation",
                "Create clear attribution and fair use notices",
                "Establish legal defense fund for potential challenges",
                "Monitor automated copyright detection systems"
            ])
        elif likelihood == "moderate":
            strategies.extend([
                "⚖️ Seek preliminary legal review",
                "Prepare comprehensive fair use defense documentation",
                "Consider insurance for copyright claims",
                "Implement takedown response procedures"
            ])
        else:
            strategies.extend([
                "✅ Document fair use rationale thoroughly",
                "Prepare attribution and legal notices",
                "Monitor for claims and respond promptly",
                "Consider proactive licensing discussions"
            ])
        
        return strategies
    
    def _generate_legal_disclaimers(self, likelihood: str) -> List[str]:
        """Generate appropriate legal disclaimers"""
        base_disclaimers = [
            "This analysis is for informational purposes only and does not constitute legal advice",
            "Fair use determination requires case-by-case analysis and may vary by jurisdiction",
            "Consult qualified legal counsel for definitive fair use guidance"
        ]
        
        if likelihood in ["very_low", "low"]:
            base_disclaimers.extend([
                "High-risk usage identified - legal consultation strongly recommended",
                "Consider alternative approaches to avoid potential infringement liability"
            ])
        
        return base_disclaimers
    
    def _create_error_analysis(self, content_id: str) -> FairUseAnalysis:
        """Create error analysis when processing fails"""
        return FairUseAnalysis(
            content_id=content_id,
            overall_score=0.0,
            likelihood="moderate",
            confidence=0.0,
            purpose_and_character={"score": 0, "factors": {}, "analysis": "Analysis failed"},
            nature_of_work={"score": 0, "factors": {}, "analysis": "Analysis failed"},
            amount_and_substantiality={"score": 0, "factors": {}, "analysis": "Analysis failed"},
            market_effect={"score": 0, "factors": {}, "analysis": "Analysis failed"},
            recommendations=["Analysis failed - seek legal counsel before use"],
            risk_mitigation=["Error in analysis - manual legal review required"],
            legal_disclaimers=["Technical error in analysis - do not rely on this assessment"]
        )
    
    async def _save_fair_use_analysis(self, analysis: FairUseAnalysis):
        """Save fair use analysis to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        factor_scores = {
            "purpose_and_character": analysis.purpose_and_character,
            "nature_of_work": analysis.nature_of_work,
            "amount_and_substantiality": analysis.amount_and_substantiality,
            "market_effect": analysis.market_effect
        }
        
        cursor.execute('''
            INSERT OR REPLACE INTO fair_use_analyses
            (content_id, overall_score, likelihood, confidence, factor_scores, 
             recommendations, analysis_date, jurisdiction)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            analysis.content_id,
            analysis.overall_score,
            analysis.likelihood,
            analysis.confidence,
            json.dumps(factor_scores),
            json.dumps(analysis.recommendations),
            analysis.analysis_date,
            analysis.jurisdiction
        ))
        
        conn.commit()
        conn.close()
    
    async def generate_compliance_report(self, content_metadata: Dict[str, Any],
                                       target_platforms: List[str]) -> LegalComplianceReport:
        """Generate comprehensive legal compliance report"""
        content_id = content_metadata.get("content_id", "unknown")
        
        try:
            # Analyze copyright compliance
            copyright_compliance = await self._analyze_copyright_compliance(content_metadata)
            
            # Analyze platform-specific compliance
            platform_compliance = await self._analyze_platform_compliance(content_metadata, target_platforms)
            
            # Analyze international compliance
            international_compliance = await self._analyze_international_compliance(content_metadata)
            
            # Calculate overall compliance score
            compliance_score = (
                copyright_compliance["score"] * 0.4 +
                platform_compliance["score"] * 0.4 +
                international_compliance["score"] * 0.2
            )
            
            # Determine compliance level
            compliance_level = self._score_to_compliance_level(compliance_score)
            
            # Generate action items
            required_actions, recommended_actions = await self._generate_compliance_actions(
                compliance_level, copyright_compliance, platform_compliance, international_compliance
            )
            
            # Assess risks
            legal_risks, financial_risks = await self._assess_compliance_risks(
                compliance_score, compliance_level
            )
            
            # Generate monitoring requirements
            monitoring_requirements = await self._generate_monitoring_requirements(target_platforms)
            
            report = LegalComplianceReport(
                content_id=content_id,
                compliance_score=compliance_score,
                compliance_level=compliance_level,
                copyright_compliance=copyright_compliance,
                platform_compliance=platform_compliance,
                international_compliance=international_compliance,
                required_actions=required_actions,
                recommended_actions=recommended_actions,
                monitoring_requirements=monitoring_requirements,
                legal_risks=legal_risks,
                financial_risks=financial_risks
            )
            
            # Save report
            await self._save_compliance_report(report)
            
            return report
            
        except Exception as e:
            self.logger.error(f"Compliance report generation failed: {str(e)}")
            return self._create_error_compliance_report(content_id)
    
    async def _analyze_copyright_compliance(self, content_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze copyright-specific compliance"""
        score = 1.0
        issues = []
        recommendations = []
        
        # Check copyright status
        copyright_status = content_metadata.get("copyright_status", "unknown")
        if copyright_status == "safe":
            score = 1.0
            recommendations.append("✅ Content confirmed as copyright-safe")
        elif copyright_status == "copyright":
            score = 0.2
            issues.append("⚠️ Copyrighted content detected")
            recommendations.append("Obtain proper licensing or use alternatives")
        else:
            score = 0.5
            issues.append("❓ Copyright status unclear")
            recommendations.append("Verify copyright status before use")
        
        # Check licensing
        license_type = content_metadata.get("license_type", "unknown")
        if license_type in ["cc0", "public_domain"]:
            pass  # Already accounted for in copyright_status
        elif license_type in ["cc_by", "cc_by_sa"]:
            recommendations.append("Ensure proper attribution per license terms")
        elif license_type == "commercial":
            issues.append("Commercial license required")
            recommendations.append("Verify commercial license compliance")
        
        return {
            "score": score,
            "issues": issues,
            "recommendations": recommendations,
            "license_compliance": license_type != "unknown"
        }
    
    async def _analyze_platform_compliance(self, content_metadata: Dict[str, Any],
                                         target_platforms: List[str]) -> Dict[str, Any]:
        """Analyze platform-specific compliance"""
        overall_score = 1.0
        platform_scores = {}
        issues = []
        recommendations = []
        
        for platform in target_platforms:
            platform_info = self.platform_guidelines.get(platform.lower(), {})
            platform_score = 1.0
            
            if platform_info.get("content_id_system"):
                if content_metadata.get("copyright_status") != "safe":
                    platform_score *= 0.5
                    issues.append(f"⚠️ {platform}: Automated detection may flag content")
            
            if not platform_info.get("fair_use_protection", True):
                if content_metadata.get("requires_fair_use", False):
                    platform_score *= 0.3
                    issues.append(f"🚨 {platform}: Limited fair use protection")
            
            platform_scores[platform] = platform_score
            overall_score = min(overall_score, platform_score)
        
        return {
            "score": overall_score,
            "platform_scores": platform_scores,
            "issues": issues,
            "recommendations": recommendations
        }
    
    async def _analyze_international_compliance(self, content_metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze international copyright compliance"""
        # Simplified international analysis
        score = 0.8  # Assume generally compliant
        issues = []
        recommendations = [
            "Consider jurisdiction-specific copyright laws",
            "EU GDPR compliance may be required for EU users",
            "Some jurisdictions have stricter fair use equivalents"
        ]
        
        return {
            "score": score,
            "issues": issues,
            "recommendations": recommendations
        }
    
    def _score_to_compliance_level(self, score: float) -> str:
        """Convert compliance score to level"""
        if score >= 0.9:
            return "fully_compliant"
        elif score >= 0.7:
            return "compliant"
        elif score >= 0.5:
            return "moderate"
        elif score >= 0.3:
            return "risky"
        else:
            return "non_compliant"
    
    async def _generate_compliance_actions(self, level: str, *compliance_analyses) -> Tuple[List[str], List[str]]:
        """Generate required and recommended compliance actions"""
        required = []
        recommended = []
        
        if level == "non_compliant":
            required.extend([
                "🚨 STOP: Do not publish until compliance issues resolved",
                "Obtain proper licenses or use alternative content",
                "Consult legal counsel immediately"
            ])
        elif level == "risky":
            required.extend([
                "⚠️ Address high-risk compliance issues before publishing",
                "Implement monitoring for copyright claims",
                "Prepare legal response procedures"
            ])
        
        # Aggregate recommendations from analyses
        for analysis in compliance_analyses:
            if isinstance(analysis, dict) and "recommendations" in analysis:
                recommended.extend(analysis["recommendations"])
        
        return required, recommended
    
    async def _assess_compliance_risks(self, score: float, level: str) -> Tuple[List[Dict], List[Dict]]:
        """Assess legal and financial risks"""
        legal_risks = []
        financial_risks = []
        
        if level in ["non_compliant", "risky"]:
            legal_risks.extend([
                {
                    "risk": "Copyright infringement lawsuit",
                    "probability": "high" if level == "non_compliant" else "medium",
                    "severity": "high",
                    "mitigation": "Obtain proper licensing or cease use"
                },
                {
                    "risk": "DMCA takedown notices",
                    "probability": "high",
                    "severity": "medium",
                    "mitigation": "Implement rapid response procedures"
                }
            ])
            
            financial_risks.extend([
                {
                    "risk": "Statutory damages ($750-$150,000 per work)",
                    "probability": "medium",
                    "severity": "high",
                    "mitigation": "Copyright insurance or legal reserves"
                },
                {
                    "risk": "Legal defense costs",
                    "probability": "high",
                    "severity": "medium",
                    "mitigation": "Legal insurance or budget allocation"
                }
            ])
        
        return legal_risks, financial_risks
    
    async def _generate_monitoring_requirements(self, platforms: List[str]) -> List[str]:
        """Generate monitoring requirements"""
        return [
            "Monitor automated copyright detection systems",
            "Track DMCA notices and copyright claims",
            "Review platform policy changes quarterly",
            "Monitor legal precedent developments",
            "Assess usage analytics for compliance impact"
        ]
    
    def _create_error_compliance_report(self, content_id: str) -> LegalComplianceReport:
        """Create error compliance report"""
        return LegalComplianceReport(
            content_id=content_id,
            compliance_score=0.0,
            compliance_level="non_compliant",
            copyright_compliance={"score": 0.0, "issues": ["Analysis failed"], "recommendations": []},
            platform_compliance={"score": 0.0, "issues": ["Analysis failed"], "recommendations": []},
            international_compliance={"score": 0.0, "issues": ["Analysis failed"], "recommendations": []},
            required_actions=["Technical error - seek legal counsel before proceeding"],
            recommended_actions=["Manual legal review required"],
            monitoring_requirements=["Monitor for system recovery"],
            legal_risks=[{"risk": "Unknown due to system error", "probability": "unknown", "severity": "unknown"}],
            financial_risks=[{"risk": "Unknown due to system error", "probability": "unknown", "severity": "unknown"}]
        )
    
    async def _save_compliance_report(self, report: LegalComplianceReport):
        """Save compliance report to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        compliance_details = {
            "copyright_compliance": report.copyright_compliance,
            "platform_compliance": report.platform_compliance,
            "international_compliance": report.international_compliance
        }
        
        cursor.execute('''
            INSERT OR REPLACE INTO compliance_reports
            (content_id, compliance_score, compliance_level, compliance_details,
             required_actions, legal_risks, report_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            report.content_id,
            report.compliance_score,
            report.compliance_level,
            json.dumps(compliance_details),
            json.dumps(report.required_actions),
            json.dumps({"legal_risks": report.legal_risks, "financial_risks": report.financial_risks}),
            report.report_date
        ))
        
        conn.commit()
        conn.close()
    
    async def get_legal_analytics(self) -> Dict[str, Any]:
        """Get legal analysis system analytics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Fair use analysis statistics
        cursor.execute('SELECT likelihood, COUNT(*) FROM fair_use_analyses GROUP BY likelihood')
        fair_use_distribution = dict(cursor.fetchall())
        
        cursor.execute('SELECT AVG(overall_score), AVG(confidence) FROM fair_use_analyses')
        fair_use_stats = cursor.fetchone()
        
        # Compliance statistics
        cursor.execute('SELECT compliance_level, COUNT(*) FROM compliance_reports GROUP BY compliance_level')
        compliance_distribution = dict(cursor.fetchall())
        
        cursor.execute('SELECT AVG(compliance_score) FROM compliance_reports')
        avg_compliance = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            "fair_use_analysis": {
                "likelihood_distribution": fair_use_distribution,
                "average_score": fair_use_stats[0] or 0,
                "average_confidence": fair_use_stats[1] or 0
            },
            "compliance_analysis": {
                "level_distribution": compliance_distribution,
                "average_compliance_score": avg_compliance
            },
            "system_status": "operational",
            "last_updated": datetime.now().isoformat()
        }