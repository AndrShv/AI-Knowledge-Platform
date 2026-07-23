import pytest
from fastapi.testclient import TestClient
from starlette import status

from modules.config.settings import create_access_token
from modules.enums.roles import Roles


# ==========================================
# 1. ТЕСТЫ ДЛЯ /auth/register
# ==========================================

def test_register_success(client: TestClient):
    """Успешная регистрация нового пользователя."""
    payload = {
        "email": "brand_new_unique_user@test.com",
        "password": "strongpassword123",
        "name": "Test User"
    }
    response = client.post("/auth/register", json=payload)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == payload["email"]
    assert "id" in data


def test_register_already_exists_fails(client: TestClient, create_test_user):
    """Ошибка при попытке зарегистрировать существующий email."""
    # Создаем пользователя с имейлом duplicate@test.com
    existing_user, _ = create_test_user(email="duplicate@test.com")

    payload = {
        "email": "duplicate@test.com",  # 👈 Исправлено: отправляем ТОТ ЖЕ email
        "password": "strongpassword123",
        "name": "Test User"
    }
    response = client.post("/auth/register", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST


# ==========================================
# 2. ТЕСТЫ ДЛЯ /auth/login
# ==========================================

def test_login_success(client: TestClient, create_test_user):
    """Успешный логин и получение JWT токена."""
    user, raw_password = create_test_user(email="login@test.com", password="my_password")

    payload = {
        "email": "login@test.com",
        "password": raw_password
    }
    response = client.post("/auth/login", json=payload)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_user_not_found(client: TestClient):
    """Ошибка при входе с несуществующим email."""
    payload = {
        "email": "notfound@test.com",
        "password": "password123"
    }
    response = client.post("/auth/login", json=payload)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_login_wrong_password(client: TestClient, create_test_user):
    """Ошибка при вводе неверного пароля."""
    user, _ = create_test_user(email="wrongpwd@test.com", password="real_password")

    payload = {
        "email": "wrongpwd@test.com",
        "password": "INCORRECT_PASSWORD"
    }
    response = client.post("/auth/login", json=payload)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ==========================================
# 3. ТЕСТЫ ДЛЯ /auth/{user_id}
# ==========================================

def test_get_user_by_id_as_admin_success(client: TestClient, create_test_user):
    """Успешное получение профиля, если пользователь является ADMIN."""
    admin_user, _ = create_test_user(email="admin@test.com", role=Roles.ADMIN.value)

    response = client.get(f"/auth/{admin_user.id}")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "admin@test.com"


def test_get_user_by_id_forbidden_for_regular_user(client: TestClient, create_test_user):
    """Отказ в доступе (403), если пользователь имеет роль USER, а не ADMIN."""
    regular_user, _ = create_test_user(email="regular@test.com", role=Roles.USER.value)

    response = client.get(f"/auth/{regular_user.id}")

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_user_by_id_not_found(client: TestClient):
    """Попытка запросить информацию по несуществующему user_id."""
    response = client.get("/auth/00000000-0000-0000-0000-000000000000")

    assert response.status_code == status.HTTP_404_NOT_FOUND


# ==========================================
# 4. ТЕСТЫ ДЛЯ /auth/me
# ==========================================

def test_get_me_success(client: TestClient, create_test_user):
    """Успешное получение собственного профиля."""

    user, raw_password = create_test_user(
        email="me@test.com",
        password="password123"
    )

    login_response = client.post(
        "/auth/login",
        json={
            "email": user.email,
            "password": raw_password
        }
    )

    assert login_response.status_code == status.HTTP_200_OK

    token = login_response.json()["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )
    print(response.status_code)
    print(response.json())

    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["id"] == str(user.id)
    assert data["email"] == user.email
    assert data["name"] == user.name


def test_get_me_user_not_found(client: TestClient):
    """Если токен содержит ID несуществующего пользователя, вернуть 401."""

    token = create_access_token(
        {"user_id": "00000000-0000-0000-0000-000000000000"}
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED