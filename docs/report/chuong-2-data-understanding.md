# Chương 2. Data Understanding

Pha thứ hai của CRISP-DM 1.0 có bốn task: thu thập, mô tả, khám phá và kiểm tra chất lượng dữ liệu (Wirth & Hipp, 2000). Pha này tương ứng bước Selection của KDD. Độ dài khoảng 1,5 trang.

## 2.1. Nguồn dữ liệu

| Nguồn | Nội dung | File |
| --- | --- | --- |
| Catalog | Bộ Kaggle *Netflix Movies and TV Shows*, đã làm sạch | `frontend/public/data/catalog.json` |
| Hành vi | Snapshot Helio xuất từ PostgreSQL, mốc cắt 2026-12-08 | `mining/data/helio-1000/` |

Catalog và dữ liệu hành vi được lưu riêng, nối với nhau qua `show_id`.

## 2.2. Mô tả dữ liệu

| Thuộc tính | Giá trị |
| --- | --- |
| Số tựa phim trong catalog | 8.807 (6.131 phim lẻ, 2.676 TV show) |
| Số thể loại | 42 |
| Số tài khoản | 1.000 (synthetic) |
| Số rating | 35.030, mỗi tài khoản 30–40 rating |
| Số tựa được chấm | 855, đều là phim lẻ |
| Lượt xem, tìm kiếm | 0 |
| Thang rating | 0–10, bước 0,5 |

Nguồn số liệu: `mining/results/helio-1000/metrics.csv` và `mining/data/helio-1000/README.md`. Số phim lẻ, TV show và tựa được chấm được đếm trực tiếp từ các file dữ liệu.

## 2.3. Khám phá dữ liệu

- **Phân phối rating:** snapshot chỉ có các mức từ 5 đến 10, mỗi mức khoảng 3.100–3.300 rating.
- **Phân phối nhãn** (theo ngưỡng ở `docs/rating-label-thresholds.md`): disliked 0, neutral 19.113 (55%), liked 15.917 (45%).
- **Độ phủ catalog:** chỉ khoảng 10% catalog (855/8.807 tựa) có rating.

*Hình đề xuất:* histogram số rating theo từng mức điểm.

## 2.4. Chất lượng dữ liệu

| Vấn đề | Hệ quả | Xử lý (Chương 3) |
| --- | --- | --- |
| Không có rating dưới 5, nên không có lớp `disliked` | Decision Tree chỉ học được 2 trên 3 lớp | Sinh bộ dữ liệu có đủ 3 lớp |
| 858/1.000 tài khoản có toàn bộ rating cùng một timestamp | Không có lịch sử trước rating, nên phần lớn dòng bị loại khỏi tập huấn luyện | Dàn đều timestamp, giữ nguyên thứ tự |
| Không có lượt xem và tìm kiếm | Hai đặc trưng về lượt xem luôn bằng 0 | Ghi nhận là giới hạn |
| Dữ liệu là synthetic | Không khái quát được cho người dùng thật | Ghi nhận ở phần Threats to validity |

Kết luận: snapshot gốc đủ để kiểm tra pipeline chạy được, nhưng không đủ để đánh giá mô hình. Vì vậy dự án tạo thêm các bộ dữ liệu dẫn xuất, mô tả ở Chương 3.
