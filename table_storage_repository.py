"""Utilities for retrieving IcM automation analysis data from Azure Table Storage."""

from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, List, Optional

from azure.core.exceptions import HttpResponseError, ResourceNotFoundError
from azure.data.tables import TableClient, TableServiceClient
from azure.identity import DefaultAzureCredential


_LOGGER = logging.getLogger(__name__)


class TableStorageIncidentRepository:
    """Fetches preprocessed IcM automation analysis records from Azure Table Storage."""

    def __init__(
        self,
        account_url: str,
        table_name: str,
        credential: Optional[Any] = None,
        connection_string: Optional[str] = None,
        enable_logging: bool = True,
    ) -> None:
        self.account_url = account_url
        self.table_name = table_name
        if enable_logging and not logging.getLogger().handlers:
            logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")

        if connection_string:
            _LOGGER.info("Connecting to table '%s' using connection string", table_name)
            self._table_client = TableClient.from_connection_string(
                conn_str=connection_string,
                table_name=table_name,
            )
        else:
            credential = credential or DefaultAzureCredential(exclude_interactive_browser_credential=False)
            _LOGGER.info("Connecting to table '%s' at %s using DefaultAzureCredential", table_name, account_url)
            # TableServiceClient constructor expects 'endpoint' in latest SDK versions
            service = TableServiceClient(endpoint=account_url, credential=credential)
            self._table_client = service.get_table_client(table_name)

    def fetch_incidents(
        self,
        tenant_name: str,
        environment: Optional[str] = None,
        limit: Optional[int] = None,
        select: Optional[Iterable[str]] = None,
        days: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve incidents for a specific tenant/partition.

        Args:
            tenant_name: PartitionKey to filter on.
            environment: Optional environment filter (e.g., "debug", "prod").
            limit: Maximum number of entities to return.
            select: Optional projection of columns to retrieve.
            days: Optional filter for incidents from the last X days.

        Returns:
            A list of table entities converted to plain Python dictionaries.
        """
        filter_expression = self._build_filter(tenant_name, environment, days)
        _LOGGER.info(
            "Querying table '%s' with filter: %s%s",
            self.table_name,
            filter_expression,
            f" (limit={limit})" if limit else "",
        )

        try:
            results = []
            pages = self._table_client.query_entities(
                query_filter=filter_expression,
                results_per_page=100,
                select=select,
            ).by_page()

            for page in pages:
                for entity in page:
                    results.append(self._normalize_entity(entity))
                    if limit and len(results) >= limit:
                        _LOGGER.info("Reached requested limit of %s entities", limit)
                        return results
            _LOGGER.info("Retrieved %s entities from table storage", len(results))
            return results
        except ResourceNotFoundError as exc:
            raise RuntimeError(
                f"Table '{self.table_name}' not found at account '{self.account_url}'."
            ) from exc
        except HttpResponseError as exc:
            raise RuntimeError(
                f"Failed to query table storage: {exc.message if hasattr(exc, 'message') else exc}"
            ) from exc

    @staticmethod
    def _build_filter(tenant_name: str, environment: Optional[str], days: Optional[int] = None) -> str:
        from datetime import datetime, timedelta
        
        safe_tenant = tenant_name.replace("'", "''")
        filters = [f"PartitionKey eq '{safe_tenant}'"]
        if environment:
            safe_env = environment.replace("'", "''")
            filters.append(f"Environment eq '{safe_env}'")
        if days:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            cutoff_str = cutoff_date.strftime('%Y-%m-%dT%H:%M:%S.000Z')
            filters.append(f"Timestamp ge datetime'{cutoff_str}'")
        return " and ".join(filters)

    @staticmethod
    def _normalize_entity(entity: Dict[str, Any]) -> Dict[str, Any]:
        normalized: Dict[str, Any] = {}
        for key, value in entity.items():
            if hasattr(value, "value"):
                normalized[key] = value.value
            else:
                normalized[key] = value
        return normalized
