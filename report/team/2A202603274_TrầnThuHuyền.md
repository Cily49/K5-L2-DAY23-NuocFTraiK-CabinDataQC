# Báo cáo cá nhân · Day 23

- MSSV: 2A202603274
- Họ và tên: Trần Thu Huyền
- Nhóm: Nước F Trái K
- Người kiểm chéo: Ninh Hải Nam

## Phần việc được giao và bằng chứng

**Đối chiếu cờ DMS và kiểm chéo script.** Rà 15 cờ DMS I-017 đến I-031 trong [issue list](../../ket-qua/issue_list.csv), mở ảnh bằng chứng và đối chiếu các mốc frame với bảng nguồn.

## Kết quả đối chiếu

Report CAB-B01 tái tạo khớp bản nộp, với 27 cờ DMS, trong đó 9 cờ mức cao. Cả 15 issue được giao khớp clip, khoảng frame và mã quy tắc. Lô luyện CAB-L01 đạt precision 86,7% và recall 100% (26/26) ở phần bắt buộc.

Theo quyết định hiện ghi trong issue list, mẫu DMS gồm 14 cờ cần xử lý và 1 ca giữ nguyên (I-031). Cả 5 ảnh đính kèm đều nằm trong đoạn được báo. Với I-030 và I-031, bảng dưới ghi phần cần xem thêm trên video trước khi sửa nhãn hoặc chốt cách xử lý.

| Issue | Kết quả rà bằng ảnh có sẵn và CSV nguồn |
| --- | --- |
| I-017 | Dòng 4 ghi start 269, end 120. Cả 150 frame từ 120 đến 269 có `gaze=phone`. Ảnh minh họa là f180 và hộp mặt ở ảnh này là [511.5, 272.8, 758.0, 508.2]. Tọa độ ghi trong issue list thuộc f190. |
| I-018 | Dòng 8 dài 6 frame, dưới ngưỡng 16 frame. Frame 143 có `eye=closed`. |
| I-019 và I-020 | Dòng 3 chỉ khớp nhãn ngáp ở 3/63 frame. Đoạn 226–288 có 63/63 frame `mouth=yawn`, nên hai cờ dẫn đến cùng một đề xuất dời sự kiện. Ảnh I-019 là f315, với hộp mặt [519.9, 254.6, 768.3, 494.5]. Tọa độ ghi trong issue list thuộc f317. |
| I-021 | Ảnh f250 cho thấy mắt nhắm. CSV ghi 48 frame liên tiếp `eye=closed` ở 230–277, trong khi sự kiện hiện có ở 60–104. |
| I-022 | Ảnh cab_1003 f160 cho thấy mắt vẫn mở, có phản sáng trên kính và điểm mí trái tụ sát. EAR tính lại từ CSV là 0,044 bên trái và 0,199 bên phải. Giữ `eye=open` ở frame mẫu và rà lại landmark mắt trái trong đoạn 154–171. |
| I-023 | Ảnh cab_1004 f100 cho thấy hai mắt nhắm, nhưng CSV ghi `eye=open`. EAR tính lại là 0,039 bên trái và 0,082 bên phải. Dòng 6 đã có sự kiện 70–109. Rà biên đoạn 92–109 để sửa nhãn frame và giữ một sự kiện sau khi kiểm biên. |
| I-024 và I-025 | Gaze trống ở cả 5 frame 300–304 của cab_1004. Ở cab_1007, hai sự kiện chồng 30 frame và chuỗi `eye=closed` trong CSV kéo dài 150–185. Dùng khoảng này làm mốc khi xem video để chốt biên. |
| I-026 đến I-029 | Tại các frame mẫu, CSV cho thấy nhóm mắt và lông mày bị đảo theo trái/phải ảnh, ID 20 lặp và thiếu 21, thiếu nhóm lông mày phải (ID 5–9), và điểm 27 có cả `occluded=1` lẫn `outside=1`. |
| I-030 | MAR tính lại tại f150 là 0,881. Cả đoạn 125–175 gồm 32 frame `talk` và 19 frame `closed`. Cần xem video để phân biệt khẩu hình nói với ngáp trước khi sửa nhãn hoặc thêm sự kiện. |
| I-031 | Cả 67 frame trong đoạn 122–188 có `head=up`, phù hợp với cách giải thích trong hồ sơ nhóm. Quyết định giữ nguyên cần được đối chiếu trên video. |

Đã đối chiếu toàn bộ 15 issue được giao với report tái tạo và CSV nguồn, đồng thời kiểm trực quan 5 ảnh PNG đính kèm. Các kết luận cần kiểm thêm trên video đã được ghi tại từng issue.
