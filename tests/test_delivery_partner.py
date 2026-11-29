import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_delivery_partner_auth_flow(client: AsyncClient):
    # Signup
    signup_res = await client.post(
        "/delivery-partner/signup",
        json={
            "name": "Fast Rider",
            "email": "rider@example.com",
            "password": "riderpassword123",
            "serviceable_zip_code": [110001, 110002],
            "max_handling_capacity": 10,
        },
    )
    assert signup_res.status_code == 200
    partner = signup_res.json()
    assert partner["name"] == "Fast Rider"
    assert partner["email"] == "rider@example.com"
    assert partner["serviceable_zip_codes"] == [110001, 110002]
    assert "password_hash" not in partner

    # Login
    login_res = await client.post(
        "/delivery-partner/login",
        data={"username": "rider@example.com", "password": "riderpassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    # Dashboard
    dash_res = await client.get(
        "/delivery-partner/dashboard",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert dash_res.status_code == 200
    assert dash_res.json()["Status"] == "Successfully Logged In"

    # Logout
    logout_res = await client.get(
        "/delivery-partner/logout",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert logout_res.status_code == 200
    assert logout_res.json()["message"] == "Logout Successful"


@pytest.mark.asyncio
async def test_delivery_partner_update_and_verify(client: AsyncClient):
    from app.utils import generate_url_safe_token

    signup_res = await client.post(
        "/delivery-partner/signup",
        json={
            "name": "Update Rider",
            "email": "updaterider@example.com",
            "password": "riderpassword123",
            "serviceable_zip_codes": [110001],
            "max_handling_capacity": 5,
        },
    )
    partner_id = signup_res.json()["id"]

    login_res = await client.post(
        "/delivery-partner/login",
        data={"username": "updaterider@example.com", "password": "riderpassword123"},
    )
    token = login_res.json()["access_token"]

    update_res = await client.post(
        "/delivery-partner/",
        json={
            "serviceable_zip_codes": [110001, 560001],
            "max_handling_capacity": 20,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["serviceable_zip_codes"] == [110001, 560001]
    assert updated["max_handling_capacity"] == 20

    verify_token = generate_url_safe_token({"id": partner_id}, salt="emailverification")
    verify_res = await client.get(
        "/delivery-partner/verify", params={"token": verify_token}
    )
    assert verify_res.status_code == 200
    assert verify_res.json() == {"detail": "Account Verified"}
