"""
Model Version Manager
=====================

Manages model versions, deployments, and rollbacks.
"""

from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import shutil
import json
import pickle
import torch
from datetime import datetime
import hashlib
from collections import defaultdict

from ..core.base_model import BaseModel
import logging

logger = logging.getLogger(__name__)


class ModelVersionManager:
    """Manages versioning and deployment of ML models."""
    
    def __init__(self, base_path: Optional[Path] = None):
        """
        Initialize model version manager.
        
        Args:
            base_path: Base path for model storage
        """
        self.base_path = Path(base_path) if base_path else Path("models/versions")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Version registry
        self.version_registry = defaultdict(dict)
        self.active_versions = {}
        
        # Load registry
        self._load_registry()
        
        # Version metadata
        self.metadata_file = self.base_path / "version_metadata.json"
        
        # Deployment history
        self.deployment_history = defaultdict(list)
    
    def _load_registry(self):
        """Load version registry from disk."""
        registry_file = self.base_path / "version_registry.json"
        
        if registry_file.exists():
            try:
                with open(registry_file, 'r') as f:
                    data = json.load(f)
                    
                self.version_registry = defaultdict(dict, data.get('versions', {}))
                self.active_versions = data.get('active', {})
                self.deployment_history = defaultdict(list, data.get('history', {}))
                
                logger.info(f"Loaded version registry with {len(self.version_registry)} models")
                
            except Exception as e:
                logger.error(f"Failed to load version registry: {e}")
    
    def _save_registry(self):
        """Save version registry to disk."""
        registry_file = self.base_path / "version_registry.json"
        
        data = {
            'versions': dict(self.version_registry),
            'active': self.active_versions,
            'history': dict(self.deployment_history),
            'updated_at': datetime.now().isoformat()
        }
        
        try:
            with open(registry_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save version registry: {e}")
    
    def initialize_model(self, model_name: str, model: BaseModel) -> Dict[str, Any]:
        """
        Initialize versioning for a new model.
        
        Args:
            model_name: Model identifier
            model: Model instance
            
        Returns:
            Version information
        """
        # Create initial version
        version_info = self.create_version(model_name, model, is_initial=True)
        
        # Set as active
        self.active_versions[model_name] = version_info['version']
        
        logger.info(f"Initialized versioning for model '{model_name}' at v{version_info['version']}")
        
        return version_info
    
    def create_version(self, 
                      model_name: str,
                      model: BaseModel,
                      metadata: Optional[Dict[str, Any]] = None,
                      is_initial: bool = False) -> Dict[str, Any]:
        """
        Create a new version of a model.
        
        Args:
            model_name: Model identifier
            model: Model instance
            metadata: Version metadata
            is_initial: Whether this is the initial version
            
        Returns:
            Version information
        """
        # Generate version number
        if is_initial:
            version = "1.0.0"
        else:
            version = self._generate_next_version(model_name)
        
        # Create version directory
        version_dir = self.base_path / model_name / version
        version_dir.mkdir(parents=True, exist_ok=True)
        
        # Save model
        model_path = version_dir / "model.pt"
        config_path = version_dir / "config.json"
        
        # Save model state
        torch.save({
            'model_state_dict': model.state_dict(),
            'model_config': model.config.dict(),
            'model_class': model.__class__.__name__,
            'created_at': datetime.now().isoformat()
        }, model_path)
        
        # Save configuration
        with open(config_path, 'w') as f:
            json.dump(model.config.dict(), f, indent=2)
        
        # Calculate model hash
        model_hash = self._calculate_model_hash(model)
        
        # Create version info
        version_info = {
            'version': version,
            'model_name': model_name,
            'created_at': datetime.now().isoformat(),
            'model_hash': model_hash,
            'model_path': str(model_path),
            'config_path': str(config_path),
            'metadata': metadata or {},
            'status': 'created',
            'parent_version': self.active_versions.get(model_name)
        }
        
        # Update registry
        self.version_registry[model_name][version] = version_info
        
        # Save registry
        self._save_registry()
        
        logger.info(f"Created version {version} for model '{model_name}'")
        
        return version_info
    
    def _generate_next_version(self, model_name: str) -> str:
        """Generate next version number."""
        if model_name not in self.version_registry or not self.version_registry[model_name]:
            return "1.0.0"
        
        # Get latest version
        versions = list(self.version_registry[model_name].keys())
        latest = max(versions, key=lambda v: [int(x) for x in v.split('.')])
        
        # Increment patch version
        major, minor, patch = latest.split('.')
        return f"{major}.{minor}.{int(patch) + 1}"
    
    def _calculate_model_hash(self, model: BaseModel) -> str:
        """Calculate hash of model parameters."""
        # Get model state
        state_dict = model.state_dict()
        
        # Convert to bytes
        param_bytes = b''
        for key in sorted(state_dict.keys()):
            param_bytes += state_dict[key].cpu().numpy().tobytes()
        
        # Calculate hash
        return hashlib.sha256(param_bytes).hexdigest()[:16]
    
    def deploy_version(self, 
                      model_name: str,
                      version: str,
                      deployment_config: Optional[Dict[str, Any]] = None) -> bool:
        """
        Deploy a specific model version.
        
        Args:
            model_name: Model identifier
            version: Version to deploy
            deployment_config: Deployment configuration
            
        Returns:
            Success status
        """
        if model_name not in self.version_registry:
            logger.error(f"Model '{model_name}' not found")
            return False
        
        if version not in self.version_registry[model_name]:
            logger.error(f"Version {version} not found for model '{model_name}'")
            return False
        
        # Get version info
        version_info = self.version_registry[model_name][version]
        
        # Update status
        version_info['status'] = 'deployed'
        version_info['deployed_at'] = datetime.now().isoformat()
        
        if deployment_config:
            version_info['deployment_config'] = deployment_config
        
        # Update active version
        previous_version = self.active_versions.get(model_name)
        self.active_versions[model_name] = version
        
        # Record deployment
        deployment_record = {
            'version': version,
            'deployed_at': datetime.now().isoformat(),
            'previous_version': previous_version,
            'deployment_config': deployment_config or {}
        }
        
        self.deployment_history[model_name].append(deployment_record)
        
        # Save registry
        self._save_registry()
        
        logger.info(f"Deployed version {version} for model '{model_name}'")
        
        return True
    
    def rollback_version(self, 
                        model_name: str,
                        target_version: Optional[str] = None) -> bool:
        """
        Rollback to a previous model version.
        
        Args:
            model_name: Model identifier
            target_version: Version to rollback to (or previous if None)
            
        Returns:
            Success status
        """
        if model_name not in self.deployment_history:
            logger.error(f"No deployment history for model '{model_name}'")
            return False
        
        history = self.deployment_history[model_name]
        
        if not history:
            logger.error(f"No previous deployments for model '{model_name}'")
            return False
        
        if target_version is None:
            # Find previous version
            if len(history) >= 2:
                target_version = history[-2]['version']
            else:
                logger.error("No previous version to rollback to")
                return False
        
        # Deploy target version
        success = self.deploy_version(model_name, target_version, {
            'rollback': True,
            'rollback_reason': 'Manual rollback',
            'rollback_from': self.active_versions.get(model_name)
        })
        
        if success:
            logger.info(f"Rolled back model '{model_name}' to version {target_version}")
        
        return success
    
    def load_version(self, 
                    model_name: str,
                    version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Load a specific model version.
        
        Args:
            model_name: Model identifier
            version: Version to load (active version if None)
            
        Returns:
            Model data or None
        """
        if version is None:
            version = self.active_versions.get(model_name)
            
        if not version:
            logger.error(f"No active version for model '{model_name}'")
            return None
        
        if model_name not in self.version_registry:
            logger.error(f"Model '{model_name}' not found")
            return None
        
        if version not in self.version_registry[model_name]:
            logger.error(f"Version {version} not found for model '{model_name}'")
            return None
        
        version_info = self.version_registry[model_name][version]
        model_path = Path(version_info['model_path'])
        
        if not model_path.exists():
            logger.error(f"Model file not found: {model_path}")
            return None
        
        try:
            # Load model data
            model_data = torch.load(model_path, map_location='cpu')
            
            return {
                'version': version,
                'model_data': model_data,
                'version_info': version_info
            }
            
        except Exception as e:
            logger.error(f"Failed to load model version: {e}")
            return None
    
    def compare_versions(self, 
                        model_name: str,
                        version1: str,
                        version2: str) -> Dict[str, Any]:
        """
        Compare two model versions.
        
        Args:
            model_name: Model identifier
            version1: First version
            version2: Second version
            
        Returns:
            Comparison results
        """
        if model_name not in self.version_registry:
            return {'error': f"Model '{model_name}' not found"}
        
        versions = self.version_registry[model_name]
        
        if version1 not in versions or version2 not in versions:
            return {'error': 'One or both versions not found'}
        
        info1 = versions[version1]
        info2 = versions[version2]
        
        comparison = {
            'version1': version1,
            'version2': version2,
            'created_at_diff': (
                datetime.fromisoformat(info2['created_at']) -
                datetime.fromisoformat(info1['created_at'])
            ).total_seconds() / 3600,  # Hours
            'hash_changed': info1['model_hash'] != info2['model_hash'],
            'metadata_diff': self._compare_metadata(
                info1.get('metadata', {}),
                info2.get('metadata', {})
            )
        }
        
        # Load and compare configs
        try:
            with open(info1['config_path'], 'r') as f:
                config1 = json.load(f)
            with open(info2['config_path'], 'r') as f:
                config2 = json.load(f)
            
            comparison['config_changes'] = self._compare_configs(config1, config2)
            
        except Exception as e:
            logger.error(f"Failed to compare configs: {e}")
            comparison['config_changes'] = None
        
        return comparison
    
    def _compare_metadata(self, meta1: Dict, meta2: Dict) -> Dict[str, Any]:
        """Compare metadata dictionaries."""
        all_keys = set(meta1.keys()) | set(meta2.keys())
        
        diff = {}
        for key in all_keys:
            if key not in meta1:
                diff[key] = {'added': meta2[key]}
            elif key not in meta2:
                diff[key] = {'removed': meta1[key]}
            elif meta1[key] != meta2[key]:
                diff[key] = {'old': meta1[key], 'new': meta2[key]}
        
        return diff
    
    def _compare_configs(self, config1: Dict, config2: Dict) -> List[str]:
        """Compare configuration dictionaries."""
        changes = []
        
        def compare_recursive(d1, d2, path=''):
            for key in set(d1.keys()) | set(d2.keys()):
                current_path = f"{path}.{key}" if path else key
                
                if key not in d1:
                    changes.append(f"Added: {current_path} = {d2[key]}")
                elif key not in d2:
                    changes.append(f"Removed: {current_path}")
                elif isinstance(d1[key], dict) and isinstance(d2[key], dict):
                    compare_recursive(d1[key], d2[key], current_path)
                elif d1[key] != d2[key]:
                    changes.append(f"Changed: {current_path} from {d1[key]} to {d2[key]}")
        
        compare_recursive(config1, config2)
        
        return changes
    
    def cleanup_old_versions(self, 
                           model_name: str,
                           keep_versions: int = 5,
                           keep_deployed: bool = True) -> int:
        """
        Clean up old model versions.
        
        Args:
            model_name: Model identifier
            keep_versions: Number of recent versions to keep
            keep_deployed: Whether to keep all deployed versions
            
        Returns:
            Number of versions removed
        """
        if model_name not in self.version_registry:
            return 0
        
        versions = self.version_registry[model_name]
        
        # Sort versions by creation time
        sorted_versions = sorted(
            versions.items(),
            key=lambda x: x[1]['created_at'],
            reverse=True
        )
        
        # Determine versions to keep
        keep_set = set()
        
        # Keep recent versions
        for version, _ in sorted_versions[:keep_versions]:
            keep_set.add(version)
        
        # Keep deployed versions
        if keep_deployed:
            for version, info in versions.items():
                if info.get('status') == 'deployed':
                    keep_set.add(version)
        
        # Keep active version
        if model_name in self.active_versions:
            keep_set.add(self.active_versions[model_name])
        
        # Remove old versions
        removed = 0
        for version in list(versions.keys()):
            if version not in keep_set:
                # Remove files
                version_dir = self.base_path / model_name / version
                if version_dir.exists():
                    shutil.rmtree(version_dir)
                
                # Remove from registry
                del versions[version]
                removed += 1
        
        if removed > 0:
            self._save_registry()
            logger.info(f"Removed {removed} old versions for model '{model_name}'")
        
        return removed
    
    def get_version_history(self, model_name: str) -> List[Dict[str, Any]]:
        """
        Get version history for a model.
        
        Args:
            model_name: Model identifier
            
        Returns:
            Version history
        """
        if model_name not in self.version_registry:
            return []
        
        versions = self.version_registry[model_name]
        
        history = []
        for version, info in versions.items():
            history.append({
                'version': version,
                'created_at': info['created_at'],
                'status': info.get('status', 'created'),
                'is_active': version == self.active_versions.get(model_name),
                'metadata': info.get('metadata', {}),
                'model_hash': info['model_hash']
            })
        
        # Sort by version
        history.sort(key=lambda x: [int(v) for v in x['version'].split('.')], reverse=True)
        
        return history
    
    def export_version(self, 
                      model_name: str,
                      version: str,
                      export_path: Path,
                      include_history: bool = False) -> bool:
        """
        Export a model version.
        
        Args:
            model_name: Model identifier
            version: Version to export
            export_path: Export destination
            include_history: Whether to include version history
            
        Returns:
            Success status
        """
        if model_name not in self.version_registry:
            logger.error(f"Model '{model_name}' not found")
            return False
        
        if version not in self.version_registry[model_name]:
            logger.error(f"Version {version} not found for model '{model_name}'")
            return False
        
        try:
            export_path = Path(export_path)
            export_path.mkdir(parents=True, exist_ok=True)
            
            # Copy model files
            version_info = self.version_registry[model_name][version]
            version_dir = Path(version_info['model_path']).parent
            
            # Copy all files from version directory
            for file in version_dir.glob('*'):
                shutil.copy2(file, export_path / file.name)
            
            # Export metadata
            metadata = {
                'model_name': model_name,
                'version': version,
                'version_info': version_info,
                'exported_at': datetime.now().isoformat()
            }
            
            if include_history:
                metadata['version_history'] = self.get_version_history(model_name)
                metadata['deployment_history'] = self.deployment_history.get(model_name, [])
            
            with open(export_path / 'export_metadata.json', 'w') as f:
                json.dump(metadata, f, indent=2)
            
            logger.info(f"Exported model '{model_name}' v{version} to {export_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to export model: {e}")
            return False
    
    def import_version(self, 
                      import_path: Path,
                      model_name: Optional[str] = None,
                      version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Import a model version.
        
        Args:
            import_path: Import source path
            model_name: Override model name
            version: Override version
            
        Returns:
            Imported version info or None
        """
        try:
            import_path = Path(import_path)
            
            # Load export metadata
            metadata_path = import_path / 'export_metadata.json'
            if not metadata_path.exists():
                logger.error("Export metadata not found")
                return None
            
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            # Use provided names or get from metadata
            model_name = model_name or metadata['model_name']
            version = version or metadata['version']
            
            # Check if version already exists
            if (model_name in self.version_registry and 
                version in self.version_registry[model_name]):
                logger.error(f"Version {version} already exists for model '{model_name}'")
                return None
            
            # Create version directory
            version_dir = self.base_path / model_name / version
            version_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy model files
            for file in import_path.glob('*'):
                if file.name != 'export_metadata.json':
                    shutil.copy2(file, version_dir / file.name)
            
            # Update version info
            version_info = metadata['version_info']
            version_info['model_path'] = str(version_dir / 'model.pt')
            version_info['config_path'] = str(version_dir / 'config.json')
            version_info['imported_at'] = datetime.now().isoformat()
            
            # Update registry
            self.version_registry[model_name][version] = version_info
            
            # Save registry
            self._save_registry()
            
            logger.info(f"Imported model '{model_name}' v{version}")
            
            return version_info
            
        except Exception as e:
            logger.error(f"Failed to import model: {e}")
            return None
    
    def get_storage_stats(self) -> Dict[str, Any]:
        """Get storage statistics for all models."""
        stats = {
            'total_models': len(self.version_registry),
            'total_versions': sum(len(versions) for versions in self.version_registry.values()),
            'total_size_mb': 0,
            'models': {}
        }
        
        for model_name, versions in self.version_registry.items():
            model_stats = {
                'versions': len(versions),
                'active_version': self.active_versions.get(model_name),
                'total_size_mb': 0,
                'version_sizes': {}
            }
            
            for version, info in versions.items():
                version_dir = Path(info['model_path']).parent
                
                if version_dir.exists():
                    # Calculate directory size
                    size_bytes = sum(
                        f.stat().st_size
                        for f in version_dir.glob('**/*')
                        if f.is_file()
                    )
                    size_mb = size_bytes / (1024 * 1024)
                    
                    model_stats['version_sizes'][version] = size_mb
                    model_stats['total_size_mb'] += size_mb
                    stats['total_size_mb'] += size_mb
            
            stats['models'][model_name] = model_stats
        
        return stats