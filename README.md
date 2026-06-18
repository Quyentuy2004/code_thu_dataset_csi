Để giúp bạn và đội ngũ quản lý hệ thống dễ dàng hơn, tôi đã cập nhật thêm mục **Hướng dẫn Quản lý USB** vào file `README.md`. Bạn có thể sao chép nội dung dưới đây và thay thế vào file cũ của mình.

---

# Hệ thống Thu thập Dữ liệu CSI & Video (Jetson Nano)

## 1. Cấu trúc thư mục

* `/code_dataset/data_csi/`: Điểm mount (gắn) của USB ngoài.
* `record_dataset8.py`: Script thu thập dữ liệu phiên bản mới nhất.

## 2. Quản lý USB (Lệnh Mount/Umount)

Vì Jetson Nano không tự động mount USB vào đúng thư mục dự án, hãy sử dụng các lệnh sau:

### Kiểm tra USB đã kết nối chưa:

```bash
lsblk

```

*Tìm thiết bị có kích thước khớp với USB của bạn (thường là `/dev/sda2`).*

### Gắn (Mount) USB vào hệ thống:

Trước khi bắt đầu thu thập dữ liệu, hãy đảm bảo USB đã được gắn đúng vị trí:

```bash
# Tạo thư mục mount nếu chưa có
sudo mkdir -p /code_dataset/data_csi

# Gắn USB (thay sda2 bằng phân vùng của bạn nếu cần)
sudo mount /dev/sda2 /code_dataset/data_csi

# Cấp quyền ghi dữ liệu cho user
sudo chown -R icclab:icclab /code_dataset/data_csi

```

### Kiểm tra dung lượng USB:

```bash
df -h /code_dataset/data_csi

```

### Ngắt kết nối USB an toàn (Trước khi rút):

Luôn chạy lệnh này để đảm bảo dữ liệu không bị hỏng:

```bash
sudo umount /code_dataset/data_csi

```

## 3. Cách sử dụng script thu thập

```bash
# Bắt đầu thu thập dữ liệu
python3 record_dataset8.py

```

* **Lưu ý:** Nhấn `Ctrl + C` để dừng chương trình. Hệ thống cần thời gian để đóng file và đồng bộ dữ liệu vào USB (`os.sync()`).

## 4. Đặc điểm dữ liệu & Pipeline

* **Định dạng CSI:** Lưu dưới dạng chuỗi `"[I,Q,I,Q,...]"` trong file CSV.
* **Đồng bộ hóa:** Video và CSI được lưu cùng thư mục theo `SESSION_ID`.
* **Tiền xử lý:** Khi huấn luyện, sử dụng `sample.astype(np.int8)` để khôi phục đúng giá trị âm/dương của sóng WiFi từ các byte đã lưu.

---

### Mẹo nhỏ cho bạn:

Để không bao giờ quên mount, bạn có thể tạo một file script nhỏ tên là `mount_usb.sh` với nội dung các lệnh `sudo mount...` ở trên, sau đó chỉ cần chạy `bash mount_usb.sh` mỗi khi khởi động Jetson.

Bạn có muốn mình hướng dẫn cách tạo lệnh tắt (alias) để mount USB nhanh hơn không?
# code_thu_dataset_csi
