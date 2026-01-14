import cv2
import numpy as np
import os

# =========================
# VIDEO LIST (ADD ALL HERE)
# =========================
VIDEO_FOLDER = "videos"

VIDEO_FILES = [
    "normal1.mp4",
    "normal2.mp4",
    "normal3.mp4",
    "risk1.mp4",
    "risk2.mp4"
]

# =========================
# STORAGE
# =========================
all_avg_movements = []
all_max_movements = []
all_medians = []
all_mads = []

print("\n CROWD CALIBRATION STARTED\n")

# =========================
# PROCESS EACH VIDEO
# =========================
for video_name in VIDEO_FILES:
    video_path = os.path.join(VIDEO_FOLDER, video_name)
    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        print(f" Could not open {video_name}")
        continue

    ret, prev_frame = cap.read()
    if not ret:
        print(f" Could not read first frame of {video_name}")
        cap.release()
        continue

    prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)

    frame_count = 0
    motion_values = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Optical Flow (Farneback)
        flow = cv2.calcOpticalFlowFarneback(
            prev_gray, gray,
            None,
            0.5, 3, 15, 3, 5, 1.2, 0
        )

        magnitude, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
        avg_motion = np.mean(magnitude)

        motion_values.append(avg_motion)

        prev_gray = gray
        frame_count += 1

    cap.release()

    if len(motion_values) == 0:
        print(f" No data for {video_name}")
        continue

    # --- Per-video statistics ---
    median_motion = np.median(motion_values)
    mad_motion = np.median(np.abs(motion_values - median_motion))
    min_motion = np.min(motion_values)
    avg_motion = np.mean(motion_values)
    max_motion = np.max(motion_values)

    all_avg_movements.append(avg_motion)
    all_max_movements.append(max_motion)
    all_medians.append(median_motion)
    all_mads.append(mad_motion)

    print(f" {video_name}")
    print(f"Frames analysed : {frame_count}")
    print(f"Min movement    : {min_motion:.5f}")
    print(f"Avg movement    : {avg_motion:.5f}")
    print(f"Median movement : {median_motion:.5f}")
    print(f"MAD (spread)    : {mad_motion:.5f}")
    print(f"Max movement    : {max_motion:.5f}")
    print("-" * 50)

# =========================
# GLOBAL THRESHOLD CALCULATION (robust)
# =========================
print("\n FINAL CALIBRATION SUMMARY\n")

global_median = np.mean(all_medians)
global_mad = np.mean(all_mads)
global_avg = np.mean(all_avg_movements)
global_max = np.mean(all_max_movements)

# Dynamic thresholds (align with app.py)
VERY_LOW = max(0, global_median - 1.0 * global_mad)
NORMAL   = global_median
ELEVATED = global_median + 1.5 * global_mad
HIGH     = global_median + 2.5 * global_mad
CRITICAL = global_median + 3.5 * global_mad
SPIKE_THRESHOLD = 2.2 * np.std(all_avg_movements)  # approximate spike threshold

print(" GLOBAL STATISTICS")
print(f"Average of medians  : {global_median:.5f}")
print(f"Average MAD (spread): {global_mad:.5f}")
print(f"Average of averages : {global_avg:.5f}")
print(f"Average of maximums : {global_max:.5f}")
print(f"Spike threshold     : {SPIKE_THRESHOLD:.5f}\n")

print(" SUGGESTED FINAL THRESHOLDS")
print(f"VERY_LOW   = {VERY_LOW:.5f}")
print(f"NORMAL     = {NORMAL:.5f}")
print(f"ELEVATED   = {ELEVATED:.5f}")
print(f"HIGH       = {HIGH:.5f}")
print(f"CRITICAL   = {CRITICAL:.5f}")

print("\n Recommendations based on calibration:")
if ELEVATED > HIGH/2:
    print("- Crowd motion can rise quickly → monitor high-risk zones closely.")
if SPIKE_THRESHOLD < CRITICAL/3:
    print("- Small spikes may trigger CRITICAL alerts → tune SPIKE_THRESHOLD if needed.")
print("- Use these thresholds directly in app.py for detection logic.\n")

print("Calibration completed successfully.")
