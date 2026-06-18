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
# CONFIG & PATH
# ==================================================
SERIAL_PORT = "/dev/ttyACM0" # Đã dùng tên Alias bạn đã tạo
BAUDRATE = 921600
CAMERA_ID = 0

# TẠO THƯ MỤC LƯU TRỮ MỚI
BASE_PATH = "/home/icclab/code_dataset/data"
SESSION_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
SAVE_PATH = os.path.join(BASE_PATH, SESSION_ID)
os.makedirs(SAVE_PATH, exist_ok=True)

VALID_SUBCARRIERS = list(range(6, 32)) + list(range(33, 59))
REAL_IDX = np.array([sc * 2 for sc in VALID_SUBCARRIERS])
IMAG_IDX = np.array([sc * 2 - 1 for sc in VALID_SUBCARRIERS])

csi_records = []
video_timestamps = []
is_recording = True

# ==================================================
# THREAD 1: TRẠM THU CSI
# ==================================================
def serial_worker():
    # CHỜ ĐẾN KHI CỔNG SẴN SÀNG
    while not os.path.exists(SERIAL_PORT):
        print(f"[CSI] Đang đợi cổng {SERIAL_PORT}...")
        time.sleep(1)
    try:
        ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0.1)
    except Exception as e:
        print("[CSI] Lỗi mở cổng:", e)
        return

    buffer = bytearray()
    MAGIC_HEADER = b'\xaa\xbb' 
    print("[CSI] Đang thu thập...")
    
    while is_recording:
        try:
            chunk = ser.read(ser.in_waiting or 1)
            if chunk:
                buffer.extend(chunk)
                while True:
                    start_idx = buffer.find(MAGIC_HEADER)
                    if start_idx == -1: 
                        if len(buffer) > 4096: del buffer[:-8]
                        break 
                        
                    if len(buffer) < start_idx + 8: break 
                        
                    csi_len = int.from_bytes(buffer[start_idx+6 : start_idx+8], byteorder='little')
                    if csi_len > 300:
                        del buffer[:start_idx + 2]
                        continue
                        
                    total_packet_len = 8 + csi_len
                    if len(buffer) < start_idx + total_packet_len: break
                        
                    packet = buffer[start_idx : start_idx + total_packet_len]
                    del buffer[:start_idx + total_packet_len]
                    
                    try:
                        csi_id = int.from_bytes(packet[2:6], byteorder='little')
                        raw_data = np.frombuffer(packet[8:], dtype=np.int8)
                        if len(raw_data) < 118: continue
                        real_parts = raw_data[REAL_IDX].astype(np.float32)
                        imag_parts = raw_data[IMAG_IDX].astype(np.float32)
                        amp = np.sqrt(real_parts**2 + imag_parts**2)
                        if len(amp) != 52: continue
                        
                        record_row = [time.time(), csi_id] + amp.tolist()
                        csi_records.append(record_row)
                    except Exception: continue
        except Exception: break

# ==================================================
# THREAD 2: TRẠM GHI VIDEO
# ==================================================
def video_worker():
    cap = cv2.VideoCapture(CAMERA_ID)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = 30.0

    video_path = os.path.join(SAVE_PATH, 'video_record.avi')
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out = cv2.VideoWriter(video_path, fourcc, fps, (width, height))
    
    frame_idx = 0
    while is_recording:
        ret, frame = cap.read()
        if ret:
            current_time = time.time()
            out.write(frame)
            video_timestamps.append([frame_idx, current_time])
            frame_idx += 1
        else:
            time.sleep(0.01)
    cap.release()
    out.release()

# ==================================================
# LƯU FILE
# ==================================================
def save_data():
    print(f"\n[HỆ THỐNG] Đang lưu vào: {SAVE_PATH}")
    
    # Lưu CSI
    if csi_records:
        with open(os.path.join(SAVE_PATH, 'csi_data.csv'), 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'csi_id'] + [f'amp_{i}' for i in range(52)])
            writer.writerows(csi_records)
        
    # Lưu Timestamps
    if video_timestamps:
        with open(os.path.join(SAVE_PATH, 'video_timestamps.csv'), 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['frame_index', 'timestamp'])
            writer.writerows(video_timestamps)
    print("-> Đã lưu xong dữ liệu!")

if __name__ == "__main__":
    t_serial = threading.Thread(target=serial_worker, daemon=True)
    t_video = threading.Thread(target=video_worker, daemon=True)
    
    t_serial.start()
    t_video.start()
    
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        is_recording = False
        time.sleep(1)
        save_data()
        sys.exit(0)
