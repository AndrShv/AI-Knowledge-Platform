import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from modules.config.database import Base, get_db
from modules.main import ai_knowledge_base_app
from modules.entity.models import DBUser
from modules.config.settings import hash_password

SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(setup_db):
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    ai_knowledge_base_app.dependency_overrides[get_db] = override_get_db
    with TestClient(ai_knowledge_base_app) as c:
        yield c
    ai_knowledge_base_app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def create_test_user(db_session):
    def _create_user(email="test@example.com", password="password123", role="user"):
        hashed_pwd = hash_password(password)
        user = DBUser(
            id=uuid.uuid4(),
            email=email,
            password=hashed_pwd,
            role=role,
            name="Test User"
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user, password

    return _create_user