# Hồ sơ gói dữ liệu cabin GĐ2 · Ô 4 của lô CAB-B01

Nhóm Nước F Trái K · L2 · Guideline Day21-DMS và Day22-OMS

## 1. Máy quét gì

| Phần | Phạm vi | Số cờ | Cờ mức cao |
| --- | --- | ---: | ---: |
| Hồ sơ | 354 dòng manifest, 56 phiếu, 354 dòng chia tập và 15 ô ma trận. Nối danh mục 110 người để lấy phụ kiện. | 27 | 27 |
| DMS | 8 clip, 2.880 frame, 11 sự kiện và 143.695 dòng điểm mặt. | 22 | 22 |
| OMS | 40 ảnh, 264 annotation COCO và 1.632 dòng pose. | 11 | 11 |
| Tổng | 7 TODO bắt buộc và các checker cơ bản. | 60 | 60 |

## 2. Người xem gì

- Đối chiếu 20 cờ với ảnh hoặc bảng nguồn, gồm 11/11 cờ OMS mức cao, 5 cờ DMS và 4 cờ hồ sơ. Mỗi cờ DMS dùng một frame đại diện và bảng liên quan trong đoạn. Cờ hồ sơ dùng khóa dòng và tên cột.
- Trong mẫu có cờ, 20 cờ chỉ ra vấn đề cần xử lý, 0 ca hợp lệ. Tỷ lệ xác nhận trong mẫu là 20/20. Mẫu ưu tiên OMS mức cao nên tỷ lệ này chỉ mô tả các cờ đã kiểm.
- Kiểm ngoài cờ hai ảnh OMS 1 và 2. Ảnh 1 có thành phần dây chéo và dây ngang ở hai ghế trước. Ảnh 2 có người ở S1, trẻ ở S5 với `can_review=true` và đồ vật ở S4. Chưa thấy lỗi trong các vùng đã đối chiếu trên hai ảnh. Kết quả quan sát là 0/2, cỡ mẫu quá nhỏ để ước lượng lỗi lọt của cả lô.

## 3. Rủi ro đã biết

- Kiểm tọa độ cổ tay chỉ phát hiện giao ở điểm pose. Phần bàn tay có thể bị mặt nạ phủ dù cổ tay nằm ngoài. Các lỗi box lỏng và đối tượng thiếu hẳn cũng cần xem ảnh gốc.
- EAR thấp có thể đến từ điểm mí đặt sai như I-001 hoặc nhãn mắt sai như I-002. Cần xem ảnh trước khi chọn chỗ sửa.
- Cờ thiếu mặt nạ dây chéo có nhiều nguyên nhân. I-013 thiếu polygon dù dây thấy được, I-015 cần kiểm lại trạng thái dây vì ngực bị che, còn I-016 lệch mã ghế giữa person và dây.
- Checker danh tính cơ bản dựa trên từ khóa, nên ghi chú có chữ GPS cũng có thể bị cờ khi thiếu tọa độ. Trên CAB-L01, hiện tượng này tạo một cờ nhầm.

## 4. Quyết định lô

**Hold.** Có clip thật thiếu phiếu (I-009) và clip gắn phiếu đã rút (I-010). Dữ liệu synthetic trong test (I-011) và sai nhãn ở DMS/OMS (I-002, I-013, I-014) cũng cần xử lý trước khi dùng lô.

Cách ly các clip liên quan đến phiếu thiếu hoặc đã rút và rà các cờ hồ sơ còn lại. Đưa synthetic ra khỏi test, kiểm phân tập theo người và xử lý các ô phủ thiếu như I-012. Sau đó sửa nhãn theo issue list trên bản làm việc, chạy lại QC và kiểm chéo các cờ mức cao trước khi đổi quyết định lô.
