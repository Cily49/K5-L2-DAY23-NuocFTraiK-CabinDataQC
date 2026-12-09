"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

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
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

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
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+|GPS|gps")
    for r in L["manifest"]:
        if bt.search(r["file"] + " " + r["ghi_chu"]):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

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
# TODO — BẮT BUỘC
# =====================================================================
def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Gợi ý: báo theo từng file của manifest, doi_tuong = tên file.
    """
    muc_bat_buoc = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        if r["source"] != "real":
            continue
        tep, ma_phieu = r["file"], r["consent_id"].strip()
        phieu = L["phieu"].get(ma_phieu)
        if not ma_phieu:
            flag("hoso", tep, "consent_id", "thieu_phieu", "cao", "Ô 2",
                 "Clip real chưa có mã phiếu đồng ý")
        elif phieu is None:
            flag("hoso", tep, "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2",
                 f"Không tìm thấy phiếu {ma_phieu} trong phieu_dong_y.csv")
        elif phieu["person_id"] != r["person_id"]:
            flag("hoso", tep, "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"Phiếu {ma_phieu} thuộc {phieu['person_id']}, clip thuộc {r['person_id']}")
        else:
            loi = [f"{muc} chưa tick" for muc in muc_bat_buoc if phieu[muc] != "1"]
            if phieu["nguoi_tick"] != "nguoi_tham_gia":
                loi.append(f"nguoi_tick={phieu['nguoi_tick']!r}")
            if phieu["trang_thai"] == "da_rut":
                loi.append("trang_thai=da_rut")
            if loi:
                flag("hoso", tep, "consent_id", "phieu_khong_hop_le", "cao", "Ô 2",
                     f"Phiếu {ma_phieu}: {', '.join(loi)}")

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    clip_theo_nguoi = defaultdict(lambda: defaultdict(set))
    so_clip_theo_o = Counter()
    for r in L["manifest"]:
        tep, person_id = r["file"], r["person_id"]
        tap = L["chia_tap"].get(tep)
        if r["source"] == "synth" and tap == "test":
            flag("hoso", tep, "split", "synth_trong_test", "cao", "Ô 3",
                 "Dữ liệu synthetic nằm trong tập test")
        if person_id and tap in ("train", "test") and tep.lower().endswith(".mp4"):
            clip_theo_nguoi[person_id][tap].add(tep)
        if r["source"] == "real" and tep.lower().endswith(".mp4"):
            nguoi = L["nguoi"].get(person_id)
            if nguoi is not None:
                so_clip_theo_o[nguoi["phu_kien"], r["light"]] += 1

    for person_id, theo_tap in sorted(clip_theo_nguoi.items()):
        if "train" in theo_tap and "test" in theo_tap:
            train = ", ".join(sorted(theo_tap["train"]))
            test = ", ".join(sorted(theo_tap["test"]))
            flag("hoso", person_id, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 f"train: {train} | test: {test}")

    muc_tieu = L["muc_tieu"]
    toi_thieu = muc_tieu["muc_tieu_moi_o"]
    for phu_kien in muc_tieu["hang"]:
        for light in muc_tieu["cot"]:
            so_clip = so_clip_theo_o[phu_kien, light]
            if so_clip < toi_thieu:
                flag("hoso", "ma_tran", f"{phu_kien}|{light}", "o_thieu", "cao", "Ô 1",
                     f"{so_clip} clip thật, mục tiêu {toi_thieu}, thiếu {toi_thieu - so_clip}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    nhan_su_kien = {
        "eyes_closed": ("eye", "closed"),
        "yawn": ("mouth", "yawn"),
        "phone": ("gaze", "phone"),
    }
    for clip in sorted(L["frames"].keys() | L["events"].keys()):
        frames = {int(r["frame"]): r for r in L["frames"].get(clip, [])}
        su_kien = defaultdict(list)
        for e in L["events"].get(clip, []):
            start, end = int(e["start"]), int(e["end"])
            if start <= end:
                su_kien[e["event"]].append((start, end, e["row"]))

        for frame, r in frames.items():
            nhan_sai = [f"{cot}={r[cot]!r}" for cot, hop_le in GIA_TRI.items()
                        if r[cot] not in hop_le]
            if nhan_sai:
                flag("dms", clip, str(frame), "gia_tri_khong_hop_le", "cao", "DMS",
                     ", ".join(nhan_sai))

        for ten, (cot, nhan) in nhan_su_kien.items():
            khoang = sorted(su_kien[ten])
            for i, (start, end, dong) in enumerate(khoang):
                trong_su_kien = [r[cot] for frame, r in frames.items() if start <= frame <= end]
                if ten == "eyes_closed":
                    lech_nhan = "open" in trong_su_kien
                    chi_tiet = "có frame eye=open"
                else:
                    so_khop = trong_su_kien.count(nhan)
                    do_dai = end - start + 1
                    lech_nhan = 2 * so_khop < do_dai
                    chi_tiet = f"{so_khop}/{do_dai} frame có {cot}={nhan}"
                if lech_nhan:
                    flag("dms", clip, f"{start}-{end}", "su_kien_vs_frame", "cao", "DMS",
                         f"dòng {dong}: {ten}, {chi_tiet}")

                for start_sau, end_sau, dong_sau in khoang[i + 1:]:
                    if start_sau > end:
                        break
                    flag("dms", clip, f"{start_sau}-{min(end, end_sau)}", "chong_lan",
                         "cao", "DMS", f"{ten}: dòng {dong} chồng dòng {dong_sau}")

            for start, end in gop_frame(f for f, r in frames.items() if r[cot] == nhan):
                do_dai = end - start + 1
                if do_dai < SO_FRAME_TOI_THIEU[ten]:
                    continue
                co_su_kien = any(2 * (min(end, t) - max(start, s) + 1) >= do_dai
                                 for s, t, _ in khoang)
                if not co_su_kien:
                    flag("dms", clip, f"{start}-{end}", "frame_thieu_su_kien", "cao", "DMS",
                         f"{do_dai} frame {cot}={nhan}, thiếu sự kiện {ten} phủ ít nhất một nửa")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, frames in L["frames"].items():
        ear_mat_mo = {mat: {} for mat in EAR_DIEM}
        for r in frames:
            if r["eye"] != "open":
                continue
            frame = int(r["frame"])
            diem = diem_dung_duoc(L, clip, frame)
            for mat, theo_frame in ear_mat_mo.items():
                ear = ear_mat(diem, mat)
                if ear is not None and math.isfinite(ear):
                    theo_frame[frame] = ear

        for mat, theo_frame in ear_mat_mo.items():
            if not theo_frame:
                continue
            moc_mo = statistics.median(theo_frame.values())
            nguong = 0.45 * moc_mo
            for start, end in gop_frame(f for f, ear in theo_frame.items() if ear < nguong):
                if end - start + 1 >= 5:
                    flag("dms", clip, f"{start}-{end}", "ear_vs_nhan", "cao", "DMS × Bài 3",
                         f"{mat}: eye=open nhưng EAR < {nguong:.4f} "
                         f"(45% trung vị {moc_mo:.4f} của clip)")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    loi = defaultdict(list)
    cap = (("mattrai", "matphai"), ("longmaytrai", "longmayphai"))
    for (clip, frame), diem in L["diem"].items():
        theo_nhom = defaultdict(list)
        for p in diem:
            theo_nhom[p["group"]].append(p)
        for group, nhom in theo_nhom.items():
            dem = Counter(int(p["point_id"]) for p in nhom)
            trung = sorted(p for p, n in dem.items() if n > 1)
            thieu = [ten for ten, ids in SKELETON.items() if not dem.keys() & set(ids)]
            occ_out = sorted({int(p["point_id"]) for p in nhom
                              if p["occluded"] == p["outside"] == "1"})
            x = {int(p["point_id"]): float(p["x"]) for p in nhom
                 if p["x"] and p["outside"] == "0"}
            dao = []
            for trai, phai in cap:
                xt = [x[p] for p in SKELETON[trai] if p in x]
                xp = [x[p] for p in SKELETON[phai] if p in x]
                if xt and xp and statistics.mean(xt) >= statistics.mean(xp):
                    dao.append(f"{trai}/{phai}")
            for ma, chi_tiet in (("trung_point_id", trung), ("thieu_skeleton", thieu),
                                 ("occ_va_out", occ_out), ("dao_trai_phai", dao)):
                if chi_tiet:
                    loi[clip, group, ma, tuple(chi_tiet)].append(frame)
    for (clip, group, ma, chi_tiet), frames in loi.items():
        for start, end in gop_frame(frames):
            flag("dms", clip, f"{start}-{end}", ma, "cao", "Bài 3",
                 f"Nhóm {group}: {', '.join(map(str, chi_tiet))}")

def pose_visible(p):
    return p["occluded"] == p["outside"] == "0" and p["x"] and p["y"]

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    Gợi ý: vẽ polygon ra ảnh nhị phân bằng PIL.ImageDraw.polygon rồi so pixel (numpy).
    """
    from PIL import Image, ImageChops, ImageDraw

    for info in L["coco"]["images"]:
        img = info["id"]
        kich_thuoc = (info["width"], info["height"])
        mat_na = []
        day_cheo = defaultdict(list)
        for a in L["anh"][img]:
            if L["ten_lop"][a["category_id"]] != "seatbelt":
                continue
            mask = Image.new("1", kich_thuoc)
            draw = ImageDraw.Draw(mask)
            for poly in a["segmentation"]:
                draw.polygon(list(zip(poly[::2], poly[1::2])), fill=1)
            dien_tich = mask.histogram()[-1]
            mat_na.append((a["id"], mask, dien_tich))
            at = a["attributes"]
            if at.get("part") == "diagonal":
                day_cheo[at.get("seat")].append((a["id"], mask))

        for a in L["anh"][img]:
            if L["ten_lop"][a["category_id"]] != "person":
                continue
            pid = a["id"]
            at = a["attributes"]
            seat = at.get("seat")
            if at.get("belt") == "fastened" and seat not in day_cheo:
                flag("oms", img, f"ann={pid}", "thieu_mat_na", "cao", "Bài 2",
                     f"Ghế {seat}: belt=fastened nhưng thiếu dây chéo")
            pose = L["pose"].get(pid, {})
            for mid, mask in day_cheo.get(seat, []):
                bi_phu = []
                for point in (10, 11):
                    p = pose.get(point)
                    if p and pose_visible(p):
                        x, y = round(float(p["x"])), round(float(p["y"]))
                        if 0 <= x < info["width"] and 0 <= y < info["height"] and mask.getpixel((x, y)):
                            bi_phu.append(str(point))
                if bi_phu:
                    flag("oms", img, f"ann={mid};{pid}", "mat_na_phu_tay", "cao", "Bài 2",
                         f"Ghế {seat}: dây chéo phủ cổ tay điểm {', '.join(bi_phu)}")

        for i, (aid, mask, area) in enumerate(mat_na):
            for bid, other_mask, other_area in mat_na[i + 1:]:
                nho = min(area, other_area)
                chung = ImageChops.logical_and(mask, other_mask).histogram()[-1]
                if nho and 10 * chung > 3 * nho:
                    flag("oms", img, f"ann={aid};{bid}", "mat_na_trung", "cao", "Bài 2",
                         f"Giao nhau {chung / nho:.1%} diện tích mặt nạ nhỏ hơn")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    for img, anns in L["anh"].items():
        for a in anns:
            if L["ten_lop"][a["category_id"]] != "person":
                continue
            pid = a["id"]
            vi_tri = f"ann={pid}"
            pose = L["pose"].get(pid, {})
            if not pose:
                flag("oms", img, vi_tri, "thieu_pose", "cao", "Bài 4", "Person thiếu skeleton")
                continue
            occ_out = [str(i) for i, p in pose.items() if p["occluded"] == p["outside"] == "1"]
            if occ_out:
                flag("oms", img, vi_tri, "pose_occ_out", "cao", "Bài 4",
                     f"Điểm vừa Occluded vừa Outside: {', '.join(occ_out)}")
            visible = {i for i, p in pose.items() if pose_visible(p)}
            if (len(visible) < NGUONG_POSE_VISIBLE and visible.intersection(MOC_DAU)
                    and not any(p["scope"] == "UNCERTAIN_SCOPE" for p in pose.values())):
                flag("oms", img, vi_tri, "pose_thieu_scope", "cao", "Bài 4",
                     f"Còn mốc đầu, chỉ {len(visible)} điểm Visible và thiếu UNCERTAIN_SCOPE")
            dao = [f"{l}/{r}" for r, l in ((6, 7), (12, 13)) if {r, l} <= visible
                   and float(pose[l]["x"]) >= float(pose[r]["x"])]
            if dao:
                flag("oms", img, vi_tri, "pose_dao_lr", "cao", "Bài 4",
                     f"Cặp trái/phải theo ảnh bị đảo: {', '.join(dao)}")

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    pass

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    pass

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    pass

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    pass

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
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
