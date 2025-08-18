from ultralytics import YOLO
import cv2
import numpy as np
import tkinter as tk
import os
import time

# Get screen size
root = tk.Tk()
WINDOW_WIDTH = root.winfo_screenwidth()
WINDOW_HEIGHT = root.winfo_screenheight()
root.destroy()

'''
Macros
'''
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
YOLO_MODEL_PATH = os.path.join(SCRIPT_DIR, "best.engine")

CAPTURE_WIDTH = 1920
CAPTURE_HEIGHT = 1080
CAPTURE_FPS = 60
CAPTURE_FLIP_METHOD = 4

FRAME_WIDTH = 1920
FRAME_HEIGHT = 1080

HUD_HEIGHT = 150
HUD_WIDTH = 720
HUD_COLOR = (126, 126, 57)

TEXT_FONT = cv2.FONT_HERSHEY_DUPLEX
TEXT_COLOR = (255, 255, 255)
SCORE_FONT_SCALE = 1.5
SCORE_FONT_THICKNESS = 4

PLAYER_TEXT_PADDING = 60
PLAYER_TEXT_HEIGHT = 60

TEXT_SHADOW_COLOR = (0,0,0) # Black
TEXT_SHADOW_PADDING = 3

TITLE_FONT_SCALE = 3
TITLE_FONT_THICKNESS = 4

MIN_CONF = 0.30
MODEL_IMAGE_HEIGHT = 640
MODEL_IMAGE_WIDTH = 640

GO_STOP_DETECTION_THRESHOLD = 30
PLAYER_DETECTION_THRESHOLD = 20
COMPARISON_STABILITY_THRESHOLD = 20  # frames

ui_frame = np.zeros((HUD_HEIGHT, HUD_WIDTH, 3), dtype=np.uint8)
background = np.zeros((WINDOW_HEIGHT, WINDOW_WIDTH, 3), dtype=np.uint8)


start_game = ["Rock", "Paper", "Scissors", "Shoot"]
start_game_flag = False
index = 0

start_game_start_time = None
word_duration = 0.75  # seconds
index = 0

last_gestures = (None, None)

gesture_history = {
    1: {"gesture": None, "count": 0},
    2: {"gesture": None, "count": 0},
}

result_display_start_time = None
RESULT_DISPLAY_DURATION = 1.0  # seconds to show result
last_result_text = None

x_offset = (WINDOW_WIDTH - FRAME_WIDTH) // 2
y_offset = (WINDOW_HEIGHT - FRAME_HEIGHT) // 2

score = {1: 0, 2: 0}  # Placeholder score

'''
YOLOv11
'''
model = YOLO(YOLO_MODEL_PATH, task="detect")


'''
Monitor Display Size
'''

'''
GSTREAMER
'''

gst_capture_pipeline = (
    f"nvarguscamerasrc ! video/x-raw(memory:NVMM), width={CAPTURE_WIDTH}, height={CAPTURE_HEIGHT}, format=NV12, framerate={CAPTURE_FPS}/1 !"
    f"nvvidconv flip-method={CAPTURE_FLIP_METHOD} ! video/x-raw, format=BGRx !"
    f"videoconvert ! video/x-raw, format=BGR ! appsink sync=false async=false drop=true max-buffers=1"
)

'''
OPENCV
'''
cap = cv2.VideoCapture(
    gst_capture_pipeline,
    cv2.CAP_GSTREAMER
)

if not cap.isOpened():
    print("Failed to open the video camera")
    exit()
else:
    print("Video capture is opened")



'''
UI
'''

# FIX: Update the global macros on the function
def create_static_hud():
    global static_hud_frame

    static_hud_frame = np.zeros((HUD_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)

    # Create the top HUD bar
    cv2.rectangle(static_hud_frame, (0,0), (FRAME_WIDTH, HUD_HEIGHT), HUD_COLOR, -1)


    # Player 1 Label
    cv2.putText(static_hud_frame, "Player 1", (PLAYER_TEXT_PADDING + TEXT_SHADOW_PADDING, PLAYER_TEXT_HEIGHT + TEXT_SHADOW_PADDING), 
                TEXT_FONT, SCORE_FONT_SCALE, (0,0,0), SCORE_FONT_THICKNESS)
    cv2.putText(static_hud_frame, "Player 1", (PLAYER_TEXT_PADDING, PLAYER_TEXT_HEIGHT),
                TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)
    
    # Player 2 Label
    (player_width, player_height), baseline = cv2.getTextSize("Player 2", TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
    x_pos = FRAME_WIDTH - (player_width // 2) - PLAYER_TEXT_PADDING
    cv2.putText(static_hud_frame, "Player 2", (x_pos + 3, PLAYER_TEXT_HEIGHT + 3),
                TEXT_FONT, SCORE_FONT_SCALE, (0,0,0), SCORE_FONT_THICKNESS)
    cv2.putText(static_hud_frame, "Player 2", (x_pos, PLAYER_TEXT_HEIGHT),
                TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)
    

def draw_ui(frame, score, override_title=None):
    ui_frame[:] = static_hud_frame # base frame content that will not change

    # Title
    title_text = override_title if override_title is not None else "Rock Paper Scissors"
    (width, height), baseline = cv2.getTextSize(title_text, TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
    text_x = (FRAME_WIDTH - width) // 2
    text_y = HUD_HEIGHT - height + (baseline // 2)
    cv2.putText(ui_frame, title_text, (text_x + 3, text_y + 3), TEXT_FONT, TITLE_FONT_SCALE, TEXT_SHADOW_COLOR, TITLE_FONT_THICKNESS)
    cv2.putText(ui_frame, title_text, (text_x, text_y), TEXT_FONT, TITLE_FONT_SCALE, TEXT_COLOR, TITLE_FONT_THICKNESS)


    # Scores
    cv2.putText(ui_frame, f"{score[1]}", (140 + 3, 130 +3), TEXT_FONT, 2, (0,0,0), SCORE_FONT_THICKNESS)
    cv2.putText(ui_frame, f"{score[1]}", (140, 130), TEXT_FONT, 2, TEXT_COLOR, SCORE_FONT_THICKNESS)

    # Player 2
    cv2.putText(ui_frame, f"{score[2]}", (FRAME_WIDTH - 180 + 3, 130 + 3), TEXT_FONT, 2, (0,0,0), SCORE_FONT_THICKNESS)
    cv2.putText(ui_frame, f"{score[2]}", (FRAME_WIDTH - 180, 130), TEXT_FONT, 2, TEXT_COLOR, SCORE_FONT_THICKNESS)

    frame[0:HUD_HEIGHT, 0:FRAME_WIDTH] = ui_frame


'''
Game Mechanics
'''
# Compare gestures
def get_winner(gesture1, gesture2):
    # Different comparisons
    outcomes = {
        ("Rock", "Scissors"): 1,
        ("Scissors", "Paper"): 1,
        ("Paper", "Rock"): 1,
        ("Scissors", "Rock"): 2,
        ("Paper", "Scissors"): 2,
        ("Rock", "Paper") : 2,
    }

    # Tie
    if gesture1 == gesture2:
        return 0

    return outcomes.get((gesture1, gesture2), -1)

# Helper for displaying text
def winner_text(winner):
    if winner == 1:
        return "Player 1 wins!"
    elif winner == 2:
        return "Player 2 wins!"
    elif winner == 0:
        return "Tie!"
    else:
        return "Invalid combination"

def compute_overlap(boxA, boxB):
    ax1, ay1, ax2, ay2 = boxA
    bx1, by1, bx2, by2 = boxB
    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    iw = max(0, ix2 - ix1)
    ih = max(0, iy2 - iy1)
    return iw * ih

'''
Main
'''
if __name__ == '__main__':
    
    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                print("Failed to grabe frame")
                break

            resize = cv2.resize(frame, (MODEL_IMAGE_WIDTH, MODEL_IMAGE_HEIGHT), interpolation=cv2.INTER_LINEAR)

            results = model(resize, verbose=False, conf=MIN_CONF)

            # Resize the frame back or use a temp frame to send to the AI model (fastest method?)

            # Put the frame on the black background (the black background is built once and persists)
            background[y_offset:y_offset + FRAME_HEIGHT, x_offset:x_offset + FRAME_WIDTH] = frame

            for result in results:
                if result.boxes is None:
                    continue

                if len(result.boxes) == 0:
                    continue


                # Get AI metadata from YOLO model
                coords = result.boxes.xyxy.cpu().numpy().astype(int).tolist()
                confs = result.boxes.conf.cpy().numpy().astype(float).tolist()
                classes = result.boxes.cls.cpu().numpy().astype(int).tolist()

                # Seperate the metadata coordinates
                for i in range(len(coords)):
                    x1, y1, x2, y2 = coords[i]
                    conf = confs[i]
                    cls_id = classes[i]
                    cls = model.names[cls_id]

                # Do we need this scaling?
                # In single component system the frame would need to be resize to the expected size
                

                # Game Logic
                player_1_gesture = None
                player_2_gesture = None

                # Game Start/Reset
                if cls == "Go":
                    go_detected = True
                    continue
                elif cls == "Stop":
                    stop_detected = True
                    continue


                center_x = (x1 + x2) // 2
                if center_x < FRAME_WIDTH // 2:
                    player1_gesture = cls
                else:
                    player2_gesture = cls

            
            if go_detected == True:
                go_cls_coutn += 1
                if go_cls_count >= GO_STOP_DETECTION_THRESHOLD:
                    game_enable = True
                go_detected = False
            else:
                go_cls_count = 0
            
            if stop_detected == True:
                stop_cls_count += 1
                if stop_cls_count >= GO_STOP_DETECTION_THRESHOLD:
                    game_enable = False
                stop_detected = False
            else:
                stop_cls_count = 0

            
            if game_enable:
                if game_phase == "idle":
                    if player_1_gesture is not None and player_2_gesture is not None:
                        player_detection_stable_frames += 1
                        if player_detection_stable_frames >= PLAYER_DETECTION_THRESHOLD:
                            game_phase = "countdown"
                            start_game_start_time = time.time()
                            index = 0
                            player_detection_stable_frames = 0 # reset counter after triggering that a player has been detected
                        else:
                            title_text = "Waiting for players"
                            player_detection_stable_frames = 0 # reset if either player disappears
                    
                    if game_phase == "countdown":
                        elapsed = time.time() - start_game_start_time
                        index = int(elapsed // word_duration)

                        if index < len(start_game):
                            title_text = start_game[index]
                        else:
                            game_phase = "compare"
                            

                    if game_phase == "compare":
                        # Stability check
                        if player_1_gesture == gesture_history[1]["gesture"]:
                            gesture_history[1]["count"] += 1
                        else:
                            gesture_history[1]["gesture"] = player_1_gesture
                            gesture_history[1]["count"] = 1
                        
                        if player_2_gesture == gesture_history[2]["gesture"]:
                            gesture_history[2]["count"] += 1
                        else:
                            gesture_history[2]["gesture"] = player_2_gesture
                            gesture_history[2]["count"] = 1

                        # Check if the number frames that the gesture has been detected meets the threshold (valid)
                        if player_1_gesture and player_2_gesture and \
                        gesture_history[1]["count"] >= COMPARISON_STABILITY_THRESHOLD and \
                        gesture_history[2]["count"] >= COMPARISON_STABILITY_THRESHOLD:
                            
                            current_gesture = (player_1_gesture, player_2_gesture) # never used delete?
                            winner = get_winner(player_1_gesture, player_2_gesture)
                            title_text = winner_text(winner)


                            if winner in [1,2]:
                                score[winner] += 1

                            result_display_start_time = time.time()
                            game_phase = "result_display"
                    
                    if game_phase == "result_display":
                        if time.time() - result_display_start_time >= RESULT_DISPLAY_DURATION:
                            # Reset for next round
                            game_phase = "idle"
                            gesture_history[1] = {"gesture": None, "count": 0}
                            gesture_history[2] = {"gesture": None, "count": 0}

                # Game is in reset
                else:
                    score = {1: 0, 2: 0} # placeholder score
                    game_phase = "idle"
                    gesture_history[1] = {"gesture": None, "count": 0}
                    gesture_history[2] = {"gesture": None, "count": 0}
                    title_text = None

                # This limits the frame size to 1080x720 (ensure that window size does not add too much latency to the system for demonstrations)
                display_frame = background[y_offset:y_offset + FRAME_HEIGHT, x_offset: x_offset + FRAME_WIDTH] 

                draw_ui(display_frame, score, override_title=title_text)
                cv2.imshow("AI Demo", background)

                # Cancel the program using key "q"
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

    except Exception as e:
        print(f"Exception occure: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        # proc.terminate() # not needed in a single component system`