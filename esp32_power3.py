#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import serial
import time
import sys

# ==========================================
# CẤU HÌNH CỔNG VÀ TỐC ĐỘ (Khớp với ESP-IDF)
# ==========================================
PORT = "/dev/ttyACM0"
BAUD = 115200

def sleep_esp32():
    print(f"💤 BẮT ĐẦU QUY TRÌNH TẮT (RU NGỦ) {PORT}...")
    try:
        # Bước 1: Mở cổng (Lúc này Linux sẽ tự động kích hoạt DTR/RTS làm ESP32 bị Reset)
        ser = serial.Serial(PORT, BAUD, timeout=2.0)
        
        # Bước 2: Cho mạch 2.5 giây để chạy xong đống Log khởi động và vào Hàm Main
        print("⏳ Đang đợi 2.5 giây để ESP32 khởi động lại và ổn định...")
        time.sleep(2.5) 
        
        # Bước 3: Xóa sạch rác trong bộ đệm để tránh đọc nhầm
        ser.reset_input_buffer() 
        
        # Bước 4: Mạch đã tỉnh, bắn lệnh Z
        print("🔫 Mạch đã sẵn sàng! Đang bắn chữ 'Z'...")
        ser.write(b'Z') 
        
        # Bước 5: Lắng nghe phản hồi "SLEEP_ACK" từ ESP32
        start_time = time.time()
        success = False
        
        while (time.time() - start_time) < 2.0: 
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if "SLEEP_ACK" in response:
                    success = True
                    break
        
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Đã nhận xác nhận (SLEEP_ACK). ESP32 đã chìm vào Deep Sleep!")
        else:
            print("❌ THẤT BẠI: Vẫn không thấy mạch trả lời (Timeout).")
            
    except Exception as e:
        print(f"❌ LỖI: Không thể mở cổng {PORT}. Chi tiết: {e}")

def wake_up_esp32():
    print(f"⚡ BẮT ĐẦU QUY TRÌNH BẬT (ĐÁNH THỨC) {PORT}...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=3.0)
        
        # Mô phỏng thao tác bấm nút RESET bằng phần cứng (chân EN)
        ser.setDTR(False)
        ser.setRTS(True)
        time.sleep(0.1) 
        
        # Nhả nút Reset ra
        ser.setDTR(False)
        ser.setRTS(False)
        
        print("⏳ Đang chờ tín hiệu khởi động từ ESP32...")
        start_time = time.time()
        success = False
        
        # Lắng nghe log Boot của ESP-IDF để xác nhận mạch đã sống dậy
        while (time.time() - start_time) < 3.0: 
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if "boot" in response.lower() or "rst:" in response.lower() or "csi_send" in response:
                    success = True
                    break
                    
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Đã nhận tín hiệu Boot. ESP32 đã thức dậy và đang phát CSI!")
        else:
            print("❌ THẤT BẠI: Đã giật điện nhưng ESP32 không phản hồi.")
            
    except Exception as e:
        print(f"❌ LỖI: Không thể mở cổng {PORT}. Chi tiết: {e}")

# ==========================================
# TRUNG TÂM ĐIỀU KHIỂN
# ==========================================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("\nSỬ DỤNG SAI CÚ PHÁP!")
        print("👉 Lệnh để TẮT mạch: python3 esp32_power.py off")
        print("👉 Lệnh để BẬT mạch: python3 esp32_power.py on\n")
        sys.exit(1)
        
    command = sys.argv[1].lower()
    
    if command == "off":
        sleep_esp32()
    elif command == "on":
        wake_up_esp32()
    else:
        print(f"❌ Lỗi: Lệnh '{command}' không hợp lệ. Chỉ chấp nhận 'on' hoặc 'off'.")#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import serial
import time
import sys

# ==========================================
# CẤU HÌNH CỔNG VÀ TỐC ĐỘ (Khớp với ESP-IDF)
# ==========================================
PORT = "/dev/ttyACM0"
BAUD = 115200

def sleep_esp32():
    print(f"💤 BẮT ĐẦU QUY TRÌNH TẮT (RU NGỦ) {PORT}...")
    try:
        # Bước 1: Mở cổng (Lúc này Linux sẽ tự động kích hoạt DTR/RTS làm ESP32 bị Reset)
        ser = serial.Serial(PORT, BAUD, timeout=2.0)
        
        # Bước 2: Cho mạch 2.5 giây để chạy xong đống Log khởi động và vào Hàm Main
        print("⏳ Đang đợi 2.5 giây để ESP32 khởi động lại và ổn định...")
        time.sleep(2.5) 
        
        # Bước 3: Xóa sạch rác trong bộ đệm để tránh đọc nhầm
        ser.reset_input_buffer() 
        
        # Bước 4: Mạch đã tỉnh, bắn lệnh Z
        print("🔫 Mạch đã sẵn sàng! Đang bắn chữ 'Z'...")
        ser.write(b'Z') 
        
        # Bước 5: Lắng nghe phản hồi "SLEEP_ACK" từ ESP32
        start_time = time.time()
        success = False
        
        while (time.time() - start_time) < 2.0: 
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if "SLEEP_ACK" in response:
                    success = True
                    break
        
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Đã nhận xác nhận (SLEEP_ACK). ESP32 đã chìm vào Deep Sleep!")
        else:
            print("❌ THẤT BẠI: Vẫn không thấy mạch trả lời (Timeout).")
            
    except Exception as e:
        print(f"❌ LỖI: Không thể mở cổng {PORT}. Chi tiết: {e}")

def wake_up_esp32():
    print(f"⚡ BẮT ĐẦU QUY TRÌNH BẬT (ĐÁNH THỨC) {PORT}...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=3.0)
        
        # Mô phỏng thao tác bấm nút RESET bằng phần cứng (chân EN)
        ser.setDTR(False)
        ser.setRTS(True)
        time.sleep(0.1) 
        
        # Nhả nút Reset ra
        ser.setDTR(False)
        ser.setRTS(False)
        
        print("⏳ Đang chờ tín hiệu khởi động từ ESP32...")
        start_time = time.time()
        success = False
        
        # Lắng nghe log Boot của ESP-IDF để xác nhận mạch đã sống dậy
        while (time.time() - start_time) < 3.0: 
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if "boot" in response.lower() or "rst:" in response.lower() or "csi_send" in response:
                    success = True
                    break
                    
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Đã nhận tín hiệu Boot. ESP32 đã thức dậy và đang phát CSI!")
        else:
            print("❌ THẤT BẠI: Đã giật điện nhưng ESP32 không phản hồi.")
            
    except Exception as e:
        print(f"❌ LỖI: Không thể mở cổng {PORT}. Chi tiết: {e}")

# ==========================================
# TRUNG TÂM ĐIỀU KHIỂN
# ==========================================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("\nSỬ DỤNG SAI CÚ PHÁP!")
        print("👉 Lệnh để TẮT mạch: python3 esp32_power.py off")
        print("👉 Lệnh để BẬT mạch: python3 esp32_power.py on\n")
        sys.exit(1)
        
    command = sys.argv[1].lower()
    
    if command == "off":
        sleep_esp32()
    elif command == "on":
        wake_up_esp32()
    else:
        print(f"❌ Lỗi: Lệnh '{command}' không hợp lệ. Chỉ chấp nhận 'on' hoặc 'off'.")
