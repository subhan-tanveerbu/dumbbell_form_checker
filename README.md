# Dumbbell Form Checker

Real-time computer vision app that watches your webcam feed, tracks your
body with MediaPipe Pose, and gives live on-screen form corrections plus
rep counting for common dumbbell exercises:

- **Bicep Curl** — checks elbow drift (elbows flaring out) and body swing/momentum
- **Shoulder Press** — checks lower-back arching and wrist alignment under elbows
- **Lateral Raise** — checks shoulder shrugging and raising past shoulder height

## 1. Install (one-time setup)

Requires Python 3.9–3.12 (MediaPipe doesn't yet support 3.13 on all platforms).

```bash
cd dumbbell_form_checker
python3 -m venv venv
source venv/bin/activate        # on Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Run

```bash
python main.py
```

A window will open showing your webcam feed with pose landmarks overlaid.

## 3. Controls

| Key | Action                          |
|-----|----------------------------------|
| `1` | Switch to Bicep Curl             |
| `2` | Switch to Shoulder Press         |
| `3` | Switch to Lateral Raise          |
| `r` | Reset rep counter                |
| `q` | Quit                             |

## Tips for best tracking

- Stand far enough back that your **full torso, both arms, and hips** are visible in frame.
- Make sure you're well-lit and facing the camera roughly head-on.
- Side-angle framing works for bicep curls too, but front-facing is most reliable for all three exercises.

## How it works

1. **MediaPipe Pose** extracts 33 body landmarks per frame (shoulders, elbows, wrists, hips, etc).
2. For each exercise, we compute the relevant joint angle (e.g. shoulder-elbow-wrist for curls) using `pose_utils.calculate_angle`.
3. A small moving-average smoother reduces landmark jitter.
4. A simple state machine (`down` → `up` → `down`) counts reps based on angle thresholds.
5. Alongside the main tracked angle, each exercise class checks a couple of common form mistakes (elbow flare, back arch, shrugging, etc.) using auxiliary distances/angles, and surfaces the first one found as an on-screen correction.

## Extending it

To add a new exercise:

1. Add a new class to `exercises.py` that subclasses `BaseExercise` and implements `update(self, lm, w, h)`, returning `(feedback_list, reps, stage, angle)`.
2. Register it in the `EXERCISES` dict at the bottom of `exercises.py` with a new key (e.g. `"4"`).
3. Update the on-screen key hint text in `main.py`'s `draw_panel`.

## Notes / limitations

- This tracks 2D landmarks only — it can't detect depth-based issues (e.g. weight path drifting toward/away from the camera) unless you angle the camera to capture that plane.
- Works best with one person in frame.
- Thresholds are tuned for a fairly "textbook" body position; you may want to nudge the angle constants in `exercises.py` if it's too strict/lenient for your body proportions or camera angle.
