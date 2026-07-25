import logging
import uuid
from uuid import UUID
from fastapi import APIRouter, HTTPException
from starlette import status
from fastapi import Depends
from sqlalchemy.orm import Session
from modules.config.database import get_db
from modules.config.settings import verify_password, create_access_token, hash_password
from modules.dto.user_info import InfoResponse, UpdateUserRequest, UpdateUserResponse
from modules.dto.login import LoginResponse, LoginRequest
from modules.dto.register import RegisterRequest, RegisterResponse
from modules.entity.models import DBUser
from modules.enums import enums
from modules.helpers.get_current_user import get_current_user
from modules.repository.user_repository import UserRepository

def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)
logger = logging.getLogger(__name__)

auth_router = APIRouter()

user_not_found_exception = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND,
    detail="User not found"
)

user_already_exists_exception = HTTPException(
    status_code=status.HTTP_400_BAD_REQUEST,
    detail="User with this email already exists"
)

invalid_credentials_exception = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Wrong email or password",
    headers={"WWW-Authenticate": "Bearer"},
)

insufficient_authorities = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail="Not enough authorities"
)

credentials_exception = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


@auth_router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, user_repo: UserRepository = Depends(get_user_repository)):
    logger.info(f"email: {data.email}")
    user = user_repo.get_user_by_email(data.email)
    if user is None:
        logger.warning("user not found")
        raise invalid_credentials_exception
    if not verify_password(data.password, str(user.password)):
        logger.warning("wrong password")
        raise invalid_credentials_exception

    jwt_token = create_access_token(data={"user_id": str(user.id)})
    logger.info("user logged in successfully")
    return {"access_token": jwt_token, "token_type": "bearer"}


@auth_router.post("/register", response_model=RegisterResponse)
def register(data: RegisterRequest, user_repo: UserRepository = Depends(get_user_repository)):
    logger.info(f"email: {data.email}")

    user = user_repo.get_user_by_email(data.email)
    if user:
        logger.warning("user already exists")
        raise user_already_exists_exception

    hashed_password = hash_password(data.password)
    user_name = getattr(data, "name", None) or data.email.split("@")[0]
    new_user = DBUser(id=uuid.uuid4(),
                      email=data.email,
                      password=hashed_password,
                      name=user_name,
                      role=enums.Roles.USER.value
                      )
    created_user = user_repo.create_user(new_user)
    logger.info("user registered successfully")
    return created_user


@auth_router.get("/me", response_model=InfoResponse)
def get_me(current_user: DBUser = Depends(get_current_user)):
    logger.info(f"current_user_id: {current_user.id}")
    return InfoResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
    )


@auth_router.get("/{user_id}", response_model=InfoResponse)
def get_user_by_id(
        user_id: UUID,
        current_user: DBUser = Depends(get_current_user),
        user_repo: UserRepository = Depends(get_user_repository)
):
    logger.info(f"user_id: {user_id}, requester_id: {current_user.id}")
    if current_user.role != enums.Roles.ADMIN.value:
        logger.warning(f"User {current_user.id} tried to access admin endpoint")
        raise insufficient_authorities

    my_info = user_repo.get_user_by_id(user_id)
    if my_info is None:
        logger.warning("user not found")
        raise user_not_found_exception

    return InfoResponse(
        id=UUID(str(my_info.id)),
        name=str(my_info.name),
        email=str(my_info.email),
        role=str(my_info.role),
        created_at=str(my_info.created_at)
    )


@auth_router.put("/{user_id}", response_model=UpdateUserResponse)
def update_user_by_id(user_id: UUID,
                      request: UpdateUserRequest,
                      current_user: DBUser = Depends(get_current_user),
                      user_repo: UserRepository = Depends(get_user_repository)):
    logger.info(f"user_id: {user_id}")
    logger.info(f"current_user_id: {current_user.id}, current_user_role: {current_user.role}")
    user = user_repo.get_user_by_id(user_id)
    if user is None:
        logger.warning("user not found")
        raise user_not_found_exception
    if user_id != current_user.id and current_user.role != enums.Roles.ADMIN.value:
        logger.warning("User has not enough authorities")
        raise insufficient_authorities
    if request.name is not None:
        user.name = request.name

    if request.email is not None:
        user.email = request.email

    if request.password is not None:
        user.password = hash_password(request.password)

    if request.role is not None and current_user.role == enums.Roles.ADMIN.value:
        user.role = request.role

    updated_user = user_repo.update_user(user)
    logger.info("user updated successfully")
    return updated_user
