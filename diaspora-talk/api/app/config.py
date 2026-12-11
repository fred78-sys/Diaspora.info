from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Diaspora Talk"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://diaspora:diaspora_dev_only@localhost:5432/diaspora"
    redis_url: str = "redis://localhost:6379/0"
    RENDER_DATABASE_URL: "postgresql+psycopg://diaspora_admin:9wAq6wZysawc9FOZ94q8fCbuUwD2Rw25@dpg-dcdvtt6gekts73bskktg-a.virginia-postgres.render.com/diaspora_talk"
    BOOTSTRAP_ADMIN_PASSWORD: "Bubblegum#11965"
    secret_key: str = "development-only-change-me"
    cors_allowed_origins: str = "http://localhost:3000"
    log_level: str = "INFO"
    llm_provider: str = "none"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = ""
    public_site_url: str = "http://localhost:3000"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "Diaspora Talk"
    rss_user_agent: str = "DiasporaTalkNewsCollector/1.0"
    login_rate_limit: int = 10
    login_rate_window_seconds: int = 900
    newsletter_ip_limit: int = 10
    newsletter_email_limit: int = 3
    newsletter_rate_window_seconds: int = 86400

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.app_env.lower() == "production":
            if len(self.secret_key) < 32 or self.secret_key == "development-only-change-me":
                raise ValueError("Production SECRET_KEY must be a unique random value of at least 32 characters.")
            if not self.cors_origins or "*" in self.cors_origins:
                raise ValueError("Production CORS_ALLOWED_ORIGINS must contain exact trusted origins.")
            if not self.public_site_url.startswith("https://"):
                raise ValueError("Production PUBLIC_SITE_URL must use HTTPS.")
            if any(not origin.startswith("https://") for origin in self.cors_origins):
                raise ValueError("All production CORS origins must use HTTPS.")
        return self

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

settings = Settings()
