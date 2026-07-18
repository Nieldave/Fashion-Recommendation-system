def test_get_profile_auto_creates_and_returns_nulls(registered_user):
    client, headers, _ = registered_user
    resp = client.get("/api/v1/profile", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["body_shape"] is None
    assert body["skin_tone"] is None


def test_profile_requires_auth(client):
    resp = client.get("/api/v1/profile")
    assert resp.status_code == 401


def test_update_profile_partial_update(registered_user):
    client, headers, _ = registered_user
    resp = client.put("/api/v1/profile", headers=headers, json={"age": 24, "budget": 3000})
    assert resp.status_code == 200
    body = resp.json()
    assert body["age"] == 24
    assert body["budget"] == 3000

    # A second partial update shouldn't clobber the first field
    resp2 = client.put("/api/v1/profile", headers=headers, json={"occupation": "student"})
    assert resp2.status_code == 200
    body2 = resp2.json()
    assert body2["age"] == 24
    assert body2["occupation"] == "student"


def test_update_measurements(registered_user):
    client, headers, _ = registered_user
    resp = client.put("/api/v1/profile/measurements", headers=headers, json={"chest_cm": 90, "waist_cm": 70})
    assert resp.status_code == 200
    body = resp.json()
    assert body["chest_cm"] == 90
    assert body["waist_cm"] == 70


def test_photo_upload_sets_body_shape_and_confidence(onboarded_user):
    client, headers, _ = onboarded_user
    resp = client.get("/api/v1/profile", headers=headers)
    body = resp.json()
    assert body["body_shape"] == "hourglass"
    assert body["body_shape_confidence"] == 0.95
    assert body["latest_measurement_log_id"] is not None


def test_photo_upload_rejects_wrong_content_type(registered_user):
    client, headers, _ = registered_user
    resp = client.post(
        "/api/v1/profile/photo", headers=headers, files={"file": ("test.txt", b"not an image", "text/plain")}
    )
    assert resp.status_code == 400


def test_recommendations_blocked_before_onboarding(registered_user):
    client, headers, _ = registered_user
    resp = client.get("/api/v1/recommendations?category=tops", headers=headers)
    assert resp.status_code == 400


def test_body_shape_feedback_requires_existing_prediction(registered_user):
    client, headers, _ = registered_user
    resp = client.post(
        "/api/v1/profile/body-shape-feedback", headers=headers, json={"user_selected_shape": "rectangle"}
    )
    assert resp.status_code == 400


def test_body_shape_feedback_corrects_profile(onboarded_user):
    client, headers, _ = onboarded_user

    resp = client.post(
        "/api/v1/profile/body-shape-feedback", headers=headers, json={"user_selected_shape": "rectangle"}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["predicted_shape"] == "hourglass"
    assert body["user_selected_shape"] == "rectangle"

    # Profile should now reflect the correction
    profile_resp = client.get("/api/v1/profile", headers=headers)
    assert profile_resp.json()["body_shape"] == "rectangle"
