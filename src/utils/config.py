"""
Configuration management for Infor Data Fabric connections.

This module handles:
- Loading ION API credentials from .ionapi files
- Environment variable management
- Connection parameter validation
- Security best practices for credential handling
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional, Any
from dotenv import load_dotenv


class ConfigManager:
    """Manages configuration and credentials for Infor Data Fabric connections."""
    
    def __init__(self, project_root: Optional[str] = None):
        """
        Initialize configuration manager.
        
        Args:
            project_root: Path to project root directory. If None, auto-detects.
        """
        self.project_root = Path(project_root) if project_root else self._find_project_root()
        self.credentials_dir = self.project_root / "credentials"
        self.drivers_dir = self.project_root / "drivers"
        
        # Load environment variables
        load_dotenv(self.project_root / ".env")
        
        # Cache for loaded credentials
        self._credential_cache: Dict[str, Dict[str, Any]] = {}
    
    def _find_project_root(self) -> Path:
        """Find the project root directory by looking for key files."""
        current = Path(__file__).parent
        while current != current.parent:
            if (current / "requirements.txt").exists():
                return current
            current = current.parent
        return Path.cwd()
    
    def load_ionapi_credentials(self, filename: Optional[str] = None) -> Dict[str, Any]:
        """
        Load credentials from an .ionapi file.
        
        Args:
            filename: Name of the .ionapi file. If None, uses the first found.
            
        Returns:
            Dictionary containing ION API credentials
            
        Raises:
            FileNotFoundError: If credential file not found
            ValueError: If credential file is invalid
        """
        if filename is None:
            # Find the first .ionapi file
            ionapi_files = list(self.credentials_dir.glob("*.ionapi"))
            if not ionapi_files:
                raise FileNotFoundError(f"No .ionapi files found in {self.credentials_dir}")
            filename = ionapi_files[0].name
        
        # Check cache first
        if filename in self._credential_cache:
            return self._credential_cache[filename]
        
        credential_path = self.credentials_dir / filename
        if not credential_path.exists():
            raise FileNotFoundError(f"Credential file not found: {credential_path}")
        
        try:
            with open(credential_path, 'r', encoding='utf-8') as f:
                credentials = json.load(f)
            
            # Validate required fields
            required_fields = ['ti', 'cn', 'ci', 'cs', 'iu', 'pu']
            missing_fields = [field for field in required_fields if field not in credentials]
            if missing_fields:
                raise ValueError(f"Missing required fields in credential file: {missing_fields}")
            
            # Cache the credentials
            self._credential_cache[filename] = credentials
            return credentials
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in credential file: {e}")
    
    def get_connection_config(self, connection_type: str = "rest") -> Dict[str, Any]:
        """
        Get connection configuration for specified type.
        
        Args:
            connection_type: Type of connection ('rest' or 'jdbc')
            
        Returns:
            Dictionary containing connection configuration
        """
        credentials = self.load_ionapi_credentials()
        
        config = {
            'tenant_id': credentials['ti'],
            'client_id': credentials['ci'],
            'client_secret': credentials['cs'],
            'base_url': credentials['iu'],
            'auth_url': credentials['pu'],
            'connection_name': credentials['cn']
        }
        
        if connection_type == "jdbc":
            # Add JDBC-specific configuration
            config.update({
                'jdbc_driver_class': 'com.infor.idl.jdbc.Driver',
                'jdbc_url': f"jdbc:infordatalake://{credentials['ti']}:.",
                'driver_path': self._find_jdbc_driver(),
                'credential_path': str(self.credentials_dir)
            })
        
        # Add environment overrides
        config.update(self._get_env_overrides())
        
        return config
    
    def _find_jdbc_driver(self) -> Optional[str]:
        """Find JDBC driver JAR file in drivers directory."""
        if not self.drivers_dir.exists():
            return None
        
        # Look for JAR files in root and subdirectories
        jar_files = list(self.drivers_dir.glob("*.jar"))
        if not jar_files:
            jar_files = list(self.drivers_dir.glob("**/*.jar"))
        
        if jar_files:
            return str(jar_files[0])
        return None
    
    def _get_env_overrides(self) -> Dict[str, Any]:
        """Get configuration overrides from environment variables."""
        overrides = {}
        
        # Environment variable mappings
        env_mappings = {
            'INFOR_TENANT_ID': 'tenant_id',
            'INFOR_CLIENT_ID': 'client_id',
            'INFOR_CLIENT_SECRET': 'client_secret',
            'INFOR_BASE_URL': 'base_url',
            'INFOR_AUTH_URL': 'auth_url',
            'INFOR_CONNECTION_TIMEOUT': 'connection_timeout',
            'INFOR_QUERY_TIMEOUT': 'query_timeout'
        }
        
        for env_var, config_key in env_mappings.items():
            value = os.getenv(env_var)
            if value:
                # Convert numeric values
                if config_key.endswith('_timeout'):
                    try:
                        value = int(value)
                    except ValueError:
                        pass
                overrides[config_key] = value
        
        return overrides
    
    def validate_configuration(self, config: Dict[str, Any]) -> bool:
        """
        Validate configuration parameters.
        
        Args:
            config: Configuration dictionary to validate
            
        Returns:
            True if configuration is valid
            
        Raises:
            ValueError: If configuration is invalid
        """
        required_fields = ['tenant_id', 'client_id', 'client_secret', 'base_url']
        missing_fields = [field for field in required_fields if not config.get(field)]
        
        if missing_fields:
            raise ValueError(f"Missing required configuration fields: {missing_fields}")
        
        # Validate URLs
        if not config['base_url'].startswith(('http://', 'https://')):
            raise ValueError("base_url must be a valid HTTP/HTTPS URL")
        
        return True
    
    def get_credential_file_path(self, filename: Optional[str] = None) -> str:
        """
        Get the full path to a credential file.
        
        Args:
            filename: Name of the credential file
            
        Returns:
            Full path to the credential file
        """
        if filename is None:
            ionapi_files = list(self.credentials_dir.glob("*.ionapi"))
            if not ionapi_files:
                raise FileNotFoundError(f"No .ionapi files found in {self.credentials_dir}")
            return str(ionapi_files[0])
        
        return str(self.credentials_dir / filename)


# Global configuration instance
config_manager = ConfigManager()


def get_config(connection_type: str = "rest") -> Dict[str, Any]:
    """
    Convenience function to get configuration.
    
    Args:
        connection_type: Type of connection ('rest' or 'jdbc')
        
    Returns:
        Configuration dictionary
    """
    return config_manager.get_connection_config(connection_type)
