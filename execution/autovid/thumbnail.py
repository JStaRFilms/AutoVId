"""$0 thumbnail helper.

The paid-looking workflow in the video uses MediaPipe + Gemini/Nano Banana style
image generation. For a strict $0 setup, this module does the useful local part:
match the target thumbnail's face direction to your closest reference selfie and
produce an image-generation/faceswap prompt you can use only with free tools.

If mediapipe/opencv are installed, yaw/pitch are estimated from landmarks. If not,
we fall back to filename tags like front, left, right, up, down.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Pose:
    image: str
    yaw: float
    pitch: float
    source: str


def filename_pose(path: Path) -> Pose:
    name = path.stem.lower()
    yaw = 0.0
    pitch = 0.0
    if "left" in name:
        yaw = -25.0
    if "right" in name:
        yaw = 25.0
    if "up" in name:
        pitch = -15.0
    if "down" in name:
        pitch = 15.0
    if "front" in name or "center" in name:
        yaw = 0.0
    return Pose(str(path), yaw, pitch, "filename-fallback")


def estimate_pose(path: str | Path) -> Pose:
    path = Path(path)
    try:
        import cv2  # type: ignore
        import mediapipe as mp  # type: ignore
    except Exception:
        return filename_pose(path)

    image = cv2.imread(str(path))
    if image is None:
        return filename_pose(path)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    face_mesh = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1, refine_landmarks=True)
    result = face_mesh.process(rgb)
    if not result.multi_face_landmarks:
        return filename_pose(path)
    h, w = image.shape[:2]
    lm = result.multi_face_landmarks[0].landmark
    # Lightweight geometric proxy: nose relative to eye center, vertical nose/chin relation.
    left_eye = lm[33]
    right_eye = lm[263]
    nose = lm[1]
    chin = lm[152]
    eye_cx = (left_eye.x + right_eye.x) / 2
    eye_cy = (left_eye.y + right_eye.y) / 2
    eye_dist = max(1e-6, abs(right_eye.x - left_eye.x))
    yaw = max(-60, min(60, (nose.x - eye_cx) / eye_dist * 70))
    face_h = max(1e-6, abs(chin.y - eye_cy))
    pitch = max(-45, min(45, (nose.y - eye_cy) / face_h * 35 - 15))
    return Pose(str(path), round(float(yaw), 2), round(float(pitch), 2), "mediapipe")


def distance(a: Pose, b: Pose) -> float:
    return math.sqrt((a.yaw - b.yaw) ** 2 + (a.pitch - b.pitch) ** 2)


def match_references(target: str | Path, refs_dir: str | Path, *, top_k: int = 2) -> tuple[Pose, list[tuple[Pose, float]]]:
    refs_dir = Path(refs_dir)
    images = [p for p in refs_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
    if not images:
        raise FileNotFoundError(f"No reference images found in {refs_dir}")
    target_pose = estimate_pose(target)
    scored: list[tuple[Pose, float]] = []
    for image in images:
        pose = estimate_pose(image)
        scored.append((pose, distance(target_pose, pose)))
    scored.sort(key=lambda x: x[1])
    return target_pose, scored[:top_k]


def make_prompt(target: str | Path, matches: list[tuple[Pose, float]], *, title_text: str = "") -> str:
    refs = "\n".join(f"- {m.image} (yaw {m.yaw}, pitch {m.pitch}, distance {d:.2f})" for m, d in matches)
    text_line = f"Replace thumbnail text with: {title_text}" if title_text else "Keep or improve the existing thumbnail text."
    return f"""Use the target thumbnail as the composition/style reference: {target}
Use the closest matching creator face reference(s):
{refs}

Task:
- Preserve the target thumbnail's composition, lighting, contrast, and emotional intensity.
- Replace the person/face with the creator from the reference image(s).
- Match head yaw/pitch closely; do not invent a different face angle.
- Keep the result realistic and non-uncanny.
- {text_line}
- Output a YouTube thumbnail, 16:9, high contrast, bold readable text.
"""


def write_thumbnail_prompt(target: str | Path, refs_dir: str | Path, output: str | Path, *, title_text: str = "") -> dict[str, object]:
    target_pose, matches = match_references(target, refs_dir)
    prompt = make_prompt(target, matches, title_text=title_text)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(prompt, encoding="utf-8")
    return {
        "target_pose": target_pose.__dict__,
        "matches": [{"pose": pose.__dict__, "distance": round(dist, 3)} for pose, dist in matches],
        "prompt_file": str(output),
    }
