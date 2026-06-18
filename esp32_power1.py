import serial
import time
import sys

PORT = "/dev/ttyACM0"
BAUD = 921600 

def sleep_esp32():
    print(f"💤 Đang gửi lệnh ru ngủ tới {PORT}...")
    try:
        # 1. KHÔNG mở thẳng bằng lệnh serial.Serial(PORT, BAUD) nữa
        # Thay vào đó, ta tạo cấu hình tĩnh trước:
        ser = serial.Serial()
        ser.port = PORT
        ser.baudrate = BAUD
        ser.timeout = 2.0
        
        # 2. BÍ QUYẾT: Khóa cứng chân Reset trước khi cắm chìa khóa mở cổng
        ser.dtr = False 
        ser.rts = False 
        
        # 3. Tiến hành mở cổng cực kỳ êm ái
        ser.open()
        
        # Đợi 0.5s để đảm bảo đường truyền ổn định rồi mới bắn lệnh
        time.sleep(0.5) 
        
        ser.reset_input_buffer() 
        ser.write(b'Z') # Bắn chữ Z
        
        print("⏳ Đang chờ xác nhận từ ESP32...")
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
            print("✅ THÀNH CÔNG: Đã nhận xác nhận (ACK). ESP32 đã chìm vào Deep Sleep!")
        else:
            print("❌ THẤT BẠI: Không nhận được phản hồi từ ESP32.")
            
    except Exception as e:
        print("❌ Lỗi cổng Serial:", e)

def wake_up_esp32():
    print(f"⚡ Đang giật điện chân EN để đánh thức {PORT}...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=3.0)
        
        ser.setDTR(False)
        ser.setRTS(True)
        time.sleep(0.1) 
        
        ser.setDTR(False)
        ser.setRTS(False)
        
        print("⏳ Đang chờ tín hiệu khởi động từ ESP32...")
        # Khi ESP32 thức dậy, nó sẽ in ra rất nhiều log Boot. 
        # Ta chỉ cần nghe thấy "ESP-ROM" hoặc "boot" là biết nó đã sống lại.
        start_time = time.time()
        success = False
        
        while (time.time() - start_time) < 3.0: # Chờ tối đa 3 giây
            if ser.in_waiting > 0:
                response = ser.readline().decode('utf-8', errors='ignore').strip()
                if "boot" in response.lower() or "rst:" in response.lower():
                    success = True
                    break
                    
        ser.close()
        
        if success:
            print("✅ THÀNH CÔNG: Đã nhận tín hiệu Boot. ESP32 đã thức dậy làm việc!")
        else:
            print("❌ THẤT BẠI: Đã giật điện nhưng ESP32 không phản hồi. Hãy kiểm tra lại dây cáp.")
            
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
