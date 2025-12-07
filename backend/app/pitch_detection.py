import numpy as np
import librosa
import math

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
        if np.max(col) < threshold_db: continue
        idx = np.argmax(col)
        freq = freqs[idx]
        midi = freq_to_midi(freq)
        note = midi_to_note_name(midi)
        detected.append({"time": float(times[t]), "freq": float(freq), "midi": midi, "note": note, "db": float(col[idx])})

    events, prev_note, start_t, prev_midi, event_db = [], None, None, None, None
    for d in detected:
        if d["note"] != prev_note:
            if prev_note is not None:
                events.append({"note": prev_note, "start_time": start_t, "end_time": prev_t, "midi": prev_midi, "max_db": event_db})
            prev_note, prev_midi, start_t, event_db = d["note"], d["midi"], d["time"], d["db"]
        else:
            if d["db"] > event_db: event_db, prev_midi = d["db"], d["midi"]
        prev_t = d["time"]
    if prev_note:
        events.append({"note": prev_note, "start_time": start_t, "end_time": prev_t, "midi": prev_midi, "max_db": event_db})
    return {"events": events}
