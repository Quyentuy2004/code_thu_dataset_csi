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

SERIAL_PORT = "/dev/ttyACM0" 
BAUDRATE = 921600
CAMERA_ID = 0

BASE_PATH = "/home/icclab/code_dataset/data"
SESSION_ID = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
SAVE_PATH = os.path.join(BASE_PATH, SESSION_ID)
os.makedirs(SAVE_PATH, exist_ok=True)

csi_records = []
video_timestamps = []
is_recording = True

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
                    if start_idx == -1: 
                        if len(buffer) > 4096: del buffer[:-8]
                        break
                    csi_len = int.from_bytes(buffer[start_idx+6 : start_idx+8], byteorder='little')
                    if len(buffer) < start_idx + 8 + csi_len: break
                    
                    packet = buffer[start_idx : start_idx + 8 + csi_len]
                    del buffer[:start_idx + 8 + csi_len]
                    
                    # Lưu timestamp + dữ liệu thô (raw byte I/Q)
                    csi_records.append([time.time()] + list(packet[8:]))
        except: break
    ser.close()

def save_data():
    print(f"\n[HỆ THỐNG] Đang lưu dữ liệu tại: {SAVE_PATH}...")
    if csi_records:
        with open(os.path.join(SAVE_PATH, 'csi_data.csv'), 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'data'])
            for row in csi_records:
                # Gom dữ liệu CSI thành 1 chuỗi "[...]" để datasets.py xử lý
                csi_data_str = "[" + ",".join(map(str, row[1:])) + "]"
                writer.writerow([row[0], csi_data_str])
    print(">>> Dữ liệu đã lưu an toàn.")

if __name__ == "__main__":
    t_serial = threading.Thread(target=serial_worker)
    t_serial.start()
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        is_recording = False
        t_serial.join()
        save_data()
        sys.exit(0)
