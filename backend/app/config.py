from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://projectxrs:localdev@localhost:5432/projectxrs'
    supabase_url: str = ''
    supabase_audience: str = 'authenticated'
    supabase_publishable_key: str = ''
    frontend_origin: str = 'http://localhost:3000'
    artifact_directory: str = '/research-private'
    artifact_manifest_sha256: str = ''
    scientific_python: str = ''
    consent_version: str = ''
    consent_text: str = ''
    pseudonym_secret: str = ''
    study_enabled: bool = False
    instrument_file: str = ''
    study_id: str = ''
    terms_version: str = ''
    terms_text: str = ''
    privacy_version: str = ''
    privacy_text: str = ''
    environment: str = 'development'
    local_evaluation: bool = False


@lru_cache
def settings():
    return Settings()
