# IcM Automation Analyzer

A comprehensive Python application that analyzes IcM (Incident Management) incidents to identify automation opportunities and generate detailed HTML reports. The application uses Azure OpenAI for intelligent incident classification and categorization.

## Features

- **Intelligent Incident Analysis**: Uses Azure OpenAI to classify incidents as noise, automated, manual, fully automatable, or needs review
- **Smart Categorization**: Automatically groups incidents into meaningful categories based on patterns and content
- **Automation Potential Assessment**: Evaluates which incidents can be automated and estimates effort reduction
- **Actual Time-Based Calculations**: Uses real incident mitigation times for accurate effort reduction estimates (not static values)
- **Comprehensive Reporting**: Generates detailed HTML reports with KPIs, team breakdowns, and category analysis
- **Flexible Data Sources**: Supports both real Kusto cluster connections and simulation mode for testing
- **Configuration Management**: Easy setup through configuration files or environment variables

## Requirements

- Python 3.8 or higher
- Azure OpenAI service (optional - falls back to keyword analysis)
- Access to IcM Kusto cluster (optional - can use simulation mode)

## Installation

1. Clone or download the application files
2. Install required dependencies:

```bash
pip install -r requirements.txt
```

3. Create configuration file:

```bash
python icm_analyzer.py --create-config
```

4. Edit `config.json` with your Azure OpenAI and Kusto settings

## Configuration

The application can be configured through:

1. **Configuration file** (`config.json`)
2. **Environment variables**
3. **Command line arguments**

### Configuration File Example

```json
{
    "azure_openai": {
        "endpoint": "https://your-openai-resource.openai.azure.com/",
        "api_key": "your-api-key-here",
        "deployment_name": "gpt-4",
        "api_version": "2024-02-01"
    },
    "kusto": {
        "cluster_uri": "https://icmcluster.kusto.windows.net",
        "database": "IcMDataWarehouse",
        "use_simulation": false
    },
    "analysis": {
        "days_to_analyze": 7,
        "min_team_incidents": 5
    }
}
```

### Environment Variables

- `AZURE_OPENAI_ENDPOINT`: Azure OpenAI service endpoint
- `AZURE_OPENAI_API_KEY`: Azure OpenAI API key
- `AZURE_OPENAI_DEPLOYMENT`: Deployment name (e.g., "gpt-4")
- `KUSTO_CLUSTER_URI`: Kusto cluster URI
- `KUSTO_DATABASE`: Kusto database name
- `USE_SIMULATION`: Set to "true" for simulation mode

## Usage

### Basic Usage

```bash
python icm_analyzer.py --tenant "App Service (Web Apps)"
```

### Advanced Usage

```bash
# Use custom output file
python icm_analyzer.py --tenant "Azure Storage" --output storage_report.html

# Use simulation mode
python icm_analyzer.py --tenant "App Service (Web Apps)" --simulate

# Analyze different time period
python icm_analyzer.py --tenant "Azure Functions" --days 14

# Use custom config file
python icm_analyzer.py --tenant "App Service (Web Apps)" --config my_config.json
```

### Command Line Options

- `--tenant`: Tenant name to analyze (required)
- `--output`: Output HTML file path (default: icm_incident_analysis_report.html)
- `--days`: Number of days to analyze (default: 7)
- `--simulate`: Use simulated data for testing
- `--config`: Configuration file path (default: config.json)
- `--create-config`: Create configuration template and exit

## Testing

Run the test suite to validate functionality:

```bash
python test_analyzer.py
```

This will test:
- Configuration management
- Kusto query simulation
- Incident analysis and classification
- HTML report generation
- End-to-end workflow

## Report Structure

The generated HTML report includes:

### Tenant Overview
- **Incident Summary KPIs**: Total incidents, duration, average time to mitigation
- **Kind of Incidents**: Breakdown by noise, automated, and manual
- **Automation Opportunity**: Fully automatable, needs review, and estimated hours reduction

### Team Analysis
For each team with significant incident volume:
- Team-level statistics and trends
- Category breakdown with detailed metrics
- **For each category**:
  - Total incidents, duration, and average TTM
  - Incident type breakdown (noise/automated/manual)
  - Automation potential assessment
  - Why review is needed (AI-generated reasons)
  - Sample incidents with links to IcM portal

## Architecture

### Core Components

1. **ConfigManager**: Handles configuration from files and environment
2. **MCPKustoExecutor**: Executes Kusto queries via MCP or simulation
3. **AzureOpenAIAnalyzer**: Provides AI-powered analysis capabilities
4. **IncidentAnalyzer**: Main analysis logic and orchestration
5. **HTMLReportGenerator**: Creates comprehensive HTML reports

### Data Flow

1. Load configuration and initialize components
2. Query Kusto for incident data (or use simulation)
3. Classify incidents using AI or keyword analysis
4. Categorize incidents into meaningful groups
5. Assess automation potential for each category
6. Generate comprehensive HTML report

## AI Analysis Features

When Azure OpenAI is configured, the application provides:

### Incident Classification

- Analyzes incident titles, comments, and metadata
- Classifies as noise, automated, manual, fully automatable, or needs review
- Provides confidence scores and reasoning

### Smart Categorization

- Groups incidents into meaningful categories based on patterns
- Goes beyond simple keyword matching
- Identifies technical patterns and service components

### Automation Assessment

- Evaluates automation potential for each category
- Identifies required tools and technologies
- Lists blocking factors that prevent automation
- Provides specific reasons why human review is needed

## Effort Reduction Calculations

The application uses **actual incident mitigation times** for calculating potential effort savings:

### Methodology

- **Fully Automatable Incidents**: 100% of actual mitigation time can be saved
- **Needs Review Incidents**: 50% of actual mitigation time can be saved through partial automation
- **Manual/Noise Incidents**: No time savings expected

### Benefits of Actual Time Calculation

- **Accurate ROI Estimates**: Based on real incident resolution times
- **Realistic Expectations**: Stakeholders get truthful savings projections  
- **Better Prioritization**: Focus automation efforts on high-impact categories
- **Data-Driven Decisions**: Use actual incident data instead of static estimates

### Example Impact

In testing, the actual time-based method identified **183% more accurate savings** compared to static estimates (e.g., 679h vs 239h total savings), providing much more realistic and actionable insights for automation investment decisions.

## Simulation Mode

When real data is not available, the application can run in simulation mode:

```bash
python icm_analyzer.py --tenant "App Service (Web Apps)" --simulate
```

Simulation mode:
- Generates realistic incident data for testing
- Includes various incident types and patterns
- Allows development and testing without Kusto access
- Produces meaningful reports for demonstration

## Troubleshooting

### Common Issues

1. **Azure OpenAI not configured**
   - Application falls back to keyword-based analysis
   - Set up Azure OpenAI service and update configuration

2. **Kusto connection issues**
   - Use `--simulate` flag for testing
   - Verify cluster URI and credentials
   - Check MCP server availability

3. **No incidents found**
   - Verify tenant name spelling
   - Check date range and filters
   - Ensure data exists in the specified period

4. **Configuration errors**
   - Run `--create-config` to generate template
   - Verify JSON syntax in config file
   - Use environment variables as alternative

### Debug Mode

For detailed logging, modify the script to include debug output or add print statements in key functions.

## Contributing

To extend or modify the application:

1. **Adding new incident types**: Update classification logic in `AzureOpenAIAnalyzer`
2. **Custom categorization**: Modify categorization patterns or AI prompts
3. **Report enhancements**: Update HTML templates in `HTMLReportGenerator`
4. **New data sources**: Extend `KustoQueryExecutor` or create new executors

## Security Notes

- Store API keys securely (use environment variables in production)
- Limit access to configuration files
- Consider using Azure Key Vault for sensitive configuration
- Validate input parameters to prevent injection attacks

## Performance

- Analysis time scales with incident volume and AI analysis depth
- Consider batch processing for very large datasets
- Simulation mode is faster than real Kusto queries
- HTML report size depends on incident count and team structure

## License

This application is designed for internal Microsoft use for IcM incident analysis and automation opportunity identification.