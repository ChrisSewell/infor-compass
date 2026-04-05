"""
Infor Data Fabric connection and query execution package.

This package provides:
- JDBC connections via JayDeBeApi
- REST API connections via HTTP requests
- Query execution and result processing
- Error handling and retry logic
"""

from .jdbc_connector import InforDataFabricJDBC

__all__ = ['InforDataFabricJDBC']

# Version information
__version__ = '1.0.0'
__author__ = 'Your Organization'
__description__ = 'infor-compass — Python CLI for Infor Data Fabric'
