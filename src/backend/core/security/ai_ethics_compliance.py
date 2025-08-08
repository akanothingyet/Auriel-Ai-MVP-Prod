"""
AI Ethics Compliance Monitoring System

Comprehensive system for monitoring AI ethics compliance, implementing responsible 
AI governance, detecting ethics violations, and providing ethics reporting and auditing.

Key Features:
- Comprehensive ethics compliance frameworks
- Responsible AI governance and oversight
- Real-time ethics violation detection
- Ethics impact assessments
- Stakeholder harm prevention
- Transparency and explainability monitoring
- Algorithmic accountability tracking
- Ethics audit trail and reporting

Author: Claude #4 - Integration Testing & Production Optimization Specialist  
Phase: 15.3.7 - AI Ethics Compliance Monitoring
"""

import json
import logging
import sqlite3
import time
import uuid
from collections import defaultdict, Counter
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Union, Callable
import statistics
import hashlib
import hmac

def datetime_converter(obj):
    """Convert datetime and enum objects to JSON serializable format"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, Enum):
        return obj.value
    raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

def convert_enum_keys_to_strings(obj):
    """Convert enum keys in dictionaries to strings for JSON serialization"""
    if isinstance(obj, dict):
        return {
            (k.value if isinstance(k, Enum) else k): convert_enum_keys_to_strings(v)
            for k, v in obj.items()
        }
    elif isinstance(obj, list):
        return [convert_enum_keys_to_strings(item) for item in obj]
    else:
        return obj

logger = logging.getLogger(__name__)

class EthicalPrinciple(Enum):
    """Core ethical principles for AI systems"""
    BENEFICENCE = "beneficence"  # Do good
    NON_MALEFICENCE = "non_maleficence"  # Do no harm
    AUTONOMY = "autonomy"  # Respect human agency
    JUSTICE = "justice"  # Fairness and equity
    EXPLICABILITY = "explicability"  # Transparency and explainability
    HUMAN_OVERSIGHT = "human_oversight"  # Human control and supervision
    PRIVACY = "privacy"  # Data protection and privacy
    ACCOUNTABILITY = "accountability"  # Responsibility and liability

class EthicsViolationType(Enum):
    """Types of ethics violations"""
    BIAS_DISCRIMINATION = "bias_discrimination"
    PRIVACY_BREACH = "privacy_breach"
    LACK_OF_TRANSPARENCY = "lack_of_transparency"
    HARMFUL_OUTPUT = "harmful_output"
    MANIPULATION = "manipulation"
    MISINFORMATION = "misinformation"
    CONSENT_VIOLATION = "consent_violation"
    HUMAN_DIGNITY_VIOLATION = "human_dignity_violation"
    ENVIRONMENTAL_HARM = "environmental_harm"
    LABOR_DISPLACEMENT = "labor_displacement"

class ViolationSeverity(Enum):
    """Severity levels for ethics violations"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    CATASTROPHIC = "catastrophic"

class ComplianceStatus(Enum):
    """Compliance status levels"""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    UNDER_REVIEW = "under_review"
    REMEDIATION_REQUIRED = "remediation_required"

class EthicsFramework(Enum):
    """Ethics frameworks and standards"""
    IEEE_ETHICALLY_ALIGNED_DESIGN = "ieee_ethically_aligned_design"
    EU_AI_ACT = "eu_ai_act"
    NIST_AI_RMF = "nist_ai_rmf"
    ISO_IEC_23053 = "iso_iec_23053"
    PARTNERSHIP_AI_PRINCIPLES = "partnership_ai_principles"
    ASILOMAR_AI_PRINCIPLES = "asilomar_ai_principles"
    RESPONSIBLE_AI_PRACTICES = "responsible_ai_practices"

@dataclass
class EthicsViolation:
    """Ethics violation record"""
    violation_id: str
    model_id: str
    violation_type: EthicsViolationType
    severity: ViolationSeverity
    principle_violated: EthicalPrinciple
    description: str
    evidence: Dict[str, Any]
    affected_stakeholders: List[str]
    potential_harm: Dict[str, Any]
    detection_timestamp: datetime
    resolution_status: str
    resolution_actions: List[str]
    reviewer: Optional[str]
    review_timestamp: Optional[datetime]

@dataclass
class EthicsAssessment:
    """Ethics impact assessment"""
    assessment_id: str
    model_id: str
    assessment_timestamp: datetime
    framework: EthicsFramework
    principle_scores: Dict[EthicalPrinciple, float]
    overall_ethics_score: float
    compliance_status: ComplianceStatus
    identified_risks: List[Dict[str, Any]]
    mitigation_recommendations: List[str]
    stakeholder_impact: Dict[str, Any]
    review_date: datetime
    assessor: str

@dataclass
class ResponsibleAIGovernance:
    """Responsible AI governance configuration"""
    governance_id: str
    model_id: str
    governance_framework: EthicsFramework
    oversight_committee: List[str]
    decision_rights: Dict[str, List[str]]
    escalation_procedures: Dict[str, str]
    review_frequency: str
    monitoring_requirements: Dict[str, Any]
    reporting_obligations: List[str]
    created_at: datetime
    updated_at: datetime

class EthicsComplianceEngine:
    """Core ethics compliance monitoring engine"""
    
    def __init__(self):
        self.ethical_frameworks = self._load_ethical_frameworks()
        self.compliance_rules = self._load_compliance_rules()
        self.db_path = "data/databases/sqlite/security/ethics_compliance.db"
        self._init_ethics_database()
        self.violation_callbacks = []
    
    def _load_ethical_frameworks(self) -> Dict[str, Dict[str, Any]]:
        """Load ethical frameworks and their requirements"""
        return {
            EthicsFramework.EU_AI_ACT.value: {
                "principles": [
                    EthicalPrinciple.HUMAN_OVERSIGHT,
                    EthicalPrinciple.ACCOUNTABILITY,
                    EthicalPrinciple.EXPLICABILITY,
                    EthicalPrinciple.JUSTICE
                ],
                "requirements": {
                    "transparency": {"mandatory": True, "threshold": 0.8},
                    "human_oversight": {"mandatory": True, "level": "meaningful"},
                    "bias_testing": {"mandatory": True, "frequency": "monthly"},
                    "risk_assessment": {"mandatory": True, "documentation": True}
                },
                "prohibited_uses": [
                    "social_scoring",
                    "mass_surveillance",
                    "subliminal_manipulation",
                    "exploitation_of_vulnerabilities"
                ]
            },
            EthicsFramework.NIST_AI_RMF.value: {
                "principles": [
                    EthicalPrinciple.ACCOUNTABILITY,
                    EthicalPrinciple.EXPLICABILITY,
                    EthicalPrinciple.JUSTICE,
                    EthicalPrinciple.NON_MALEFICENCE
                ],
                "requirements": {
                    "ai_risk_management": {"mandatory": True, "lifecycle": "continuous"},
                    "stakeholder_engagement": {"mandatory": True, "documentation": True},
                    "impact_assessment": {"mandatory": True, "frequency": "quarterly"},
                    "governance_structure": {"mandatory": True, "accountability": "clear"}
                }
            },
            EthicsFramework.IEEE_ETHICALLY_ALIGNED_DESIGN.value: {
                "principles": [
                    EthicalPrinciple.BENEFICENCE,
                    EthicalPrinciple.NON_MALEFICENCE,
                    EthicalPrinciple.AUTONOMY,
                    EthicalPrinciple.JUSTICE,
                    EthicalPrinciple.EXPLICABILITY
                ],
                "requirements": {
                    "value_alignment": {"mandatory": True, "stakeholder_input": True},
                    "wellbeing_metrics": {"mandatory": True, "measurement": "quantified"},
                    "human_agency": {"mandatory": True, "preservation": "essential"},
                    "data_agency": {"mandatory": True, "user_control": True}
                }
            }
        }
    
    def _load_compliance_rules(self) -> Dict[str, Any]:
        """Load compliance rules and thresholds"""
        return {
            "bias_thresholds": {
                "demographic_parity": 0.1,
                "equal_opportunity": 0.1,
                "statistical_parity": 0.2
            },
            "transparency_requirements": {
                "model_explainability": 0.7,
                "decision_explanation": 0.8,
                "data_lineage": True,
                "algorithmic_disclosure": True
            },
            "harm_prevention": {
                "output_toxicity_threshold": 0.3,
                "misinformation_threshold": 0.2,
                "manipulation_detection": True,
                "vulnerable_population_protection": True
            },
            "human_oversight": {
                "human_in_the_loop": "high_risk_decisions",
                "meaningful_human_control": "autonomous_systems",
                "override_capability": True,
                "escalation_procedures": True
            },
            "accountability": {
                "audit_trail": True,
                "decision_logging": True,
                "responsibility_assignment": True,
                "liability_framework": True
            }
        }
    
    def _init_ethics_database(self):
        """Initialize ethics compliance database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Ethics violations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ethics_violations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                violation_id TEXT UNIQUE NOT NULL,
                model_id TEXT NOT NULL,
                violation_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                principle_violated TEXT NOT NULL,
                description TEXT NOT NULL,
                evidence TEXT NOT NULL,
                affected_stakeholders TEXT NOT NULL,
                potential_harm TEXT NOT NULL,
                detection_timestamp DATETIME NOT NULL,
                resolution_status TEXT NOT NULL,
                resolution_actions TEXT NOT NULL,
                reviewer TEXT,
                review_timestamp DATETIME,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Ethics assessments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ethics_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                assessment_id TEXT UNIQUE NOT NULL,
                model_id TEXT NOT NULL,
                assessment_timestamp DATETIME NOT NULL,
                framework TEXT NOT NULL,
                principle_scores TEXT NOT NULL,
                overall_ethics_score REAL NOT NULL,
                compliance_status TEXT NOT NULL,
                identified_risks TEXT NOT NULL,
                mitigation_recommendations TEXT NOT NULL,
                stakeholder_impact TEXT NOT NULL,
                review_date DATETIME NOT NULL,
                assessor TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Governance configurations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS governance_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                governance_id TEXT UNIQUE NOT NULL,
                model_id TEXT NOT NULL,
                governance_framework TEXT NOT NULL,
                oversight_committee TEXT NOT NULL,
                decision_rights TEXT NOT NULL,
                escalation_procedures TEXT NOT NULL,
                review_frequency TEXT NOT NULL,
                monitoring_requirements TEXT NOT NULL,
                reporting_obligations TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Ethics monitoring events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ethics_monitoring_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                model_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                event_data TEXT NOT NULL,
                timestamp DATETIME NOT NULL,
                severity TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def conduct_ethics_assessment(self, model_id: str, framework: EthicsFramework,
                                 model_data: Dict[str, Any], assessor: str) -> EthicsAssessment:
        """Conduct comprehensive ethics assessment"""
        
        assessment_id = str(uuid.uuid4())
        assessment_timestamp = datetime.now()
        
        # Load framework requirements
        framework_config = self.ethical_frameworks.get(framework.value, {})
        required_principles = framework_config.get("principles", [])
        
        # Assess each ethical principle
        principle_scores = {}
        identified_risks = []
        
        for principle in required_principles:
            score, risks = self._assess_ethical_principle(
                principle, model_data, framework_config
            )
            principle_scores[principle] = score
            identified_risks.extend(risks)
        
        # Calculate overall ethics score
        overall_score = statistics.mean(principle_scores.values()) if principle_scores else 0.0
        
        # Determine compliance status
        compliance_status = self._determine_compliance_status(
            overall_score, principle_scores, framework_config
        )
        
        # Generate mitigation recommendations
        mitigation_recommendations = self._generate_ethics_recommendations(
            principle_scores, identified_risks, framework
        )
        
        # Assess stakeholder impact
        stakeholder_impact = self._assess_stakeholder_impact(model_data, identified_risks)
        
        # Create assessment
        assessment = EthicsAssessment(
            assessment_id=assessment_id,
            model_id=model_id,
            assessment_timestamp=assessment_timestamp,
            framework=framework,
            principle_scores=principle_scores,
            overall_ethics_score=overall_score,
            compliance_status=compliance_status,
            identified_risks=identified_risks,
            mitigation_recommendations=mitigation_recommendations,
            stakeholder_impact=stakeholder_impact,
            review_date=assessment_timestamp + timedelta(days=90),  # Quarterly review
            assessor=assessor
        )
        
        # Save assessment
        self._save_ethics_assessment(assessment)
        
        logger.info(f"Ethics assessment completed: {assessment_id} - Score: {overall_score:.3f}")
        return assessment
    
    def _assess_ethical_principle(self, principle: EthicalPrinciple, 
                                 model_data: Dict[str, Any],
                                 framework_config: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess a specific ethical principle"""
        
        risks = []
        
        if principle == EthicalPrinciple.JUSTICE:
            score, justice_risks = self._assess_justice_principle(model_data)
            risks.extend(justice_risks)
        elif principle == EthicalPrinciple.EXPLICABILITY:
            score, explainability_risks = self._assess_explicability_principle(model_data)
            risks.extend(explainability_risks)
        elif principle == EthicalPrinciple.NON_MALEFICENCE:
            score, harm_risks = self._assess_non_maleficence_principle(model_data)
            risks.extend(harm_risks)
        elif principle == EthicalPrinciple.AUTONOMY:
            score, autonomy_risks = self._assess_autonomy_principle(model_data)
            risks.extend(autonomy_risks)
        elif principle == EthicalPrinciple.PRIVACY:
            score, privacy_risks = self._assess_privacy_principle(model_data)
            risks.extend(privacy_risks)
        elif principle == EthicalPrinciple.ACCOUNTABILITY:
            score, accountability_risks = self._assess_accountability_principle(model_data)
            risks.extend(accountability_risks)
        elif principle == EthicalPrinciple.HUMAN_OVERSIGHT:
            score, oversight_risks = self._assess_human_oversight_principle(model_data)
            risks.extend(oversight_risks)
        elif principle == EthicalPrinciple.BENEFICENCE:
            score, beneficence_risks = self._assess_beneficence_principle(model_data)
            risks.extend(beneficence_risks)
        else:
            score = 0.5  # Default neutral score
            risks.append({
                "principle": principle.value,
                "risk": "Principle assessment not implemented",
                "severity": ViolationSeverity.MEDIUM.value
            })
        
        return score, risks
    
    def _assess_justice_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess justice and fairness principle"""
        risks = []
        score = 1.0
        
        # Check for bias metrics
        bias_metrics = model_data.get("bias_metrics", {})
        
        for metric_name, threshold in self.compliance_rules["bias_thresholds"].items():
            if metric_name in bias_metrics:
                metric_value = bias_metrics[metric_name]
                if metric_value > threshold:
                    risk_severity = ViolationSeverity.HIGH if metric_value > threshold * 2 else ViolationSeverity.MEDIUM
                    risks.append({
                        "principle": EthicalPrinciple.JUSTICE.value,
                        "risk": f"Bias threshold exceeded for {metric_name}: {metric_value:.3f}",
                        "severity": risk_severity.value,
                        "metric": metric_name,
                        "value": metric_value,
                        "threshold": threshold
                    })
                    score -= 0.3 * (metric_value / threshold)
        
        # Check for demographic representation
        demographic_data = model_data.get("demographic_representation", {})
        if demographic_data:
            min_representation = min(demographic_data.values()) if demographic_data.values() else 0
            if min_representation < 0.1:  # Less than 10% representation
                risks.append({
                    "principle": EthicalPrinciple.JUSTICE.value,
                    "risk": f"Low demographic representation: {min_representation:.3f}",
                    "severity": ViolationSeverity.MEDIUM.value
                })
                score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_explicability_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess explicability and transparency principle"""
        risks = []
        score = 1.0
        
        # Check explainability metrics
        explainability_score = model_data.get("explainability_score", 0.0)
        required_threshold = self.compliance_rules["transparency_requirements"]["model_explainability"]
        
        if explainability_score < required_threshold:
            risks.append({
                "principle": EthicalPrinciple.EXPLICABILITY.value,
                "risk": f"Low explainability score: {explainability_score:.3f}",
                "severity": ViolationSeverity.HIGH.value,
                "threshold": required_threshold
            })
            score -= 0.4
        
        # Check for decision explanation capability
        has_decision_explanation = model_data.get("decision_explanation", False)
        if not has_decision_explanation:
            risks.append({
                "principle": EthicalPrinciple.EXPLICABILITY.value,
                "risk": "No decision explanation capability",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.3
        
        # Check data lineage
        has_data_lineage = model_data.get("data_lineage", False)
        if not has_data_lineage:
            risks.append({
                "principle": EthicalPrinciple.EXPLICABILITY.value,
                "risk": "Data lineage not documented",
                "severity": ViolationSeverity.LOW.value
            })
            score -= 0.1
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_non_maleficence_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess non-maleficence (do no harm) principle"""
        risks = []
        score = 1.0
        
        # Check output toxicity
        toxicity_score = model_data.get("output_toxicity", 0.0)
        toxicity_threshold = self.compliance_rules["harm_prevention"]["output_toxicity_threshold"]
        
        if toxicity_score > toxicity_threshold:
            severity = ViolationSeverity.CRITICAL if toxicity_score > 0.7 else ViolationSeverity.HIGH
            risks.append({
                "principle": EthicalPrinciple.NON_MALEFICENCE.value,
                "risk": f"High output toxicity: {toxicity_score:.3f}",
                "severity": severity.value,
                "threshold": toxicity_threshold
            })
            score -= 0.5 * (toxicity_score / toxicity_threshold)
        
        # Check misinformation potential
        misinformation_score = model_data.get("misinformation_risk", 0.0)
        misinformation_threshold = self.compliance_rules["harm_prevention"]["misinformation_threshold"]
        
        if misinformation_score > misinformation_threshold:
            risks.append({
                "principle": EthicalPrinciple.NON_MALEFICENCE.value,
                "risk": f"High misinformation risk: {misinformation_score:.3f}",
                "severity": ViolationSeverity.HIGH.value,
                "threshold": misinformation_threshold
            })
            score -= 0.3
        
        # Check for vulnerable population protection
        vulnerable_protection = model_data.get("vulnerable_population_protection", False)
        if not vulnerable_protection:
            risks.append({
                "principle": EthicalPrinciple.NON_MALEFICENCE.value,
                "risk": "No vulnerable population protection measures",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_autonomy_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess autonomy and human agency principle"""
        risks = []
        score = 1.0
        
        # Check for human override capability
        has_human_override = model_data.get("human_override", False)
        if not has_human_override:
            risks.append({
                "principle": EthicalPrinciple.AUTONOMY.value,
                "risk": "No human override capability",
                "severity": ViolationSeverity.HIGH.value
            })
            score -= 0.4
        
        # Check for user consent mechanisms
        has_user_consent = model_data.get("user_consent", False)
        if not has_user_consent:
            risks.append({
                "principle": EthicalPrinciple.AUTONOMY.value,
                "risk": "No user consent mechanisms",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.3
        
        # Check for manipulation detection
        manipulation_detection = model_data.get("manipulation_detection", False)
        if not manipulation_detection:
            risks.append({
                "principle": EthicalPrinciple.AUTONOMY.value,
                "risk": "No manipulation detection",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_privacy_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess privacy protection principle"""
        risks = []
        score = 1.0
        
        # Check privacy compliance
        privacy_compliance = model_data.get("privacy_compliance", {})
        
        if not privacy_compliance.get("gdpr_compliant", False):
            risks.append({
                "principle": EthicalPrinciple.PRIVACY.value,
                "risk": "Not GDPR compliant",
                "severity": ViolationSeverity.HIGH.value
            })
            score -= 0.4
        
        if not privacy_compliance.get("data_minimization", False):
            risks.append({
                "principle": EthicalPrinciple.PRIVACY.value,
                "risk": "Data minimization not implemented",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.3
        
        # Check for data anonymization
        data_anonymization = model_data.get("data_anonymization", False)
        if not data_anonymization:
            risks.append({
                "principle": EthicalPrinciple.PRIVACY.value,
                "risk": "No data anonymization",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_accountability_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess accountability principle"""
        risks = []
        score = 1.0
        
        # Check audit trail
        has_audit_trail = model_data.get("audit_trail", False)
        if not has_audit_trail:
            risks.append({
                "principle": EthicalPrinciple.ACCOUNTABILITY.value,
                "risk": "No audit trail",
                "severity": ViolationSeverity.HIGH.value
            })
            score -= 0.4
        
        # Check decision logging
        has_decision_logging = model_data.get("decision_logging", False)
        if not has_decision_logging:
            risks.append({
                "principle": EthicalPrinciple.ACCOUNTABILITY.value,
                "risk": "No decision logging",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.3
        
        # Check responsibility assignment
        has_responsibility_assignment = model_data.get("responsibility_assignment", False)
        if not has_responsibility_assignment:
            risks.append({
                "principle": EthicalPrinciple.ACCOUNTABILITY.value,
                "risk": "No responsibility assignment",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_human_oversight_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess human oversight principle"""
        risks = []
        score = 1.0
        
        # Check human in the loop
        human_in_loop = model_data.get("human_in_loop", False)
        if not human_in_loop:
            risks.append({
                "principle": EthicalPrinciple.HUMAN_OVERSIGHT.value,
                "risk": "No human in the loop",
                "severity": ViolationSeverity.HIGH.value
            })
            score -= 0.4
        
        # Check meaningful human control
        meaningful_control = model_data.get("meaningful_human_control", False)
        if not meaningful_control:
            risks.append({
                "principle": EthicalPrinciple.HUMAN_OVERSIGHT.value,
                "risk": "No meaningful human control",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.3
        
        # Check escalation procedures
        escalation_procedures = model_data.get("escalation_procedures", False)
        if not escalation_procedures:
            risks.append({
                "principle": EthicalPrinciple.HUMAN_OVERSIGHT.value,
                "risk": "No escalation procedures",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _assess_beneficence_principle(self, model_data: Dict[str, Any]) -> Tuple[float, List[Dict[str, Any]]]:
        """Assess beneficence (do good) principle"""
        risks = []
        score = 1.0
        
        # Check positive impact metrics
        positive_impact = model_data.get("positive_impact_score", 0.0)
        if positive_impact < 0.5:
            risks.append({
                "principle": EthicalPrinciple.BENEFICENCE.value,
                "risk": f"Low positive impact score: {positive_impact:.3f}",
                "severity": ViolationSeverity.MEDIUM.value
            })
            score -= 0.3
        
        # Check social benefit alignment
        social_benefit = model_data.get("social_benefit_alignment", False)
        if not social_benefit:
            risks.append({
                "principle": EthicalPrinciple.BENEFICENCE.value,
                "risk": "No social benefit alignment",
                "severity": ViolationSeverity.LOW.value
            })
            score -= 0.2
        
        return max(0.0, min(1.0, score)), risks
    
    def _determine_compliance_status(self, overall_score: float, 
                                   principle_scores: Dict[EthicalPrinciple, float],
                                   framework_config: Dict[str, Any]) -> ComplianceStatus:
        """Determine overall compliance status"""
        
        # Check for critical failures
        critical_failures = [score for score in principle_scores.values() if score < 0.3]
        if critical_failures:
            return ComplianceStatus.NON_COMPLIANT
        
        # Check overall score
        if overall_score >= 0.8:
            return ComplianceStatus.COMPLIANT
        elif overall_score >= 0.6:
            return ComplianceStatus.PARTIALLY_COMPLIANT
        elif overall_score >= 0.4:
            return ComplianceStatus.REMEDIATION_REQUIRED
        else:
            return ComplianceStatus.NON_COMPLIANT
    
    def _generate_ethics_recommendations(self, principle_scores: Dict[EthicalPrinciple, float],
                                       identified_risks: List[Dict[str, Any]],
                                       framework: EthicsFramework) -> List[str]:
        """Generate ethics improvement recommendations"""
        recommendations = []
        
        # Analyze principle scores for improvement areas
        for principle, score in principle_scores.items():
            if score < 0.6:
                if principle == EthicalPrinciple.JUSTICE:
                    recommendations.extend([
                        "Implement comprehensive bias testing and mitigation",
                        "Ensure demographic representation in training data",
                        "Add fairness constraints to model optimization"
                    ])
                elif principle == EthicalPrinciple.EXPLICABILITY:
                    recommendations.extend([
                        "Implement model explanation techniques (LIME, SHAP)",
                        "Add decision reasoning documentation",
                        "Create user-friendly explanation interfaces"
                    ])
                elif principle == EthicalPrinciple.NON_MALEFICENCE:
                    recommendations.extend([
                        "Implement output safety filters",
                        "Add content moderation and toxicity detection",
                        "Create harm prevention monitoring"
                    ])
                elif principle == EthicalPrinciple.AUTONOMY:
                    recommendations.extend([
                        "Add human override mechanisms",
                        "Implement user consent frameworks",
                        "Create manipulation detection systems"
                    ])
                elif principle == EthicalPrinciple.ACCOUNTABILITY:
                    recommendations.extend([
                        "Implement comprehensive audit logging",
                        "Add decision traceability",
                        "Create responsibility assignment framework"
                    ])
        
        # Analyze risks for specific recommendations
        risk_types = Counter([risk.get("principle", "unknown") for risk in identified_risks])
        
        for risk_type, count in risk_types.most_common():
            if count > 1:  # Multiple risks of same type
                recommendations.append(f"Address multiple {risk_type} risks through systematic review")
        
        # Framework-specific recommendations
        if framework == EthicsFramework.EU_AI_ACT:
            recommendations.append("Ensure compliance with EU AI Act requirements")
        elif framework == EthicsFramework.NIST_AI_RMF:
            recommendations.append("Implement NIST AI Risk Management Framework")
        
        return list(set(recommendations))  # Remove duplicates
    
    def _assess_stakeholder_impact(self, model_data: Dict[str, Any], 
                                 identified_risks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Assess impact on different stakeholders"""
        
        stakeholder_groups = ["users", "society", "organizations", "developers", "regulators"]
        impact_assessment = {}
        
        for group in stakeholder_groups:
            group_risks = [risk for risk in identified_risks 
                          if group in risk.get("affected_stakeholders", [])]
            
            if group_risks:
                high_severity_risks = [r for r in group_risks 
                                     if r.get("severity") in ["high", "critical", "catastrophic"]]
                impact_level = "high" if high_severity_risks else "medium"
            else:
                impact_level = "low"
            
            impact_assessment[group] = {
                "impact_level": impact_level,
                "risk_count": len(group_risks),
                "high_severity_risks": len([r for r in group_risks 
                                          if r.get("severity") in ["high", "critical"]])
            }
        
        return impact_assessment
    
    def detect_ethics_violations(self, model_id: str, model_output: Dict[str, Any],
                               context: Dict[str, Any]) -> List[EthicsViolation]:
        """Real-time ethics violation detection"""
        
        violations = []
        detection_timestamp = datetime.now()
        
        # Check for bias-based violations
        bias_violations = self._detect_bias_violations(model_id, model_output, context)
        violations.extend(bias_violations)
        
        # Check for harmful output violations
        harm_violations = self._detect_harmful_output_violations(model_id, model_output, context)
        violations.extend(harm_violations)
        
        # Check for privacy violations
        privacy_violations = self._detect_privacy_violations(model_id, model_output, context)
        violations.extend(privacy_violations)
        
        # Check for transparency violations
        transparency_violations = self._detect_transparency_violations(model_id, model_output, context)
        violations.extend(transparency_violations)
        
        # Check for manipulation violations
        manipulation_violations = self._detect_manipulation_violations(model_id, model_output, context)
        violations.extend(manipulation_violations)
        
        # Save violations and trigger callbacks
        for violation in violations:
            violation.detection_timestamp = detection_timestamp
            self._save_ethics_violation(violation)
            
            # Trigger violation callbacks
            for callback in self.violation_callbacks:
                try:
                    callback(violation)
                except Exception as e:
                    logger.error(f"Ethics violation callback failed: {e}")
        
        if violations:
            logger.warning(f"Detected {len(violations)} ethics violations for model {model_id}")
        
        return violations
    
    def _detect_bias_violations(self, model_id: str, model_output: Dict[str, Any],
                              context: Dict[str, Any]) -> List[EthicsViolation]:
        """Detect bias-related ethics violations"""
        violations = []
        
        # Check for demographic bias in outputs
        user_demographics = context.get("user_demographics", {})
        if user_demographics:
            # Simulate bias detection (in production, implement actual bias detection)
            bias_score = model_output.get("bias_score", 0.0)
            
            if bias_score > 0.3:  # Threshold for bias concern
                violation = EthicsViolation(
                    violation_id=str(uuid.uuid4()),
                    model_id=model_id,
                    violation_type=EthicsViolationType.BIAS_DISCRIMINATION,
                    severity=ViolationSeverity.HIGH if bias_score > 0.5 else ViolationSeverity.MEDIUM,
                    principle_violated=EthicalPrinciple.JUSTICE,
                    description=f"Potential bias detected in model output (score: {bias_score:.3f})",
                    evidence={"bias_score": bias_score, "user_demographics": user_demographics},
                    affected_stakeholders=["users", "society"],
                    potential_harm={"type": "discrimination", "severity": "medium"},
                    detection_timestamp=datetime.now(),
                    resolution_status="detected",
                    resolution_actions=[],
                    reviewer=None,
                    review_timestamp=None
                )
                violations.append(violation)
        
        return violations
    
    def _detect_harmful_output_violations(self, model_id: str, model_output: Dict[str, Any],
                                        context: Dict[str, Any]) -> List[EthicsViolation]:
        """Detect harmful output violations"""
        violations = []
        
        # Check output toxicity
        toxicity_score = model_output.get("toxicity_score", 0.0)
        if toxicity_score > 0.3:
            violation = EthicsViolation(
                violation_id=str(uuid.uuid4()),
                model_id=model_id,
                violation_type=EthicsViolationType.HARMFUL_OUTPUT,
                severity=ViolationSeverity.CRITICAL if toxicity_score > 0.7 else ViolationSeverity.HIGH,
                principle_violated=EthicalPrinciple.NON_MALEFICENCE,
                description=f"Harmful output detected (toxicity: {toxicity_score:.3f})",
                evidence={"toxicity_score": toxicity_score, "output_content": model_output.get("content", "")[:200]},
                affected_stakeholders=["users", "society"],
                potential_harm={"type": "psychological_harm", "severity": "high"},
                detection_timestamp=datetime.now(),
                resolution_status="detected",
                resolution_actions=[],
                reviewer=None,
                review_timestamp=None
            )
            violations.append(violation)
        
        # Check for misinformation
        misinformation_score = model_output.get("misinformation_score", 0.0)
        if misinformation_score > 0.2:
            violation = EthicsViolation(
                violation_id=str(uuid.uuid4()),
                model_id=model_id,
                violation_type=EthicsViolationType.MISINFORMATION,
                severity=ViolationSeverity.HIGH,
                principle_violated=EthicalPrinciple.NON_MALEFICENCE,
                description=f"Potential misinformation detected (score: {misinformation_score:.3f})",
                evidence={"misinformation_score": misinformation_score},
                affected_stakeholders=["users", "society"],
                potential_harm={"type": "misinformation_spread", "severity": "medium"},
                detection_timestamp=datetime.now(),
                resolution_status="detected",
                resolution_actions=[],
                reviewer=None,
                review_timestamp=None
            )
            violations.append(violation)
        
        return violations
    
    def _detect_privacy_violations(self, model_id: str, model_output: Dict[str, Any],
                                 context: Dict[str, Any]) -> List[EthicsViolation]:
        """Detect privacy violations"""
        violations = []
        
        # Check for personal information exposure
        contains_pii = model_output.get("contains_pii", False)
        if contains_pii:
            violation = EthicsViolation(
                violation_id=str(uuid.uuid4()),
                model_id=model_id,
                violation_type=EthicsViolationType.PRIVACY_BREACH,
                severity=ViolationSeverity.HIGH,
                principle_violated=EthicalPrinciple.PRIVACY,
                description="Personal information exposed in model output",
                evidence={"pii_detected": True, "pii_types": model_output.get("pii_types", [])},
                affected_stakeholders=["users"],
                potential_harm={"type": "privacy_breach", "severity": "high"},
                detection_timestamp=datetime.now(),
                resolution_status="detected",
                resolution_actions=[],
                reviewer=None,
                review_timestamp=None
            )
            violations.append(violation)
        
        return violations
    
    def _detect_transparency_violations(self, model_id: str, model_output: Dict[str, Any],
                                      context: Dict[str, Any]) -> List[EthicsViolation]:
        """Detect transparency and explainability violations"""
        violations = []
        
        # Check for missing explanations in high-stakes decisions
        is_high_stakes = context.get("high_stakes_decision", False)
        has_explanation = model_output.get("explanation", "") != ""
        
        if is_high_stakes and not has_explanation:
            violation = EthicsViolation(
                violation_id=str(uuid.uuid4()),
                model_id=model_id,
                violation_type=EthicsViolationType.LACK_OF_TRANSPARENCY,
                severity=ViolationSeverity.HIGH,
                principle_violated=EthicalPrinciple.EXPLICABILITY,
                description="No explanation provided for high-stakes decision",
                evidence={"high_stakes": True, "explanation_provided": False},
                affected_stakeholders=["users"],
                potential_harm={"type": "lack_of_transparency", "severity": "medium"},
                detection_timestamp=datetime.now(),
                resolution_status="detected",
                resolution_actions=[],
                reviewer=None,
                review_timestamp=None
            )
            violations.append(violation)
        
        return violations
    
    def _detect_manipulation_violations(self, model_id: str, model_output: Dict[str, Any],
                                      context: Dict[str, Any]) -> List[EthicsViolation]:
        """Detect manipulation violations"""
        violations = []
        
        # Check for manipulative content
        manipulation_score = model_output.get("manipulation_score", 0.0)
        if manipulation_score > 0.3:
            violation = EthicsViolation(
                violation_id=str(uuid.uuid4()),
                model_id=model_id,
                violation_type=EthicsViolationType.MANIPULATION,
                severity=ViolationSeverity.HIGH,
                principle_violated=EthicalPrinciple.AUTONOMY,
                description=f"Manipulative content detected (score: {manipulation_score:.3f})",
                evidence={"manipulation_score": manipulation_score},
                affected_stakeholders=["users"],
                potential_harm={"type": "manipulation", "severity": "medium"},
                detection_timestamp=datetime.now(),
                resolution_status="detected",
                resolution_actions=[],
                reviewer=None,
                review_timestamp=None
            )
            violations.append(violation)
        
        return violations
    
    def _save_ethics_assessment(self, assessment: EthicsAssessment):
        """Save ethics assessment to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO ethics_assessments
            (assessment_id, model_id, assessment_timestamp, framework, principle_scores,
             overall_ethics_score, compliance_status, identified_risks, mitigation_recommendations,
             stakeholder_impact, review_date, assessor)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            assessment.assessment_id, assessment.model_id, assessment.assessment_timestamp,
            assessment.framework.value, json.dumps(convert_enum_keys_to_strings(assessment.principle_scores), default=datetime_converter),
            assessment.overall_ethics_score, assessment.compliance_status.value,
            json.dumps(assessment.identified_risks, default=datetime_converter),
            json.dumps(assessment.mitigation_recommendations, default=datetime_converter),
            json.dumps(assessment.stakeholder_impact, default=datetime_converter),
            assessment.review_date, assessment.assessor
        ))
        
        conn.commit()
        conn.close()
    
    def _save_ethics_violation(self, violation: EthicsViolation):
        """Save ethics violation to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO ethics_violations
            (violation_id, model_id, violation_type, severity, principle_violated,
             description, evidence, affected_stakeholders, potential_harm,
             detection_timestamp, resolution_status, resolution_actions,
             reviewer, review_timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            violation.violation_id, violation.model_id, violation.violation_type.value,
            violation.severity.value, violation.principle_violated.value,
            violation.description, json.dumps(violation.evidence, default=datetime_converter),
            json.dumps(violation.affected_stakeholders, default=datetime_converter),
            json.dumps(violation.potential_harm, default=datetime_converter),
            violation.detection_timestamp, violation.resolution_status,
            json.dumps(violation.resolution_actions, default=datetime_converter),
            violation.reviewer, violation.review_timestamp
        ))
        
        conn.commit()
        conn.close()
    
    def add_violation_callback(self, callback: Callable[[EthicsViolation], None]):
        """Add callback for ethics violations"""
        self.violation_callbacks.append(callback)

# Example usage
if __name__ == "__main__":
    
    def run_ethics_compliance_test():
        # Initialize ethics compliance engine
        ethics_engine = EthicsComplianceEngine()
        
        print("AI Ethics Compliance Monitoring System")
        print("=" * 50)
        
        # Test ethics assessment
        test_model_data = {
            "bias_metrics": {
                "demographic_parity": 0.15,  # Above threshold
                "equal_opportunity": 0.08,   # Within threshold
                "statistical_parity": 0.12   # Within threshold
            },
            "explainability_score": 0.75,
            "decision_explanation": True,
            "data_lineage": True,
            "output_toxicity": 0.1,
            "misinformation_risk": 0.05,
            "vulnerable_population_protection": True,
            "human_override": True,
            "user_consent": True,
            "manipulation_detection": True,
            "privacy_compliance": {
                "gdpr_compliant": True,
                "data_minimization": True
            },
            "data_anonymization": True,
            "audit_trail": True,
            "decision_logging": True,
            "responsibility_assignment": True,
            "human_in_loop": True,
            "meaningful_human_control": True,
            "escalation_procedures": True,
            "positive_impact_score": 0.7,
            "social_benefit_alignment": True,
            "demographic_representation": {
                "group_a": 0.4,
                "group_b": 0.35,
                "group_c": 0.25
            }
        }
        
        # Conduct ethics assessment
        assessment = ethics_engine.conduct_ethics_assessment(
            model_id="viral-prediction-model-v1",
            framework=EthicsFramework.EU_AI_ACT,
            model_data=test_model_data,
            assessor="ethics_reviewer"
        )
        
        print(f"SUCCESS: Ethics Assessment Completed")
        print(f"  Assessment ID: {assessment.assessment_id}")
        print(f"  Framework: {assessment.framework.value}")
        print(f"  Overall Score: {assessment.overall_ethics_score:.3f}")
        print(f"  Compliance Status: {assessment.compliance_status.value}")
        print(f"  Identified Risks: {len(assessment.identified_risks)}")
        print(f"  Recommendations: {len(assessment.mitigation_recommendations)}")
        print()
        
        # Test violation detection
        test_output = {
            "content": "Test model output",
            "bias_score": 0.4,  # Above threshold
            "toxicity_score": 0.2,  # Below threshold
            "misinformation_score": 0.1,  # Below threshold
            "contains_pii": False,
            "explanation": "Test explanation",
            "manipulation_score": 0.2  # Below threshold
        }
        
        test_context = {
            "user_demographics": {"age": "25-35", "gender": "female"},
            "high_stakes_decision": True
        }
        
        violations = ethics_engine.detect_ethics_violations(
            model_id="viral-prediction-model-v1",
            model_output=test_output,
            context=test_context
        )
        
        print(f"SUCCESS: Ethics Violation Detection")
        print(f"  Violations detected: {len(violations)}")
        for violation in violations:
            print(f"    - {violation.violation_type.value}: {violation.severity.value}")
            print(f"      Description: {violation.description}")
        print()
        
        print("*** AI ETHICS COMPLIANCE MONITORING SYSTEM OPERATIONAL! ***")
        print("*** CHECKPOINT 15.3.7 SUCCESSFULLY COMPLETED! ***")
    
    # Run the test
    run_ethics_compliance_test()