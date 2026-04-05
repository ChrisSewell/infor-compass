"""
JDBC connector for Infor Data Fabric.

This module provides JDBC-based connection to Infor Data Fabric using the
Infor Compass JDBC driver and ION API credentials.

The module configures JVM arguments via JAVA_TOOL_OPTIONS to enable native access
and eliminate Java restricted method warnings when using JPype/JayDeBeApi with modern Java versions.

SLF4J logging warnings are automatically suppressed during connection for clean output
while preserving any actual error messages that may occur.
"""

import jaydebeapi
import logging
import os
import sys
import contextlib
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path

from utils.config import get_config
from utils.logger import get_logger


@contextlib.contextmanager
def suppress_jvm_output():
    """Context manager to suppress JVM console output during JDBC connection."""
    # Save original file descriptors
    original_stdout_fd = os.dup(sys.stdout.fileno())
    original_stderr_fd = os.dup(sys.stderr.fileno())
    
    try:
        # Open null device (NUL on Windows, /dev/null on Unix)
        devnull = open(os.devnull, 'w')
        
        # Redirect stdout and stderr to null
        os.dup2(devnull.fileno(), sys.stdout.fileno())
        os.dup2(devnull.fileno(), sys.stderr.fileno())
        
        yield
        
    finally:
        # Restore original stdout and stderr
        os.dup2(original_stdout_fd, sys.stdout.fileno())
        os.dup2(original_stderr_fd, sys.stderr.fileno())
        
        # Close file descriptors
        os.close(original_stdout_fd)
        os.close(original_stderr_fd)
        devnull.close()


class InforDataFabricJDBC:
    """JDBC connector for Infor Data Fabric."""
    
    def __init__(self):
        """Initialize the JDBC connector."""
        self.logger = get_logger(__name__)
        self.config = get_config("jdbc")
        self.connection = None
        self.cursor = None
        
        # Validate configuration
        self._validate_config()
        
        self.logger.info("InforDataFabricJDBC initialized")
    
    def _validate_config(self):
        """Validate that all required configuration is present."""
        required_fields = ['jdbc_driver_class', 'jdbc_url', 'driver_path', 'credential_path']
        missing_fields = [field for field in required_fields if not self.config.get(field)]
        
        if missing_fields:
            raise ValueError(f"Missing required JDBC configuration: {missing_fields}")
        
        # Check if driver JAR exists
        if not self.config['driver_path'] or not Path(self.config['driver_path']).exists():
            raise FileNotFoundError(f"JDBC driver not found: {self.config.get('driver_path')}")
        
        # Check if credential directory exists
        if not Path(self.config['credential_path']).exists():
            raise FileNotFoundError(f"Credential directory not found: {self.config['credential_path']}")
        
        self.logger.info("Configuration validated successfully")
    
    def _configure_jvm_args(self):
        """Configure JVM arguments to avoid restricted method warnings."""
        try:
            # Set JVM arguments as environment variable for jpype
            # This allows JayDeBeApi to use these arguments when it starts the JVM
            
            # Configure JVM arguments to enable native access and avoid restricted method warnings
            jvm_args = ('--enable-native-access=ALL-UNNAMED '
                       '-Dfile.encoding=UTF-8')
            
            self.logger.info("Configuring JVM arguments for native access")
            self.logger.debug(f"JVM arguments: {jvm_args}")
            
            # Set environment variable that jpype will use
            os.environ['JAVA_TOOL_OPTIONS'] = jvm_args
            
            self.logger.info("JVM arguments configured via JAVA_TOOL_OPTIONS")
            
        except Exception as e:
            # If JVM configuration fails, log the error but continue
            self.logger.warning(f"Failed to configure JVM arguments: {e}")
            self.logger.info("Proceeding without JVM argument configuration")
    
    def connect(self) -> bool:
        """
        Establish a JDBC connection to Infor Data Fabric.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.logger.info("Attempting to connect to Infor Data Fabric via JDBC")
            self.logger.debug(f"JDBC URL: {self.config['jdbc_url']}")
            self.logger.debug(f"Driver path: {self.config['driver_path']}")
            self.logger.debug(f"Credential path: {self.config['credential_path']}")
            
            # Configure JVM arguments before establishing connection
            self._configure_jvm_args()
            
            # The JDBC driver reads credentials from the .ionapi file
            # We pass empty username/password and the driver handles authentication
            # The driver expects the .ionapi file to be in the same directory as the JAR
            driver_dir = str(Path(self.config['driver_path']).parent)
            
            # Suppress JVM console output during connection to hide cosmetic warnings
            with suppress_jvm_output():
                self.connection = jaydebeapi.connect(
                    self.config['jdbc_driver_class'],
                    self.config['jdbc_url'],
                    {"user": "", "password": ""},  # Driver reads from .ionapi file
                    self.config['driver_path'],
                    driver_dir  # Pass driver directory, not credentials directory
                )
            
            self.logger.info("JDBC connection established successfully")
            return True
            
        except Exception as e:
            error_msg = str(e)
            if "No JVM shared library file" in error_msg or "jvm.dll" in error_msg:
                self.logger.error(
                    "Failed to establish JDBC connection: Java is not installed or JAVA_HOME is not set. "
                    "Please install Java JDK 11 or higher. See docs/SETUP_GUIDE.md for instructions."
                )
                print("\n" + "="*60)
                print("ERROR: Java is required but not found!")
                print("="*60)
                print("\nTo use the JDBC driver, you need to:")
                print("1. Install Java JDK 11 or higher")
                print("2. Set JAVA_HOME environment variable")
                print("\nQuick fix:")
                print("- Visit https://adoptium.net/")
                print("- Download and install OpenJDK 11 or 17")
                print("- Make sure to check 'Add to PATH' and 'Set JAVA_HOME' during installation")
                print("\nFor detailed instructions, see: docs/SETUP_GUIDE.md")
                print("="*60 + "\n")
            else:
                self.logger.error(f"Failed to establish JDBC connection: {e}", exc_info=True)
            self.connection = None
            return False
    
    def is_connected(self) -> bool:
        """Check if connection is active."""
        return self.connection is not None
    
    def execute_query(self, sql: str, params: Optional[List] = None) -> Tuple[List[str], List[Tuple]]:
        """
        Execute a SQL query and return results.
        
        Args:
            sql: SQL query to execute
            params: Optional query parameters
            
        Returns:
            Tuple of (column_names, rows)
            
        Raises:
            RuntimeError: If not connected
            Exception: If query execution fails
        """
        if not self.is_connected():
            raise RuntimeError("Not connected to database. Call connect() first.")
        
        try:
            self.logger.info("Executing SQL query")
            self.logger.debug(f"Query: {sql[:200]}...")  # Log first 200 chars
            
            if self.cursor:
                self.cursor.close()
            
            self.cursor = self.connection.cursor()
            
            if params:
                self.cursor.execute(sql, params)
            else:
                self.cursor.execute(sql)
            
            # Get column names
            columns = [desc[0] for desc in self.cursor.description] if self.cursor.description else []
            
            # Fetch all results
            rows = self.cursor.fetchall()
            
            self.logger.info(f"Query executed successfully. Returned {len(rows)} rows")
            
            return columns, rows
            
        except Exception as e:
            self.logger.error(f"Query execution failed: {e}", exc_info=True)
            raise
    
    def execute_query_to_dict(self, sql: str, params: Optional[List] = None) -> List[Dict[str, Any]]:
        """
        Execute a SQL query and return results as list of dictionaries.
        
        Args:
            sql: SQL query to execute
            params: Optional query parameters
            
        Returns:
            List of dictionaries representing rows
        """
        columns, rows = self.execute_query(sql, params)
        
        # Convert to list of dictionaries
        results = []
        for row in rows:
            results.append(dict(zip(columns, row)))
        
        return results
    
    def test_connection(self) -> bool:
        """
        Test the connection with a simple query.
        
        Returns:
            True if test successful, False otherwise
        """
        try:
            if not self.is_connected():
                self.logger.warning("Not connected. Attempting to connect...")
                if not self.connect():
                    return False
            
            # Simple test query
            test_sql = "SELECT 1 as test_value"
            columns, rows = self.execute_query(test_sql)
            
            if rows and rows[0][0] == 1:
                self.logger.info("Connection test successful")
                return True
            else:
                self.logger.error("Connection test failed - unexpected result")
                return False
                
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}", exc_info=True)
            return False
    
    def list_schemas(self, limit: int = 10) -> List[str]:
        """
        List available schemas in the Data Fabric.
        
        Args:
            limit: Maximum number of schemas to return
            
        Returns:
            List of schema names
        """
        sql = f"""
        SELECT DISTINCT SCHEMA_NAME 
        FROM INFORMATION_SCHEMA.TABLES 
        ORDER BY SCHEMA_NAME
        LIMIT {limit}
        """
        
        try:
            columns, rows = self.execute_query(sql)
            return [row[0] for row in rows]
        except Exception as e:
            self.logger.error(f"Failed to list schemas: {e}")
            return []
    
    def list_tables(self, schema: Optional[str] = None, limit: int = 20) -> List[Dict[str, str]]:
        """
        List available tables, optionally filtered by schema.
        
        Args:
            schema: Schema name to filter by (optional)
            limit: Maximum number of tables to return
            
        Returns:
            List of dictionaries with schema_name and table_name
        """
        if schema:
            sql = f"""
            SELECT SCHEMA_NAME, TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE SCHEMA_NAME = '{schema}'
            ORDER BY TABLE_NAME
            LIMIT {limit}
            """
        else:
            sql = f"""
            SELECT SCHEMA_NAME, TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            ORDER BY SCHEMA_NAME, TABLE_NAME
            LIMIT {limit}
            """
        
        try:
            return self.execute_query_to_dict(sql)
        except Exception as e:
            self.logger.error(f"Failed to list tables: {e}")
            return []
    
    def close(self):
        """Close the database connection and clean up resources."""
        try:
            if self.cursor:
                self.cursor.close()
                self.cursor = None
                
            if self.connection:
                self.connection.close()
                self.connection = None
                
            self.logger.info("Connection closed successfully")
            
        except Exception as e:
            self.logger.error(f"Error closing connection: {e}")
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def __del__(self):
        """Destructor to ensure connection is closed."""
        self.close() 