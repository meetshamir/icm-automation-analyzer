"""
Query Azure Table Storage to find all manual incidents and compute average human effort
"""
import argparse
import logging
from datetime import datetime, timedelta
from table_storage_repository import TableStorageIncidentRepository
from config import get_config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main(days_filter=None):
    # Initialize repository
    repo = TableStorageIncidentRepository(
        account_url="https://icmsummarystorage.table.core.windows.net/",
        table_name="IcMAutomationAnalysis",
        enable_logging=True
    )
    
    # Build filter expression
    filter_expression = "WasManuallyHandled eq true"
    
    if days_filter:
        # Calculate the cutoff date (N days ago)
        cutoff_date = datetime.utcnow() - timedelta(days=days_filter)
        # Format for Azure Table Storage: yyyy-MM-ddTHH:mm:ss.fffffffZ
        cutoff_str = cutoff_date.strftime('%Y-%m-%dT%H:%M:%S.000Z')
        filter_expression += f" and Timestamp ge datetime'{cutoff_str}'"
        logger.info(f"Filtering incidents from the last {days_filter} days (since {cutoff_date.strftime('%Y-%m-%d')})")
    else:
        logger.info("Querying all manual incidents (no date filter)")
    
    # Query for manual incidents across all tenants
    logger.info(f"Filter expression: {filter_expression}")
    
    # We need to query by accessing the table client directly
    try:
        results = []
        
        pages = repo._table_client.query_entities(
            query_filter=filter_expression,
            results_per_page=1000
        ).by_page()
        
        for page in pages:
            for entity in page:
                results.append(repo._normalize_entity(entity))
        
        logger.info(f"Found {len(results)} manual incidents")
        manual_incidents = results
        
    except Exception as e:
        logger.error(f"Error querying table: {e}")
        return
    
    if not manual_incidents:
        logger.info("No manual incidents found.")
        return
    
    # Calculate statistics
    total_incidents = len(manual_incidents)
    total_effort = sum(inc.get('HumanEffortHours', 0) for inc in manual_incidents)
    avg_effort = total_effort / total_incidents if total_incidents > 0 else 0
    
    # Breakdown by AutomationPotential
    high_potential = [inc for inc in manual_incidents 
                     if inc.get('CanBeAutomated', False) 
                     and inc.get('AutomationPotential', '').lower() == 'high']
    
    low_potential = [inc for inc in manual_incidents 
                    if inc.get('CanBeAutomated', False) 
                    and inc.get('AutomationPotential', '').lower() == 'low']
    
    cannot_automate = [inc for inc in manual_incidents 
                      if not inc.get('CanBeAutomated', False)]
    
    # Calculate effort for each category
    high_effort = sum(inc.get('HumanEffortHours', 0) for inc in high_potential)
    low_effort = sum(inc.get('HumanEffortHours', 0) for inc in low_potential)
    cannot_effort = sum(inc.get('HumanEffortHours', 0) for inc in cannot_automate)
    
    # Print results
    print("\n" + "="*80)
    print("📊 MANUAL INCIDENTS HUMAN EFFORT ANALYSIS")
    if days_filter:
        print(f"    (Last {days_filter} days)")
    else:
        print("    (All time)")
    print("="*80)
    print(f"\n🎯 OVERALL STATISTICS:")
    print(f"   Total Manual Incidents: {total_incidents:,}")
    print(f"   Total Human Effort: {total_effort:,.1f} hours")
    print(f"   Average Effort per Incident: {avg_effort:.2f} hours")
    
    print(f"\n🤖 AUTOMATION POTENTIAL BREAKDOWN:")
    print(f"\n   ✅ MOSTLY AUTOMATABLE (CanBeAutomated=True, AutomationPotential=high):")
    print(f"      Count: {len(high_potential):,} incidents ({len(high_potential)/total_incidents*100:.1f}%)")
    print(f"      Total Effort: {high_effort:,.1f} hours ({high_effort/total_effort*100:.1f}%)")
    print(f"      Avg Effort: {high_effort/len(high_potential):.2f} hours" if high_potential else "      Avg Effort: 0.00 hours")
    print(f"      Potential Reduction (75%): {high_effort * 0.75:,.1f} hours")
    
    print(f"\n   ⚠️  PARTIALLY AUTOMATABLE (CanBeAutomated=True, AutomationPotential=low):")
    print(f"      Count: {len(low_potential):,} incidents ({len(low_potential)/total_incidents*100:.1f}%)")
    print(f"      Total Effort: {low_effort:,.1f} hours ({low_effort/total_effort*100:.1f}%)")
    print(f"      Avg Effort: {low_effort/len(low_potential):.2f} hours" if low_potential else "      Avg Effort: 0.00 hours")
    print(f"      Potential Reduction (50%): {low_effort * 0.50:,.1f} hours")
    
    print(f"\n   ❌ HUMAN NEEDED (CanBeAutomated=False):")
    print(f"      Count: {len(cannot_automate):,} incidents ({len(cannot_automate)/total_incidents*100:.1f}%)")
    print(f"      Total Effort: {cannot_effort:,.1f} hours ({cannot_effort/total_effort*100:.1f}%)")
    print(f"      Avg Effort: {cannot_effort/len(cannot_automate):.2f} hours" if cannot_automate else "      Avg Effort: 0.00 hours")
    print(f"      Potential Reduction: 0.0 hours (requires human intervention)")
    
    print(f"\n💰 TOTAL POTENTIAL HOURS REDUCTION:")
    total_reduction = (high_effort * 0.75) + (low_effort * 0.50)
    print(f"   {total_reduction:,.1f} hours ({total_reduction/total_effort*100:.1f}% of total manual effort)")
    
    print("\n" + "="*80)
    
    # Sample incidents from each category
    if high_potential:
        print(f"\n📋 SAMPLE MOSTLY AUTOMATABLE INCIDENTS (showing first 3):")
        for inc in high_potential[:3]:
            print(f"   • {inc.get('RowKey', 'N/A')}: {inc.get('HumanEffortHours', 0):.1f}h")
            print(f"     Title: {inc.get('Title', 'N/A')[:80]}...")
    
    if low_potential:
        print(f"\n📋 SAMPLE PARTIALLY AUTOMATABLE INCIDENTS (showing first 3):")
        for inc in low_potential[:3]:
            print(f"   • {inc.get('RowKey', 'N/A')}: {inc.get('HumanEffortHours', 0):.1f}h")
            print(f"     Title: {inc.get('Title', 'N/A')[:80]}...")
    
    if cannot_automate:
        print(f"\n📋 SAMPLE HUMAN NEEDED INCIDENTS (showing first 3):")
        for inc in cannot_automate[:3]:
            print(f"   • {inc.get('RowKey', 'N/A')}: {inc.get('HumanEffortHours', 0):.1f}h")
            print(f"     Title: {inc.get('Title', 'N/A')[:80]}...")
    
    print("\n" + "="*80 + "\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Query manual incidents and calculate human effort statistics')
    parser.add_argument('--days', type=int, default=None, 
                       help='Filter incidents from the last N days (e.g., --days 7 for last 7 days)')
    
    args = parser.parse_args()
    main(args.days)
