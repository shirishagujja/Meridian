def test_register_and_me(client):
    register = client.post(
        "/api/v1/auth/register",
        json={"email": "grace@example.com", "password": "correct-horse-battery"},
    )
    assert register.status_code == 201
    access_token = register.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "grace@example.com"


def test_register_duplicate_email_rejected(client, registered_user):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "ada@example.com", "password": "another-password"},
    )
    assert response.status_code == 409


def test_login_wrong_password_rejected(client, registered_user):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ada@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_me_without_token_rejected(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_refresh_rotates_token_and_rejects_reuse(client, registered_user):
    # The register call already set the refresh cookie on the client's cookie jar.
    first_refresh = client.post("/api/v1/auth/refresh")
    assert first_refresh.status_code == 200
    first_cookie = client.cookies.get("meridian_refresh_token")

    second_refresh = client.post("/api/v1/auth/refresh")
    assert second_refresh.status_code == 200
    second_cookie = client.cookies.get("meridian_refresh_token")
    assert second_cookie != first_cookie

    # Replaying the now-rotated-away first token must be rejected and burn the family.
    client.cookies.set("meridian_refresh_token", first_cookie)
    reuse_attempt = client.post("/api/v1/auth/refresh")
    assert reuse_attempt.status_code == 401

    # The legitimately-rotated second token is now also revoked (family killed).
    client.cookies.set("meridian_refresh_token", second_cookie)
    after_theft = client.post("/api/v1/auth/refresh")
    assert after_theft.status_code == 401
