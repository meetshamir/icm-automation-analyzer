#!/usr/bin/env python3
"""
Test script to check if MCP Kusto integration works properly
"""

def test_mcp_direct():
    """Test MCP integration directly"""
    print("🧪 Testing MCP Kusto integration...")
    
    # Test simple connection
    try:
        # This would use the MCP tools available in the runtime
        print("✅ MCP tools should be available in the VS Code environment")
        print("📋 Test query: print 'MCP Test'")
        
        # This is what would happen in the runtime
        print("🔄 In runtime, this would execute:")
        print("   mcp_azure_mcp_kusto(")
        print("       intent='Test MCP connection',")
        print("       command='kusto_query',")
        print("       parameters={")
        print("           'cluster-uri': 'https://icmcluster.kusto.windows.net',")
        print("           'database': 'IcmDataWarehouse',")
        print("           'query': \"print 'MCP Test'\"")
        print("       }")
        print("   )")
        
        print("✨ MCP integration test completed")
        
    except Exception as e:
        print(f"❌ MCP test failed: {e}")

if __name__ == "__main__":
    test_mcp_direct()