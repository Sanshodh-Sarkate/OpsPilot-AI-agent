import uuid  
from pydantic  import  BaseModel ,  ConfigDict , EmailStr , Field

from backend.schemas.user_schema  import UserResponse 

## Organization Register 
class CompanyRegisterRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=150)
    company_details: str | None = Field(default=None, max_length=1000)
    admin_name: str = Field(min_length=2, max_length=100)
    admin_email: EmailStr
    admin_password: str = Field(min_length=8, max_length=50)

## Login request schemma
class LoginRequest(BaseModel):
    email: EmailStr
    password: str


## Organization Response schema 
class OrganizationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    details: str | None
    is_active: bool


# this for the Token response  
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    organization: OrganizationResponse | None = None
