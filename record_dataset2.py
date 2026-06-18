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
# CONFIG
# ==================================================
SERIAL_PORT = "/dev/ttyACM0" 
BAUDRATE = 921600
CAMERA_ID = 0

BASE_PATH = "/home/icclab/code_dataset/data"
SESSION_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
SAVE_PATH = os.path.join(BASE_PATH, SESSION_ID)
os.makedirs(SAVE_PATH, exist_ok=True)

# Khởi tạo biến toàn cục
csi_records = []
video_timestamps = []
is_recording = True

# Thread an toàn để ghi dữ liệu
def serial_worker():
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
                    
                    # Log dữ liệu
                    csi_records.append([time.time()] + list(packet[8:]))
        except: break
    ser.close()

def video_worker():
    cap = cv2.VideoCapture(CAMERA_ID)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    video_path = os.path.join(SAVE_PATH, 'video_record.avi')
    out = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*'XVID'), 20.0, (width, height))
    
    frame_idx = 0
    while is_recording:
        ret, frame = cap.read()
        if ret:
            out.write(frame)
            video_timestamps.append([frame_idx, time.time()])
            frame_idx += 1
    
    out.release() # BẮT BUỘC PHẢI CÓ ĐỂ ĐÓNG FILE AVI
    cap.release()

# Hàm lưu dữ liệu an toàn
def save_data():
    print("\n[HỆ THỐNG] Đang ghi dữ liệu vào ổ cứng...")
    
    # 1. Ghi CSI
    with open(os.path.join(SAVE_PATH, 'csi_data.csv'), 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(csi_records)
    
    # 2. Ghi Timestamps
    with open(os.path.join(SAVE_PATH, 'video_timestamps.csv'), 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerows(video_timestamps)
    
    print(f"-> Hoàn tất! Dữ liệu nằm tại: {SAVE_PATH}")

if __name__ == "__main__":
    t_serial = threading.Thread(target=serial_worker)
    t_video = threading.Thread(target=video_worker)
    
    t_serial.start()
    t_video.start()
    
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        print("\nĐang dừng chương trình, vui lòng không rút USB...")
        is_recording = False
        t_serial.join() # Đợi thread dừng hẳn
        t_video.join()  # Đợi thread dừng hẳn
        save_data()     # Lưu dữ liệu sau khi thread đã đóng
        os.sync()       # Lệnh ép buộc hệ thống đẩy RAM xuống ổ cứng
        print("Đã an toàn để rút USB.")
