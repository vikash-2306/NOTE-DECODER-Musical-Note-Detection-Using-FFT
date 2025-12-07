import os, subprocess
from .utils import ensure_dir

def separate(audio_path: str, out_dir: str):
    """
    Separate audio into 4 stems using Demucs (mdx_extra).
    Returns dict of stem name → file path.
    """
    ensure_dir(out_dir)
    print("🎵 Running Demucs 4-stem separation...")

    # Run Demucs
    subprocess.run([
        "demucs",
        "--name=mdx_extra",   # 4-stem: vocals, drums, bass, other
        "-o", out_dir,
        audio_path
    ], check=True)

    # Demucs output path: out_dir/mdx_extra/<track_name>
    base = os.path.splitext(os.path.basename(audio_path))[0]
    model_dir = os.path.join(out_dir, "mdx_extra", base)  # ✅ removed extra 'demucs'

    if not os.path.exists(model_dir):
        raise FileNotFoundError(f"Demucs output not found: {model_dir}")

    # Collect stems
    stems = {}
    for f in os.listdir(model_dir):
        if f.endswith(".wav"):
            stems[f.replace(".wav", "")] = os.path.join(model_dir, f)

    return stems

