import base64

def save_audio_from_base64(base64_audio: str, filename: str):
    """
    Saves audio from base64 string to a file.
    """
    with open(filename, "wb") as f:
        f.write(base64.b64decode(base64_audio))
