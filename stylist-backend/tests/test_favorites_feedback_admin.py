def test_add_and_list_favorite(registered_user):
    client, headers, _ = registered_user
    resp = client.post(
        "/api/v1/favorites", headers=headers,
        json={"product_external_id": "MOCK1", "product_title": "Test Blouse", "product_url": "https://amazon.in/x"},
    )
    assert resp.status_code == 201
    favorite_id = resp.json()["id"]

    listing = client.get("/api/v1/favorites", headers=headers)
    assert listing.status_code == 200
    assert any(f["id"] == favorite_id for f in listing.json())


def test_delete_favorite(registered_user):
    client, headers, _ = registered_user
    add = client.post(
        "/api/v1/favorites", headers=headers,
        json={"product_external_id": "MOCK1", "product_title": "Test Blouse", "product_url": "https://amazon.in/x"},
    )
    favorite_id = add.json()["id"]

    delete = client.delete(f"/api/v1/favorites/{favorite_id}", headers=headers)
    assert delete.status_code == 204

    listing = client.get("/api/v1/favorites", headers=headers)
    assert not any(f["id"] == favorite_id for f in listing.json())


def test_delete_nonexistent_favorite_404s(registered_user):
    client, headers, _ = registered_user
    resp = client.delete("/api/v1/favorites/not-a-real-id", headers=headers)
    assert resp.status_code == 404


def test_favorites_isolated_per_user(registered_user, client):
    import uuid
    client1, headers1, _ = registered_user
    client1.post(
        "/api/v1/favorites", headers=headers1,
        json={"product_external_id": "MOCK1", "product_title": "User1 Item", "product_url": "https://amazon.in/x"},
    )

    second_email = f"test-{uuid.uuid4().hex[:12]}@example.com"
    register2 = client.post("/api/v1/auth/register", json={"email": second_email, "password": "testpassword123"})
    headers2 = {"Authorization": f"Bearer {register2.json()['access_token']}"}

    listing2 = client.get("/api/v1/favorites", headers=headers2)
    assert listing2.json() == []


def test_submit_feedback(registered_user):
    client, headers, _ = registered_user
    resp = client.post(
        "/api/v1/feedback", headers=headers,
        json={"product_external_id": "MOCK1", "rating": 5, "fit_tag": "perfect_fit", "would_buy_again": True},
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "recorded"


def test_feedback_rating_out_of_range_rejected(registered_user):
    client, headers, _ = registered_user
    resp = client.post("/api/v1/feedback", headers=headers, json={"product_external_id": "MOCK1", "rating": 10})
    assert resp.status_code == 422


def test_admin_stats_requires_admin(registered_user):
    client, headers, _ = registered_user
    resp = client.get("/api/v1/admin/stats", headers=headers)
    assert resp.status_code == 403


def test_admin_stats_accessible_to_admin(registered_user):
    import asyncio
    client, headers, email = registered_user

    async def _make_admin():
        from sqlalchemy import select
        from app.core.database import AsyncSessionLocal
        from app.models.user import User

        async with AsyncSessionLocal() as db:
            result = await db.execute(select(User).where(User.email == email))
            user = result.scalar_one()
            user.is_admin = True
            await db.commit()

    asyncio.run(_make_admin())

    resp = client.get("/api/v1/admin/stats", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert "user_count" in body
    assert body["user_count"] >= 1
