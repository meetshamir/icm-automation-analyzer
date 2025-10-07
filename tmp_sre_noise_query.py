from table_storage_repository import TableStorageIncidentRepository

repo = TableStorageIncidentRepository(
    account_url="https://icmsummarystorage.table.core.windows.net/",
    table_name="IcMAutomationAnalysis",
    enable_logging=False,
)

incidents = repo.fetch_incidents(tenant_name="LogicApps")
noise_sre = [
    inc for inc in incidents
    if inc.get("IsNoise") and inc.get("AutomatedBySREAgent")
]

print(f"Total SRE Agent incidents: {sum(1 for inc in incidents if inc.get('AutomatedBySREAgent'))}")
print(f"Noise incidents handled by SRE Agent: {len(noise_sre)}")
print(f"Non-noise incidents handled by SRE Agent: {sum(1 for inc in incidents if inc.get('AutomatedBySREAgent') and not inc.get('IsNoise'))}")

print("\nSample noise incidents handled by SRE Agent:")
for inc in noise_sre[:5]:
    print("-")
    print(f"Incident ID: {inc.get('RowKey')}")
    print(f"Title: {inc.get('Title')}")
    print(f"Team: {inc.get('OwningTeamName')}")
    print(f"WasAutomated: {inc.get('WasAutomated')}")
    print(f"WasManuallyHandled: {inc.get('WasManuallyHandled')}")
    print(f"AutomatedBySREAgentReason: {inc.get('AutomatedBySREAgentReason')}")
    print(f"IsNoiseReasoning: {inc.get('IsNoiseReasoning')}")

print("\nExample non-noise SRE Agent incidents:")
non_noise_sre = [
    inc for inc in incidents
    if inc.get("AutomatedBySREAgent") and not inc.get("IsNoise")
]
for inc in non_noise_sre[:5]:
    print("-")
    print(f"Incident ID: {inc.get('RowKey')}")
    print(f"Title: {inc.get('Title')}")
    print(f"Team: {inc.get('OwningTeamName')}")
    print(f"WasAutomated: {inc.get('WasAutomated')}")
    print(f"WasManuallyHandled: {inc.get('WasManuallyHandled')}")
    print(f"AutomatedBySREAgentReason: {inc.get('AutomatedBySREAgentReason')}")
    print(f"IsNoiseReasoning: {inc.get('IsNoiseReasoning')}")
