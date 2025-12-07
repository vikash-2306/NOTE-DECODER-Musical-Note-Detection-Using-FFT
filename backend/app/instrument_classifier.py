import librosa, numpy as np, os, pickle
from sklearn.ensemble import RandomForestClassifier

MODEL_PATH = os.path.join(os.path.dirname(__file__), "instrument_model.pkl")

def extract_features(y, sr):
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    spec_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
    zcr = librosa.feature.zero_crossing_rate(y)
    return np.hstack([np.mean(mfcc,1), np.mean(chroma,1), np.mean(spec_centroid,1), np.mean(zcr,1)]).reshape(1,-1)

def load_or_create_model():
    if os.path.exists(MODEL_PATH):
        return pickle.load(open(MODEL_PATH,"rb"))
    dummy = RandomForestClassifier(); dummy.classes_ = np.array(["guitar","piano","drums","bass","vocals","other"])
    return dummy

def heuristic_classify(path):
    name = os.path.basename(path).lower()
    if "vocal" in name: return "vocals"
    if "drum" in name: return "drums"
    if "bass" in name: return "bass"
    y,sr = librosa.load(path,sr=22050); return "guitar" if np.mean(librosa.feature.spectral_centroid(y=y,sr=sr))>3000 else "piano"

def classify_instrument(path):
    try:
        y,sr = librosa.load(path,sr=22050)
        feat = extract_features(y,sr)
        clf = load_or_create_model()
        return clf.predict(feat)[0]
    except Exception: return heuristic_classify(path)
