import serial
import time
import sys

# Cấu hình cổng kết nối tới ESP32
PORT = "/dev/ttyACM0"
BAUD = 921600  # Chỉnh đúng với Baudrate bạn đang nạp cho ESP32

def sleep_esp32():
    print(f"💤 Đang gửi lệnh ru ngủ tới {PORT}...")
    try:
        # Mở cổng Serial
        ser = serial.Serial(PORT, BAUD, timeout=1)
        # Bắn ký tự 'Z' xuống ESP32
        ser.write(b'Z') 
        time.sleep(0.5)
        ser.close()
        print("✅ THÀNH CÔNG: ESP32 đã chìm vào Deep Sleep (Đã ngắt phát CSI)!")
    except Exception as e:
        print("❌ Lỗi cổng Serial:", e)

def wake_up_esp32():
    print(f"⚡ Đang giật điện mạch nạp để đánh thức {PORT}...")
    try:
        # Mở cổng Serial (Việc mở cổng đôi khi đã đủ để reset mạch)
        ser = serial.Serial(PORT, BAUD)
        
        # Mô phỏng thao tác bấm nút RESET trên bo mạch (Chân EN)
        # Kéo chân DTR xuống và RTS lên
        ser.setDTR(False)
        ser.setRTS(True)
        time.sleep(0.1) # Giữ nút 0.1 giây
        
        # Nhả nút ra
        ser.setDTR(False)
        ser.setRTS(False)
        time.sleep(0.5) # Đợi mạch khởi động lên
        
        ser.close()
        print("✅ THÀNH CÔNG: ESP32 đã thức dậy và bắt đầu phát sóng CSI!")
    except Exception as e:
        print("❌ Lỗi cổng Serial:", e)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Sử dụng: python3 esp32_power.py [on/off]")
        sys.exit(1)
        
    command = sys.argv[1].lower()
    if command == "off":
        sleep_esp32()
    elif command == "on":
        wake_up_esp32()
    else:
        print("Lệnh không hợp lệ. Chỉ dùng 'on' hoặc 'off'")
