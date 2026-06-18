#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import serial
import numpy as np
import time
import threading
import sys
import cv2
import csv
import os
from datetime import datetime

# ==================================================
# CẤU HÌNH
# ==================================================
SERIAL_PORT = "/dev/ttyACM0" 
BAUDRATE = 921600
CAMERA_ID = 0

BASE_PATH = "/home/icclab/code_dataset/data_csi"
SESSION_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
SAVE_PATH = os.path.join(BASE_PATH, SESSION_ID)
os.makedirs(SAVE_PATH, exist_ok=True)

# Khởi tạo biến lưu trữ
csi_records = []
video_timestamps = []
is_recording = True

# Thống kê
stats = {"total_received": 0, "last_id": None, "lost_packets": 0}

# ==================================================
# THREAD THU CSI
# ==================================================
def serial_worker():
    while not os.path.exists(SERIAL_PORT): time.sleep(1)
    try:
        ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0.1)
    except: return

    MAGIC_HEADER = b'\xaa\xbb'
    buffer = bytearray()
    
    while is_recording:
        try:
            chunk = ser.read(ser.in_waiting or 1)
            if chunk:
                buffer.extend(chunk)
                while len(buffer) >= 8:
                    start_idx = buffer.find(MAGIC_HEADER)
                    if start_idx == -1: break
                    
                    csi_len = int.from_bytes(buffer[start_idx+6 : start_idx+8], byteorder='little')
                    if len(buffer) < start_idx + 8 + csi_len: break
                    
                    packet = buffer[start_idx : start_idx + 8 + csi_len]
                    del buffer[:start_idx + 8 + csi_len]
                    
                    # KIỂM TRA DỮ LIỆU RỖNG
                    if csi_len < 10: continue 

                    # TÍNH TOÁN MẤT GÓI
                    current_id = int.from_bytes(packet[2:6], byteorder='little')
                    if stats["last_id"] is not None:
                        diff = current_id - stats["last_id"]
                        if diff > 1: stats["lost_packets"] += (diff - 1)
                    stats["last_id"] = current_id
                    stats["total_received"] += 1
                    
                    csi_records.append([time.time()] + list(packet[8:]))
        except: break
    ser.close()

# ==================================================
# THREAD QUAY VIDEO
# ==================================================
def video_worker():
    cap = cv2.VideoCapture(CAMERA_ID)
    width, height = int(cap.get(3)), int(cap.get(4))
    video_path = os.path.join(SAVE_PATH, 'video_record.avi')
    out = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*'XVID'), 20.0, (width, height))
    
    frame_idx = 0
    while is_recording:
        ret, frame = cap.read()
        if ret:
            cv2.putText(frame, f"Frame: {frame_idx}", (50, 50), 1, 2, (0, 255, 0), 2)
            out.write(frame)
            video_timestamps.append([frame_idx, time.time()])
            frame_idx += 1
    out.release()
    cap.release()

# ==================================================
# LƯU DỮ LIỆU + TỔNG KẾT
# ==================================================
# ==================================================
# LƯU DỮ LIỆU AN TOÀN (CẬP NHẬT ĐỂ ĐẢM BẢO GHI FILE)
# ==================================================
def save_data(start_time):
    duration = time.time() - start_time
    print(f"\n" + "="*30)
    print(f"[TỔNG KẾT DỮ LIỆU]")
    print(f"- Tổng thời gian thu: {duration:.2f} giây")
    print(f"- Tổng gói CSI nhận: {stats['total_received']} gói")
    print(f"- Gói CSI bị mất: {stats['lost_packets']} gói")
    print(f"- Số khung hình video: {len(video_timestamps)}")
    print("="*30)
    
    # 1. Lưu CSI
    if csi_records:
        with open(os.path.join(SAVE_PATH, 'csi_data.csv'), 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'data'])
            for row in csi_records:
                raw_data = np.array(row[1:], dtype=np.uint8).astype(np.int8)
                csi_data_str = "[" + ",".join(map(str, raw_data)) + "]"
                writer.writerow([row[0], csi_data_str])
        print(f"[OK] Đã lưu csi_data.csv với {len(csi_records)} dòng.")
    else:
        print("[CẢNH BÁO] Không có dữ liệu CSI để lưu!")

    # 2. Lưu Video Timestamps (luôn tạo file nếu có danh sách)
    if video_timestamps:
        with open(os.path.join(SAVE_PATH, 'video_timestamps.csv'), 'w', newline='') as f:
            csv.writer(f).writerows(video_timestamps)
        print(f"[OK] Đã lưu video_timestamps.csv với {len(video_timestamps)} dòng.")
    else:
        print("[CẢNH BÁO] Không có dữ liệu video_timestamps!")
    
    os.sync()
    print(">>> Dữ liệu đã lưu an toàn tại:", SAVE_PATH)

if __name__ == "__main__":
    start_time = time.time() # Ghi nhận thời điểm bắt đầu
    t_serial = threading.Thread(target=serial_worker)
    t_video = threading.Thread(target=video_worker)
    t_serial.start()
    t_video.start()
    
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        print("\n[HỆ THỐNG] Đang dừng... vui lòng đợi...")
        is_recording = False
        t_serial.join()
        t_video.join()
        save_data(start_time)
        sys.exit(0)
