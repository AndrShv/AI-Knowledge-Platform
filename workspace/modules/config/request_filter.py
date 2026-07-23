from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette import status
import jwt
from modules.config.settings import settings

security_bearer = HTTPBearer()
credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось валидировать токен",
        headers={"WWW-Authenticate": "Bearer"},
    )

async def filter_request(credentials: HTTPAuthorizationCredentials = Depends(security_bearer)):
    if credentials is None:

        raise credentials_exception
    token = credentials.credentials
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id: str = payload.get("user_id")
        if user_id is None:
            return credentials_exception
        return user_id
    except:
        raise credentials_exception
