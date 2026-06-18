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

BASE_PATH = "/home/icclab/code_dataset/data"
SESSION_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
SAVE_PATH = os.path.join(BASE_PATH, SESSION_ID)
os.makedirs(SAVE_PATH, exist_ok=True)

# Khởi tạo biến lưu trữ
csi_records = []
video_timestamps = []
is_recording = True

# ==================================================
# THREAD THU CSI
# ==================================================
def serial_worker():
    # Chờ cổng sẵn sàng
    while not os.path.exists(SERIAL_PORT):
        time.sleep(1)
    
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
                    
                    # Lưu timestamp + dữ liệu thô (raw byte I/Q)
                    csi_records.append([time.time()] + list(packet[8:]))
        except: break
    ser.close()

# ==================================================
# THREAD QUAY VIDEO
# ==================================================
def video_worker():
    cap = cv2.VideoCapture(CAMERA_ID)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    video_path = os.path.join(SAVE_PATH, 'video_record.avi')
    out = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*'XVID'), 20.0, (width, height))
    
    frame_idx = 0
    start_time = time.time()
    
    while is_recording:
        ret, frame = cap.read()
        if ret:
            out.write(frame)
            video_timestamps.append([frame_idx, time.time()])
            frame_idx += 1
            
            if frame_idx % 10 == 0:
                elapsed = time.time() - start_time
                sys.stdout.write(f"\r[Video] Đang ghi: {frame_idx} khung hình | Thời gian: {elapsed:.1f}s")
                sys.stdout.flush()
    
    out.release()
    cap.release()
    print(f"\n[Video] Hoàn tất ghi {frame_idx} khung hình.")

# ==================================================
# LƯU DỮ LIỆU AN TOÀN (ĐÃ SỬA ĐỂ GOM CSI VÀO 1 CỘT)
# ==================================================
def save_data():
    print(f"\n[HỆ THỐNG] Đang lưu dữ liệu tại: {SAVE_PATH}...")
    
    if csi_records:
        with open(os.path.join(SAVE_PATH, 'csi_data.csv'), 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'data']) # Header chuẩn
            
            for row in csi_records:
                timestamp = row[0]
                # Gom dữ liệu CSI (từ phần tử thứ 2 trở đi) thành chuỗi "[...]"
                # Format này giúp hàm split(',') trong datasets.py hoạt động chính xác
                csi_data_str = "[" + ",".join(map(str, row[1:])) + "]"
                writer.writerow([timestamp, csi_data_str])
    
    if video_timestamps:
        with open(os.path.join(SAVE_PATH, 'video_timestamps.csv'), 'w', newline='') as f:
            csv.writer(f).writerows(video_timestamps)
    
    os.sync() # Đẩy dữ liệu từ RAM xuống USB
    print(">>> Dữ liệu đã lưu an toàn. Bạn có thể rút USB.")

if __name__ == "__main__":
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
        save_data()
        sys.exit(0)
