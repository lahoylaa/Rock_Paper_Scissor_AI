import socket
import cv2
import numpy as np
import multiprocessing
import threading
import json
import time
import tkinter as tk
import os

# Get screen size
root = tk.Tk()
screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()
root.destroy()

# Move mouse to the bottom right corner
os.system(f"xdotool mousemove {screen_width} {screen_height}")

cv2.namedWindow("AI Demo", cv2.WND_PROP_FULLSCREEN)
cv2.setWindowProperty("AI Demo", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

VIDEO_PORT = 5000
METADATA_PORT = 5001

RECEIVE_WIDTH = 1920
RECEIVE_HEIGHT = 1080

HUD_COLOR = (126, 126, 57)
TEXT_COLOR = (255, 255, 255)
HUD_WIDTH = RECEIVE_WIDTH
HUD_HEIGHT = 150
TITLE_FONT_SCALE = 3
TITLE_FONT_THICKNESS = 4
SCORE_FONT_SCALE = 1.5
SCORE_FONT_THICKNESS = 4
TEXT_FONT = cv2.FONT_HERSHEY_DUPLEX
PLAYER_TEXT_PADDING = 60
PLAYER_TEXT_HEIGHT = 60

GO_STOP_DETECTION_THRESHOLD = 30
PLAYER_DETECTION_THRESHOLD = 20
COMPARISON_STABILITY_THRESHOLD = 20  # frames

ui_frame = np.zeros((HUD_HEIGHT, HUD_WIDTH, 3), dtype=np.uint8)

count = 0

# Countdown timer for game comparisons
ROUND_START_DELAY = 3  # seconds
countdown_active = False

# AI Bounding Box
color = (0, 255, 0)

# Game Mechanics
ORIGIN_X = 0
ORIGIN_Y = 0

score = {1: 0, 2: 0}

start_game = ["Rock", "Paper", "Scissors", "Shoot"]
start_game_flag = False
index = 0

# Initialize these before main loop
start_game_start_time = None
word_duration = 0.75  # seconds
index = 0

game_phase = "idle"  # Can be: idle → countdown → compare

player_detection_stable_frames = 0

result_display_start_time = None
RESULT_DISPLAY_DURATION = 1.0  # seconds to show result
last_result_text = None

last_gestures = (None, None)

gesture_history = {
    1: {"gesture": None, "count": 0},
    2: {"gesture": None, "count": 0},
}

# GStreamer receiving pipeline
gst_str = (
    f'udpsrc port={VIDEO_PORT} caps="application/x-rtp, encoding-name=JPEG, payload=26" ! '
    'rtpjpegdepay ! jpegdec ! videoconvert ! appsink sync=false async=false drop=true max-buffers=1'
)


# Run once on initialization
def create_static_hud():
    global static_hud_frame
    
    static_hud_frame = np.zeros((HUD_HEIGHT, RECEIVE_WIDTH, 3), dtype=np.uint8)

    # Top HUD bar
    cv2.rectangle(static_hud_frame, (0, 0), (RECEIVE_WIDTH, HUD_HEIGHT), HUD_COLOR, -1)

    # Player 1 Label
    cv2.putText(static_hud_frame, "Player 1", (PLAYER_TEXT_PADDING + 3, PLAYER_TEXT_HEIGHT + 3),
                TEXT_FONT, SCORE_FONT_SCALE, (0, 0, 0), SCORE_FONT_THICKNESS)
    cv2.putText(static_hud_frame, "Player 1", (PLAYER_TEXT_PADDING, PLAYER_TEXT_HEIGHT),
                TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)

    # Player 2 Label
    (player_width, player_height), baseline = cv2.getTextSize("Player 2", TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
    x_pos = RECEIVE_WIDTH - (player_width // 2) - PLAYER_TEXT_PADDING
    cv2.putText(static_hud_frame, "Player 2", (x_pos + 3, PLAYER_TEXT_HEIGHT + 3),
                TEXT_FONT, SCORE_FONT_SCALE, (0, 0, 0), SCORE_FONT_THICKNESS)
    cv2.putText(static_hud_frame, "Player 2", (x_pos, PLAYER_TEXT_HEIGHT),
                TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)


# Then each frame:
def draw_ui(frame, score, override_title=None):
    ui_frame[:] = static_hud_frame  # Copy static content

    # Title
    title_text = override_title if override_title is not None else "Rock Paper Scissors"
    (width, height), baseline = cv2.getTextSize(title_text, TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
    text_x = (RECEIVE_WIDTH - width) // 2
    text_y = HUD_HEIGHT - height + (baseline // 2)
    cv2.putText(ui_frame, title_text, (text_x + 3, text_y + 3), TEXT_FONT, TITLE_FONT_SCALE, (0,0,0), TITLE_FONT_THICKNESS)
    cv2.putText(ui_frame, title_text, (text_x, text_y), TEXT_FONT, TITLE_FONT_SCALE, TEXT_COLOR, TITLE_FONT_THICKNESS)

    # Scores
    cv2.putText(ui_frame, f"{score[1]}", (140 + 3, 130 + 3), TEXT_FONT, 2, (0,0,0), SCORE_FONT_THICKNESS)
    cv2.putText(ui_frame, f"{score[1]}", (140, 130), TEXT_FONT, 2, TEXT_COLOR, SCORE_FONT_THICKNESS)
    cv2.putText(ui_frame, f"{score[2]}", (RECEIVE_WIDTH - 180 + 3, 130 + 3), TEXT_FONT, 2, (0,0,0), SCORE_FONT_THICKNESS)
    cv2.putText(ui_frame, f"{score[2]}", (RECEIVE_WIDTH - 180, 130), TEXT_FONT, 2, TEXT_COLOR, SCORE_FONT_THICKNESS)

    # Blend onto frame
    frame[0:HUD_HEIGHT, 0:RECEIVE_WIDTH] = ui_frame

# # UI drawing function
# def draw_ui(frame, score, override_title=None):

#     ui_frame[:] = 0  # Clear previous HUD

#     # Top HUD bar
#     cv2.rectangle(ui_frame, (0, 0), (RECEIVE_WIDTH, HUD_HEIGHT), HUD_COLOR, -1)

#     # Title
#     title_text = override_title if override_title is not None else "Rock Paper Scissors"

#     (width, height), baseline = cv2.getTextSize(title_text, TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
#     text_x = (RECEIVE_WIDTH - width) // 2
#     text_y = HUD_HEIGHT - height + (baseline // 2)
#     cv2.putText(ui_frame, title_text, (text_x, text_y), TEXT_FONT, TITLE_FONT_SCALE, TEXT_COLOR, TITLE_FONT_THICKNESS)

#     # Player scores
#     (player_width, player_height), baseline = cv2.getTextSize("Player 1", TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
#     cv2.putText(ui_frame, "Player 1", (PLAYER_TEXT_PADDING + 3, PLAYER_TEXT_HEIGHT + 3), TEXT_FONT, SCORE_FONT_SCALE, (0,0,0), SCORE_FONT_THICKNESS)
#     cv2.putText(ui_frame, "Player 1", (PLAYER_TEXT_PADDING, PLAYER_TEXT_HEIGHT), TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)

#     (score_width, score_height), baseline = cv2.getTextSize(str(score[1]), TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
#     cv2.putText(ui_frame, f"{score[1]}", (140, 130), TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)

#     (player_width, player_height), baseline = cv2.getTextSize("Player 2", TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
#     cv2.putText(ui_frame, "Player 2", (RECEIVE_WIDTH - (player_width // 2) - PLAYER_TEXT_PADDING + 3, PLAYER_TEXT_HEIGHT + 3), TEXT_FONT, SCORE_FONT_SCALE, (0,0,0), SCORE_FONT_THICKNESS)
#     cv2.putText(ui_frame, "Player 2", (RECEIVE_WIDTH - (player_width // 2) - PLAYER_TEXT_PADDING, PLAYER_TEXT_HEIGHT), TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)
    
#     (score_width, score_height), baseline = cv2.getTextSize(str(score[2]), TEXT_FONT, TITLE_FONT_SCALE, TITLE_FONT_THICKNESS)
#     cv2.putText(ui_frame, f"{score[2]}", (RECEIVE_WIDTH - 140, 130), TEXT_FONT, SCORE_FONT_SCALE, TEXT_COLOR, SCORE_FONT_THICKNESS)

#     frame[0:HUD_HEIGHT, 0:HUD_WIDTH] = ui_frame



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
        ("Rock", "Paper"): 2,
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

# Metadata receiver
def metadata_receiver(shared_metadata):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", METADATA_PORT))
    while True:
        try:
            data, _ = sock.recvfrom(65535)
            metadata = json.loads(data.decode())
            shared_metadata[:] = metadata
        except Exception as e:
            print(f"[MetaReceiver] Error: {e}")

# Frame reader thread
def frame_reader(cap, frame_holder, frame_lock):
    while cap.isOpened():
        ret, frame = cap.read()
        with frame_lock:
            frame_holder['ret'] = ret
            frame_holder['frame'] = frame

if __name__ == '__main__':

    manager = multiprocessing.Manager()
    shared_metadata = manager.list()

    # Start metadata receiver process
    proc = multiprocessing.Process(target=metadata_receiver, args=(shared_metadata,))
    proc.start()

    cap = cv2.VideoCapture(gst_str, cv2.CAP_GSTREAMER)
    if not cap.isOpened():
        print("Camera not opened")
        # exit()
    print("Camera opened")

    frame_holder = {'ret': False, 'frame': None}
    frame_lock = threading.Lock()

    reader_thread = threading.Thread(target=frame_reader, args=(cap, frame_holder, frame_lock))
    reader_thread.daemon = True
    reader_thread.start()

    last_valid_frame = np.zeros((RECEIVE_HEIGHT, RECEIVE_WIDTH, 3), dtype=np.uint8)

    x_offset = (screen_width - RECEIVE_WIDTH) // 2
    y_offset = (screen_height - RECEIVE_HEIGHT) // 2

    score = {1: 0, 2: 0}  # Placeholder score

    game_enable = False
    go_cls_count = 0
    stop_cls_count = 0

    go_detected = False
    stop_detected = False
    
    create_static_hud()

    try:
        while True:

            # Frame update
            with frame_lock:
                ret = frame_holder['ret']
                frame = frame_holder['frame'].copy() if frame_holder['frame'] is not None else None

            if frame is not None:
                last_valid_frame = frame

            # Build black background and place last valid frame in the center
            background = np.zeros((screen_height, screen_width, 3), dtype=np.uint8)
            background[y_offset:y_offset + RECEIVE_HEIGHT, x_offset:x_offset + RECEIVE_WIDTH] = last_valid_frame

            local_metadata = list(shared_metadata)

            # Game Logic
            player_1_gesture = None
            player_2_gesture = None

            for item in local_metadata:
                x1 = item['x1'] + x_offset
                y1 = item['y1'] + y_offset
                x2 = item['x2'] + x_offset
                y2 = item['y2'] + y_offset
                cls = item['class']
                conf = item['conf']

                label = f"{cls} {conf:.2f}"
                cv2.rectangle(background, (x1, y1), (x2, y2), color, 2)
                cv2.putText(background, label, (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)           

                # Game Start/Reset
                if cls == "Go":
                    go_detected = True
                    continue
                elif cls == "Stop":
                    stop_detected = True
                    continue
                
                center_x = (x1 + x2) // 2
                if center_x < RECEIVE_WIDTH // 2:
                    player_1_gesture = cls
                else:
                    player_2_gesture = cls

            if go_detected == True:           
                go_cls_count += 1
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
                            player_detection_stable_frames = 0  # reset counter after triggering
                    else:
                        title_text = "Waiting for players"
                        player_detection_stable_frames = 0  # reset if either player disappears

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

                    if player_1_gesture and player_2_gesture and \
                    gesture_history[1]["count"] >= COMPARISON_STABILITY_THRESHOLD and \
                    gesture_history[2]["count"] >= COMPARISON_STABILITY_THRESHOLD:
                        
                        current_gestures = (player_1_gesture, player_2_gesture)
                        winner = get_winner(player_1_gesture, player_2_gesture)
                        title_text = winner_text(winner)

                        if winner in [1, 2]:
                            score[winner] += 1
                        
                        result_display_start_time = time.time()
                        game_phase = "result_display"

                if game_phase == "result_display":
                    if time.time() - result_display_start_time >= RESULT_DISPLAY_DURATION:
                        # Reset for next round
                        game_phase = "idle"
                        gesture_history[1] = {"gesture": None, "count": 0}
                        gesture_history[2] = {"gesture": None, "count": 0}

            # Game is reset
            else:
                score = {1: 0, 2: 0}  # Placeholder score
                game_phase = "idle"
                gesture_history[1] = {"gesture": None, "count": 0}
                gesture_history[2] = {"gesture": None, "count": 0}
                title_text = None       

            display_frame = background[y_offset:y_offset + RECEIVE_HEIGHT, x_offset:x_offset + RECEIVE_WIDTH]

            draw_ui(display_frame, score, override_title=title_text)
            cv2.imshow("AI Demo", background)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

    except Exception as e:
        print(f"Exception occured: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        proc.terminate()