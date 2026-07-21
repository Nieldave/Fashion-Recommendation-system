from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    age: int | None = Field(default=None, description="User's age in years", examples=[24])
    gender: str | None = Field(default=None, examples=["female"])
    height_cm: float | None = Field(default=None, description="Height in centimeters", examples=[165])
    weight_kg: float | None = Field(default=None, description="Weight in kilograms", examples=[58])
    occupation: str | None = Field(default=None, examples=["student"])
    favorite_colors: list[str] | None = Field(default=None, examples=[["white", "navy"]])
    favorite_brands: list[str] | None = Field(default=None, examples=[["Zara", "H&M"]])
    budget: float | None = Field(default=None, description="Budget in INR for a single item", examples=[2500])
    style_preferences: list[str] | None = Field(default=None, examples=[["Casual", "Old Money"]])
    occasions: list[str] | None = Field(default=None, examples=[["Office", "Interview"]])

    model_config = {
        "json_schema_extra": {
            "example": {
                "age": 24,
                "gender": "female",
                "height_cm": 165,
                "weight_kg": 58,
                "occupation": "student",
                "favorite_colors": ["white", "navy"],
                "favorite_brands": ["Zara", "H&M"],
                "budget": 2500,
                "style_preferences": ["Casual", "Old Money"],
                "occasions": ["Office", "Interview"],
            }
        }
    }


class MeasurementsUpdate(BaseModel):
    chest_cm: float | None = Field(default=None, examples=[90])
    waist_cm: float | None = Field(default=None, examples=[70])
    hip_cm: float | None = Field(default=None, examples=[95])
    shoulder_cm: float | None = Field(default=None, examples=[40])

    model_config = {
        "json_schema_extra": {
            "example": {"chest_cm": 90, "waist_cm": 70, "hip_cm": 95, "shoulder_cm": 40}
        }
    }


class BodyShapeFeedbackCreate(BaseModel):
    """Submitted when a user corrects the predicted body shape."""
    measurement_log_id: str | None = Field(
        default=None,
        description="ID from ProfileOut.latest_measurement_log_id — links the correction back to the exact "
        "measurements that produced the (wrong) prediction. Omit if unavailable.",
    )
    user_selected_shape: str = Field(
        description="One of: hourglass, pear, inverted_triangle, apple, rectangle",
        examples=["rectangle"],
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "measurement_log_id": "3fae7b1e-8c2d-4e9a-9b1a-1234567890ab",
                "user_selected_shape": "rectangle",
            }
        }
    }


class BodyShapeFeedbackOut(BaseModel):
    id: str
    predicted_shape: str
    predicted_confidence: float
    user_selected_shape: str

    model_config = {"from_attributes": True}


class ProfileOut(BaseModel):
    photo_url: str | None
    body_shape: str | None
    body_shape_confidence: float | None = Field(
        default=None, description="0-1 — how much closer to the winning shape than the runner-up. See classify()."
    )
    latest_measurement_log_id: str | None = Field(
        default=None, description="Pass this back in POST /api/v1/profile/body-shape-feedback if the user corrects it."
    )
    skin_tone: str | None
    skin_tone_confidence: float | None = Field(
        default=None, description="0-1 — margin-based confidence from the LAB undertone classifier."
    )
    age: int | None
    gender: str | None
    height_cm: float | None
    weight_kg: float | None
    occupation: str | None
    favorite_colors: list | None
    favorite_brands: list | None
    budget: float | None
    style_preferences: list | None
    occasions: list | None
    chest_cm: float | None
    waist_cm: float | None
    hip_cm: float | None
    shoulder_cm: float | None

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "photo_url": "https://bucket.example.com/profile-photos/user-id/photo.jpg",
                "body_shape": "hourglass",
                "body_shape_confidence": 0.87,
                "latest_measurement_log_id": "3fae7b1e-8c2d-4e9a-9b1a-1234567890ab",
                "skin_tone": "warm",
                "age": 24,
                "gender": "female",
                "height_cm": 165,
                "weight_kg": 58,
                "occupation": "student",
                "favorite_colors": ["white", "navy"],
                "favorite_brands": ["Zara"],
                "budget": 2500,
                "style_preferences": ["Casual"],
                "occasions": ["Office", "Interview"],
                "chest_cm": None,
                "waist_cm": None,
                "hip_cm": None,
                "shoulder_cm": None,
            }
        },
    }
