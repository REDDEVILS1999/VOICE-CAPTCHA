from pydantic import BaseModel, field_validator
from pathlib import Path

class ConfigWriteRequest(BaseModel):
    captcha_length: int
    retry_attempts: int
    prompt_file: str

    @field_validator("captcha_length")
    @classmethod
    def validate_captcha_length(cls, v: int) -> int:
        if v < 3 or v > 10:
            raise ValueError("captcha_length must be between 3 and 10")
        return v

    @field_validator("retry_attempts")
    @classmethod
    def validate_retry_attempts(cls, v: int) -> int:
        if v < 0:
            raise ValueError("retry_attempts must be non-negative")
        return v

    @field_validator("prompt_file")
    @classmethod
    def validate_prompt_file(cls, v: str) -> str:
        base_dir = Path("/opt/voicecaptcha/prompts").resolve()
        p = Path(v).resolve()

        if p.suffix.lower() != ".wav":
            raise ValueError("prompt_file must be a .wav file")

        if base_dir not in p.parents:
            raise ValueError("prompt_file must be under /opt/voicecaptcha/prompts/")

        if not p.is_file():
            raise ValueError("prompt_file does not exist")

        return str(p)

