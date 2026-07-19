"""
main.py
Real-time dumbbell workout form checker.

Controls (while the webcam window is focused):
    1 - switch to Bicep Curl
    2 - switch to Shoulder Press
    3 - switch to Lateral Raise
    r - reset rep counter for current exercise
    q - quit

Run:
    python main.py
"""

import cv2
import mediapipe as mp

from exercises import EXERCISES, BicepCurl

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils


def draw_panel(frame, exercise, feedback, angle):
    h, w = frame.shape[:2]
    panel_h = 130
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, panel_h), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    cv2.putText(frame, exercise.name, (15, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(frame, f"Reps: {exercise.reps}", (15, 65),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.putText(frame, f"Angle: {int(angle)} deg  |  Stage: {exercise.stage}", (15, 95),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

    # Feedback banner at the bottom - green if good, red/yellow if correction needed
    is_good = feedback == ["Good form"]
    color = (0, 200, 0) if is_good else (0, 0, 255)
    banner_y = h - 50
    cv2.rectangle(frame, (0, banner_y - 30), (w, h), (20, 20, 20), -1)
    text = feedback[0] if feedback else ""
    cv2.putText(frame, text, (15, h - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    cv2.putText(frame, "Keys: 1=Curl 2=Press 3=Lateral Raise  r=reset  q=quit",
                (15, panel_h + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open webcam. Check your camera index/permissions.")
        return

    exercise = BicepCurl()

    with mp_pose.Pose(min_detection_confidence=0.6, min_tracking_confidence=0.6) as pose:
        while cap.isOpened():
            ok, frame = cap.read()
            if not ok:
                break

            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = pose.process(rgb)

            feedback = ["No person detected"]
            angle = 0

            if results.pose_landmarks:
                lm = results.pose_landmarks.landmark
                feedback, reps, stage, angle = exercise.update(lm, w, h)

                mp_drawing.draw_landmarks(
                    frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                    mp_drawing.DrawingSpec(color=(0, 200, 0), thickness=2, circle_radius=2),
                    mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2),
                )

            draw_panel(frame, exercise, feedback, angle)
            cv2.imshow("Dumbbell Form Checker", frame)

            key = cv2.waitKey(10) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('r'):
                exercise.reset()
            if key in [ord(k) for k in EXERCISES.keys()]:
                new_cls = EXERCISES[chr(key)]
                if not isinstance(exercise, new_cls):
                    exercise = new_cls()

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
