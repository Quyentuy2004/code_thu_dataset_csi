#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import serial
import numpy as np
import time
import threading
import sys
import cv2
import csv

# ==================================================
# CONFIG
# ==================================================
SERIAL_PORT = "/dev/ttyACM0"
BAUDRATE = 921600
CAMERA_ID = 0  # 0 cho USB Webcam. Nếu dùng cam CSI của Jetson thì cần chuỗi GStreamer

VALID_SUBCARRIERS = list(range(6, 32)) + list(range(33, 59))
REAL_IDX = np.array([sc * 2 for sc in VALID_SUBCARRIERS])
IMAG_IDX = np.array([sc * 2 - 1 for sc in VALID_SUBCARRIERS])

# Lưu trữ dữ liệu
csi_records = []  # Chứa: [timestamp, csi_id, amp_1, amp_2, ..., amp_52]
video_timestamps = [] # Chứa: [frame_index, timestamp]

is_recording = True

# ==================================================
# THREAD 1: TRẠM THU CSI (GẮN TIMESTAMP)
# ==================================================
def serial_worker():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=0.1)
        try: ser.set_buffer_size(rx_size=1048576) 
        except: pass
    except Exception as e:
        print("[CSI] Lỗi mở cổng:", e)
        return

    buffer = bytearray()
    MAGIC_HEADER = b'\xaa\xbb' 
    print("[CSI] Đã sẵn sàng thu thập dữ liệu...")
    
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

                        # ĐÓNG DẤU THỜI GIAN NGAY LÚC NHẬN XONG GÓI
                        current_time = time.time()
                        
                        # Lưu vào RAM trước để đảm bảo tốc độ siêu cao
                        record_row = [current_time, csi_id] + amp.tolist()
                        csi_records.append(record_row)
                            
                    except Exception:
                        continue
        except Exception:
            break

# ==================================================
# THREAD 2: TRẠM GHI VIDEO (GẮN TIMESTAMP)
# ==================================================
def video_worker():
    cap = cv2.VideoCapture(CAMERA_ID)
    if not cap.isOpened():
        print("[Video] Không tìm thấy Camera!")
        return

    # Lấy thông số camera
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = 30.0 # Ép cứng 30 FPS cho chuẩn

    # Thiết lập file lưu Video
    fourcc = cv2.VideoWriter_fourcc(*'XVID')
    out = cv2.VideoWriter('video_record.avi', fourcc, fps, (width, height))
    
    print(f"[Video] Bắt đầu ghi hình ({width}x{height} @ 30FPS)...")
    frame_idx = 0
    
    while is_recording:
        ret, frame = cap.read()
        if ret:
            # ĐÓNG DẤU THỜI GIAN NGAY LÚC CHỤP XONG FRAME
            current_time = time.time()
            
            # (Tùy chọn) In luôn thời gian lên góc màn hình video để dễ nhìn bằng mắt thường
            cv2.putText(frame, f"Time: {current_time:.3f}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            cv2.putText(frame, f"Frame: {frame_idx}", (10, 70), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            out.write(frame)
            video_timestamps.append([frame_idx, current_time])
            frame_idx += 1
            
            # Hiển thị cửa sổ (Có thể cmt dòng này nếu Jetson Nano bị lag)
          #  cv2.imshow('Recording...', frame)
           # if cv2.waitKey(1) & 0xFF == ord('q'):
            #    break
        else:
            time.sleep(0.01)

    cap.release()
    out.release()
    cv2.destroyAllWindows()

# ==================================================
# LƯU FILE KHI KẾT THÚC
# ==================================================
def save_data():
    print("\n[HỆ THỐNG] Đang lưu dữ liệu ra ổ cứng, vui lòng đợi...")
    
    # Lưu CSI
    if csi_records:
        with open('csi_data.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            header = ['timestamp', 'csi_id'] + [f'amp_{i}' for i in range(52)]
            writer.writerow(header)
            writer.writerows(csi_records)
        print(f"-> Đã lưu {len(csi_records)} gói CSI vào 'csi_data.csv'")
        
    # Lưu Timestamp của Video
    if video_timestamps:
        with open('video_timestamps.csv', 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['frame_index', 'timestamp'])
            writer.writerows(video_timestamps)
        print(f"-> Đã lưu {len(video_timestamps)} mốc thời gian khung hình vào 'video_timestamps.csv'")

if __name__ == "__main__":
    t_serial = threading.Thread(target=serial_worker, daemon=True)
    t_video = threading.Thread(target=video_worker, daemon=True)
    
    t_serial.start()
    t_video.start()
    
    print("==================================================")
    print(">>> HỆ THỐNG ĐANG GHI HÌNH VÀ THU THẬP DỮ LIỆU CSI")
    print(">>> Bấm tổ hợp phím [Ctrl + C] ở cửa sổ Terminal để DỪNG VÀ LƯU FILE.")
    print("==================================================")
    
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        is_recording = False
        time.sleep(1) # Chờ các luồng đóng file
        save_data()
        sys.exit(0)
