from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.Services import db_integration_services
from backend.core.security import UserRole
from backend.db.models import User
from backend.db.session import get_db
from backend.routes.deps import require_roles
from backend.schemas.db_integration import (
    DatabaseIntegrationCreateRequest,
    IntegrationResponse,
    
)

router = APIRouter(prefix="/api/v1/admin/integrations", tags=["Integrations"])


# Connect an external PostgreSQL database and auto-discover its order schema (Admin only)
@router.post("/database", response_model=IntegrationResponse, status_code=status.HTTP_201_CREATED)
def connect_database(
    payload: DatabaseIntegrationCreateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> IntegrationResponse:
    integration = db_integration_services.connect_database(
        db=db,
        current_admin=current_admin,
        database_url=payload.database_url,
        preferred_table=payload.preferred_table,
    )
    return IntegrationResponse.model_validate(integration)


# View the current organization's database integration and mapping (Admin only)
@router.get("/database", response_model=IntegrationResponse)
def get_database_integration(
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> IntegrationResponse:
    integration = db_integration_services.get_org_integration(
        db=db,
        organization_id=current_admin.organization_id,
    )
    return IntegrationResponse.model_validate(integration)


@router.put("/database" , response_model=IntegrationResponse)
def update_database(
    payload : DatabaseIntegrationCreateRequest,
    db : Session =  Depends(get_db),
    current_admin : User  = Depends(require_roles(UserRole.ADMIN))
) -> IntegrationResponse :
      integration  =  db_integration_services.update_database(
        db = db , current_admin=current_admin , database_url=payload.database_url , preferred_table=payload.preferred_table
      )

      return  IntegrationResponse.model_validate(integration)



@router.delete("database")
def delete_database(
    db : Session =  Depends(get_db),
    current_admin : User  = Depends(require_roles(UserRole.ADMIN)) ) -> dict[str ,str]:
    return db_integration_services.delete_database(db=db  , current_admin=current_admin)
    
