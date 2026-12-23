from datetime import datetime , timedelta , timezone
from enum  import  Enum

import jwt 
from pwdlib import PasswordHash

from backend.core.config import settings

# Role  based  
class UserRole(str, Enum):
    EMPLOYEE = "Employee"
    MANAGER = "Manager"
    ADMIN = "Admin"

Password_hasher  = PasswordHash.recommended()


## hash password  
def  hash_password(password : str) -> str:
    return Password_hasher.hash(password)

     
## verify  password  
def  verify_password(plain_password : str  , hashed_password: str) ->  bool:
    return  Password_hasher.verify(plain_password , hashed_password)


# create  access token 
def create_access_token(user_id: str, role: str, organization_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": user_id,
        "role": role,
        "org": organization_id,
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


# decode  access token 
def decode_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )

