from operator import pos
from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy.orm import Session
from backend.Services import auth_services
from backend.db.models import User
from backend.db.session import get_db
from backend.routes.deps import get_current_user
from backend.schemas.auth_schema import (
    CompanyRegisterRequest,
    LoginRequest,
    TokenResponse,
)
from backend.schemas.user_schema import UserResponse

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])

# register organization
@router.post("/register-organization" , response_model=TokenResponse ,   status_code=status.HTTP_201_CREATED)
def regster_org(payload : CompanyRegisterRequest , db : Session = Depends(get_db)) -> TokenResponse:
    return auth_services.register_organization(db = db , payload=payload)


# Login admin
@router.post("/login" , response_model=TokenResponse)
def login(payload  :LoginRequest ,  db : Session = Depends(get_db))->TokenResponse:
    return auth_services.login_user(db , payload=payload)    


@router.get('/me' ,  response_model=UserResponse)
def getMe(current_user : User =  Depends(get_current_user)) -> User:
    return current_user