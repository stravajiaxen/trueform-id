"""Install the two official, versioned MediaPipe model bundles for local fitting."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
from shutil import copyfileobj

MODEL_DIR = Path(__file__).resolve().parents[1] / ".trueform" / "vision-models"
MODELS = {"face_landmarker": "face_landmarker", "pose_landmarker": "pose_landmarker_full"}
DIGESTS = {
    "face_landmarker": "64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff",
    "pose_landmarker_full": "5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1",
}


if __name__ == "__main__":
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for task, model in MODELS.items():
        path = MODEL_DIR / (model + ".task")
        url = f"https://storage.googleapis.com/mediapipe-models/{task}/{model}/float16/1/{model}.task"
        with urlopen(url, timeout=120) as response, path.with_suffix(".part").open("wb") as output:
            copyfileobj(response, output)
        partial = path.with_suffix(".part")
        if sha256(partial.read_bytes()).hexdigest() != DIGESTS[model]:
            raise ValueError("Model download failed verification: "+model)
        partial.replace(path)
        print(path.name)
