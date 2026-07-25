import uuid
from fastapi.testclient import TestClient
from starlette import status

from modules.config.settings import create_access_token
from modules.enums.enums import Roles


def get_auth_headers(client: TestClient, email: str, password: str) -> dict:
    login_res = client.post("/auth/login", json={"email": email, "password": password})
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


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
    existing_user, _ = create_test_user(email="duplicate@test.com")

    payload = {
        "email": "duplicate@test.com",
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
    admin_user, raw_password = create_test_user(
        email="admin@test.com",
        password="admin_password123",
        role=Roles.ADMIN.value
    )
    headers = get_auth_headers(client, admin_user.email, raw_password)

    response = client.get(f"/auth/{admin_user.id}", headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["email"] == "admin@test.com"


def test_get_user_by_id_forbidden_for_regular_user(client: TestClient, create_test_user):
    """Отказ в доступе (403), если пользователь имеет роль USER, а не ADMIN."""
    regular_user, raw_password = create_test_user(
        email="regular@test.com",
        password="password123",
        role=Roles.USER.value
    )
    headers = get_auth_headers(client, regular_user.email, raw_password)

    response = client.get(f"/auth/{regular_user.id}", headers=headers)

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_get_user_by_id_not_found(client: TestClient, create_test_user):
    """Попытка запросить информацию по несуществующему user_id под админом."""
    admin_user, raw_password = create_test_user(
        email="admin_search@test.com",
        password="password123",
        role=Roles.ADMIN.value
    )
    headers = get_auth_headers(client, admin_user.email, raw_password)

    non_existent_id = str(uuid.uuid4())
    response = client.get(f"/auth/{non_existent_id}", headers=headers)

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
    headers = get_auth_headers(client, user.email, raw_password)

    response = client.get("/auth/me", headers=headers)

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
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED



# ==========================================
# 5. ТЕСТЫ ДЛЯ /auth/{user_id} (PUT)
# ==========================================

def test_update_own_profile_success(client: TestClient, create_test_user):
    """Обычный пользователь может успешно обновить свой собственный профиль."""
    user, raw_password = create_test_user(
        email="update_me@test.com",
        password="old_password",
        role=Roles.USER.value
    )
    headers = get_auth_headers(client, user.email, raw_password)

    payload = {
        "name": "New Updated Name",
        "email": "new_email@test.com",
        "role": Roles.USER.value,
        "password": "new_strong_password123"
    }

    response = client.put(f"/auth/{user.id}", json=payload, headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == payload["name"]
    assert data["email"] == payload["email"]
    assert data["id"] == str(user.id)

    login_res = client.post("/auth/login", json={
        "email": payload["email"],
        "password": payload["password"]
    })
    assert login_res.status_code == status.HTTP_200_OK


def test_update_other_user_as_admin_success(client: TestClient, create_test_user):
    """Администратор может успешно обновить профиль любого другого пользователя."""
    admin_user, admin_password = create_test_user(
        email="admin_updater@test.com",
        password="admin_pass",
        role=Roles.ADMIN.value
    )
    target_user, _ = create_test_user(
        email="target_user@test.com",
        role=Roles.USER.value
    )

    headers = get_auth_headers(client, admin_user.email, admin_password)

    payload = {
        "name": "Admin Changed Name",
        "email": "target_user@test.com",
        "role": Roles.ADMIN.value,
        "password": "new_password_by_admin"
    }

    response = client.put(f"/auth/{target_user.id}", json=payload, headers=headers)

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["name"] == payload["name"]
    assert data["role"] == Roles.ADMIN.value


def test_update_other_user_as_regular_user_forbidden(client: TestClient, create_test_user):
    """Обычный пользователь получает 403 при попытке обновить чужой профиль."""
    user1, user1_password = create_test_user(email="user1@test.com", password="pass")
    user2, _ = create_test_user(email="user2@test.com")

    headers = get_auth_headers(client, user1.email, user1_password)

    payload = {
        "name": "Hack Attempt",
        "email": "user2@test.com",
        "role": Roles.USER.value,
        "password": "some_password"
    }

    response = client.put(f"/auth/{user2.id}", json=payload, headers=headers)

    assert response.status_code == status.HTTP_403_FORBIDDEN


def test_update_user_not_found(client: TestClient, create_test_user):
    """404 при попытке обновить несуществующего пользователя (под Админом)."""
    admin_user, admin_password = create_test_user(
        email="admin_404@test.com",
        password="admin_pass",
        role=Roles.ADMIN.value
    )
    headers = get_auth_headers(client, admin_user.email, admin_password)

    payload = {
        "name": "Ghost",
        "email": "ghost@test.com",
        "role": Roles.USER.value,
        "password": "some_password"
    }

    non_existent_id = str(uuid.uuid4())
    response = client.put(f"/auth/{non_existent_id}", json=payload, headers=headers)

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_update_user_invalid_email_validation_error(client: TestClient, create_test_user):
    """422 Unprocessable Entity, если передан некорректный email (проверка EmailStr)."""
    user, raw_password = create_test_user(email="val_test@test.com", password="pass")
    headers = get_auth_headers(client, user.email, raw_password)

    payload = {
        "name": "Bad Email User",
        "email": "invalid-email-format",
        "role": Roles.USER.value,
        "password": "password123"
    }

    response = client.put(f"/auth/{user.id}", json=payload, headers=headers)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY