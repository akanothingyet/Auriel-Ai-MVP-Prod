"""
Copyright Protection System - Checkpoint 3.3 Main Orchestrator
Unified system that integrates all copyright protection components.
"""

import os
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass

# Import all copyright system components
from .copyright_fingerprinting_engine import AudioFingerprintEngine, AudioFingerprint, CopyrightMatch
from .copyright_database_manager import CopyrightDatabaseManager, MusicTrack, CopyrightRiskProfile
from .music_alternative_engine import MusicAlternativeEngine, AlternativeRecommendation
from .fair_use_analyzer import FairUseAnalyzer, FairUseAnalysis, LegalComplianceReport
from .copyright_integration_api import CopyrightIntegrationAPI, CopyrightAnalysisRequest, CopyrightAnalysisResponse

@dataclass
class CopyrightSystemStatus:
    """Overall copyright system status"""
    operational: bool
    components_status: Dict[str, str]
    performance_metrics: Dict[str, Any]
    last_check: str
    warnings: List[str]
    errors: List[str]

class CopyrightProtectionSystem:
    """
    Main copyright protection system orchestrator.
    Provides unified interface to all copyright protection capabilities.
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        if config is None:
            config = {}
        
        self.config = config
        self.db_path = config.get("database_path", "data/copyright_database.db")
        
        # Setup logging
        self.logger = self._setup_logging()
        
        # Initialize core components
        self.fingerprint_engine = AudioFingerprintEngine(self.db_path)
        self.database_manager = CopyrightDatabaseManager(self.db_path)
        self.alternative_engine = MusicAlternativeEngine(self.db_path)
        self.fair_use_analyzer = FairUseAnalyzer(self.db_path)
        self.integration_api = CopyrightIntegrationAPI(self.db_path)
        
        # System state
        self.initialized = False
        self.last_health_check = None
        
        self.logger.info("Copyright Protection System initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for copyright protection system"""
        logger = logging.getLogger("CopyrightProtectionSystem")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    async def initialize(self):
        """Initialize all components and perform system checks"""
        try:
            self.logger.info("Initializing copyright protection system...")
            
            # Perform component health checks
            await self._health_check_components()
            
            # Initialize database if needed
            await self._ensure_database_populated()
            
            # Set up integration callbacks
            await self._setup_integration_callbacks()
            
            self.initialized = True
            self.logger.info("Copyright protection system initialization complete")
            
        except Exception as e:
            self.logger.error(f"System initialization failed: {str(e)}")
            raise
    
    # ===== PRIMARY API METHODS =====
    
    async def analyze_audio_comprehensive(self, audio_file_path: str, 
                                        options: Dict[str, Any] = None) -> CopyrightAnalysisResponse:
        """
        Comprehensive audio copyright analysis
        """
        if not self.initialized:
            await self.initialize()
        
        if options is None:
            options = {}
        
        # Create analysis request
        request = CopyrightAnalysisRequest(
            request_id=f"analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            audio_file_path=audio_file_path,
            content_metadata=options.get("metadata", {}),
            usage_context=options.get("usage_context", {}),
            target_platforms=options.get("platforms", ["youtube", "tiktok", "instagram"]),
            analysis_options=options.get("analysis_options", {
                "include_alternatives": True,
                "include_fair_use": True,
                "include_compliance": True,
                "similarity_threshold": 0.7
            })
        )
        
        # Use integration API for analysis
        return await self.integration_api.analyze_copyright_comprehensive(request)
    
    async def quick_copyright_check(self, audio_file_path: str, 
                                  platforms: List[str] = None) -> Dict[str, Any]:
        """Quick copyright check for real-time use"""
        if not self.initialized:
            await self.initialize()
        
        return await self.integration_api.quick_copyright_check(audio_file_path, platforms)
    
    async def get_safe_alternatives(self, search_criteria: Dict[str, Any], 
                                  limit: int = 10) -> List[Dict[str, Any]]:
        """Get safe music alternatives"""
        if not self.initialized:
            await self.initialize()
        
        return await self.integration_api.get_safe_music_alternatives(search_criteria, limit)
    
    async def add_safe_track(self, track_data: Dict[str, Any]) -> bool:
        """Add a new safe track to the database"""
        try:
            track = MusicTrack(**track_data)
            await self.database_manager.add_music_track(track)
            
            # Assess risk for the new track
            await self.database_manager._assess_track_risk(track.track_id)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to add safe track: {str(e)}")
            return False
    
    async def batch_analyze_audio_files(self, audio_files: List[str], 
                                      options: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Batch analyze multiple audio files"""
        if not self.initialized:
            await self.initialize()
        
        return await self.integration_api.batch_copyright_analysis(audio_files, options)
    
    # ===== COMPONENT ACCESS =====
    
    def get_fingerprint_engine(self) -> AudioFingerprintEngine:
        """Get direct access to fingerprinting engine"""
        return self.fingerprint_engine
    
    def get_database_manager(self) -> CopyrightDatabaseManager:
        """Get direct access to database manager"""
        return self.database_manager
    
    def get_alternative_engine(self) -> MusicAlternativeEngine:
        """Get direct access to alternative engine"""
        return self.alternative_engine
    
    def get_fair_use_analyzer(self) -> FairUseAnalyzer:
        """Get direct access to fair use analyzer"""
        return self.fair_use_analyzer
    
    def get_integration_api(self) -> CopyrightIntegrationAPI:
        """Get direct access to integration API"""
        return self.integration_api
    
    # ===== SYSTEM MONITORING =====
    
    async def get_system_status(self) -> CopyrightSystemStatus:
        """Get comprehensive system status"""
        try:
            # Get status from all components
            fingerprint_status = await self.fingerprint_engine.get_copyright_analytics()
            database_status = await self.database_manager.get_database_statistics()
            alternative_status = await self.alternative_engine.get_recommendation_analytics()
            legal_status = await self.fair_use_analyzer.get_legal_analytics()
            api_status = await self.integration_api.get_system_status()
            
            # Determine overall operational status
            operational = all([
                fingerprint_status.get("system_status") == "operational",
                database_status is not None,
                alternative_status.get("recommendation_engine_status") == "operational",
                legal_status.get("system_status") == "operational",
                api_status.get("overall_status") == "operational"
            ])
            
            # Collect component statuses
            components_status = {
                "fingerprint_engine": fingerprint_status.get("system_status", "unknown"),
                "database_manager": "operational" if database_status else "error",
                "alternative_engine": alternative_status.get("recommendation_engine_status", "unknown"),
                "legal_analyzer": legal_status.get("system_status", "unknown"),
                "integration_api": api_status.get("overall_status", "unknown")
            }
            
            # Collect performance metrics
            performance_metrics = {
                "total_tracks": database_status.get("total_tracks", 0),
                "safe_tracks": database_status.get("copyright_status_distribution", {}).get("safe", 0),
                "api_requests": api_status.get("api_performance", {}).get("total_requests", 0),
                "cache_hit_rate": api_status.get("cache_status", {}).get("cache_hit_rate", 0.0),
                "average_processing_time": api_status.get("api_performance", {}).get("average_processing_time", 0.0)
            }
            
            warnings = []
            errors = []
            
            # Check for warnings and errors
            if performance_metrics["safe_tracks"] < 10:
                warnings.append("Low number of safe tracks in database")
            
            if performance_metrics["cache_hit_rate"] < 0.1:
                warnings.append("Low cache hit rate - consider system optimization")
            
            if not operational:
                errors.append("One or more components not operational")
            
            return CopyrightSystemStatus(
                operational=operational,
                components_status=components_status,
                performance_metrics=performance_metrics,
                last_check=datetime.now().isoformat(),
                warnings=warnings,
                errors=errors
            )
            
        except Exception as e:
            self.logger.error(f"System status check failed: {str(e)}")
            return CopyrightSystemStatus(
                operational=False,
                components_status={},
                performance_metrics={},
                last_check=datetime.now().isoformat(),
                warnings=[],
                errors=[f"Status check failed: {str(e)}"]
            )
    
    async def health_check(self) -> bool:
        """Perform health check on all components"""
        try:
            status = await self.get_system_status()
            self.last_health_check = datetime.now()
            
            if not status.operational:
                self.logger.warning(f"Health check failed: {status.errors}")
                return False
            
            if status.warnings:
                self.logger.warning(f"Health check warnings: {status.warnings}")
            
            self.logger.info("Health check passed")
            return True
            
        except Exception as e:
            self.logger.error(f"Health check failed: {str(e)}")
            return False
    
    # ===== INTERNAL METHODS =====
    
    async def _health_check_components(self):
        """Perform health checks on all components"""
        self.logger.info("Performing component health checks...")
        
        # Basic component initialization check
        components = [
            ("Fingerprint Engine", self.fingerprint_engine),
            ("Database Manager", self.database_manager),
            ("Alternative Engine", self.alternative_engine),
            ("Fair Use Analyzer", self.fair_use_analyzer),
            ("Integration API", self.integration_api)
        ]
        
        for name, component in components:
            if component is None:
                raise RuntimeError(f"{name} failed to initialize")
            self.logger.info(f"✓ {name} initialized")
    
    async def _ensure_database_populated(self):
        """Ensure database has minimum required data"""
        try:
            stats = await self.database_manager.get_database_statistics()
            
            if stats["total_tracks"] < 5:
                self.logger.info("Database appears empty, populating with initial safe tracks...")
                # The database manager should automatically populate during initialization
                await asyncio.sleep(1)  # Allow population to complete
                
                # Verify population
                updated_stats = await self.database_manager.get_database_statistics()
                self.logger.info(f"Database now contains {updated_stats['total_tracks']} tracks")
            
        except Exception as e:
            self.logger.warning(f"Database population check failed: {str(e)}")
    
    async def _setup_integration_callbacks(self):
        """Setup callbacks for integration with other systems"""
        # Register callback for transcription integration
        async def transcription_callback(request, response):
            self.logger.info(f"Transcription integration callback: {request.request_id}")
            # Additional processing for transcription system integration could go here
        
        await self.integration_api.register_transcription_callback(transcription_callback)
    
    # ===== CONFIGURATION =====
    
    def update_config(self, new_config: Dict[str, Any]):
        """Update system configuration"""
        self.config.update(new_config)
        self.logger.info("System configuration updated")
    
    def get_config(self) -> Dict[str, Any]:
        """Get current system configuration"""
        return self.config.copy()
    
    # ===== CLEANUP =====
    
    async def shutdown(self):
        """Gracefully shutdown the copyright protection system"""
        try:
            self.logger.info("Shutting down copyright protection system...")
            
            # Cleanup components if they have cleanup methods
            components = [
                self.fingerprint_engine,
                self.database_manager,
                self.alternative_engine,
                self.fair_use_analyzer,
                self.integration_api
            ]
            
            for component in components:
                if hasattr(component, '__del__'):
                    try:
                        component.__del__()
                    except:
                        pass
            
            self.initialized = False
            self.logger.info("Copyright protection system shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {str(e)}")

# Factory function for easy instantiation
def create_copyright_protection_system(config: Dict[str, Any] = None) -> CopyrightProtectionSystem:
    """
    Factory function to create and initialize copyright protection system
    """
    return CopyrightProtectionSystem(config)

# Async factory function
async def create_and_initialize_copyright_system(config: Dict[str, Any] = None) -> CopyrightProtectionSystem:
    """
    Factory function to create and initialize copyright protection system
    """
    system = CopyrightProtectionSystem(config)
    await system.initialize()
    return system