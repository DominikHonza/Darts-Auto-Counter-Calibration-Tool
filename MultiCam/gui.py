import cv2
from MultiCam.board_calibration import BoardCalibration
from MultiCam.warp import normalize_board
import json
import os
import random

CONFIG_FILE = "calibration.json"
IMAGE_PATH = "frame.jpg"

OFFSET = 1000
TRACKBAR_PADDING = 500


def nothing(_):
    pass


def get_val(name):
    return cv2.getTrackbarPos(name, "Controls") - OFFSET


def clamp(value, minimum, maximum):
    return max(minimum, min(value, maximum))


def build_config(tl, bl, center, angle):
    return {
        "tl": list(tl),
        "bl": list(bl),
        "center": list(center),
        "angle": angle,
    }


def save_config(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)


img = cv2.imread(IMAGE_PATH)

if img is None:
    print("Image not found!")
    exit()

h, w = img.shape[:2]
x_max = w + OFFSET + TRACKBAR_PADDING
y_max = h + OFFSET + TRACKBAR_PADDING

# --------------------------------------------------
# CONFIG
# --------------------------------------------------

default_config = {
    "tl": [100, 100],
    "bl": [100, h - 100],
    "center": [w // 2, h // 2],
    "angle": 64
}

hit_points = [
    (random.randint(0, w), random.randint(0, h))
    for _ in range(5)
]

if os.path.exists(CONFIG_FILE):
    with open(CONFIG_FILE, "r") as f:
        config = json.load(f)
        print("Loaded config")
else:
    config = default_config

# --------------------------------------------------
# WINDOWS
# --------------------------------------------------

cv2.namedWindow("Controls", cv2.WINDOW_NORMAL)
cv2.namedWindow("Original", cv2.WINDOW_NORMAL)
cv2.namedWindow("Warped", cv2.WINDOW_NORMAL)

cv2.resizeWindow("Controls", 950, 400)

# --------------------------------------------------
# TRACKBARS
# --------------------------------------------------

cv2.createTrackbar("tl_x", "Controls", clamp(config["tl"][0] + OFFSET, 0, x_max), x_max, nothing)
cv2.createTrackbar("tl_y", "Controls", clamp(config["tl"][1] + OFFSET, 0, y_max), y_max, nothing)

cv2.createTrackbar("bl_x", "Controls", clamp(config["bl"][0] + OFFSET, 0, x_max), x_max, nothing)
cv2.createTrackbar("bl_y", "Controls", clamp(config["bl"][1] + OFFSET, 0, y_max), y_max, nothing)

cv2.createTrackbar("center_x", "Controls", clamp(config["center"][0] + OFFSET, 0, x_max), x_max, nothing)
cv2.createTrackbar("center_y", "Controls", clamp(config["center"][1] + OFFSET, 0, y_max), y_max, nothing)

cv2.createTrackbar("angle", "Controls", config.get("angle", 64), 360, nothing)

cv2.createTrackbar("hit_x", "Controls", clamp(config.get("hit", [w//2, h//2])[0] + OFFSET, 0, x_max), x_max, nothing)
cv2.createTrackbar("hit_y", "Controls", clamp(config.get("hit", [w//2, h//2])[1] + OFFSET, 0, y_max), y_max, nothing)


# --------------------------------------------------
# ACTIVE POINT
# --------------------------------------------------

active = "tl"
last_saved_config = None

def move_point(name, dx, dy):
    current_x = cv2.getTrackbarPos(f"{name}_x", "Controls")
    current_y = cv2.getTrackbarPos(f"{name}_y", "Controls")

    cv2.setTrackbarPos(
        f"{name}_x",
        "Controls",
        clamp(current_x + dx, 0, x_max),
    )

    cv2.setTrackbarPos(
        f"{name}_y",
        "Controls",
        clamp(current_y + dy, 0, y_max),
    )

# --------------------------------------------------
# LOOP
# --------------------------------------------------

while True:

    tl = (get_val("tl_x"), get_val("tl_y"))
    bl = (get_val("bl_x"), get_val("bl_y"))
    center = (get_val("center_x"), get_val("center_y"))

    # MIRROR
    tr = (center[0] + (center[0] - tl[0]), tl[1])
    br = (center[0] + (center[0] - bl[0]), bl[1])
    
    angle = cv2.getTrackbarPos("angle", "Controls")

    hit = (get_val("hit_x"), get_val("hit_y"))
    current_config = build_config(tl, bl, center, angle)

    calibration = BoardCalibration([tl, tr, br, bl])

    try:
        original, warped, results = normalize_board(img, calibration, angle_offset=angle, hit_points=hit_points)
    except Exception as e:
        original = img.copy()
        warped = img.copy()
        cv2.putText(warped, str(e), (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)

    preview = original.copy()

    #for r in results:
        #print(r)

    # center
    cv2.circle(preview, center, 8, (0,0,255), -1)
    cv2.line(preview, center, (center[0], center[1] + 500), (0,255,255), 2)

    # body
    for p in [tl, tr, br, bl]:
        cv2.circle(preview, p, 6, (255,0,0), -1)

    # highlight active
    cv2.putText(preview, f"ACTIVE: {active}", (10, 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
    
    # Hitpoint
    for p in hit_points:
        cv2.circle(preview, p, 5, (0,255,255), -1)

    cv2.imshow("Original", preview)
    cv2.imshow("Warped", warped)

    key = cv2.waitKeyEx(30)

    # --------------------------------------------------
    # SWITCH ACTIVE
    # --------------------------------------------------

    if key == ord('1'): active = "tl"
    if key == ord('2'): active = "bl"
    if key == ord('3'): active = "center"

    # --------------------------------------------------
    # ARROWS (1px)
    # --------------------------------------------------

    step = 1

    if key == 2490368:   # UP
        move_point(active, 0, -step)
    elif key == 2621440: # DOWN
        move_point(active, 0, step)
    elif key == 2424832: # LEFT
        move_point(active, -step, 0)
    elif key == 2555904: # RIGHT
        move_point(active, step, 0)

    # --------------------------------------------------
    # SHIFT + ARROWS (rychlé)
    # --------------------------------------------------

    fast = 5

    if key == (2490368 + 0x10000):
        move_point(active, 0, -fast)
    elif key == (2621440 + 0x10000):
        move_point(active, 0, fast)
    elif key == (2424832 + 0x10000):
        move_point(active, -fast, 0)
    elif key == (2555904 + 0x10000):
        move_point(active, fast, 0)

    # --------------------------------------------------
    # SAVE
    # --------------------------------------------------

    if key == ord('s'):
        save_config(current_config)
        last_saved_config = current_config
        print("Saved config")

    if current_config != last_saved_config:
        save_config(current_config)
        last_saved_config = current_config

    # EXIT
    if key == ord('q') or key == 27:
        break

cv2.destroyAllWindows()
