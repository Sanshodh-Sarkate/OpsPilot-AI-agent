import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.Services import auth_services
from backend.core.security import UserRole
from backend.db.models import User
from backend.db.session import get_db
from backend.routes.deps import require_roles
from backend.schemas.user_schema import (
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])

# invite and create the staff 
@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    payload: UserCreateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    return auth_services.create_org_user(
        db=db,
        payload=payload,
        current_admin=current_admin,
    )


## list all user under org  
@router.get("/users", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[User]:
    return auth_services.list_org_users(
        db=db,
        organization_id=current_admin.organization_id,
    )

# update the  user  
@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> User:
    return auth_services.update_org_user(
        db=db,
        user_id=user_id,
        payload=payload,
        current_admin=current_admin,
    )