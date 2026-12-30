from contextvars import ContextVar

# Holds the active company's organization_id for the current request
current_org_id: ContextVar[str | None] = ContextVar("current_org_id", default=None)
