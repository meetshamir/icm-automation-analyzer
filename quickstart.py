#!/usr/bin/env python3
"""
Quick Start Guide for IcM Automation Analyzer

This script demonstrates the basic usage of the IcM Automation Analyzer
and helps users get started quickly.
"""

import os
import sys

def print_header():
    """Print welcome header"""
    print("=" * 60)
    print("      IcM Automation Analyzer - Quick Start Guide")
    print("=" * 60)
    print()

def check_setup():
    """Check if the application is properly set up"""
    print("🔍 Checking setup...")
    
    required_files = [
        "icm_analyzer.py",
        "mcp_kusto_executor.py", 
        "azure_openai_analyzer.py",
        "config.py"
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print(f"❌ Missing files: {', '.join(missing_files)}")
        return False
    
    print("✅ All required files found")
    return True

def setup_configuration():
    """Guide user through configuration setup"""
    print("\\n🔧 Configuration Setup...")
    
    if not os.path.exists("config.json"):
        print("📋 Creating configuration template...")
        os.system("python icm_analyzer.py --create-config")
        print("✅ Configuration template created as 'config.template.json'")
        print("💡 Copy this to 'config.json' and update with your Azure OpenAI settings")
        print("   Or set environment variables:")
        print("   - AZURE_OPENAI_ENDPOINT")
        print("   - AZURE_OPENAI_API_KEY") 
        print("   - AZURE_OPENAI_DEPLOYMENT")
    else:
        print("✅ Configuration file found: config.json")

def demonstrate_usage():
    """Show usage examples"""
    print("\\n🚀 Usage Examples:")
    print()
    
    examples = [
        {
            "description": "Basic analysis with simulation",
            "command": 'python icm_analyzer.py --tenant "App Service (Web Apps)" --simulate'
        },
        {
            "description": "Custom output file and time range",
            "command": 'python icm_analyzer.py --tenant "Azure Storage" --days 14 --output storage_report.html --simulate'
        },
        {
            "description": "Real data analysis (requires Kusto access)",
            "command": 'python icm_analyzer.py --tenant "App Service (Web Apps)"'
        },
        {
            "description": "Run test suite",
            "command": 'python test_analyzer.py'
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"{i}. {example['description']}:")
        print(f"   {example['command']}")
        print()

def run_sample_analysis():
    """Run a sample analysis"""
    print("🎯 Running Sample Analysis...")
    print("This will generate a sample report using simulated data...")
    print()
    
    command = 'python icm_analyzer.py --tenant "App Service (Web Apps)" --simulate --output quickstart_report.html'
    print(f"Executing: {command}")
    
    result = os.system(command)
    
    if result == 0:
        print("\\n✅ Sample analysis completed!")
        print("📊 Report generated: quickstart_report.html")
        print("🌐 Open the HTML file in your browser to view the report")
    else:
        print("\\n❌ Sample analysis failed")
        print("💡 Try running: python test_analyzer.py")

def show_next_steps():
    """Show next steps for users"""
    print("\\n📚 Next Steps:")
    print()
    print("1. 🔧 Configure Azure OpenAI (optional but recommended):")
    print("   - Set up Azure OpenAI service")
    print("   - Update config.json with endpoint and API key")
    print("   - This enables AI-powered incident analysis")
    print()
    print("2. 🔗 Connect to real Kusto cluster:")
    print("   - Configure MCP Azure tools")
    print("   - Update Kusto settings in config.json")
    print("   - Remove --simulate flag from commands")
    print()
    print("3. 📊 Customize reports:")
    print("   - Modify HTMLReportGenerator for custom styling")
    print("   - Add new KPIs or metrics")
    print("   - Integrate with other systems")
    print()
    print("4. 🧪 Advanced analysis:")
    print("   - Customize AI prompts in AzureOpenAIAnalyzer")
    print("   - Add new incident classification rules")
    print("   - Extend categorization logic")
    
def main():
    """Main quick start flow"""
    print_header()
    
    if not check_setup():
        print("\\n❌ Setup incomplete. Please ensure all files are present.")
        return 1
    
    setup_configuration()
    demonstrate_usage()
    
    # Ask user if they want to run sample analysis
    print("\\n❓ Would you like to run a sample analysis now? (y/N): ", end="")
    
    try:
        response = input().lower().strip()
        if response in ['y', 'yes']:
            run_sample_analysis()
    except (KeyboardInterrupt, EOFError):
        print("\\nSkipping sample analysis.")
    
    show_next_steps()
    
    print("\\n🎉 Quick start complete!")
    print("💡 For detailed documentation, see README.md")
    print("🐛 For issues or questions, check the troubleshooting section in README.md")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())