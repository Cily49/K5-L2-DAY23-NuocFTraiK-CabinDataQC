# Hồ sơ gói dữ liệu cabin GĐ2 · Ô 4: QC lô CAB-B01

Nhóm Nước F Trái K · L2 · 09/12/2026

Guideline Day 21 DMS, Day 22 OMS và bảng mã Day 23.

## 1. Máy quét gì

| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---:|---:|
| Hồ sơ | 354 dòng manifest và chia tập, 110 người, 56 phiếu, 15 ô phủ | 29 | 26 |
| DMS | 8 clip, 2.880 frame, 11 sự kiện, 143.695 dòng landmark | 27 | 9 |
| OMS | 40 ảnh, 264 annotation COCO, 1.632 dòng pose | 22 | 12 |
| **Tổng** | | **78** | **47** |

Hồ sơ kiểm tên, tọa độ, biển số, phiếu đồng ý, giao nhau theo người giữa train và test, synthetic ở test và độ phủ ánh sáng × phụ kiện. DMS kiểm biên, độ dài, chồng lấn và đối chiếu hai chiều giữa event và nhãn frame, cấu trúc landmark và EAR từng mắt theo clip. OMS kiểm box theo ghế, thuộc tính, mask dây và pose, dùng vùng ghế của CAB-B01. Các quy tắc nâng cao thêm kiểm MAR, số sự kiện theo kịch bản, ghế theo hông, ghế trẻ em và vị trí landmark.

| Phiên bản trên CAB-L01 | Số cờ | Precision bắt buộc | Recall bắt buộc |
|---|---:|---:|---:|
| Starter | 30 | 26,7% | 30,8% (8/26) |
| Starter + đối chiếu sự kiện và EAR | 37 | 31,4% | 42,3% (11/26) |
| Bản nộp | 52 | 86,7% | 100% (26/26) |

Bản nộp đạt 40/40 điểm script bắt buộc trên lô luyện. Lô CAB-B01 dùng danh sách cờ và đối chiếu mẫu dưới đây.

## 2. Bằng chứng đã đối chiếu

- [Issue list](../../ket-qua/issue_list.csv) ghi 42 cờ gồm 16 OMS (đủ 12/12 mức cao), 15 DMS và 11 hồ sơ. Kết quả gồm 39 cờ có lỗi cần xử lý và 3 ca giữ nguyên, tương đương 39/42 = 92,9% trên mẫu đã kiểm. Có 17 issue đính kèm ảnh, các ca còn lại ghi khung tọa độ, frame hoặc khóa bảng nguồn. Các cờ trùng nguyên nhân vẫn có thể dẫn đến cùng một lần sửa, như I-019 và I-020.
- OMS đối chiếu ảnh gốc với overlay box, mask, pose và sơ đồ ghế. Ảnh 19 tại I-005 có hai mask dây ngang trùng 91,6% diện tích mask nhỏ hơn. Ở I-006, cổ tay nhìn thấy che dây nhưng polygon tô xuyên qua tay. Ở I-012, vị trí hông nằm trong S3 và dây S3 đã có, nên cần sửa mã ghế của người. Ở I-015 và I-016, ghế trẻ em trống là hợp lệ.
- DMS mở frame giữa đoạn bằng `xem.py` rồi đối chiếu dữ liệu và biên sự kiện trong CSV. I-022 và I-023 cho thấy cùng một cờ EAR có thể dẫn đến hai hành động. cab_1003 frame 160 có lóa kính và EAR thấp một bên, ưu tiên sửa landmark. cab_1004 frame 100 cho thấy cả hai mắt nhắm, cần sửa nhãn eye và rà event. I-031 ghi ca ngẩng đầu hợp lệ.
- Hồ sơ nối khóa giữa manifest, phiếu và bảng chia tập. Ví dụ I-033 tìm thấy C021 đã bị rút dù mã phiếu còn được tham chiếu. I-038 xác nhận một ảnh synthetic nằm ở test.
- Kiểm ngoài cờ 4 ảnh OMS (1, 2, 6, 40) và 3 frame ngoài các đoạn được báo (cab_1001 f10, cab_1003 f20, cab_1008 f45). Số lỗi phát hiện trực tiếp trong mẫu là 0/7. Ảnh 40 có person child bật `can_review`, đúng hàng chờ. Frame đeo kính f20 có mắt mở và landmark hợp lý. Mẫu nhỏ, chọn theo dạng ca, nên chỉ dùng 0/7 làm số quan sát.

## 3. Rủi ro còn lại

- Box có thể quá rộng, sai biên hoặc thiếu hẳn đối tượng mà không vi phạm cấu trúc. Kiểm tay theo từng ghế và kiểm lại các đoạn sát biên sự kiện.
- Cờ thiếu mặt nạ có thể do sai seat hoặc belt ở vùng che. Xem ảnh và hông trước khi sửa, như I-011 và I-012.
- Cờ ghế trẻ em trống cần nhìn ảnh để phân biệt ghế trống hợp lệ với thiếu nhãn trẻ (I-014 đến I-016). MAR cao và đổi thứ tự dọc cũng có thể do khẩu hình hay góc máy. Ưu tiên xem frame gốc và các frame lân cận.
- Số clip theo ma trận là số đếm trước khi cách ly mục chưa có quyền sử dụng. Cần đếm lại độ phủ sau khi làm sạch hồ sơ.

## 4. Quyết định lô

**Hold.** Cách ly các mục của P021 đã rút đồng ý và các mục thiếu, sai hoặc chưa đủ phiếu (I-032 đến I-036). Gỡ thông tin định danh khỏi phần xuất giao khách (I-040 đến I-042).

Trước khi phát hành, team model phải chia lại theo người, đưa synthetic khỏi test (I-037, I-038) và đếm lại độ phủ (I-039). QA sửa các lỗi sự kiện, mask, thuộc tính và pose theo issue list, sau đó chạy lại checker và kiểm khép từng cờ mức cao.
