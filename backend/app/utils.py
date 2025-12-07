import os, uuid

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def unique_filename(prefix='file', ext='wav'):
    return f"{prefix}_{uuid.uuid4().hex}.{ext}"
