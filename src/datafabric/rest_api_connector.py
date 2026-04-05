"""
REST API connector for Infor Data Fabric.

This module provides:
- OAuth authentication
- Job submission and status polling
- Result retrieval and processing
- Error handling and retry mechanisms
"""

import requests
from base64 import b64encode
from time import sleep
from typing import Any, Dict
from utils.config import get_config
from utils.logger import get_logger


class InforDataFabricAPI:
    """Handles REST API interactions with Infor Data Fabric."""
    
    def __init__(self):
        """
        Initialize the API connector with required credentials and URLs.
        """
        self.config = get_config("rest")
        self.logger = get_logger(__name__)
        self.access_token = None
    
    def authenticate(self) -> bool:
        """
        Authenticate using Data Fabric API method.

        Returns:
            True if authentication is successful, else False
        """
        # Try Data Fabric direct authentication first
        auth_endpoints = [
            # Data Fabric OAuth endpoint
            f"{self.config['base_url']}/oauth/token",
            # Data Fabric auth endpoint 
            f"{self.config['base_url']}/auth/token",
            # ION API OAuth endpoint
            f"{self.config['auth_url']}token.oauth2"
        ]
        
        for auth_url in auth_endpoints:
            self.logger.debug(f"Trying authentication endpoint: {auth_url}")
            
            # Try client_credentials grant first
            if self._try_client_credentials_auth(auth_url):
                return True
            
            # Try password grant with client credentials
            if self._try_password_grant_auth(auth_url):
                return True
        
        self.logger.log_authentication("DataFabric_API", success=False)
        self.logger.error("All Data Fabric authentication methods failed")
        return False
    
    def _try_client_credentials_auth(self, auth_url: str) -> bool:
        """Try client credentials OAuth flow."""
        try:
            auth_pair = f"{self.config['client_id']}:{self.config['client_secret']}"
            encoded_auth = b64encode(auth_pair.encode()).decode()
            
            response = requests.post(auth_url, headers={
                "Authorization": f"Basic {encoded_auth}",
                "Content-Type": "application/x-www-form-urlencoded"
            }, data={
                "grant_type": "client_credentials"
            }, timeout=30)
            
            if response.ok:
                token_data = response.json()
                self.access_token = token_data.get('access_token')
                if self.access_token:
                    self.logger.log_authentication("client_credentials", success=True)
                    self.logger.info(f"Client credentials authentication successful with {auth_url}")
                    return True
            
            self.logger.warning(f"Client credentials failed for {auth_url}: {response.status_code} - {response.text}")
            return False
            
        except Exception as e:
            self.logger.debug(f"Exception in client credentials auth for {auth_url}: {str(e)}")
            return False
    
    def _try_password_grant_auth(self, auth_url: str) -> bool:
        """Try password grant OAuth flow."""
        try:
            # Method 1: Username/password in body with client_id/secret
            data = {
                "grant_type": "password",
                "client_id": self.config['client_id'],
                "client_secret": self.config['client_secret'],
                "username": self.config['client_id'],
                "password": self.config['client_secret']
            }
            
            response = requests.post(auth_url, headers={
                "Content-Type": "application/x-www-form-urlencoded"
            }, data=data, timeout=30)
            
            if response.ok:
                token_data = response.json()
                self.access_token = token_data.get('access_token')
                if self.access_token:
                    self.logger.log_authentication("password_grant", success=True)
                    self.logger.info(f"Password grant authentication successful with {auth_url}")
                    return True
            
            self.logger.warning(f"Password grant failed for {auth_url}: {response.status_code} - {response.text}")
            return False
            
        except Exception as e:
            self.logger.debug(f"Exception in password grant auth for {auth_url}: {str(e)}")
            return False

    def submit_query(self, sql: str) -> str:
        """
        Submit a SQL query to the Infor Data Fabric.

        Args:
            sql: SQL query to execute

        Returns:
            Job ID if query submission is successful
        """
        url = f"{self.config['base_url']}/jobs"
        response = requests.post(url, json={"sqlText": sql}, headers={
            "Authorization": f"Bearer {self.access_token}"
        })

        if response.ok:
            job_id = response.json().get("id")
            self.logger.info(f"Query submitted successfully with Job ID: {job_id}")
            return job_id

        self.logger.error("Failed to submit query.", sql=sql, error=response.text)
        return ""

    def check_query_status(self, job_id: str) -> str:
        """
        Check the status of a submitted query job.

        Args:
            job_id: Job ID to check the status for

        Returns:
            Current status of the job
        """
        url = f"{self.config['base_url']}/jobs/{job_id}/status"
        response = requests.get(url, headers={
            "Authorization": f"Bearer {self.access_token}"
        })

        if response.ok:
            status = response.json().get("status")
            self.logger.info(f"Checked job status: {status}", job_id=job_id)
            return status

        self.logger.error("Failed to check job status.", job_id=job_id, error=response.text)
        return "ERROR"

    def get_query_results(self, job_id: str) -> Any:
        """
        Retrieve results for a completed query job.

        Args:
            job_id: Job ID to retrieve results for

        Returns:
            Query results
        """
        url = f"{self.config['base_url']}/jobs/{job_id}/result"
        response = requests.get(url, headers={
            "Authorization": f"Bearer {self.access_token}"
        })

        if response.ok:
            results = response.json()
            self.logger.info(f"Query results retrieved for Job ID: {job_id}")
            return results

        self.logger.error("Failed to retrieve query results.", job_id=job_id, error=response.text)
        return None

    def execute_full_query(self, sql: str, poll_interval: int = 5) -> Any:
        """
        Execute a full query using the REST API and return results.

        Args:
            sql: SQL query to execute
            poll_interval: Time to wait between status checks

        Returns:
            Query results if successful, else None
        """
        self.logger.log_query_start(sql[:8], sql)
        if not self.authenticate():
            self.logger.error("Authentication failed, cannot execute query.")
            return None
        job_id = self.submit_query(sql)

        if not job_id:
            self.logger.error("Failed to submit query.")
            return None

        while True:
            status = self.check_query_status(job_id)
            if status == "COMPLETED":
                return self.get_query_results(job_id)
            elif status == "FAILED":
                self.logger.error("Query failed during execution.", job_id=job_id)
                return None
            self.logger.info(f"Query status: {status}. Waiting...")
            sleep(poll_interval)
