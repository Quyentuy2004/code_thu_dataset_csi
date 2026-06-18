#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import serial
import time
import sys

# ==========================================
# CẤU HÌNH CHO CON ESP32 THU (RX)
# ==========================================
PORT = "/dev/ttyACM1"  # NHỚ SỬA CỔNG NÀY (Có thể là ttyACM0 hoặc ttyACM1 tùy thứ tự cắm)
BAUD = 921600          # Tốc độ siêu cao của con Thu

def sleep_esp32_rx():
    print(f"💤 BẮT ĐẦU TẮT MẠCH THU (RX) TẠI {PORT}...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=0.1)
        
        print("⏳ Đợi 2.5 giây cho mạch ổn định...")
        time.sleep(2.5) 
        ser.reset_input_buffer() 
        
        print("🔫 Bắt đầu xả đạn 'Z' vào luồng CSI...")
        start_time = time.time()
        success = False
        
        while (time.time() - start_time) < 5.0: 
            ser.write(b'Z') 
            
            if ser.in_waiting > 0:
                # Phải dùng errors='ignore' vì luồng CSI có thể chứa ký tự lạ gây lỗi decode
                lines = ser.readlines() 
                for line in lines:
                    response = line.decode('utf-8', errors='ignore').strip()
                    if "SLEEP_ACK" in response:
                        success = True
                        break
            if success:
                break 
                
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Mạch THU đã tắt đèn và ngừng xuất CSI!")
        else:
            print("❌ THẤT BẠI: Không ép được mạch Thu đi ngủ.")
            
    except Exception as e:
        print(f"❌ LỖI MỞ CỔNG: {e}")

def wake_up_esp32_rx():
    print(f"⚡ ĐÁNH THỨC MẠCH THU (RX) TẠI {PORT}...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=1.0)
        
        # Mô phỏng thao tác bấm nút RESET để mạch tỉnh dậy
        ser.setDTR(False)
        ser.setRTS(True)
        time.sleep(0.1) 
        ser.setDTR(False)
        ser.setRTS(False)
        
        print("⏳ Đang chờ mạch Thu khởi động lại và xả dữ liệu nhị phân...")
        start_time = time.time()
        success = False
        
        while (time.time() - start_time) < 3.0: 
            if ser.in_waiting > 0:
                # ĐỌC MỚI: Đọc thẳng một cục byte thô
                raw_data = ser.read(ser.in_waiting)
                
                # Bắt đúng Header nhị phân 0xAA 0xBB mà code C++ đang phát ra
                if b'\xaa\xbb' in raw_data:
                    success = True
                    break
            
            time.sleep(0.1)
                    
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Mạch THU đã thức dậy và đang bắn data CSI nhị phân!")
        else:
            print("❌ THẤT BẠI: Đã kích hoạt mạch nhưng không bắt được sóng CSI.")
            
    except Exception as e:
        print(f"❌ LỖI MỞ CỔNG: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("👉 Lệnh: python3 esp32_rx_power.py [on/off]")
        sys.exit(1)
        
    command = sys.argv[1].lower()
    if command == "off":
        sleep_esp32_rx()
    elif command == "on":
        wake_up_esp32_rx()
