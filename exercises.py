"""
exercises.py
One class per dumbbell exercise. Each class:
  - tracks a small state machine (down/up) to count reps
  - inspects joint angles each frame and returns a list of
    short, real-time form-correction strings (empty list = good form)

All classes expose the same interface so main.py can swap them freely:
    exercise.update(landmarks, w, h) -> (feedback_list, rep_count, stage)
"""

from pose_utils import calculate_angle, landmark_xy, euclidean, smooth

# MediaPipe Pose landmark indices we use
L_SHOULDER, R_SHOULDER = 11, 12
L_ELBOW, R_ELBOW = 13, 14
L_WRIST, R_WRIST = 15, 16
L_HIP, R_HIP = 23, 24
L_KNEE, R_KNEE = 25, 26
L_EAR, R_EAR = 7, 8


class BaseExercise:
    name = "Exercise"

    def __init__(self):
        self.stage = "start"      # e.g. "down" / "up"
        self.reps = 0
        self._angle_hist_l = []
        self._angle_hist_r = []

    def reset(self):
        self.__init__()


class BicepCurl(BaseExercise):
    name = "Dumbbell Bicep Curl"

    # angle thresholds (elbow angle: shoulder-elbow-wrist)
    DOWN_ANGLE = 150   # arm mostly straight = bottom of rep
    UP_ANGLE = 55      # arm curled = top of rep
    ELBOW_DRIFT_LIMIT = 0.06  # fraction of frame width the elbow may drift

    def __init__(self):
        super().__init__()
        self._elbow_x_ref_l = None
        self._elbow_x_ref_r = None

    def update(self, lm, w, h):
        feedback = []

        shoulder_l = landmark_xy(lm, L_SHOULDER, w, h)
        elbow_l = landmark_xy(lm, L_ELBOW, w, h)
        wrist_l = landmark_xy(lm, L_WRIST, w, h)
        shoulder_r = landmark_xy(lm, R_SHOULDER, w, h)
        elbow_r = landmark_xy(lm, R_ELBOW, w, h)
        wrist_r = landmark_xy(lm, R_WRIST, w, h)
        hip_l = landmark_xy(lm, L_HIP, w, h)
        hip_r = landmark_xy(lm, R_HIP, w, h)

        angle_l = smooth(calculate_angle(shoulder_l, elbow_l, wrist_l), self._angle_hist_l)
        angle_r = smooth(calculate_angle(shoulder_r, elbow_r, wrist_r), self._angle_hist_r)
        angle = (angle_l + angle_r) / 2

        # --- elbow drift (elbow should stay pinned near torso) ---
        if self._elbow_x_ref_l is None:
            self._elbow_x_ref_l = shoulder_l[0]
            self._elbow_x_ref_r = shoulder_r[0]

        drift_l = abs(elbow_l[0] - shoulder_l[0]) / w
        drift_r = abs(elbow_r[0] - shoulder_r[0]) / w
        if drift_l > self.ELBOW_DRIFT_LIMIT or drift_r > self.ELBOW_DRIFT_LIMIT:
            feedback.append("Keep elbows tucked in - don't let them drift forward/out")

        # --- torso lean / momentum swing (shoulder-hip vertical alignment) ---
        torso_tilt = abs(shoulder_l[0] - hip_l[0]) / w
        if torso_tilt > 0.08:
            feedback.append("Avoid swinging your back - control the weight, don't use momentum")

        # --- rep counting ---
        if angle > self.DOWN_ANGLE:
            self.stage = "down"
        if angle < self.UP_ANGLE and self.stage == "down":
            self.stage = "up"
            self.reps += 1

        if not feedback:
            feedback.append("Good form")

        return feedback, self.reps, self.stage, angle


class ShoulderPress(BaseExercise):
    name = "Dumbbell Shoulder Press"

    DOWN_ANGLE = 95    # elbow bent ~90 deg at rack position
    UP_ANGLE = 160     # arm extended overhead

    def update(self, lm, w, h):
        feedback = []

        shoulder_l = landmark_xy(lm, L_SHOULDER, w, h)
        elbow_l = landmark_xy(lm, L_ELBOW, w, h)
        wrist_l = landmark_xy(lm, L_WRIST, w, h)
        shoulder_r = landmark_xy(lm, R_SHOULDER, w, h)
        elbow_r = landmark_xy(lm, R_ELBOW, w, h)
        wrist_r = landmark_xy(lm, R_WRIST, w, h)
        hip_l = landmark_xy(lm, L_HIP, w, h)
        hip_r = landmark_xy(lm, R_HIP, w, h)

        angle_l = smooth(calculate_angle(shoulder_l, elbow_l, wrist_l), self._angle_hist_l)
        angle_r = smooth(calculate_angle(shoulder_r, elbow_r, wrist_r), self._angle_hist_r)
        angle = (angle_l + angle_r) / 2

        # --- back arch check: shoulder should stay roughly above hip ---
        lean_l = (shoulder_l[0] - hip_l[0]) / w
        lean_r = (shoulder_r[0] - hip_r[0]) / w
        if abs(lean_l) > 0.09 or abs(lean_r) > 0.09:
            feedback.append("Don't arch your lower back - brace your core")

        # --- wrists should stay above/in line with elbows near lockout ---
        if angle > 140:
            if wrist_l[0] < elbow_l[0] - 0.05 * w or wrist_r[0] > elbow_r[0] + 0.05 * w:
                feedback.append("Press straight up - keep wrists stacked over elbows")

        if angle < self.DOWN_ANGLE:
            self.stage = "down"
        if angle > self.UP_ANGLE and self.stage == "down":
            self.stage = "up"
            self.reps += 1

        if not feedback:
            feedback.append("Good form")

        return feedback, self.reps, self.stage, angle


class LateralRaise(BaseExercise):
    name = "Dumbbell Lateral Raise"

    DOWN_ANGLE = 25    # arm at side
    UP_ANGLE = 80      # arm raised to ~shoulder height
    OVER_RAISE_ANGLE = 110  # raising past shoulder height (shrugging risk)

    def update(self, lm, w, h):
        feedback = []

        shoulder_l = landmark_xy(lm, L_SHOULDER, w, h)
        elbow_l = landmark_xy(lm, L_ELBOW, w, h)
        hip_l = landmark_xy(lm, L_HIP, w, h)
        ear_l = landmark_xy(lm, L_EAR, w, h)

        shoulder_r = landmark_xy(lm, R_SHOULDER, w, h)
        elbow_r = landmark_xy(lm, R_ELBOW, w, h)
        hip_r = landmark_xy(lm, R_HIP, w, h)
        ear_r = landmark_xy(lm, R_EAR, w, h)

        # angle of arm abduction: hip-shoulder-elbow
        angle_l = smooth(calculate_angle(hip_l, shoulder_l, elbow_l), self._angle_hist_l)
        angle_r = smooth(calculate_angle(hip_r, shoulder_r, elbow_r), self._angle_hist_r)
        angle = (angle_l + angle_r) / 2

        # --- shrugging check: shoulder shouldn't rise too close to ear ---
        shrug_l = euclidean(shoulder_l, ear_l) / h
        shrug_r = euclidean(shoulder_r, ear_r) / h
        if shrug_l < 0.12 or shrug_r < 0.12:
            feedback.append("Relax your shoulders - don't shrug them up toward your ears")

        if angle > self.OVER_RAISE_ANGLE:
            feedback.append("Lower slightly - raise only to shoulder height")

        if angle < self.DOWN_ANGLE:
            self.stage = "down"
        if self.DOWN_ANGLE < angle < self.OVER_RAISE_ANGLE and angle > self.UP_ANGLE and self.stage == "down":
            self.stage = "up"
            self.reps += 1

        if not feedback:
            feedback.append("Good form")

        return feedback, self.reps, self.stage, angle


EXERCISES = {
    "1": BicepCurl,
    "2": ShoulderPress,
    "3": LateralRaise,
}
