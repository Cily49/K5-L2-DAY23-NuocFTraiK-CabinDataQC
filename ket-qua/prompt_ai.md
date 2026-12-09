# Quy tắc QC nhờ AI · Phiếu đồng ý

## Prompt

1. **Dữ liệu vào.** Dùng `hoso/manifest.csv` với các cột `file, person_id, source, consent_id` và `hoso/phieu_dong_y.csv` với khóa `consent_id`, cột `person_id`, sáu cột tick và hai cột `nguoi_tick, trang_thai`. Giá trị ô đã tick là chuỗi `1`. Đầu vào hàm là dữ liệu đã nạp bởi `nap_lo`.
2. **Quy tắc.** Chỉ kiểm `source=real`. Báo thiếu mã, mã không tồn tại hoặc phiếu sai người. Phiếu đúng người phải tick đủ `muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi`, do `nguoi_tham_gia` tự tick và có trạng thái khác `da_rut`.
3. **Kết quả ra.** Gọi `flag` với phần `hoso`, đối tượng là tên file, vị trí `consent_id`, mức `cao`, bài `Ô 2`. Dùng các mã `thieu_phieu`, `phieu_khong_ton_tai`, `phieu_sai_nguoi`, `phieu_khong_hop_le`. Ghi mã phiếu và lý do cụ thể để người kiểm lần theo bảng.
4. **Ràng buộc.** Dùng thư viện chuẩn Python và hàm sẵn có trong repo. Giữ từng kiểm tra ngắn, chỉ dùng mã người và mã phiếu giả lập trong ví dụ. Chạy riêng từng ca trên hàm thực tế và đối chiếu mã cờ.

## Kết quả thử

Phiếu hợp lệ trong bộ thử có đủ sáu mục tick, `nguoi_tick=nguoi_tham_gia` và `trang_thai=hieu_luc`. Mỗi ca gọi trực tiếp `todo1_hoso_phieu` với một dòng manifest giả lập.

| Ca | Đầu vào | Mã cờ quan sát |
| --- | --- | --- |
| Sai 1 | Clip real, mã phiếu trống | `thieu_phieu` |
| Sai 2 | Clip real, mã C99 không có trong bảng | `phieu_khong_ton_tai` |
| Sai 3 | Clip của P02 dùng phiếu C01 của P01 | `phieu_sai_nguoi` |
| Sai 4 | Phiếu C01 đúng người, `lien_he=0` | `phieu_khong_hop_le` |
| Sai 5 | Phiếu C01 đủ mục tick nhưng `trang_thai=da_rut` | `phieu_khong_hop_le` |
| Đúng 1 | Clip real của P01 có phiếu C01 hợp lệ | 0 |
| Đúng 2 | Clip real của P01 có phiếu C02 hợp lệ | 0 |
| Đúng 3 | Synthetic không có person_id hay consent_id | 0 |
| Đúng 4 | Synthetic có mã người giả S01, không có consent_id | 0 |
| Đúng 5 | Synthetic có mã C99 không tồn tại trong bảng phiếu | 0 |

Bộ sai sinh đúng 5 cờ. Bộ hợp lệ sinh 0 cờ. Khi tích hợp, bỏ checker thiếu phiếu cũ khỏi luồng chạy, dùng `consent_id` làm vị trí báo cáo và gộp lý do phiếu không hợp lệ vào một cờ cho từng file.
