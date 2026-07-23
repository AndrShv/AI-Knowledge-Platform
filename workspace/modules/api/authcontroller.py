import logging
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette import status

from modules.config.database import get_db
from modules.config.settings import verify_password, create_access_token, hash_password
from modules.dto.user_info import InfoRequest, InfoResponse
from modules.dto.login import LoginResponse, LoginRequest
from modules.dto.register import RegisterRequest, RegisterResponse
from modules.entity.models import DBUser
from modules.enums import roles
from modules.helpers.user_info import get_current_user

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
def login(data: LoginRequest, db: Session = Depends(get_db)):
    logging.info(f"email: {data.email}")
    db_user = db.query(DBUser).filter(DBUser.email == data.email).first()
    if db_user is None:
        logging.warning("user not found")
        raise invalid_credentials_exception
    if not verify_password(data.password, str(db_user.password)):
        logging.warning("wrong password")
        raise invalid_credentials_exception

    jwt_token = create_access_token(data={"user_id": str(db_user.id)})
    logging.info("user logged in successfully")
    return {"access_token": jwt_token, "token_type": "bearer"}


@auth_router.post("/register", response_model=RegisterResponse)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    logging.info(f"email: {data.email}")

    existing_user = db.query(DBUser).filter(DBUser.email == data.email).first()
    if existing_user:
        logging.warning("user already exists")
        raise user_already_exists_exception

    hashed_password = hash_password(data.password)
    user_name = getattr(data, "name", None) or data.email.split("@")[0]

    db_user = DBUser(
        id=uuid.uuid4(),
        email=data.email,
        password=hashed_password,
        name=user_name,
        role=roles.Roles.USER.value
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    logging.info("user registered successfully")
    return db_user

@auth_router.get("/me", response_model=InfoResponse)
def get_me(current_user: DBUser = Depends(get_current_user)):
    return InfoResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role,
        created_at=current_user.created_at,
    )

@auth_router.get("/{user_id}", response_model=InfoResponse)
def get_user_by_id(user_id: UUID, db: Session = Depends(get_db)):
    logging.info(f"user_id: {user_id}")
    my_info = db.query(DBUser).filter(DBUser.id == user_id).first()
    if my_info is None:
        logging.warning("user not found")
        raise user_not_found_exception
    if my_info.role == roles.Roles.ADMIN.value:
        logging.info("user role is admin")
        return InfoResponse(
            id=my_info.id,
            name=str(my_info.name),
            email=str(my_info.email),
            role=str(my_info.role),
            created_at=str(my_info.created_at)
        )
    else:
        logging.warning("user role is not admin")
        raise insufficient_authorities


