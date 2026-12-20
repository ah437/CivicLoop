"""Settings come from environment variables. Missing secrets stop the program at start."""

import os
from dataclasses import dataclass, field


class ConfigError(RuntimeError):
    """A setting is missing or unsafe."""


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name, str(default))
    try:
        return int(raw)
    except ValueError:
        raise ConfigError(f"{name} must be a whole number, not {raw!r}") from None


def _flag(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes"}


def _secret(name: str, minimum: int = 12) -> str:
    """Read a secret from NAME or from the file named in NAME_FILE."""
    path = os.environ.get(f"{name}_FILE")
    value = ""
    if path:
        with open(path, encoding="utf-8") as f:
            value = f.read().strip()
    value = value or os.environ.get(name, "")
    if len(value) < minimum:
        raise ConfigError(f"{name} is missing or shorter than {minimum} characters")
    return value


@dataclass(frozen=True)
class SystemSettings:
    base_url: str
    client_id: str
    client_secret: str = field(repr=False)


@dataclass(frozen=True)
class Settings:
    database_url: str = field(repr=False)
    signing_key: str = field(repr=False)
    previous_signing_key: str | None = field(repr=False)
    crm: SystemSettings
    work: SystemSettings
    demo_crm: SystemSettings | None      # set when the demo must keep using the simulators
    demo_work: SystemSettings | None
    salesforce_api_version: str
    servicenow_table: str
    demo_mode: bool
    simulator_url: str
    secure_cookies: bool
    token_minutes: int
    http_timeout: float
    max_attempts: int
    retry_base_seconds: float
    retry_cap_seconds: float
    web_dir: str


def _demo(system: str, main_url: str) -> SystemSettings | None:
    """The simulator's address for the demo, when the main address is the real product."""
    url = os.environ.get(f"DEMO_{system}_BASE_URL", "").rstrip("/")
    if not url or url == main_url:
        return None
    return SystemSettings(url, os.environ.get(f"DEMO_{system}_CLIENT_ID", "civicloop"), _secret(f"DEMO_{system}_CLIENT_SECRET"))


def load() -> Settings:
    crm_url = os.environ.get("CRM_BASE_URL", "http://localhost:8100/salesforce").rstrip("/")
    work_url = os.environ.get("WORK_BASE_URL", "http://localhost:8100/servicenow").rstrip("/")
    return Settings(
        database_url=_secret("DATABASE_URL"),
        signing_key=_secret("SIGNING_KEY", 32),
        previous_signing_key=_secret("PREVIOUS_SIGNING_KEY", 32) if os.environ.get("PREVIOUS_SIGNING_KEY") else None,
        crm=SystemSettings(
            crm_url,
            os.environ.get("CRM_CLIENT_ID", "civicloop"),
            _secret("CRM_CLIENT_SECRET"),
        ),
        work=SystemSettings(
            work_url,
            os.environ.get("WORK_CLIENT_ID", "civicloop"),
            _secret("WORK_CLIENT_SECRET"),
        ),
        demo_crm=_demo("CRM", crm_url),
        demo_work=_demo("WORK", work_url),
        salesforce_api_version=os.environ.get("SALESFORCE_API_VERSION", "v62.0"),
        servicenow_table=os.environ.get("SERVICENOW_TABLE", "u_civicloop_work_order"),
        demo_mode=_flag("DEMO_MODE"),
        simulator_url=os.environ.get("SIMULATOR_URL", "http://localhost:8100").rstrip("/"),
        secure_cookies=_flag("SECURE_COOKIES", True),
        token_minutes=_int("TOKEN_MINUTES", 30),
        http_timeout=float(_int("HTTP_TIMEOUT_SECONDS", 5)),
        max_attempts=_int("MAX_ATTEMPTS", 6),
        retry_base_seconds=_int("RETRY_BASE_MS", 2000) / 1000,
        retry_cap_seconds=float(_int("RETRY_CAP_SECONDS", 300)),
        web_dir=os.environ.get("WEB_DIR", "web"),
    )
