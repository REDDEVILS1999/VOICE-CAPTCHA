from pydantic import BaseModel

class ConfigResponse(BaseModel):
    captcha_length: int
    retry_attempts: int
    prompt_file: str

