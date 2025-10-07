#!/usr/bin/env python3
"""
Azure Kusto SDK Executor for IcM Automation Analyzer

This module provides direct Kusto integration using the Azure Kusto SDK
instead of relying on MCP tools. Uses Azure credential authentication.
"""

import json
from typing import Dict, Any, Optional, List
from azure.kusto.data import KustoClient, KustoConnectionStringBuilder
from azure.identity import (
    AzureCliCredential, 
    ManagedIdentityCredential, 
    EnvironmentCredential, 
    InteractiveBrowserCredential
)
from azure.kusto.data.exceptions import KustoServiceError
from azure.identity import DefaultAzureCredential, InteractiveBrowserCredential, AzureCliCredential

class KustoSDKExecutor:
    """Direct Kusto executor using Azure Kusto SDK with credential authentication"""
    
    def __init__(self, cluster_uri: str = "https://icmcluster.kusto.windows.net", 
                 database: str = "IcMDataWarehouse"):
        self.cluster_uri = cluster_uri
        self.database = database
        self.client = None
        self._connection_verified = False
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Kusto client with Azure credential authentication"""
        try:
            print(f"Initializing Kusto SDK client for {self.cluster_uri}")
            
            # Try Azure Identity SDK credentials in order of preference
            auth_methods = [
                ("Azure CLI Credential", self._try_azure_cli_credential),
                ("Managed Identity Credential", self._try_managed_identity_credential),
                ("Environment Credential", self._try_environment_credential),
                ("Interactive Browser Credential", self._try_interactive_credential),
                ("Legacy Device Code", self._try_legacy_device_code)
            ]
            
            for auth_name, auth_method in auth_methods:
                try:
                    print(f"🔑 Attempting {auth_name}...")
                    
                    kcsb = auth_method()
                    if kcsb:
                        # Create the client
                        print(f"🔗 Creating Kusto client with {auth_name}...")
                        self.client = KustoClient(kcsb)
                        
                        # Test the connection with a simple query
                        print(f"🧪 Testing connection with {auth_name}...")
                        test_result = self.client.execute(self.database, "print 'Connection test'")
                        print(f"🎉 Successfully connected to Kusto using {auth_name}")
                        self._connection_verified = True
                        return  # Success - stop trying other methods
                    else:
                        print(f"⚠️ {auth_name} returned no connection string")
                    
                except Exception as e:
                    print(f"❌ {auth_name} failed: {e}")
                    # Continue to next method
                    self.client = None
                    continue
            
            print("❌ All authentication methods failed")
            print("⚠️  Falling back to simulation mode")
            self.client = None
                
        except Exception as e:
            print(f"Failed to initialize Kusto SDK client: {e}")
            print("⚠️  Falling back to simulation mode")
            self.client = None
    
    def _try_azure_cli_credential(self):
        """Try Azure CLI credential authentication"""
        try:
            from azure.identity import AzureCliCredential
            credential = AzureCliCredential()
            # Test the credential first
            token = credential.get_token("https://kusto.kusto.windows.net/.default")
            print(f"✅ Azure CLI credential validated - token expires: {token.expires_on}")
            
            # Try different connection string methods based on available SDK version
            try:
                # Method 1: Try with_aad_token_credential (newer SDK versions)
                kcsb = KustoConnectionStringBuilder.with_aad_token_credential(
                    connection_string=self.cluster_uri,
                    credential=credential
                )
                print("✅ Using with_aad_token_credential method")
                return kcsb
            except AttributeError:
                # Method 2: Fallback to manual token method
                print("⚠️ with_aad_token_credential not available, using access token")
                kcsb = KustoConnectionStringBuilder.with_aad_application_token_authentication(
                    connection_string=self.cluster_uri,
                    application_token=token.token
                )
                return kcsb
        except Exception as e:
            print(f"Azure CLI credential error: {e}")
            return None
    
    def _try_managed_identity_credential(self):
        """Try Managed Identity credential authentication"""
        try:
            from azure.identity import ManagedIdentityCredential
            credential = ManagedIdentityCredential()
            # Test the credential
            token = credential.get_token("https://kusto.kusto.windows.net/.default")
            print(f"✅ Managed Identity credential validated")
            
            # Try different connection string methods
            try:
                kcsb = KustoConnectionStringBuilder.with_aad_token_credential(
                    connection_string=self.cluster_uri,
                    credential=credential
                )
                return kcsb
            except AttributeError:
                kcsb = KustoConnectionStringBuilder.with_aad_application_token_authentication(
                    connection_string=self.cluster_uri,
                    application_token=token.token
                )
                return kcsb
        except Exception as e:
            print(f"Managed Identity credential error: {e}")
            return None
    
    def _try_environment_credential(self):
        """Try Environment credential authentication (Service Principal)"""
        try:
            from azure.identity import EnvironmentCredential
            credential = EnvironmentCredential()
            # Test the credential
            token = credential.get_token("https://kusto.kusto.windows.net/.default")
            print(f"✅ Environment credential validated")
            
            # Try different connection string methods
            try:
                kcsb = KustoConnectionStringBuilder.with_aad_token_credential(
                    connection_string=self.cluster_uri,
                    credential=credential
                )
                return kcsb
            except AttributeError:
                kcsb = KustoConnectionStringBuilder.with_aad_application_token_authentication(
                    connection_string=self.cluster_uri,
                    application_token=token.token
                )
                return kcsb
        except Exception as e:
            print(f"Environment credential error: {e}")
            return None
    
    def _try_interactive_credential(self):
        """Try Interactive Browser credential authentication"""
        try:
            from azure.identity import InteractiveBrowserCredential
            credential = InteractiveBrowserCredential()
            # Test the credential
            token = credential.get_token("https://kusto.kusto.windows.net/.default")
            print(f"✅ Interactive Browser credential validated")
            
            # Try different connection string methods
            try:
                kcsb = KustoConnectionStringBuilder.with_aad_token_credential(
                    connection_string=self.cluster_uri,
                    credential=credential
                )
                return kcsb
            except AttributeError:
                kcsb = KustoConnectionStringBuilder.with_aad_application_token_authentication(
                    connection_string=self.cluster_uri,
                    application_token=token.token
                )
                return kcsb
        except Exception as e:
            print(f"Interactive Browser credential error: {e}")
            return None
    
    def _try_legacy_device_code(self):
        """Try legacy device code authentication (fallback)"""
        try:
            kcsb = KustoConnectionStringBuilder.with_aad_device_authentication(self.cluster_uri)
            return kcsb
        except Exception as e:
            print(f"Legacy device code error: {e}")
            return None
    
    def execute_query(self, query: str) -> Dict[str, Any]:
        """
        Execute a Kusto query using the Azure Kusto SDK
        """
        if not self.client:
            print("⚠️  Kusto SDK client not available, using simulation")
            return self._execute_simulated_query(query)
        
        try:
            print(f"Executing Kusto query on {self.cluster_uri}/{self.database}")
            print(f"Query:\n{query}")
            # Execute the query
            response = self.client.execute(self.database, query)
            
            # Convert response to our expected format
            results = []
            if response.primary_results:
                # Get the primary result table
                primary_table = response.primary_results[0]
                
                # Convert to list of dictionaries
                for row in primary_table:
                    row_dict = {}
                    for i, col_name in enumerate(primary_table.columns):
                        row_dict[col_name.column_name] = row[i]
                    results.append(row_dict)
            
            print(f"✅ Query executed successfully, returned {len(results)} rows")
            
            return {
                "results": results,
                "row_count": len(results),
                "execution_time": "N/A",  # Kusto SDK doesn't provide this easily
                "status": "success"
            }
            
        except KustoServiceError as e:
            print(f"❌ Kusto service error: {e}")
            return {
                "results": [],
                "row_count": 0,
                "error": str(e),
                "status": "error"
            }
            
        except Exception as e:
            print(f"❌ Query execution failed: {e}")
            print("⚠️  Falling back to simulation")
            return self._execute_simulated_query(query)
    
    def _execute_simulated_query(self, query: str) -> Dict[str, Any]:
        """Fallback to simulation when SDK is not available"""
        from mcp_kusto_executor import SimulatedKustoExecutor
        simulator = SimulatedKustoExecutor(self.cluster_uri, self.database)
        return simulator.execute_query(query)
    
    def test_connection(self) -> bool:
        """Test the connection to Kusto cluster"""
        if not self.client:
            print("❌ Kusto SDK client not initialized")
            return False
        
        try:
            test_query = "print 'Connection test'"
            result = self.execute_query(test_query)
            success = result.get("status") == "success"
            
            if success:
                print("✅ Kusto SDK connection verified successfully")
            else:
                print("❌ Kusto SDK connection test failed")
                
            self._connection_verified = success
            return success
            
        except Exception as e:
            print(f"❌ Connection test failed: {e}")
            self._connection_verified = False
            return False
    
    def is_connected(self) -> bool:
        """Check if connection has been verified"""
        return self._connection_verified and self.client is not None
    
    def get_query_schema(self, table_name: str) -> Dict[str, Any]:
        """Get the schema for a specific table"""
        if not self.client:
            return {"error": "Client not available"}
        
        try:
            schema_query = f"{table_name} | getschema"
            response = self.client.execute(self.database, schema_query)
            
            schema = []
            if response.primary_results:
                for row in response.primary_results[0]:
                    schema.append({
                        "column_name": row[0],
                        "column_type": row[1],
                        "column_ordinal": row[2] if len(row) > 2 else None
                    })
            
            return {
                "table_name": table_name,
                "schema": schema,
                "status": "success"
            }
            
        except Exception as e:
            print(f"Failed to get schema for {table_name}: {e}")
            return {"error": str(e), "status": "error"}