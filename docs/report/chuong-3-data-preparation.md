# Chương 3. Data Preparation

Pha thứ ba của CRISP-DM 1.0 có các task: chọn, làm sạch, tạo và định dạng dữ liệu (Wirth & Hipp, 2000). Pha này tương ứng các bước Preprocessing và Transformation của KDD. Độ dài khoảng 2 trang.

## 3.1. Chọn dữ liệu

- Chỉ dùng các sự kiện xảy ra trước mốc cắt của snapshot.
- Bỏ rating 0, vì đó là dòng cũ mang nghĩa "No rating" (`mining/week6_baseline_export.py`).
- Khi xếp hạng, loại khỏi danh sách ứng viên những phim người dùng đã chấm hoặc đã xem.

## 3.2. Làm sạch catalog

Hàm `clean_row` trong `mining/data_cleaning.py` gắn cờ lỗi cho từng dòng:

- trùng hoặc thiếu `show_id`;
- thiếu tiêu đề, mô tả hoặc thể loại;
- loại nội dung không hợp lệ;
- thời lượng phim (số phút) hoặc số mùa của TV show sai định dạng.

Kết quả là một CSV đã làm sạch và một manifest ghi lại các dòng có lỗi.

## 3.3. Tạo thuộc tính

### Văn bản cho TF-IDF

- Mỗi phim có một văn bản gồm tiêu đề, mô tả và thể loại.
- Cấu hình `TfidfVectorizer`: chữ thường, giữ stop word, chỉ dùng unigram (`mining/tfidf.py`, `VECTOR_CONFIG`).
- Vector được chuẩn hoá L2, nên tích vô hướng của hai vector chính là cosine similarity.

### Nhãn phân lớp

| Nhãn | Khoảng rating |
| --- | --- |
| disliked | 0,5–4,5 |
| neutral | 5–7,5 |
| liked | 8–10 |

Cơ sở chọn ngưỡng: `docs/rating-label-thresholds.md`.

### Đặc trưng cho Decision Tree (9 đặc trưng)

Mọi đặc trưng chỉ dùng lịch sử *trước* rating đích, để tránh rò rỉ dữ liệu tương lai.

| Nhóm | Đặc trưng |
| --- | --- |
| Nội dung | `content_profile_similarity`: cosine giữa phim đích và trung bình vector các phim đã thích |
| Thể loại | `genre_affinity`: mức trùng thể loại giữa phim đích và các phim đã thích |
| Hoạt động | `watch_event_rows_7d`, `unique_watched_titles_30d`, `liked_titles_30d`, `days_since_last_interaction` |
| Lịch sử rating | `user_prior_mean`: điểm trung bình người dùng thường chấm. `genre_prior_mean`: điểm trung bình cho các phim cùng thể loại. `disliked_genre_affinity`: mức trùng với các thể loại người dùng đã chê |

Nhóm lịch sử rating được thêm sau khi phân tích lỗi (xem Chương 5). Giá trị thiếu được thay bằng trung vị của tập train, kèm một cột đánh dấu thiếu cho mỗi đặc trưng.

### Vector người dùng cho K-means

- Tỉ lệ từng thể loại trong các phim người dùng đã thích, cộng thêm hai số đếm lượt xem đã lấy `log1p` (`mining/user_behavior_features.py`).
- Chuẩn hoá bằng `StandardScaler`, chỉ fit trên những người dùng đủ dữ liệu.

## 3.4. Tạo bộ dữ liệu dẫn xuất

Bộ dữ liệu gốc có hai vấn đề (Chương 2): không có lớp `disliked`, và phần lớn rating của mỗi người dùng cùng một timestamp. Dự án tạo bộ `helio-1000-signal` để khắc phục (`mining/evaluate_helio_1000_signal.py`).

1. Mỗi người dùng được gán 2 thể loại yêu thích và 1 thể loại tránh, lấy từ những thể loại họ đã chấm.
2. Mỗi rating có một điểm ẩn: `điểm = tỉ lệ thể loại yêu thích − tỉ lệ thể loại tránh + độ lệch riêng của người dùng + nhiễu N(0; 0,2)`.
3. Sắp xếp toàn bộ rating theo điểm ẩn, rồi cắt theo tỉ lệ disliked 22%, neutral 28%, liked 50%.
4. Giữ thứ tự rating của từng người dùng, dàn các rating cách nhau 6 giờ.

Kết quả: 7.707 disliked, 9.808 neutral, 17.515 liked. Có 34.030 dòng dùng được để huấn luyện, so với 4.786 dòng trên bộ gốc (`mining/data/helio-1000-signal/README.md`).

Tỉ lệ 22/28/50 mô phỏng xu hướng người dùng thật hay chấm điểm cao (phân phối hình chữ J).

## 3.5. Chia dữ liệu

- Chia theo thời gian, không chia ngẫu nhiên: 60% train, 20% validation, 20% test (`mining/decision_tree.py`, hàm `chronological_split`).
- Trên bộ signal: 20.418 / 6.806 / 6.806 dòng (`mining/results/helio-1000-signal/metrics.json`).
- Tập validation dùng để chọn mức cắt tỉa cây. Tập test chỉ dùng một lần để báo cáo kết quả.
