"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2.

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Bảy hàm todo1 … todo7 kiểm phần bắt buộc. Các hàm tuychon kiểm quy tắc nâng cao.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM,
                         MOC_DAU, NGUONG_POSE_VISIBLE, doc_csv, ear_mat, mar, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm Visible có toạ độ."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"].get((clip, frame), [])
            if p["x"] and p["y"] and p["occluded"] == p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
TOA_DO = re.compile(r"(?<![\w.])[+-]?(?:[0-8]?\d|90)\.\d{3,}\s*[,;]\s*"
                   r"[+-]?(?:1[0-7]\d|180|\d{1,2})\.\d{3,}(?![\w.])")
TEN_VIET_HOA = re.compile(r"\b[A-Z][a-z]+_[A-Z][a-z]+")
GPS = re.compile(r"\bGPS\b", re.IGNORECASE)


def hoso_danh_tinh_co_ban(L):
    for r in L["manifest"]:
        for cot in ("file", "ghi_chu"):
            gia_tri = r[cot]
            if TEN_VIET_HOA.search(gia_tri):
                flag("hoso", r["file"], cot, "danh_tinh_ten", "cao", "Ô 2", "Mẫu họ tên viết hoa")
            if GPS.search(gia_tri) and TOA_DO.search(gia_tri):
                flag("hoso", r["file"], cot, "danh_tinh_gps", "cao", "Ô 2", "GPS có cặp tọa độ")


def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# Quy tắc bắt buộc
# =====================================================================
def todo1_hoso_phieu(L):
    """Kiểm phiếu theo từng dòng dữ liệu người thật."""
    muc_tick = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        ma = r["consent_id"]
        phieu = L["phieu"].get(ma)
        if not ma:
            quy_tac, ly_do = "thieu_phieu", "Dữ liệu thật thiếu mã phiếu"
        elif phieu is None:
            quy_tac, ly_do = "phieu_khong_ton_tai", f"Không tìm thấy phiếu {ma}"
        elif phieu["person_id"] != r["person_id"]:
            quy_tac = "phieu_sai_nguoi"
            ly_do = f"Phiếu {ma} của {phieu['person_id']}, manifest ghi {r['person_id']}"
        else:
            loi = [cot for cot in muc_tick if phieu[cot] != "1"]
            if phieu["nguoi_tick"] != "nguoi_tham_gia":
                loi.append("nguoi_tick khác nguoi_tham_gia")
            if phieu["trang_thai"] != "hieu_luc":
                loi.append(f"trang_thai={phieu['trang_thai']}")
            if not loi:
                continue
            quy_tac, ly_do = "phieu_khong_hop_le", f"Phiếu {ma}: " + ", ".join(loi)
        flag("hoso", r["file"], "consent_id", quy_tac, "cao", "Ô 2", ly_do)


def todo2_hoso_chia_tap_ma_tran(L):
    theo_nguoi = defaultdict(set)
    phu = Counter()
    for r in L["manifest"]:
        tap = L["chia_tap"].get(r["file"])
        if r["source"] in {"synth", "synthetic"} and tap == "test":
            flag("hoso", r["file"], "split", "synth_trong_test", "cao", "Ô 3", "Synthetic ở tập test")
        if r["source"] != "real":
            continue
        if r["person_id"] and tap:
            theo_nguoi[r["person_id"]].add(tap)
        nguoi = L["nguoi"].get(r["person_id"])
        if nguoi:
            phu[nguoi["phu_kien"], r["light"]] += 1
    for nguoi, cac_tap in sorted(theo_nguoi.items()):
        if {"train", "test"} <= cac_tap:
            flag("hoso", nguoi, "split", "ro_ri_nguoi", "cao", "Ô 3", "Cùng người ở train và test")
    muc_tieu = L["muc_tieu"]["muc_tieu_moi_o"]
    for phu_kien in L["muc_tieu"]["hang"]:
        for light in L["muc_tieu"]["cot"]:
            so_clip = phu[phu_kien, light]
            if so_clip < muc_tieu:
                flag("hoso", "ma_tran", f"{phu_kien}|{light}", "o_thieu", "tb", "Ô 1",
                     f"{so_clip} clip thật / mục tiêu {muc_tieu}")


def bao_doan(clip, frames, quy_tac, bai, chi_tiet, toi_thieu=1, muc="tb"):
    for s, t in gop_frame(frames):
        if t - s + 1 >= toi_thieu:
            flag("dms", clip, f"{s}-{t}", quy_tac, muc, bai, chi_tiet)


def todo3_dms_su_kien_vs_frame(L):
    nhan_su_kien = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}
    for clip in sorted(L["frames"].keys() | L["events"].keys()):
        frames = L["frames"].get(clip, [])
        su_kien = defaultdict(list)
        nhan_sai = defaultdict(list)
        for r in frames:
            for cot, gia_tri in GIA_TRI.items():
                if r[cot] not in gia_tri:
                    nhan_sai[cot, r[cot]].append(int(r["frame"]))
        for (cot, gia_tri), ds in nhan_sai.items():
            bao_doan(clip, ds, "gia_tri_khong_hop_le", "DMS", f"{cot}={gia_tri!r}")
        for e in L["events"].get(clip, []):
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s or ten not in nhan_su_kien:
                continue
            su_kien[ten].append((s, t, e["row"]))
            cot, nhan = nhan_su_kien[ten]
            trong_doan = [r[cot] for r in frames if s <= int(r["frame"]) <= t]
            so_khop = trong_doan.count(nhan)
            lech = "open" in trong_doan if ten == "eyes_closed" else 2 * so_khop < t - s + 1
            if lech:
                chi_tiet = ("có eye=open" if ten == "eyes_closed"
                            else f"{so_khop}/{t - s + 1} frame {cot}={nhan}")
                flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS",
                     f"dòng {e['row']} {ten}: {chi_tiet}")
        for ten, (cot, nhan) in nhan_su_kien.items():
            khoang = sorted(su_kien[ten])
            for i, (s, t, row) in enumerate(khoang):
                for s2, t2, row2 in khoang[i + 1:]:
                    if s2 > t:
                        break
                    flag("dms", clip, f"{s2}-{min(t, t2)}", "chong_lan", "tb", "DMS",
                         f"{ten}: dòng {row} và {row2} chồng nhau")
            for s, t in gop_frame(int(r["frame"]) for r in frames if r[cot] == nhan):
                do_dai = t - s + 1
                if do_dai < SO_FRAME_TOI_THIEU[ten]:
                    continue
                if all(2 * (min(t, b) - max(s, a) + 1) < do_dai for a, b, _ in khoang):
                    flag("dms", clip, f"{s}-{t}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{do_dai} frame {cot}={nhan}, thiếu sự kiện {ten} phủ ít nhất một nửa")


def todo4_dms_ear(L):
    """Hiệu chỉnh trung vị EAR của từng mắt từ các frame open trong clip."""
    for clip, frames in L["frames"].items():
        mo = [(int(r["frame"]), diem_dung_duoc(L, clip, int(r["frame"])))
              for r in frames if r["eye"] == "open"]
        doan_mat = defaultdict(list)
        for mat in EAR_DIEM:
            ear = [(f, ear_mat(diem, mat)) for f, diem in mo]
            hop_le = [(f, v) for f, v in ear if v is not None]
            if hop_le:
                nguong = 0.45 * statistics.median(v for _, v in hop_le)
                for s, t in gop_frame(f for f, v in hop_le if v < nguong):
                    if t - s + 1 >= 5:
                        doan_mat[s, t].append(f"{mat} < {nguong:.3f}")
        for (s, t), mat in sorted(doan_mat.items()):
            flag("dms", clip, f"{s}-{t}", "ear_vs_nhan", "tb", "DMS × Bài 3",
                 "eye=open, EAR " + ", ".join(mat))


def todo5_bai3_cau_truc(L):
    loi = defaultdict(list)
    for clip, frames in L["frames"].items():
        for r in frames:
            frame = int(r["frame"])
            if not L["diem"].get((clip, frame)):
                loi[clip, "thieu_skeleton"].append(frame)
    for (clip, frame), diem in L["diem"].items():
        nhom = defaultdict(list)
        for p in diem:
            nhom[p["group"]].append(p)
        for ps in nhom.values():
            dem = Counter(int(p["point_id"]) for p in ps)
            hien_co = {p["skeleton"] for p in ps}
            if any(n > 1 for n in dem.values()):
                loi[clip, "trung_point_id"].append(frame)
            if SKELETON.keys() - hien_co:
                loi[clip, "thieu_skeleton"].append(frame)
            if any(p["occluded"] == p["outside"] == "1" for p in ps):
                loi[clip, "occ_va_out"].append(frame)
            x = defaultdict(list)
            for p in ps:
                if p["outside"] == "0" and p["x"]:
                    x[p["skeleton"]].append(float(p["x"]))
            for trai, phai in (("mattrai", "matphai"), ("longmaytrai", "longmayphai")):
                if x[trai] and x[phai] and statistics.mean(x[trai]) >= statistics.mean(x[phai]):
                    loi[clip, "dao_trai_phai"].append(frame)
    mo_ta = {
        "trung_point_id": "Point ID lặp trong group",
        "thieu_skeleton": "Thiếu toàn bộ điểm của ít nhất một skeleton",
        "occ_va_out": "Có điểm vừa Occluded vừa Outside",
        "dao_trai_phai": "Trung bình x mắt hoặc lông mày trái không nhỏ hơn bên phải",
    }
    for (clip, quy_tac), ds in loi.items():
        bao_doan(clip, ds, quy_tac, "Bài 3", mo_ta[quy_tac])


def pose_visible(diem):
    return bool(diem and diem["x"] and diem["y"] and diem["occluded"] == diem["outside"] == "0")


def todo6_bai2_mat_na(L):
    from itertools import combinations

    from PIL import Image, ImageChops, ImageDraw

    kich_thuoc = {im["id"]: (im["width"], im["height"]) for im in L["coco"]["images"]}
    for img, anns in L["anh"].items():
        mat_na = []
        day_cheo = defaultdict(list)
        for a in anns:
            if L["ten_lop"][a["category_id"]] != "seatbelt":
                continue
            anh = Image.new("1", kich_thuoc[img])
            ve = ImageDraw.Draw(anh)
            for poly in a.get("segmentation") or []:
                if len(poly) >= 6 and len(poly) % 2 == 0:
                    ve.polygon(list(zip(poly[::2], poly[1::2])), fill=1)
            mask = anh
            dien_tich = mask.width * mask.height - mask.histogram()[0]
            if dien_tich:
                mat_na.append((a["id"], mask, dien_tich))
                if a.get("attributes", {}).get("part") == "diagonal":
                    day_cheo[a["attributes"].get("seat")].append((a["id"], mask))
        for a in anns:
            if L["ten_lop"][a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            seat = at.get("seat")
            if not seat:
                continue
            if at.get("belt") == "fastened" and not day_cheo[seat]:
                flag("oms", img, f"ann={a['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"{seat} belt=fastened thiếu mặt nạ diagonal")
            pose = L["pose"].get(a["id"], {})
            for ma, mask in day_cheo[seat]:
                trung_tay = []
                for p in (10, 11):
                    if pose_visible(pose.get(p)):
                        x, y = (float(pose[p][k]) for k in ("x", "y"))
                        if 0 <= x < mask.width and 0 <= y < mask.height and mask.getpixel((int(x), int(y))):
                            trung_tay.append(f"{p}=({x:g}, {y:g})")
                if trung_tay:
                    flag("oms", img, f"ann={ma};{a['id']}", "mat_na_phu_tay", "cao", "Bài 2",
                         "Cổ tay Visible trong mặt nạ diagonal: " + ", ".join(trung_tay))
        for (id1, m1, n1), (id2, m2, n2) in combinations(mat_na, 2):
            giao = ImageChops.logical_and(m1, m2)
            ty_le = (giao.width * giao.height - giao.histogram()[0]) / min(n1, n2)
            if ty_le > 0.30:
                flag("oms", img, f"ann={id1};{id2}", "mat_na_trung", "cao", "Bài 2",
                     f"Vùng giao = {ty_le:.1%} diện tích mặt nạ nhỏ hơn")


def todo7_bai4_pose(L):
    for img, anns in L["anh"].items():
        for a in anns:
            if L["ten_lop"][a["category_id"]] != "person":
                continue
            vi_tri = f"ann={a['id']}"
            pts = L["pose"].get(a["id"])
            if not pts:
                flag("oms", img, vi_tri, "thieu_pose", "cao", "Bài 4", "Box person không có pose")
                continue
            hai_trang_thai = [str(p) for p, r in pts.items() if r["occluded"] == r["outside"] == "1"]
            if hai_trang_thai:
                flag("oms", img, vi_tri, "pose_occ_out", "cao", "Bài 4",
                     "Occluded và Outside: điểm " + ", ".join(hai_trang_thai))
            visible = sum(map(pose_visible, pts.values()))
            con_dau = any(p in pts and pts[p]["outside"] == "0" and pts[p]["x"] and pts[p]["y"]
                          for p in MOC_DAU)
            if visible < NGUONG_POSE_VISIBLE and con_dau and not any(
                r["scope"] == "UNCERTAIN_SCOPE" for r in pts.values()
            ):
                flag("oms", img, vi_tri, "pose_thieu_scope", "cao", "Bài 4",
                     f"{visible} điểm Visible, còn mốc đầu nhưng thiếu UNCERTAIN_SCOPE")
            dao = []
            for phai, trai in ((6, 7), (12, 13)):
                if pose_visible(pts.get(phai)) and pose_visible(pts.get(trai)):
                    if float(pts[trai]["x"]) >= float(pts[phai]["x"]):
                        dao.append(f"x({trai})={pts[trai]['x']} ≥ x({phai})={pts[phai]['x']}")
            if dao:
                flag("oms", img, vi_tri, "pose_dao_lr", "cao", "Bài 4", ", ".join(dao))

# =====================================================================
# Quy tắc nâng cao
# =====================================================================
HO_THUONG = re.compile(r"\b(?:nguyen|tran|le|pham|hoang|huynh|phan|vu|vo|dang|bui|do)"
                      r"[._][a-z]{2,}[._][a-z]{2,}(?=[_.\s]|$)")
BIEN_SO = re.compile(r"\b\d{2}[A-Z]-\d{3}\.\d{2}\b", re.IGNORECASE)


def tuychon_danh_tinh_nang_cao(L):
    for r in L["manifest"]:
        for cot in ("file", "ghi_chu"):
            gia_tri = r[cot]
            if HO_THUONG.search(gia_tri):
                flag("hoso", r["file"], cot, "danh_tinh_ten_nang_cao", "cao", "Ô 2",
                     "Mẫu họ tên chữ thường")
            if TOA_DO.search(gia_tri) and not re.search(r"\bGPS\b", gia_tri, re.IGNORECASE):
                flag("hoso", r["file"], cot, "danh_tinh_gps_nang_cao", "cao", "Ô 2",
                     "Cặp tọa độ thập phân không có tiền tố GPS")
            if BIEN_SO.search(gia_tri):
                flag("hoso", r["file"], cot, "danh_tinh_bien_so", "cao", "Ô 2", "Mẫu biển số")


def tuychon_dms_mar_kich_ban(L):
    nguong_mar = 0.55  # Ngưỡng thử nghiệm cho lô mô phỏng, dùng để chọn đoạn xem lại.
    theo_clip = {os.path.splitext(r["file"])[0]: r for r in L["manifest"]}
    for clip, frames in L["frames"].items():
        nghi_ngap = []
        for r in frames:
            if r["mouth"] in ("yawn", "occluded"):
                continue
            f = int(r["frame"])
            ty_so = mar(diem_dung_duoc(L, clip, f))
            if ty_so is not None and ty_so >= nguong_mar:
                nghi_ngap.append(f)
        bao_doan(clip, nghi_ngap, "mar_vs_nhan", "DMS × Bài 3",
                 f"MAR ≥ {nguong_mar} nhưng nhãn miệng khác yawn", toi_thieu=10)
        if clip not in theo_clip:
            continue
        ma = theo_clip[clip]["scenario"]
        kich_ban = L["kich_ban"].get(ma)
        if not kich_ban:
            continue
        ky_vong = {}
        for muc in kich_ban["su_kien_ky_vong"].split(";"):
            if "=" in muc:
                ten, so = muc.split("=", 1)
                ky_vong[ten] = int(so)
        dem = Counter(e["event"] for e in L["events"].get(clip, []))
        lech = [f"{ten}: {dem[ten]}/{ky_vong.get(ten, 0)}"
                for ten in SU_KIEN if dem[ten] != ky_vong.get(ten, 0)]
        if lech:
            flag("dms", clip, "", "lech_kich_ban", "thap", "Ô 1 × DMS", f"{ma}: " + ", ".join(lech))


def nam_trong(x, y, vung):
    x1, y1, x2, y2 = vung
    return x1 <= x <= x2 and y1 <= y <= y2


def tuychon_oms_nang_cao(L):
    for img, anns in L["anh"].items():
        nguoi = [a for a in anns if L["ten_lop"][a["category_id"]] == "person"]
        tre = [a for a in nguoi if a.get("attributes", {}).get("age") == "child"]
        for a in nguoi:
            pts = L["pose"].get(a["id"], {})
            if not pts:
                continue
            at = a.get("attributes", {})
            vi_tri = f"ann={a['id']}"
            if at.get("belt") == "fastened" and all(not pose_visible(pts.get(p)) for p in (6, 7)):
                flag("oms", img, vi_tri, "belt_khong_can_cu", "tb", "Bài 1 × 4",
                     "belt=fastened khi cả hai vai đều không Visible")
            if all(pose_visible(pts.get(p)) for p in (12, 13)):
                x, y = (statistics.mean(float(pts[p][k]) for p in (12, 13)) for k in ("x", "y"))
                ghe = [seat for seat, vung in L["vung_ghe"].items() if nam_trong(x, y, vung)]
                if len(ghe) == 1 and at.get("seat") and ghe[0] != at["seat"]:
                    flag("oms", img, vi_tri, "seat_theo_hong", "tb", "Bài 1 × 4",
                         f"Hông ({x:.1f}, {y:.1f}) trong {ghe[0]}, nhãn {at['seat']}")
        for a in anns:
            if L["ten_lop"][a["category_id"]] != "child_seat":
                continue
            seat = a.get("attributes", {}).get("seat")
            if not seat:
                continue
            x, y, w, h = a["bbox"]
            ung_vien = []
            for b in tre:
                x2, y2, w2, h2 = b["bbox"]
                if nam_trong(x2 + w2 / 2, y2 + h2 / 2, (x, y, x + w, y + h)):
                    ung_vien.append(b)
                    if b.get("attributes", {}).get("seat") not in (seat, None, ""):
                        flag("oms", img, f"ann={a['id']};{b['id']}", "ghe_tre_lech", "tb", "Bài 1",
                             f"Tâm box trẻ trong child_seat {seat} nhưng nhãn seat khác")
            if not ung_vien and not any(b.get("attributes", {}).get("seat") == seat for b in tre):
                flag("oms", img, f"ann={a['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"child_seat {seat}: kiểm ảnh để phân biệt ghế trống và thiếu nhãn trẻ")


def tuychon_bai3_vi_tri(L):
    for clip, frames in L["frames"].items():
        truoc = None
        loi = defaultdict(list)
        for r in frames:
            f = int(r["frame"])
            x1, y1, x2, y2 = (float(r[k]) for k in ("face_x1", "face_y1", "face_x2", "face_y2"))
            diem = diem_dung_duoc(L, clip, f)
            toa_do = [(float(p["x"]), float(p["y"])) for p in L["diem"].get((clip, f), [])
                      if p["outside"] == "0" and p["x"] and p["y"]]
            if any(not nam_trong(x, y, (x1, y1, x2, y2)) for x, y in toa_do):
                loi["diem_ngoai_hop"].append(f)
            mat = [diem[p][1] for p in SKELETON["mattrai"] + SKELETON["matphai"] if p in diem]
            mui = [diem[p][1] for p in SKELETON["songmui"] if p in diem]
            mieng = [diem[p][1] for p in SKELETON["moingoai"] if p in diem]
            if mat and mui and mieng and not statistics.mean(mat) < statistics.mean(mui) < statistics.mean(mieng):
                loi["thu_tu_doc"].append(f)
            if truoc and f == truoc[0] + 1 and x2 > x1:
                for ps in SKELETON.values():
                    chung = [p for p in ps if p in diem and p in truoc[1]]
                    if len(chung) >= 2:
                        dx, dy = [statistics.mean(diem[p][i] - truoc[1][p][i] for p in chung)
                                  for i in (0, 1)]
                        if math.hypot(dx, dy) > 0.10 * (x2 - x1):
                            loi["nhay_diem"].append(f)
                            break
            truoc = (f, diem)
        bao_doan(clip, loi["diem_ngoai_hop"], "diem_ngoai_hop", "Bài 3", "Điểm có tọa độ, không Outside, nằm ngoài hộp mặt")
        bao_doan(clip, loi["nhay_diem"], "nhay_diem", "Bài 3", "Skeleton dịch >10% bề rộng mặt")
        bao_doan(clip, loi["thu_tu_doc"], "thu_tu_doc", "Bài 3", "Kiểm thứ tự dọc mắt, mũi, miệng", muc="thap")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    FLAGS.clear()
    for fn in (hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
