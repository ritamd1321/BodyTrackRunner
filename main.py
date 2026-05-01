import cv2
import mediapipe as mp
import pyautogui
import time
import math

# Initialize MediaPipe
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose

# ------------------------
# CONFIGURATION
# ------------------------
# Horizontal Zones (0.0 is left, 1.0 is right)
LEFT_THRESHOLD = 0.40  # Lean closer to left edge
RIGHT_THRESHOLD = 0.60 # Lean closer to right edge

# Vertical Zones (0.0 is top, 1.0 is bottom)
JUMP_THRESHOLD = 0.30  # Hands must go above this line
SQUAT_THRESHOLD = 0.65 # Head must go below this line

# Cooldown to prevent spamming keys (in seconds)
ACTION_COOLDOWN = 0.35 

# ------------------------
# SETUP
# ------------------------
cap = cv2.VideoCapture(0)
cap.set(3, 640) # Set width
cap.set(4, 480) # Set height

last_action_time = 0
current_action = "NEUTRAL"

# Colors (BGR)
COLOR_NEUTRAL = (255, 255, 255)
COLOR_ACTIVE = (0, 255, 0)
COLOR_LINES = (0, 255, 255)

print("Starting Camera... Press 'q' to quit.")

with mp_pose.Pose(min_detection_confidence=0.6,
                  min_tracking_confidence=0.6) as pose:

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            print("Ignoring empty camera frame.")
            break

        # Flip frame horizontally for mirror effect
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        
        # Convert to RGB for MediaPipe
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = pose.process(rgb)

        # Draw UI Lines (Visual Debugging)
        # Left/Right Dividers
        cv2.line(frame, (int(w * LEFT_THRESHOLD), 0), (int(w * LEFT_THRESHOLD), h), COLOR_LINES, 2)
        cv2.line(frame, (int(w * RIGHT_THRESHOLD), 0), (int(w * RIGHT_THRESHOLD), h), COLOR_LINES, 2)
        # Squat Line
        cv2.line(frame, (0, int(h * SQUAT_THRESHOLD)), (w, int(h * SQUAT_THRESHOLD)), COLOR_LINES, 2)
        
        action_text = "NEUTRAL"
        color_status = COLOR_NEUTRAL

        if result.pose_landmarks:
            landmarks = result.pose_landmarks.landmark

            # Get Coordinates
            nose = landmarks[mp_pose.PoseLandmark.NOSE]
            left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST]
            right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST]
            shoulders_y = (landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER].y + 
                           landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER].y) / 2

            # --------------------------
            # GESTURE LOGIC
            # --------------------------
            
            # Check for current time for cooldown
            current_time = time.time()
            time_diff = current_time - last_action_time

            # 1. JUMP (Hands raised high)
            if (left_wrist.y < JUMP_THRESHOLD or right_wrist.y < JUMP_THRESHOLD):
                action_text = "JUMP"
                color_status = COLOR_ACTIVE
                if time_diff > ACTION_COOLDOWN:
                    pyautogui.press("up")
                    last_action_time = current_time

            # 2. SQUAT (Head drops below threshold)
            elif nose.y > SQUAT_THRESHOLD:
                action_text = "SLIDE"
                color_status = COLOR_ACTIVE
                if time_diff > ACTION_COOLDOWN:
                    pyautogui.press("down")
                    last_action_time = current_time

            # 3. MOVE LEFT (Nose moves to left zone)
            elif nose.x < LEFT_THRESHOLD:
                action_text = "LEFT"
                color_status = COLOR_ACTIVE
                if time_diff > ACTION_COOLDOWN:
                    pyautogui.press("left")
                    last_action_time = current_time

            # 4. MOVE RIGHT (Nose moves to right zone)
            elif nose.x > RIGHT_THRESHOLD:
                action_text = "RIGHT"
                color_status = COLOR_ACTIVE
                if time_diff > ACTION_COOLDOWN:
                    pyautogui.press("right")
                    last_action_time = current_time

            # Draw Skeleton
            mp_drawing.draw_landmarks(frame, result.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        # Status Overlay
        cv2.rectangle(frame, (0,0), (200, 60), (0,0,0), -1)
        cv2.putText(frame, action_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 
                    1, color_status, 2, cv2.LINE_AA)

        cv2.imshow("Gesture Control (Subway Surfers)", frame)

        if cv2.waitKey(1) == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()
