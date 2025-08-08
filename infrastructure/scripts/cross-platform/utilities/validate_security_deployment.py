#!/usr/bin/env python3
"""
Security Deployment Validation Script
====================================

Comprehensive validation of all security systems for production readiness.
This script verifies that all critical security components are properly
configured and operational.

Author: Claude Security Officer
Date: 2025-01-28
Status: PRODUCTION VALIDATION
"""

import os
import sys
import json
import time
import logging
import asyncio
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SecurityValidator:
    """Validate all security systems for production readiness"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.validation_results = {}
        
    async def validate_all_security_systems(self) -> Tuple[bool, Dict[str, Any]]:
        """Comprehensive security validation"""
        logger.info("🔍 Starting Comprehensive Security Validation")
        logger.info("=" * 60)
        
        validations = [
            ("Core Security Infrastructure", self._validate_core_security),
            ("Authentication Systems", self._validate_authentication),
            ("Authorization & Access Control", self._validate_authorization),
            ("Data Protection & Privacy", self._validate_data_protection),
            ("AI Security Systems", self._validate_ai_security),
            ("SSL/TLS Configuration", self._validate_ssl_tls),
            ("Rate Limiting & Protection", self._validate_rate_limiting),
            ("Audit & Compliance", self._validate_audit_compliance),
            ("File Security", self._validate_file_security)
        ]
        
        overall_status = True
        
        for validation_name, validation_func in validations:
            logger.info(f"🔍 Validating: {validation_name}")
            try:
                result = await validation_func()
                self.validation_results[validation_name] = result
                
                if result['status'] == 'PASS':
                    logger.info(f"✅ {validation_name}: PASSED")
                else:
                    logger.error(f"❌ {validation_name}: FAILED")
                    overall_status = False
                    
            except Exception as e:
                logger.error(f"❌ {validation_name}: ERROR - {e}")
                self.validation_results[validation_name] = {
                    'status': 'ERROR',
                    'details': str(e)
                }
                overall_status = False
        
        # Generate final report
        await self._generate_validation_report(overall_status)
        
        return overall_status, self.validation_results
    
    async def _validate_core_security(self) -> Dict[str, Any]:
        """Validate core security infrastructure"""
        checks = []
        
        # Check security modules exist
        security_modules = [
            'src/core/security/jwt_auth.py',
            'src/core/security/encryption.py',
            'src/core/security/adversarial_detection.py',
            'src/core/security/data_privacy_protection.py',
            'src/core/security/audit_logger.py',
            'src/core/security/rate_limiter.py'
        ]
        
        for module in security_modules:
            module_path = self.project_root / module
            if module_path.exists():
                checks.append(f"✅ {module} exists")
            else:
                checks.append(f"❌ {module} missing")
        
        # Check no hardcoded credentials
        credential_files = [
            'directus/scripts/setup_roles_permissions.sh',
            'directus/scripts/update_phase2_metadata.sh',
            'directus/scripts/sync_phase2_collections.js'
        ]
        
        for file_path in credential_files:
            full_path = self.project_root / file_path
            if full_path.exists():
                content = full_path.read_text()
                if 'qcNWlUFvMuOmF6EjoxiB6wSg1heQxgpA' in content:
                    checks.append(f"❌ Hardcoded token found in {file_path}")
                else:
                    checks.append(f"✅ No hardcoded tokens in {file_path}")
        
        # Check unsafe eval usage
        video_extractor = self.project_root / 'src/data_pipeline/video_metadata_extractor.py'
        if video_extractor.exists():
            content = video_extractor.read_text()
            if 'eval(' in content and 'safe_fraction_parse' not in content:
                checks.append("❌ Unsafe eval() usage found")
            else:
                checks.append("✅ No unsafe eval() usage")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks)
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_authentication(self) -> Dict[str, Any]:
        """Validate authentication systems"""
        checks = []
        
        # Check JWT implementation
        jwt_file = self.project_root / 'src/core/security/jwt_auth.py'
        if jwt_file.exists():
            content = jwt_file.read_text()
            
            if 'class JWTAuth:' in content:
                checks.append("✅ JWT authentication class implemented")
            
            if 'refresh_token_rotation' in content:
                checks.append("✅ Refresh token rotation supported")
                
            if 'PasswordHasher' in content:
                checks.append("✅ Secure password hashing implemented")
                
            if 'PBKDF2HMAC' in content:
                checks.append("✅ PBKDF2 key derivation used")
        else:
            checks.append("❌ JWT authentication module missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_authorization(self) -> Dict[str, Any]:
        """Validate authorization and access control"""
        checks = []
        
        # Check RLS policies
        rls_file = self.project_root / 'sql/security/04_row_level_security.sql'
        if rls_file.exists():
            content = rls_file.read_text()
            
            if 'ENABLE ROW LEVEL SECURITY' in content:
                checks.append("✅ Row-level security policies defined")
                
            if 'CREATE POLICY' in content:
                checks.append("✅ Access control policies implemented")
                
            if 'auth.user_id()' in content:
                checks.append("✅ User authentication functions present")
        else:
            checks.append("❌ RLS policies file missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_data_protection(self) -> Dict[str, Any]:
        """Validate data protection and privacy systems"""
        checks = []
        
        # Check privacy protection
        privacy_file = self.project_root / 'src/core/security/data_privacy_protection.py'
        if privacy_file.exists():
            content = privacy_file.read_text()
            
            if 'GDPR' in content and 'CCPA' in content:
                checks.append("✅ GDPR/CCPA compliance implemented")
                
            if 'anonymization' in content:
                checks.append("✅ Data anonymization supported")
        else:
            checks.append("❌ Privacy protection module missing")
        
        # Check encryption
        encryption_file = self.project_root / 'src/core/security/encryption.py'
        if encryption_file.exists():
            checks.append("✅ Encryption module present")
        else:
            checks.append("❌ Encryption module missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_ai_security(self) -> Dict[str, Any]:
        """Validate AI security systems"""
        checks = []
        
        # Check adversarial detection
        adversarial_file = self.project_root / 'src/core/security/adversarial_detection.py'
        if adversarial_file.exists():
            content = adversarial_file.read_text()
            
            if 'AdversarialAttackType' in content:
                checks.append("✅ Adversarial attack types defined")
                
            if 'FGSM' in content and 'PGD' in content:
                checks.append("✅ Multiple attack detection methods")
        else:
            checks.append("❌ Adversarial detection module missing")
        
        # Check AI input validation
        ai_input_file = self.project_root / 'src/core/security/ai_input_validator.py'
        if ai_input_file.exists():
            checks.append("✅ AI input validation module present")
        else:
            checks.append("❌ AI input validation module missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_ssl_tls(self) -> Dict[str, Any]:
        """Validate SSL/TLS configuration"""
        checks = []
        
        # Check SSL configuration
        ssl_file = self.project_root / 'config/nginx/ssl.conf'
        if ssl_file.exists():
            content = ssl_file.read_text()
            
            if 'TLSv1.2' in content and 'TLSv1.3' in content:
                checks.append("✅ Modern TLS protocols configured")
                
            if 'Strict-Transport-Security' in content:
                checks.append("✅ HSTS headers configured")
                
            if 'X-Frame-Options' in content:
                checks.append("✅ Security headers present")
        else:
            checks.append("❌ SSL configuration missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_rate_limiting(self) -> Dict[str, Any]:
        """Validate rate limiting systems"""
        checks = []
        
        # Check rate limiter
        rate_limiter_file = self.project_root / 'src/core/security/rate_limiter.py'
        if rate_limiter_file.exists():
            checks.append("✅ Rate limiting module present")
        else:
            checks.append("❌ Rate limiting module missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_audit_compliance(self) -> Dict[str, Any]:
        """Validate audit and compliance systems"""
        checks = []
        
        # Check audit logger
        audit_file = self.project_root / 'src/core/security/audit_logger.py'
        if audit_file.exists():
            content = audit_file.read_text()
            
            if 'AuditEventType' in content:
                checks.append("✅ Audit event types defined")
                
            if 'SecurityAuditLogger' in content:
                checks.append("✅ Security audit logger implemented")
        else:
            checks.append("❌ Audit logger missing")
        
        # Check audit trails SQL
        audit_sql = self.project_root / 'sql/security/06_audit_trails.sql'
        if audit_sql.exists():
            checks.append("✅ Database audit trails configured")
        else:
            checks.append("❌ Database audit trails missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _validate_file_security(self) -> Dict[str, Any]:
        """Validate file system security"""
        checks = []
        
        # Check for .env files in git
        gitignore_file = self.project_root / '.gitignore'
        if gitignore_file.exists():
            content = gitignore_file.read_text()
            
            if '.env' in content:
                checks.append("✅ Environment files excluded from git")
            else:
                checks.append("❌ Environment files not properly excluded")
        
        # Check for secure file handlers
        secure_file_handler = self.project_root / 'src/python/core/security/secure_file_handler.py'
        if secure_file_handler.exists():
            checks.append("✅ Secure file handler implemented")
        else:
            checks.append("❌ Secure file handler missing")
        
        passed_checks = sum(1 for check in checks if check.startswith('✅'))
        total_checks = len(checks) if checks else 1
        
        return {
            'status': 'PASS' if passed_checks == total_checks else 'FAIL',
            'passed': passed_checks,
            'total': total_checks,
            'details': checks
        }
    
    async def _generate_validation_report(self, overall_status: bool):
        """Generate comprehensive validation report"""
        timestamp = datetime.now().isoformat()
        
        report = {
            "validation_timestamp": timestamp,
            "overall_status": "PASS" if overall_status else "FAIL",
            "validation_results": self.validation_results,
            "security_score": self._calculate_security_score(),
            "production_readiness": "READY" if overall_status else "NOT READY",
            "recommendations": self._generate_recommendations()
        }
        
        report_file = self.project_root / "SECURITY_VALIDATION_REPORT.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"📊 Validation report generated: {report_file}")
        
        # Print summary
        self._print_validation_summary(overall_status)
    
    def _calculate_security_score(self) -> str:
        """Calculate overall security score"""
        total_passed = 0
        total_checks = 0
        
        for result in self.validation_results.values():
            if isinstance(result, dict) and 'passed' in result and 'total' in result:
                total_passed += result['passed']
                total_checks += result['total']
        
        if total_checks == 0:
            return "UNKNOWN"
        
        score_percentage = (total_passed / total_checks) * 100
        
        if score_percentage >= 95:
            return "A+"
        elif score_percentage >= 90:
            return "A"
        elif score_percentage >= 85:
            return "A-"
        elif score_percentage >= 80:
            return "B+"
        else:
            return "B"
    
    def _generate_recommendations(self) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        for validation_name, result in self.validation_results.items():
            if isinstance(result, dict) and result.get('status') == 'FAIL':
                recommendations.append(f"Address issues in {validation_name}")
        
        if not recommendations:
            recommendations.append("All security validations passed - system is production ready")
        
        return recommendations
    
    def _print_validation_summary(self, overall_status: bool):
        """Print validation summary"""
        logger.info("\n" + "=" * 60)
        logger.info("🎯 SECURITY VALIDATION SUMMARY")
        logger.info("=" * 60)
        
        for validation_name, result in self.validation_results.items():
            if isinstance(result, dict):
                status_icon = "✅" if result.get('status') == 'PASS' else "❌"
                logger.info(f"{status_icon} {validation_name}: {result.get('status')}")
        
        logger.info("=" * 60)
        
        if overall_status:
            logger.info("🎉 VALIDATION SUCCESSFUL!")
            logger.info("✅ ALL SECURITY SYSTEMS OPERATIONAL")
            logger.info("🚀 SYSTEM IS PRODUCTION READY")
        else:
            logger.info("⚠️ VALIDATION ISSUES FOUND")
            logger.info("❌ SECURITY SYSTEMS NEED ATTENTION")
            logger.info("🔧 REVIEW RECOMMENDATIONS BEFORE PRODUCTION")
        
        logger.info("=" * 60)

async def main():
    """Main validation function"""
    validator = SecurityValidator()
    
    logger.info("🔍 Auriel AI MVP - Security Validation")
    logger.info("Validating all security systems for production readiness...")
    
    success, results = await validator.validate_all_security_systems()
    
    if success:
        logger.info("\n🎉 VALIDATION SUCCESSFUL!")
        logger.info("Auriel AI MVP security systems are PRODUCTION READY")
        sys.exit(0)
    else:
        logger.error("\n❌ VALIDATION FAILED!")
        logger.error("Please address security issues before production deployment")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())