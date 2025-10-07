#!/usr/bin/env python3
"""
Configuration management for IcM Automation Analyzer

This module handles configuration settings for Azure OpenAI, Kusto connections,
and other service integrations.
"""

import json
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class AzureOpenAIConfig:
    """Configuration for Azure OpenAI service"""
    endpoint: str
    api_key: str
    api_version: str = "2024-02-01"
    deployment_name: str = "gpt-4"
    max_tokens: int = 4000
    temperature: float = 0.1
    # OpenAI SDK retry configuration (uses built-in retry logic)
    max_retries: int = 3

@dataclass
class KustoConfig:
    """Configuration for Kusto cluster connection"""
    cluster_uri: str = "https://icmcluster.kusto.windows.net"
    database: str = "IcMDataWarehouse"
    use_simulation: bool = False
    prefer_mcp: bool = False
    auth_method: str = "device_code"
    fallback_to_simulation: bool = True

@dataclass
class AnalysisConfig:
    """Configuration for analysis parameters"""
    days_to_analyze: int = 7
    min_team_incidents: int = 5
    automation_confidence_threshold: float = 0.7
    sample_incidents_per_category: int = 10

class ConfigManager:
    """Manages application configuration"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or environment variables"""
        config = {}
        
        # Try to load from config file first
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                print(f"Configuration loaded from {self.config_file}")
            except Exception as e:
                print(f"Warning: Could not load config file {self.config_file}: {e}")
        
        # Override with environment variables if available
        env_config = self._load_from_env()
        config.update(env_config)
        
        return config
    
    def _load_from_env(self) -> Dict[str, Any]:
        """Load configuration from environment variables"""
        env_config = {}
        
        # Azure OpenAI settings
        if os.getenv('AZURE_OPENAI_ENDPOINT'):
            env_config.setdefault('azure_openai', {})
            env_config['azure_openai']['endpoint'] = os.getenv('AZURE_OPENAI_ENDPOINT')
        
        if os.getenv('AZURE_OPENAI_API_KEY'):
            env_config.setdefault('azure_openai', {})
            env_config['azure_openai']['api_key'] = os.getenv('AZURE_OPENAI_API_KEY')
        
        if os.getenv('AZURE_OPENAI_DEPLOYMENT'):
            env_config.setdefault('azure_openai', {})
            env_config['azure_openai']['deployment_name'] = os.getenv('AZURE_OPENAI_DEPLOYMENT')
        
        # Kusto settings
        if os.getenv('KUSTO_CLUSTER_URI'):
            env_config.setdefault('kusto', {})
            env_config['kusto']['cluster_uri'] = os.getenv('KUSTO_CLUSTER_URI')
        
        if os.getenv('KUSTO_DATABASE'):
            env_config.setdefault('kusto', {})
            env_config['kusto']['database'] = os.getenv('KUSTO_DATABASE')
        
        if os.getenv('USE_SIMULATION'):
            env_config.setdefault('kusto', {})
            env_config['kusto']['use_simulation'] = os.getenv('USE_SIMULATION').lower() == 'true'
        
        return env_config
    
    def get_azure_openai_config(self) -> Optional[AzureOpenAIConfig]:
        """Get Azure OpenAI configuration"""
        openai_config = self.config.get('azure_openai', {})
        
        if not openai_config.get('endpoint') or not openai_config.get('api_key'):
            print("Warning: Azure OpenAI configuration not found. Some features will be disabled.")
            return None
        
        return AzureOpenAIConfig(
            endpoint=openai_config['endpoint'],
            api_key=openai_config['api_key'],
            api_version=openai_config.get('api_version', '2024-02-01'),
            deployment_name=openai_config.get('deployment_name', 'gpt-4'),
            max_tokens=openai_config.get('max_tokens', 4000),
            temperature=openai_config.get('temperature', 0.1)
        )
    
    def get_kusto_config(self) -> KustoConfig:
        """Get Kusto configuration"""
        kusto_config = self.config.get('kusto', {})
        
        return KustoConfig(
            cluster_uri=kusto_config.get('cluster_uri', 'https://icmcluster.kusto.windows.net'),
            database=kusto_config.get('database', 'IcMDataWarehouse'),
            use_simulation=kusto_config.get('use_simulation', False),
            prefer_mcp=kusto_config.get('prefer_mcp', False),
            auth_method=kusto_config.get('auth_method', 'device_code'),
            fallback_to_simulation=kusto_config.get('fallback_to_simulation', True)
        )
    
    def get_analysis_config(self) -> AnalysisConfig:
        """Get analysis configuration"""
        analysis_config = self.config.get('analysis', {})
        
        return AnalysisConfig(
            days_to_analyze=analysis_config.get('days_to_analyze', 7),
            min_team_incidents=analysis_config.get('min_team_incidents', 5),
            automation_confidence_threshold=analysis_config.get('automation_confidence_threshold', 0.7),
            sample_incidents_per_category=analysis_config.get('sample_incidents_per_category', 10)
        )
    
    def save_config_template(self) -> None:
        """Save a configuration template file"""
        template_config = {
            "azure_openai": {
                "endpoint": "https://your-openai-resource.openai.azure.com/",
                "api_key": "your-api-key-here",
                "api_version": "2024-02-01",
                "deployment_name": "gpt-4",
                "max_tokens": 4000,
                "temperature": 0.1
            },
            "kusto": {
                "cluster_uri": "https://icmcluster.kusto.windows.net",
                "database": "IcMDataWarehouse",
                "use_simulation": False
            },
            "analysis": {
                "days_to_analyze": 7,
                "min_team_incidents": 5,
                "automation_confidence_threshold": 0.7,
                "sample_incidents_per_category": 10
            }
        }
        
        template_filename = "config.template.json"
        with open(template_filename, 'w') as f:
            json.dump(template_config, f, indent=4)
        
        print(f"Configuration template saved to {template_filename}")
        print("Copy this to config.json and update with your actual values")


# Global config manager instance
config_manager = ConfigManager()

def get_config() -> ConfigManager:
    """Get the global configuration manager"""
    return config_manager

if __name__ == "__main__":
    # Create a configuration template
    config_manager.save_config_template()