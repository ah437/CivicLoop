"""Clients for the two outside systems. Both share the same failure handling."""

from .base import CallResult, DeliveryError, OAuthClient
from .salesforce import SalesforceClient
from .servicenow import ServiceNowClient

__all__ = ["CallResult", "DeliveryError", "OAuthClient", "SalesforceClient", "ServiceNowClient"]
