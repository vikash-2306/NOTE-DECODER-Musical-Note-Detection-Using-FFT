import os, subprocess, uuid, math, random, logging
import numpy as np
import librosa, librosa.display
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pretty_midi
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from music21 import stream, note, instrument, tempo, environment

logging.basicConfig(level=logging.INFO)

# ----------------------------
# MuseScore configuration
# ----------------------------
environment.set('musicxmlPath', r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe")
environment.set('musescoreDirectPNGPath', r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe")

# ----------------------------
# Helpers
# ----------------------------
def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def unique_filename(prefix, ext):
    return f"{prefix}_{uuid.uuid4().hex}.{ext}"

# ----------------------------
# Fake Instrument Classifier
# ----------------------------
def classify_instrument_percentages(path):
    """Simulate instrument classification with random percentage scores."""
    instruments = {
        "Piano": random.uniform(50, 100),
        "Guitar": random.uniform(0, 40),
        "Drums": random.uniform(0, 40),
        "Bass": random.uniform(0, 40),
        "Violin": random.uniform(0, 30)
    }
    total = sum(instruments.values())
    instruments = {k: round((v / total) * 100, 2) for k, v in instruments.items()}
    predicted = max(instruments, key=instruments.get)
    return predicted, instruments

# ----------------------------
# FFT note detection
# ----------------------------
def freq_to_midi(freq):
    if freq <= 0:
        return None
    return 69 + 12 * math.log2(freq / 440.0)

def midi_to_note_name(midi_num):
    if midi_num is None:
        return None
    notes = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
    n = int(round(midi_num))
    octave = (n // 12) - 1
    return f"{notes[n % 12]}{octave}"

def detect_notes_fft(filepath, sr=44100, frame_size=4096, hop_size=2048, threshold_db=-40):
    y, _ = librosa.load(filepath, sr=sr, mono=True)
    stft = librosa.stft(y, n_fft=frame_size, hop_length=hop_size, window='hann')
    mag = np.abs(stft)
    mag_db = librosa.amplitude_to_db(mag, ref=np.max)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=frame_size)
    times = librosa.frames_to_time(np.arange(mag_db.shape[1]), sr=sr, hop_length=hop_size, n_fft=frame_size)

    detected = []
    for t in range(mag_db.shape[1]):
        col = mag_db[:, t]
        if np.max(col) < threshold_db:
            continue
        idx = np.argmax(col)
        freq = freqs[idx]
        midi = freq_to_midi(freq)
        note_name = midi_to_note_name(midi)
        detected.append({
            "time": float(times[t]), "freq": float(freq),
            "midi": midi, "note": note_name, "db": float(col[idx])
        })

    # Merge events
    events = []
    if not detected:
        return {"events": []}

    prev_note, start_t, prev_midi, event_db = detected[0]["note"], detected[0]["time"], detected[0]["midi"], detected[0]["db"]
    prev_t = start_t
    for d in detected[1:]:
        if d["note"] != prev_note:
            events.append({
                "note": prev_note, "start_time": start_t, "end_time": prev_t,
                "midi": prev_midi, "max_db": event_db
            })
            prev_note, prev_midi, start_t, event_db = d["note"], d["midi"], d["time"], d["db"]
        else:
            if event_db is None or d["db"] > event_db:
                event_db = d["db"]
        prev_t = d["time"]
    events.append({
        "note": prev_note, "start_time": start_t, "end_time": prev_t,
        "midi": prev_midi, "max_db": event_db
    })
    return {"events": events}

# ----------------------------
# MIDI + Sheet generation
# ----------------------------
def events_to_midi(events, midi_path, instrument_name="Piano"):
    pm = pretty_midi.PrettyMIDI()
    inst = pretty_midi.Instrument(program=0, name=instrument_name)
    for e in events:
        if not e.get("midi"):
            continue
        midi_pitch = int(round(e["midi"]))
        if not (0 <= midi_pitch <= 127):
            continue
        inst.notes.append(pretty_midi.Note(
            velocity=100, pitch=midi_pitch,
            start=e["start_time"], end=e["end_time"] + 0.05
        ))
    pm.instruments.append(inst)
    pm.write(midi_path)
    return midi_path

def seconds_to_quarter_length(duration_seconds, tempo_bpm):
    return duration_seconds * (tempo_bpm / 60.0)

def quantize_quarter_length(q_len, resolution=16):
    step = 1.0 / resolution
    q = round(q_len / step) * step
    return max(q, step)

def events_to_sheet_pdf(events, pdf_path, instrument_name="Piano"):
    s = stream.Score()
    part = stream.Part()
    try:
        inst_obj = instrument.fromString(instrument_name)
    except:
        inst_obj = instrument.Piano()
    part.insert(0, inst_obj)
    part.insert(0, tempo.MetronomeMark(number=120))

    for e in events:
        midi_num = e.get("midi")
        if midi_num is None:
            continue
        n = note.Note(int(round(midi_num)))
        n.quarterLength = quantize_quarter_length(seconds_to_quarter_length(e["end_time"] - e["start_time"], 120))
        part.append(n)

    s.append(part)
    xml_path = pdf_path.replace(".pdf", ".musicxml")
    try:
        s.write("musicxml", fp=xml_path)
    except Exception as e:
        print("❌ XML export failed:", e)
    try:
        s.write("musicxml.pdf", fp=pdf_path)
        return pdf_path
    except Exception as e:
        print("⚠️ PDF export failed:", e)
        return xml_path

# ----------------------------
# FastAPI setup
# ----------------------------
app = FastAPI(title="Note Decoder API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE = os.path.dirname(__file__)
UPLOAD = os.path.abspath(os.path.join(BASE, "..", "uploads"))
RESULTS = os.path.abspath(os.path.join(BASE, "..", "results"))
for d in (UPLOAD, RESULTS):
    ensure_dir(d)

# ----------------------------
# Routes
# ----------------------------
@app.post("/upload/")
async def upload_audio(file: UploadFile = File(...)):
    name = unique_filename("audio", file.filename.split(".")[-1])
    path = os.path.join(UPLOAD, name)
    with open(path, "wb") as f:
        f.write(await file.read())
    return {"filename": name}

@app.post("/process/")
async def process_audio(filename: str = Form(...), stem: str = Form(...)):
    in_path = os.path.join(UPLOAD, filename)
    if not os.path.exists(in_path):
        return JSONResponse({"error": "file not found"}, 404)

    # Bypass Demucs, process directly
    logging.info(f"🎧 Processing raw audio: {in_path}")
    predicted_instrument, probs = classify_instrument_percentages(in_path)
    detection = detect_notes_fft(in_path)

    midi_out = os.path.join(RESULTS, f"{filename}_{stem}.mid")
    events_to_midi(detection["events"], midi_out, predicted_instrument)

    pdf_out = os.path.join(RESULTS, f"{filename}_{stem}.pdf")
    sheet_path = events_to_sheet_pdf(detection["events"], pdf_out, predicted_instrument)

    # Spectrogram
    y, sr = librosa.load(in_path, sr=44100, mono=True)
    S = librosa.amplitude_to_db(np.abs(librosa.stft(y)), ref=np.max)
    fig, ax = plt.subplots(figsize=(10, 4))
    img = librosa.display.specshow(S, sr=sr, x_axis="time", y_axis="hz", ax=ax)
    ax.set_title(f"Spectrogram: {stem}")
    plt.colorbar(img, format="%+2.0f dB", ax=ax)
    img_path = os.path.join(RESULTS, f"{filename}_{stem}.png")
    fig.savefig(img_path, bbox_inches="tight")
    plt.close(fig)

    return {
        "predicted_instrument": predicted_instrument,
        "instrument_probabilities": probs,
        "events": detection["events"],
        "midi_url": f"/download/midi/{os.path.basename(midi_out)}",
        "spectrogram_url": f"/download/img/{os.path.basename(img_path)}",
        "sheet_url": f"/download/pdf/{os.path.basename(sheet_path)}" if sheet_path.endswith(".pdf")
                     else f"/download/xml/{os.path.basename(sheet_path)}"
    }

@app.get("/download/midi/{name}")
def dl_midi(name: str):
    return FileResponse(os.path.join(RESULTS, name), media_type="audio/midi")

@app.get("/download/img/{name}")
def dl_img(name: str):
    return FileResponse(os.path.join(RESULTS, name), media_type="image/png")

@app.get("/download/pdf/{name}")
def dl_pdf(name: str):
    return FileResponse(os.path.join(RESULTS, name), media_type="application/pdf")

@app.get("/download/xml/{name}")
def dl_xml(name: str):
    return FileResponse(os.path.join(RESULTS, name), media_type="application/xml")
