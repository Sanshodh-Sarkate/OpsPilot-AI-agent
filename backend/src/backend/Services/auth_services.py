import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.security import (
    UserRole,
    create_access_token,
    hash_password,
    verify_password,
)
from backend.db.models import Organization, User
from backend.schemas.auth_schema import (
    CompanyRegisterRequest,
    LoginRequest,
    OrganizationResponse,
    TokenResponse,
)
from backend.schemas.user_schema import (
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)

# register organization 
def register_organization(db : Session , payload : CompanyRegisterRequest) -> TokenResponse:
    ## first check  alredy org  exist or not 
    if db.scalar(select(Organization).where(Organization.name == payload.company_name)):
        raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="Organization name already registered.",
    )

    ## check alredy  admin email  
    if db.scalar(select(User).where(User.email ==  payload.admin_email)):
        raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="email already registered.",
    )
 
    # prepare org  
    org = Organization(
        name =  payload.company_name,
        details = payload.company_details,
        is_active = True
    )

    # add in the db 
    db.add(org)
    db.flush()   ## set the org id 

     
    # prepare the admin_user data  
    admin_user=  User(
        name =  payload.admin_name,
        email = payload.admin_email,
        password_hash = hash_password(password =  payload.admin_password),
        organization_id = str(org.id),
        role  = UserRole.ADMIN.value,
        is_active  = True   
    )

    # add  in teh  db  
    db.add(admin_user)
    db.commit()

    db.refresh(org)
    db.refresh(admin_user)

    ## create the access token
    token = create_access_token(user_id=str(admin_user.id) , role =  admin_user.role , organization_id=admin_user.organization_id)

    # return response 
    return   TokenResponse(
        access_token=token,
        user= UserResponse.model_validate(admin_user),
        organization=OrganizationResponse.model_validate(org)
    )


# Login admin  
def login_user(db: Session, payload: LoginRequest) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled.",
        )

    org = None
    try:
        org_uuid = uuid.UUID(user.organization_id)
        org = db.scalar(select(Organization).where(Organization.id == org_uuid))
        if org and not org.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Organization account is disabled.",
            )
    except ValueError:
        pass

    token = create_access_token(
        user_id=str(user.id),
        role=user.role,
        organization_id=user.organization_id,
    )
    return TokenResponse(
        access_token=token,
        user=UserResponse.model_validate(user),
        organization=OrganizationResponse.model_validate(org) if org else None,
    )

## create the  user 
def create_org_user(
    db: Session,
    payload: UserCreateRequest,
    current_admin: User,
) -> User:
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered.",
        )

    new_user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role.value,
        organization_id=current_admin.organization_id,  # Strict tenant isolation
        is_active=True,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

# list all user  
def list_org_users(db: Session, organization_id: str) -> list[User]:
    return list(
        db.scalars(
            select(User)
            .where(User.organization_id == organization_id)
            .order_by(User.created_at.desc())
        )
    )


# update user  
def update_org_user(
    db: Session,
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    current_admin: User,
) -> User:
    user = db.scalar(
        select(User).where(
            User.id == user_id,
            User.organization_id == current_admin.organization_id,
        )
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found in your organization.",
        )

    if user.id == current_admin.id:
        if payload.is_active is False or (
            payload.role is not None and payload.role != UserRole.ADMIN
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin cannot deactivate or demote themselves.",
            )

    if payload.role is not None:
        user.role = payload.role.value
    if payload.is_active is not None:
        user.is_active = payload.is_active

    db.commit()
    db.refresh(user)
    return user