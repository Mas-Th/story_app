from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    engine: str
    model_loaded: bool
    output_format: str
    sample_rate_hz: int
    pending: int
    capacity: int
