"""
Central settings object. Everything reads config from here — never hardcode
secrets or URLs in route files. Values come from environment variables
(.env locally, dashboard env vars on Render/Railway in production).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DATABASE_URL: str

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    # Gemini
    GEMINI_API_KEY: str = ""

    # Amazon Product Advertising API — currently unused (RapidAPI provider below
    # is the active one); kept here in case you switch to PA-API later.
    AMAZON_ACCESS_KEY: str = ""
    AMAZON_SECRET_KEY: str = ""
    AMAZON_ASSOCIATE_TAG: str = ""
    AMAZON_REGION: str = "IN"

    # RapidAPI "Real-Time Amazon Data" — alternative to PA-API, no Associates
    # approval needed. See app/services/recommendation/providers/rapidapi_amazon_provider.py
    RAPIDAPI_KEY: str = ""
    RAPIDAPI_AMAZON_HOST: str = "real-time-amazon-data.p.rapidapi.com"

    # CORS — comma separated list of allowed frontend origins
    CORS_ORIGINS: str = "http://localhost:3000"

    # Redis (optional, used for rate limiting / caching once you need it)
    REDIS_URL: str = ""

    STORAGE_BUCKET_URL: str = ""

    # Vision pipeline — MediaPipe Tasks model files (see models/README.md
    # for the download step; these are not bundled with the pip package)
    POSE_LANDMARKER_MODEL_PATH: str = "models/pose_landmarker.task"
    SELFIE_SEGMENTER_MODEL_PATH: str = "models/selfie_segmenter.tflite"
    FACE_DETECTOR_MODEL_PATH: str = "models/blaze_face_short_range.tflite"

    APP_VERSION: str = "1.0.0"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
