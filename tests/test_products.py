from uuid import uuid4
import pytest
from httpx import AsyncClient

from app.database.models import TagName
from app.utils import generate_url_safe_token


@pytest.mark.asyncio
async def test_unauthorized_product_access(client: AsyncClient):
    get_res = await client.get(f"/product/?id={uuid4()}")
    assert get_res.status_code == 401

    post_res = await client.post(
        "/product/",
        json={"name": "Wireless Mouse", "price": 29.99, "stock": 50},
    )
    assert post_res.status_code == 401


@pytest.mark.asyncio
async def test_create_product_success(auth_client: AsyncClient):
    response = await auth_client.post(
        "/product/",
        json={
            "name": "Wireless Mouse",
            "price": 29.99,
            "stock": 50,
            "destination": 110001,
            "client_contact_email": "buyer@example.com",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Wireless Mouse"
    assert data["price"] == 29.99
    assert data["stock"] == 50
    assert data["status"] == "placed"
    assert len(data["timeline"]) == 1
    assert "id" in data


@pytest.mark.asyncio
async def test_create_product_no_delivery_partner(auth_client: AsyncClient):
    response = await auth_client.post(
        "/product/",
        json={
            "name": "Remote Item",
            "price": 25.0,
            "stock": 5,
            "destination": 999999,
        },
    )
    assert response.status_code == 406
    assert response.json()["detail"] == "No delivery partner available"


@pytest.mark.asyncio
async def test_create_product_validation_error(auth_client: AsyncClient):
    response = await auth_client.post(
        "/product/",
        json={"name": "Cheap Item", "price": -5.0, "stock": 10},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_product_success_and_path(auth_client: AsyncClient, client: AsyncClient):
    create_res = await auth_client.post(
        "/product/",
        json={"name": "Mechanical Keyboard", "price": 89.99, "stock": 20},
    )
    product_id = create_res.json()["id"]

    response = await auth_client.get(f"/product/?id={product_id}")
    assert response.status_code == 200
    assert response.json()["id"] == product_id
    assert response.json()["name"] == "Mechanical Keyboard"

    path_res = await client.get(f"/product/{product_id}")
    assert path_res.status_code == 200
    assert path_res.json()["id"] == product_id


@pytest.mark.asyncio
async def test_get_product_not_found(auth_client: AsyncClient):
    response = await auth_client.get(f"/product/?id={uuid4()}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_patch_product_by_seller_and_partner(
    auth_client: AsyncClient, client: AsyncClient, partner_token: str
):
    create_res = await auth_client.post(
        "/product/",
        json={"name": "Gaming Monitor", "price": 199.99, "stock": 15},
    )
    product_id = create_res.json()["id"]

    # Seller updates price & stock
    patch_res = await auth_client.patch(
        f"/product/?id={product_id}",
        json={"price": 179.99, "stock": 10},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["price"] == 179.99
    assert patch_res.json()["stock"] == 10

    # Delivery partner updates delivery status
    partner_patch = await client.patch(
        f"/product/?id={product_id}",
        json={
            "status": "in_transit",
            "location": 110001,
            "description": "Departed hub",
        },
        headers={"Authorization": f"Bearer {partner_token}"},
    )
    assert partner_patch.status_code == 200
    assert partner_patch.json()["status"] == "in_transit"
    assert len(partner_patch.json()["timeline"]) == 2


@pytest.mark.asyncio
async def test_patch_product_empty_body(auth_client: AsyncClient):
    create_res = await auth_client.post(
        "/product/",
        json={"name": "USB Cable", "price": 9.99, "stock": 100},
    )
    product_id = create_res.json()["id"]

    response = await auth_client.patch(f"/product/?id={product_id}", json={})
    assert response.status_code == 400
    assert response.json()["detail"] == "No data provided"


@pytest.mark.asyncio
async def test_patch_product_not_found(auth_client: AsyncClient):
    response = await auth_client.patch(
        f"/product/?id={uuid4()}",
        json={"price": 50.0},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_cancel_product_flow(auth_client: AsyncClient):
    create_res = await auth_client.post(
        "/product/",
        json={"name": "Webcam", "price": 49.99, "stock": 8},
    )
    product_id = create_res.json()["id"]

    cancel_res = await auth_client.get(f"/product/cancel?id={product_id}")
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "cancelled"

    second_cancel = await auth_client.get(f"/product/cancel?id={product_id}")
    assert second_cancel.status_code == 400
    assert second_cancel.json()["detail"] == "Product is already cancelled"


@pytest.mark.asyncio
async def test_product_tags_and_tracking_and_review(
    auth_client: AsyncClient, client: AsyncClient
):
    create_res = await auth_client.post(
        "/product/",
        json={"name": "Glass Vase", "price": 39.99, "stock": 12},
    )
    product_id = create_res.json()["id"]

    # Add tag
    add_tag = await auth_client.post(
        "/product/tag",
        params={"id": product_id, "tag_name": TagName.FRAGILE.value},
    )
    assert add_tag.status_code == 200
    assert any(t["name"] == TagName.FRAGILE.value for t in add_tag.json()["tags"])

    # Query tagged products
    tagged = await client.get(
        "/product/tagged",
        params={"tag_name": TagName.FRAGILE.value},
    )
    assert tagged.status_code == 200
    assert product_id in [item["id"] for item in tagged.json()]

    # Remove tag
    rem_tag = await auth_client.delete(
        "/product/tag",
        params={"id": product_id, "tag_name": TagName.FRAGILE.value},
    )
    assert rem_tag.status_code == 200
    assert rem_tag.json()["tags"] == []

    # HTML tracking page
    track_res = await client.get("/product/track", params={"id": product_id})
    assert track_res.status_code == 200
    assert "text/html" in track_res.headers["content-type"]

    # Review form + submission
    token = generate_url_safe_token({"id": product_id})
    review_form = await client.get("/product/review", params={"token": token})
    assert review_form.status_code == 200
    assert "text/html" in review_form.headers["content-type"]

    submit_res = await client.post(
        "/product/review",
        params={"token": token},
        data={"rating": 5, "comment": "Fast and safe delivery"},
    )
    assert submit_res.status_code == 200
    assert submit_res.json() == {"detail": "Review Submitted"}


@pytest.mark.asyncio
async def test_delete_product_success(auth_client: AsyncClient):
    create_res = await auth_client.post(
        "/product/",
        json={"name": "Desk Lamp", "price": 24.99, "stock": 30},
    )
    product_id = create_res.json()["id"]

    delete_res = await auth_client.delete(f"/product/?id={product_id}")
    assert delete_res.status_code == 200
    assert delete_res.json()["message"] == f"Product {product_id} deleted successfully"

    get_res = await auth_client.get(f"/product/?id={product_id}")
    assert get_res.status_code == 404


@pytest.mark.asyncio
async def test_delete_product_not_found(auth_client: AsyncClient):
    response = await auth_client.delete(f"/product/?id={uuid4()}")
    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"
