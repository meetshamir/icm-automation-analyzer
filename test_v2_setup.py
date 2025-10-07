#!/usr/bin/env python3
"""
Test script for IcM Automation Analyzer V2
Validates configuration and connectivity before running full analysis
"""

import sys
from config import get_config
from table_storage_repository import TableStorageIncidentRepository
from azure_openai_analyzer import AzureOpenAIAnalyzer

def test_configuration():
    """Test configuration loading"""
    print("🔧 Testing configuration...")
    try:
        config = get_config()
        print("  ✅ Config loaded successfully")
        
        openai_config = config.get_azure_openai_config()
        print(f"  ✅ Azure OpenAI endpoint: {openai_config.endpoint}")
        print(f"  ✅ Deployment: {openai_config.deployment_name}")
        return True
    except Exception as e:
        print(f"  ❌ Configuration error: {e}")
        return False

def test_table_storage():
    """Test Table Storage connectivity"""
    print("\n📊 Testing Table Storage connection...")
    try:
        repository = TableStorageIncidentRepository(
            account_url="https://icmsummarystorage.table.core.windows.net/",
            table_name="IcMAutomationAnalysis",
            enable_logging=False
        )
        print("  ✅ Table Storage client initialized")
        
        # Try to fetch 1 incident as a test
        print("  🔍 Attempting to fetch sample data...")
        incidents = repository.fetch_incidents(
            tenant_name="App Service (Web Apps)",
            limit=1
        )
        
        if incidents:
            print(f"  ✅ Successfully fetched {len(incidents)} sample incident")
            sample = incidents[0]
            print(f"     Sample Incident ID: {sample.get('IncidentId', 'N/A')}")
            print(f"     Title: {sample.get('Title', 'N/A')[:50]}...")
            return True
        else:
            print("  ⚠️  No incidents found (check tenant name or permissions)")
            return False
            
    except Exception as e:
        print(f"  ❌ Table Storage error: {e}")
        return False

def test_azure_openai():
    """Test Azure OpenAI connectivity"""
    print("\n🤖 Testing Azure OpenAI connection...")
    try:
        config = get_config()
        analyzer = AzureOpenAIAnalyzer(config.get_azure_openai_config())
        
        if not analyzer.is_available():
            print("  ⚠️  Azure OpenAI client not initialized")
            print("     The tool will use fallback categorization")
            return False
        
        print("  ✅ Azure OpenAI client initialized")
        
        # Test a simple completion
        print("  🔍 Testing API call...")
        response = analyzer.client.chat.completions.create(
            model=analyzer.config.deployment_name,
            messages=[
                {"role": "user", "content": "Say 'test successful' in 2 words"}
            ],
            max_tokens=10,
            temperature=0
        )
        
        result = response.choices[0].message.content
        print(f"  ✅ API call successful: {result}")
        return True
        
    except Exception as e:
        print(f"  ❌ Azure OpenAI error: {e}")
        print("     The tool will use fallback categorization")
        return False

def main():
    """Run all tests"""
    print("=" * 60)
    print("IcM Automation Analyzer V2 - Configuration Test")
    print("=" * 60)
    
    results = {
        'config': test_configuration(),
        'storage': test_table_storage(),
        'openai': test_azure_openai()
    }
    
    print("\n" + "=" * 60)
    print("Test Summary:")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test_name.upper()}: {status}")
    
    print("\n" + "=" * 60)
    
    if all(results.values()):
        print("✅ All tests passed! Ready to run the analyzer.")
        print("\nTry: python icm_analyzer_v2.py --tenant \"App Service (Web Apps)\" --limit 10")
        return 0
    elif results['config'] and results['storage']:
        print("⚠️  Basic functionality available (Azure OpenAI optional)")
        print("   The analyzer will work with fallback categorization")
        print("\nTry: python icm_analyzer_v2.py --tenant \"App Service (Web Apps)\" --limit 10")
        return 0
    else:
        print("❌ Critical tests failed. Please fix errors before running.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
