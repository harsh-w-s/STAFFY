import jwt
import pytest

from tests.conftest import TEST_SECRET, make_token


async def test_valid_token_returns_user(client):
    token = make_token("alice", "MANAGER")
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json() == {"username": "alice", "role": "MANAGER"}


async def test_missing_token_is_401(client):
    response = await client.get("/me")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_expired_token_is_401(client):
    token = make_token(expires_in=-10)
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Token expired"


async def test_wrong_secret_is_401(client):
    token = make_token(secret="a-different-secret-" + "y" * 46)
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid token"


async def test_unsigned_token_is_rejected(client):
    token = jwt.encode({"sub": "mallory", "role": "ADMIN", "exp": 9999999999}, None, "none")
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


async def test_unknown_role_is_401(client):
    token = make_token(role="SUPERUSER")
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


async def test_token_without_expiry_is_401(client):
    token = jwt.encode({"sub": "alice", "role": "ADMIN"}, TEST_SECRET.encode(), "HS256")
    response = await client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


@pytest.mark.parametrize("algorithm", ["HS256", "HS384", "HS512"])
def test_accepts_every_hmac_strength_jjwt_may_choose(algorithm):
    # jjwt picks HS256/384/512 from the secret's length (64+ byte secrets give HS512).
    from staffy_copilot.auth import decode_token

    token = make_token("bob", "EMPLOYEE", algorithm=algorithm)
    assert decode_token(token, TEST_SECRET)["sub"] == "bob"
