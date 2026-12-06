"""Application settings read from environment variables or the ``.env`` file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Database connection settings.

    Each field is read from the environment variable with the same name in
    upper case (for example ``postgres_host`` from ``POSTGRES_HOST``). When the
    variable is not set, the value from the ``.env`` file is used, and then the
    default value of the field.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str
    postgres_password: str
    postgres_db: str
    # inside docker compose the api reaches the database with the host "db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    @property
    def database_url(self) -> str:
        """Connection string in the format that psycopg expects."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
