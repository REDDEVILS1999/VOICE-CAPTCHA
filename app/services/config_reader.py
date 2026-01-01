from config_store import get_config as get_config_from_store

def get_config():
    """Get configuration using the unified config_store"""
    config = get_config_from_store()

    if config:
        # Map field names to match the expected API response
        return {
            "captcha_length": config["captcha_length"],
            "retry_attempts": config["retry_attempts"],
            "prompt_file": config["prompt_wav_path"]  # Map prompt_wav_path to prompt_file
        }

    return None
