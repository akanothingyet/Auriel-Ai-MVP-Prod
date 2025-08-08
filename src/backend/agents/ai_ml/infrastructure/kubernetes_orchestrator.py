#!/usr/bin/env python3

"""
Auriel AI - Kubernetes Orchestration System
Enterprise Cloud Infrastructure (Checkpoint 8.3)

Advanced container management and scaling system for production-scale infrastructure.
Provides automatic scaling, resource management, and health monitoring.
"""

import asyncio
import logging
import yaml
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from kubernetes import client, config, watch
import threading
import time
import json
import psutil
import subprocess
from pathlib import Path

@dataclass
class ContainerConfig:
    """Container configuration for deployments"""
    name: str
    image: str
    cpu_request: str
    memory_request: str
    cpu_limit: str
    memory_limit: str
    replicas: int
    gpu_enabled: bool = False
    gpu_type: str = "nvidia.com/gpu"
    ports: List[int] = None
    env_vars: Dict[str, str] = None
    volume_mounts: List[Dict] = None
    
    def __post_init__(self):
        if self.ports is None:
            self.ports = []
        if self.env_vars is None:
            self.env_vars = {}
        if self.volume_mounts is None:
            self.volume_mounts = []

@dataclass
class ScalingPolicy:
    """Horizontal Pod Autoscaler configuration"""
    min_replicas: int
    max_replicas: int
    target_cpu_utilization: int
    target_memory_utilization: int
    scale_up_stabilization: int = 60
    scale_down_stabilization: int = 300
    
@dataclass
class ClusterMetrics:
    """Real-time cluster metrics"""
    timestamp: datetime
    total_nodes: int
    available_nodes: int
    total_pods: int
    running_pods: int
    pending_pods: int
    failed_pods: int
    cpu_utilization: float
    memory_utilization: float
    gpu_utilization: float
    storage_utilization: float
    network_throughput: float

class KubernetesOrchestrator:
    """
    Advanced Kubernetes orchestration system for Auriel AI infrastructure.
    
    Features:
    - Automatic deployment management
    - Horizontal Pod Autoscaling
    - Resource monitoring and optimization
    - Health checks and recovery
    - GPU resource coordination
    - Service mesh integration
    """
    
    def __init__(self, namespace: str = "auriel-ai", config_path: Optional[str] = None):
        self.namespace = namespace
        self.logger = self._setup_logging()
        
        # Load Kubernetes configuration
        try:
            if config_path:
                config.load_kube_config(config_file=config_path)
            else:
                config.load_incluster_config()  # For in-cluster deployment
        except:
            config.load_kube_config()  # Fallback to default config
            
        # Initialize Kubernetes clients
        self.v1 = client.CoreV1Api()
        self.apps_v1 = client.AppsV1Api()
        self.autoscaling_v1 = client.AutoscalingV1Api()
        self.metrics_v1beta1 = client.CustomObjectsApi()
        
        # System state
        self.deployments: Dict[str, ContainerConfig] = {}
        self.scaling_policies: Dict[str, ScalingPolicy] = {}
        self.cluster_metrics: Optional[ClusterMetrics] = None
        self.monitoring_active = False
        self.monitoring_thread: Optional[threading.Thread] = None
        
        # Auriel AI specific configurations
        self.ai_services = {
            "clip-selection": ContainerConfig(
                name="clip-selection",
                image="auriel/clip-selection:latest",
                cpu_request="2",
                memory_request="4Gi",
                cpu_limit="4",
                memory_limit="8Gi",
                replicas=3,
                gpu_enabled=True,
                ports=[8001]
            ),
            "audio-analysis": ContainerConfig(
                name="audio-analysis", 
                image="auriel/audio-analysis:latest",
                cpu_request="1",
                memory_request="2Gi",
                cpu_limit="2",
                memory_limit="4Gi",
                replicas=2,
                ports=[8002]
            ),
            "scene-detection": ContainerConfig(
                name="scene-detection",
                image="auriel/scene-detection:latest", 
                cpu_request="2",
                memory_request="4Gi",
                cpu_limit="4",
                memory_limit="8Gi",
                replicas=2,
                gpu_enabled=True,
                ports=[8003]
            ),
            "transcription": ContainerConfig(
                name="transcription",
                image="auriel/transcription:latest",
                cpu_request="1",
                memory_request="2Gi", 
                cpu_limit="2",
                memory_limit="4Gi",
                replicas=2,
                ports=[8004]
            ),
            "trend-analysis": ContainerConfig(
                name="trend-analysis",
                image="auriel/trend-analysis:latest",
                cpu_request="1",
                memory_request="1Gi",
                cpu_limit="2",
                memory_limit="2Gi",
                replicas=3,
                ports=[8005]
            )
        }
        
        self.logger.info("Kubernetes Orchestrator initialized")

    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger(f"auriel.kubernetes.orchestrator")
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    async def initialize_cluster(self) -> bool:
        """Initialize the cluster with namespace and basic resources"""
        try:
            # Create namespace if it doesn't exist
            await self._ensure_namespace()
            
            # Create GPU device plugin if needed
            await self._setup_gpu_support()
            
            # Deploy monitoring stack
            await self._deploy_monitoring()
            
            # Initialize all AI services
            for service_name, config in self.ai_services.items():
                await self.deploy_service(service_name, config)
                
            self.logger.info("Cluster initialization completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Cluster initialization failed: {e}")
            return False

    async def _ensure_namespace(self):
        """Ensure the namespace exists"""
        try:
            self.v1.read_namespace(name=self.namespace)
        except client.exceptions.ApiException as e:
            if e.status == 404:
                # Namespace doesn't exist, create it
                namespace_body = client.V1Namespace(
                    metadata=client.V1ObjectMeta(name=self.namespace)
                )
                self.v1.create_namespace(body=namespace_body)
                self.logger.info(f"Created namespace: {self.namespace}")

    async def _setup_gpu_support(self):
        """Setup GPU support with device plugin"""
        gpu_daemon_set = {
            "apiVersion": "apps/v1",
            "kind": "DaemonSet",
            "metadata": {
                "name": "nvidia-device-plugin-daemonset",
                "namespace": "kube-system"
            },
            "spec": {
                "selector": {"matchLabels": {"name": "nvidia-device-plugin-ds"}},
                "updateStrategy": {"type": "RollingUpdate"},
                "template": {
                    "metadata": {"labels": {"name": "nvidia-device-plugin-ds"}},
                    "spec": {
                        "tolerations": [{"operator": "Exists"}],
                        "priorityClassName": "system-node-critical",
                        "containers": [{
                            "image": "nvcr.io/nvidia/k8s-device-plugin:v0.14.0",
                            "name": "nvidia-device-plugin-ctr",
                            "env": [{"name": "FAIL_ON_INIT_ERROR", "value": "false"}],
                            "securityContext": {"allowPrivilegeEscalation": False},
                            "volumeMounts": [{
                                "name": "device-plugin",
                                "mountPath": "/var/lib/kubelet/device-plugins"
                            }]
                        }],
                        "volumes": [{
                            "name": "device-plugin",
                            "hostPath": {"path": "/var/lib/kubelet/device-plugins"}
                        }]
                    }
                }
            }
        }
        
        try:
            apps_v1_api = client.AppsV1Api()
            apps_v1_api.create_namespaced_daemon_set(
                namespace="kube-system",
                body=gpu_daemon_set
            )
            self.logger.info("GPU device plugin deployed")
        except client.exceptions.ApiException as e:
            if e.status != 409:  # Ignore if already exists
                self.logger.warning(f"GPU plugin deployment warning: {e}")

    async def _deploy_monitoring(self):
        """Deploy monitoring stack (Prometheus, Grafana)"""
        # This would typically deploy Prometheus and Grafana
        # For now, we'll set up basic monitoring endpoints
        monitoring_config = {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": "auriel-monitoring",
                "namespace": self.namespace
            },
            "spec": {
                "selector": {"app": "auriel-monitoring"},
                "ports": [
                    {"port": 9090, "name": "prometheus"},
                    {"port": 3000, "name": "grafana"}
                ]
            }
        }
        
        try:
            self.v1.create_namespaced_service(
                namespace=self.namespace,
                body=monitoring_config
            )
            self.logger.info("Monitoring services configured")
        except client.exceptions.ApiException as e:
            if e.status != 409:
                self.logger.warning(f"Monitoring deployment warning: {e}")

    async def deploy_service(self, service_name: str, config: ContainerConfig) -> bool:
        """Deploy a service with auto-scaling"""
        try:
            # Create deployment
            deployment = await self._create_deployment(service_name, config)
            
            # Create service
            service = await self._create_service(service_name, config)
            
            # Create HPA (Horizontal Pod Autoscaler)
            if service_name not in self.scaling_policies:
                self.scaling_policies[service_name] = ScalingPolicy(
                    min_replicas=max(1, config.replicas // 2),
                    max_replicas=config.replicas * 3,
                    target_cpu_utilization=70,
                    target_memory_utilization=80
                )
            
            await self._create_hpa(service_name, self.scaling_policies[service_name])
            
            self.deployments[service_name] = config
            self.logger.info(f"Deployed service: {service_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to deploy {service_name}: {e}")
            return False

    async def _create_deployment(self, name: str, config: ContainerConfig) -> client.V1Deployment:
        """Create Kubernetes deployment"""
        
        # Container specification
        container = client.V1Container(
            name=name,
            image=config.image,
            ports=[client.V1ContainerPort(container_port=port) for port in config.ports],
            resources=client.V1ResourceRequirements(
                requests={
                    "cpu": config.cpu_request,
                    "memory": config.memory_request
                },
                limits={
                    "cpu": config.cpu_limit,
                    "memory": config.memory_limit
                }
            ),
            env=[
                client.V1EnvVar(name=k, value=v) 
                for k, v in config.env_vars.items()
            ]
        )
        
        # Add GPU resources if enabled
        if config.gpu_enabled:
            container.resources.requests[config.gpu_type] = "1"
            container.resources.limits[config.gpu_type] = "1"
        
        # Pod template
        template = client.V1PodTemplateSpec(
            metadata=client.V1ObjectMeta(labels={"app": name}),
            spec=client.V1PodSpec(containers=[container])
        )
        
        # Deployment spec
        spec = client.V1DeploymentSpec(
            replicas=config.replicas,
            selector=client.V1LabelSelector(
                match_labels={"app": name}
            ),
            template=template
        )
        
        # Deployment object
        deployment = client.V1Deployment(
            api_version="apps/v1",
            kind="Deployment",
            metadata=client.V1ObjectMeta(name=name),
            spec=spec
        )
        
        # Create deployment
        try:
            result = self.apps_v1.create_namespaced_deployment(
                body=deployment, 
                namespace=self.namespace
            )
            self.logger.info(f"Created deployment: {name}")
            return result
        except client.exceptions.ApiException as e:
            if e.status == 409:  # Already exists, update instead
                result = self.apps_v1.patch_namespaced_deployment(
                    name=name,
                    namespace=self.namespace,
                    body=deployment
                )
                self.logger.info(f"Updated deployment: {name}")
                return result
            else:
                raise

    async def _create_service(self, name: str, config: ContainerConfig) -> client.V1Service:
        """Create Kubernetes service"""
        service = client.V1Service(
            api_version="v1",
            kind="Service",
            metadata=client.V1ObjectMeta(name=name),
            spec=client.V1ServiceSpec(
                selector={"app": name},
                ports=[
                    client.V1ServicePort(port=port, target_port=port) 
                    for port in config.ports
                ],
                type="ClusterIP"
            )
        )
        
        try:
            result = self.v1.create_namespaced_service(
                body=service,
                namespace=self.namespace
            )
            self.logger.info(f"Created service: {name}")
            return result
        except client.exceptions.ApiException as e:
            if e.status == 409:  # Already exists
                result = self.v1.patch_namespaced_service(
                    name=name,
                    namespace=self.namespace,
                    body=service
                )
                self.logger.info(f"Updated service: {name}")
                return result
            else:
                raise

    async def _create_hpa(self, name: str, policy: ScalingPolicy):
        """Create Horizontal Pod Autoscaler"""
        hpa = client.V1HorizontalPodAutoscaler(
            api_version="autoscaling/v1",
            kind="HorizontalPodAutoscaler",
            metadata=client.V1ObjectMeta(name=f"{name}-hpa"),
            spec=client.V1HorizontalPodAutoscalerSpec(
                scale_target_ref=client.V1CrossVersionObjectReference(
                    api_version="apps/v1",
                    kind="Deployment",
                    name=name
                ),
                min_replicas=policy.min_replicas,
                max_replicas=policy.max_replicas,
                target_cpu_utilization_percentage=policy.target_cpu_utilization
            )
        )
        
        try:
            result = self.autoscaling_v1.create_namespaced_horizontal_pod_autoscaler(
                body=hpa,
                namespace=self.namespace
            )
            self.logger.info(f"Created HPA for: {name}")
            return result
        except client.exceptions.ApiException as e:
            if e.status == 409:  # Already exists
                result = self.autoscaling_v1.patch_namespaced_horizontal_pod_autoscaler(
                    name=f"{name}-hpa",
                    namespace=self.namespace,
                    body=hpa
                )
                self.logger.info(f"Updated HPA for: {name}")
                return result
            else:
                raise

    async def get_cluster_status(self) -> Dict[str, Any]:
        """Get comprehensive cluster status"""
        try:
            # Get nodes
            nodes = self.v1.list_node()
            
            # Get pods
            pods = self.v1.list_namespaced_pod(namespace=self.namespace)
            
            # Get deployments
            deployments = self.apps_v1.list_namespaced_deployment(namespace=self.namespace)
            
            # Calculate metrics
            node_count = len(nodes.items)
            ready_nodes = sum(1 for node in nodes.items 
                            if any(condition.type == "Ready" and condition.status == "True" 
                                 for condition in node.status.conditions))
            
            pod_count = len(pods.items)
            running_pods = sum(1 for pod in pods.items 
                             if pod.status.phase == "Running")
            pending_pods = sum(1 for pod in pods.items 
                             if pod.status.phase == "Pending")
            failed_pods = sum(1 for pod in pods.items 
                            if pod.status.phase == "Failed")
            
            deployment_count = len(deployments.items)
            ready_deployments = sum(1 for dep in deployments.items
                                  if dep.status.ready_replicas == dep.status.replicas)
            
            return {
                "cluster_health": "healthy" if ready_nodes == node_count else "degraded",
                "nodes": {
                    "total": node_count,
                    "ready": ready_nodes,
                    "not_ready": node_count - ready_nodes
                },
                "pods": {
                    "total": pod_count,
                    "running": running_pods,
                    "pending": pending_pods,
                    "failed": failed_pods
                },
                "deployments": {
                    "total": deployment_count,
                    "ready": ready_deployments,
                    "not_ready": deployment_count - ready_deployments
                },
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get cluster status: {e}")
            return {"error": str(e), "timestamp": datetime.now().isoformat()}

    async def scale_service(self, service_name: str, replicas: int) -> bool:
        """Scale a service to specified replica count"""
        try:
            # Update deployment
            deployment = self.apps_v1.read_namespaced_deployment(
                name=service_name,
                namespace=self.namespace
            )
            
            deployment.spec.replicas = replicas
            
            self.apps_v1.patch_namespaced_deployment(
                name=service_name,
                namespace=self.namespace,
                body=deployment
            )
            
            # Update stored configuration
            if service_name in self.deployments:
                self.deployments[service_name].replicas = replicas
                
            self.logger.info(f"Scaled {service_name} to {replicas} replicas")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to scale {service_name}: {e}")
            return False

    async def update_service_image(self, service_name: str, new_image: str) -> bool:
        """Update service image (rolling update)"""
        try:
            deployment = self.apps_v1.read_namespaced_deployment(
                name=service_name,
                namespace=self.namespace
            )
            
            # Update container image
            for container in deployment.spec.template.spec.containers:
                if container.name == service_name:
                    container.image = new_image
                    break
            
            # Trigger rolling update
            self.apps_v1.patch_namespaced_deployment(
                name=service_name,
                namespace=self.namespace,
                body=deployment
            )
            
            # Update stored configuration
            if service_name in self.deployments:
                self.deployments[service_name].image = new_image
                
            self.logger.info(f"Updated {service_name} image to {new_image}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update {service_name} image: {e}")
            return False

    def start_monitoring(self):
        """Start continuous cluster monitoring"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.monitoring_thread = threading.Thread(target=self._monitor_cluster)
            self.monitoring_thread.daemon = True
            self.monitoring_thread.start()
            self.logger.info("Cluster monitoring started")

    def stop_monitoring(self):
        """Stop cluster monitoring"""
        self.monitoring_active = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=5)
        self.logger.info("Cluster monitoring stopped")

    def _monitor_cluster(self):
        """Continuous cluster monitoring loop"""
        while self.monitoring_active:
            try:
                # Update cluster metrics
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                status = loop.run_until_complete(self.get_cluster_status())
                
                # Check for issues and trigger alerts
                self._check_cluster_health(status)
                
                time.sleep(30)  # Monitor every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                time.sleep(60)  # Longer wait on error

    def _check_cluster_health(self, status: Dict[str, Any]):
        """Check cluster health and trigger alerts"""
        if status.get("cluster_health") != "healthy":
            self.logger.warning("Cluster health degraded")
            
        # Check for failed pods
        failed_pods = status.get("pods", {}).get("failed", 0)
        if failed_pods > 0:
            self.logger.error(f"{failed_pods} pods in failed state")
            
        # Check for pending pods (might indicate resource constraints)
        pending_pods = status.get("pods", {}).get("pending", 0)
        if pending_pods > 5:  # Threshold
            self.logger.warning(f"{pending_pods} pods pending - possible resource constraints")

    async def get_service_logs(self, service_name: str, lines: int = 100) -> List[str]:
        """Get recent logs from a service"""
        try:
            pods = self.v1.list_namespaced_pod(
                namespace=self.namespace,
                label_selector=f"app={service_name}"
            )
            
            all_logs = []
            for pod in pods.items:
                if pod.status.phase == "Running":
                    logs = self.v1.read_namespaced_pod_log(
                        name=pod.metadata.name,
                        namespace=self.namespace,
                        tail_lines=lines
                    )
                    all_logs.extend([
                        f"[{pod.metadata.name}] {line}" 
                        for line in logs.split('\n') if line.strip()
                    ])
            
            return all_logs[-lines:] if all_logs else []
            
        except Exception as e:
            self.logger.error(f"Failed to get logs for {service_name}: {e}")
            return [f"Error retrieving logs: {e}"]

    async def cleanup_cluster(self):
        """Clean up cluster resources"""
        try:
            # Delete all deployments
            for service_name in self.deployments:
                self.apps_v1.delete_namespaced_deployment(
                    name=service_name,
                    namespace=self.namespace
                )
                
                # Delete service
                self.v1.delete_namespaced_service(
                    name=service_name,
                    namespace=self.namespace
                )
                
                # Delete HPA
                try:
                    self.autoscaling_v1.delete_namespaced_horizontal_pod_autoscaler(
                        name=f"{service_name}-hpa",
                        namespace=self.namespace
                    )
                except:
                    pass  # HPA might not exist
            
            self.logger.info("Cluster cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Cluster cleanup failed: {e}")

# Example usage and testing
async def main():
    """Example usage of Kubernetes Orchestrator"""
    orchestrator = KubernetesOrchestrator(namespace="auriel-ai")
    
    # Initialize cluster
    print("Initializing cluster...")
    await orchestrator.initialize_cluster()
    
    # Start monitoring
    orchestrator.start_monitoring()
    
    # Get cluster status
    print("\nCluster Status:")
    status = await orchestrator.get_cluster_status()
    print(json.dumps(status, indent=2))
    
    # Wait a bit then cleanup (for testing)
    await asyncio.sleep(60)
    
    print("\nCleaning up...")
    await orchestrator.cleanup_cluster()
    
    orchestrator.stop_monitoring()

if __name__ == "__main__":
    asyncio.run(main())