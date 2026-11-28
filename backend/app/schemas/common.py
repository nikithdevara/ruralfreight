from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelSchema(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
    )


class HealthResponse(CamelSchema):
    status: str
    service: str
    environment: str
    version: str


class ReadinessResponse(CamelSchema):
    status: str
    database_connected: bool
    postgis_version: str | None = None
    detail: str | None = None
