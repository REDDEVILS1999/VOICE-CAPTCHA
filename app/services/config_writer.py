from config_store import update_config

def save_config(data: dict):
    """Save configuration using the unified config_store"""
    try:
        # Map the data fields to match our config_store function
        captcha_length = data.get("captcha_length")
        retry_attempts = data.get("retry_attempts")
        prompt_wav_path = data.get("prompt_file")  # Map prompt_file to prompt_wav_path

        success = update_config(
            captcha_length=captcha_length,
            retry_attempts=retry_attempts,
            prompt_wav_path=prompt_wav_path,
        )

        if not success:
            raise Exception("Failed to update configuration")

        return {"status": "success", "message": "Configuration updated"}

    except Exception as e:
        raise Exception(f"Configuration save failed: {str(e)}")
