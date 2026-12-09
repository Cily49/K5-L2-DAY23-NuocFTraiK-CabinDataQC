# Day 23 · Kiểm phiếu đồng ý với trợ lý AI

## Prompt

1. **Dữ liệu vào**. Nhận `L["manifest"]` từ `hoso/manifest.csv` gồm `file`, `source`, `person_id`, `consent_id`. Tra `L["phieu"]` theo `consent_id` trong `hoso/phieu_dong_y.csv`. Sáu cột tick dùng chuỗi `"1"` khi đã đánh dấu.
2. **Quy tắc guideline**. Chỉ kiểm đồng ý khi `source=real`. Mã phiếu phải tồn tại và `person_id` phải khớp manifest. Phiếu phải đủ sáu tick `muc_dich`, `du_lieu`, `thoi_han`, `rut_lai`, `lien_he`, `don_vi`. Người tick phải là `nguoi_tham_gia` và trạng thái phải còn hiệu lực.
3. **Kết quả ra**. Viết hàm `todo1_hoso_phieu(L)` gọi `flag()` tối đa một lần cho mỗi mục cần kiểm. Báo `hoso`, tên file, `consent_id`, mã quy tắc tương ứng, mức `cao`, bài `Ô 2` và nguyên nhân. Dùng `thieu_phieu`, `phieu_khong_ton_tai`, `phieu_sai_nguoi`, `phieu_khong_hop_le` theo bảng mã.
4. **Ràng buộc**. Dùng thư viện chuẩn và API sẵn có. Chỉ dùng schema và dòng giả danh để thử. Bỏ lời gọi checker thiếu phiếu cũ khi tích hợp. Giữ nguyên dữ liệu nguồn. Thử đủ năm ca sai và năm ca đúng.

## Kết quả thử

| Ca sai cố ý | Kỳ vọng | Thực tế |
|---|---|---|
| S01 · real, thiếu mã | `thieu_phieu` | 1 cờ đúng mã |
| S02 · real, mã ngoài bảng | `phieu_khong_ton_tai` | 1 cờ đúng mã |
| S03 · real, mã của người khác | `phieu_sai_nguoi` | 1 cờ đúng mã |
| S04 · real, phiếu bị rút | `phieu_khong_hop_le` | 1 cờ đúng mã |
| S05 · real, thiếu tick `lien_he` và nhân viên tick hộ | `phieu_khong_hop_le`, nêu đủ hai lý do | 1 cờ đúng mã, đủ hai lý do |

| Ca đúng | Kỳ vọng | Thực tế |
|---|---|---|
| D01 · real, tự tick đủ và có hiệu lực | 0 cờ | 0 cờ |
| D02 · real, clip thứ hai của cùng người dùng phiếu còn hiệu lực | 0 cờ | 0 cờ |
| D03 · real, người khác dùng đúng phiếu của mình | 0 cờ | 0 cờ |
| D04 · synth, mã trống | 0 cờ | 0 cờ |
| D05 · synth, tham chiếu mã cũ không tồn tại | 0 cờ từ quy tắc đồng ý | 0 cờ |

Khi tích hợp, phần kiểm phiếu bỏ qua synthetic trước khi tra mã. Nếu phiếu có nhiều điều kiện sai, nội dung một cờ liệt kê đủ lý do. Ngày rút phiếu và người mà phiếu thuộc về phải đối chiếu với bảng nguồn trước khi xử lý.

### Lệnh tái lập

```sh
PYTHONPATH=src python - <<'PY'
import kiem_cabin as qc

muc = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
hop_le = dict.fromkeys(muc, "1")
hop_le.update(person_id="P1", nguoi_tick="nguoi_tham_gia", trang_thai="hieu_luc")
phieu = {
    "C1": hop_le,
    "C2": dict(hop_le, person_id="P2"),
    "C3": dict(hop_le, trang_thai="da_rut"),
    "C4": dict(hop_le, lien_he="0", nguoi_tick="nhan_vien"),
}
ca = [
    ("S01", "real", "P1", "", "thieu_phieu"),
    ("S02", "real", "P1", "C0", "phieu_khong_ton_tai"),
    ("S03", "real", "P1", "C2", "phieu_sai_nguoi"),
    ("S04", "real", "P1", "C3", "phieu_khong_hop_le"),
    ("S05", "real", "P1", "C4", "phieu_khong_hop_le"),
    ("D01", "real", "P1", "C1", None),
    ("D02", "real", "P1", "C1", None),
    ("D03", "real", "P2", "C2", None),
    ("D04", "synth", "SYN1", "", None),
    ("D05", "synth", "SYN2", "C0", None),
]
for ten, source, nguoi, ma, ky_vong in ca:
    qc.FLAGS.clear()
    dong = dict(file=ten, source=source, person_id=nguoi, consent_id=ma)
    qc.todo1_hoso_phieu({"manifest": [dong], "phieu": phieu})
    assert [f["quy_tac"] for f in qc.FLAGS] == ([ky_vong] if ky_vong else [])
    if ten == "S05":
        chi_tiet = qc.FLAGS[0]["chi_tiet"]
        assert "lien_he" in chi_tiet and "nguoi_tick" in chi_tiet
    print(ten, len(qc.FLAGS), ky_vong or "hợp lệ")
PY
```
