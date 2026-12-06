# Cơ sở chọn ngưỡng nhãn rating (liked / neutral / disliked)

Tài liệu này giải thích vì sao Decision Tree của CineMind gán nhãn rating như hiện tại, nghiên cứu nào hỗ trợ hoặc phản bác cách làm đó, và đề xuất ngưỡng mới.

## 1. Ngưỡng hiện tại

`mining/preference_features.py`: `label_for` dùng thang 0–10, bước 0.5:

| Rating | Nhãn |
| --- | --- |
| 0–3 | `disliked` |
| 3.5 | bỏ (không có nhãn) |
| 4–6 | `neutral` |
| 6.5 | bỏ (không có nhãn) |
| 7–10 | `liked` |

Ngưỡng `>= 7` cũng được dùng để xác định "phim đã thích" ở bốn chỗ khác: `baseline_features.py:137`, `core.py:64`, `core.py:251` và `prepare.py:359`. Hai thứ dựa vào danh sách phim đã thích là vector hồ sơ cosine và vector K-means.

Code hiện không ghi lý do chọn các ngưỡng này.

## 2. Bằng chứng từ nghiên cứu

### 2.1. Rating ở giữa thang điểm nhiễu nhất

Amatriain, Pujol và Oliver (UMAP 2009) cho 118 người chấm lại cùng 100 phim trong ba lượt, thang 1–5 sao. Các kết quả chính:

- Xác suất một người chấm lệch so với chính mình cao nhất ở mức 2 và 3 sao. Mức 1 và 5 sao ổn định nhất.
- Hơn 90% số lần chấm lệch chỉ lệch ±1 bậc. Chiếm nhiều nhất là lệch giữa 2–3 sao (khoảng 34%) và giữa 3–4 sao (25%).
- Bỏ các rating 2, 3 hoặc 4 khỏi dữ liệu làm độ tin cậy tăng (bỏ mức 3 thì từ 0.924 lên 0.95). Bỏ các rating cực trị 1 hoặc 5 thì độ tin cậy giảm.
- Kết luận của tác giả: rating cực trị nhất quán hơn ý kiến ở mức vừa phải ("extreme ratings are more consistent than mild opinions").

**Hệ quả cho dự án:** ranh giới giữa các nhãn nên tránh vùng giữa thang điểm. Nhãn `liked` nên dựa trên các mức cao rõ ràng.

### 2.2. Phân phối hình chữ J và thiên lệch tích cực

Hu, Pavlou và Zhang (CACM 2009) chỉ ra rằng rating trực tuyến có phân phối hai đỉnh lệch, hình chữ J. Hai nguyên nhân là purchasing bias (người chọn xem phim thường đã có thiện cảm sẵn) và under-reporting bias (người có ý kiến trung bình ít khi chấm).

**Hệ quả cho dự án:** một mức điểm nghe có vẻ "khá" như 7/10 thường mang nghĩa trung bình đối với người dùng thật. Ngưỡng `liked` cần cao hơn mức "trên trung bình" theo nghĩa số học.

### 2.3. Quy ước trong đánh giá recommender

Nhiều nghiên cứu trên MovieLens nhị phân hóa rating bằng cách coi **≥ 4/5 là tích cực**. Quy đổi sang thang 10 là **≥ 8/10**. Ví dụ là FlowCF (2025) và một nghiên cứu so sánh năm 2025, cả hai gọi đây là thực hành chuẩn. Cũng có bài dùng ≥ 3 hoặc > 3.5, nên đây là quy ước phổ biến chứ không phải quy tắc tuyệt đối.

Herlocker và cộng sự (ACM TOIS 2004) là bài tổng quan nền tảng về đánh giá collaborative filtering. Bài này đưa ra khái niệm "magic barrier": nhiễu tự nhiên trong rating đặt ra giới hạn độ chính xác mà mọi model đều không vượt qua được.

### 2.4. Mỗi người dùng một thang điểm riêng

Koren (KDD 2008) dự đoán rating theo dạng `μ + b_u + b_i`, tức trung bình toàn cục cộng độ lệch của user và độ lệch của phim. Hai người cho cùng 7 điểm có thể mang hai thái độ khác nhau, tùy người đó thường chấm cao hay chấm thấp.

### 2.5. Thực tế sản phẩm: Netflix

Tháng 3/2017, Netflix bỏ hệ thống 5 sao và chuyển sang thumbs up/down. Trong thử nghiệm năm 2016, cách chấm thumbs tạo ra nhiều rating hơn 200% so với chấm sao. Netflix không công bố số liệu về độ chính xác. Đây chỉ là dấu hiệu cho thấy người dùng dễ nói "thích / không thích" hơn là chọn một mức điểm ở giữa.

## 3. Đề xuất ngưỡng mới

### 3.1. Phương án A: ngưỡng tuyệt đối mới (khuyên dùng ngay)

| Rating | Nhãn hiện tại | Nhãn đề xuất |
| --- | --- | --- |
| 0 | `disliked` trong `label_for`; bước export Week 6 bỏ (dòng legacy "No rating") | giữ nguyên như hiện tại |
| 0.5–3 | `disliked` | `disliked` |
| 3.5–4.5 | bỏ / `neutral` | `disliked` |
| 5–6 | `neutral` | `neutral` |
| 6.5–7.5 | bỏ / `liked` | `neutral` |
| 8–10 | `liked` | `liked` |

Mọi mức nửa sao từ 0.5 trở lên đều có nhãn, không còn khoảng bỏ. Rating 0 giữ nguyên hành vi cũ vì `prepare_ratings` gọi `label_for` cho mọi dòng; cho rating 0 raise lỗi có thể làm hỏng pipeline Week 4.

**Trạng thái:** đã áp dụng. `mining/preference_features.py` có `DISLIKED_MAX_RATING` và `LIKED_MIN_RATING`; `backend/.../baseline_features.py` có `LIKED_MIN_RATING`. `week6_baseline_export.py --self-check` kiểm tra hai giá trị này khớp nhau.

Lý do:

- **`liked` ≥ 8** khớp với quy ước ≥ 4/5 (mục 2.3). Ngưỡng này nằm trên vùng nhiễu giữa thang (2.1) và đã tính đến thiên lệch tích cực (2.2).
- **`disliked` ≤ 4.5:** 4/10 tương đương 2 sao. Trên thang lệch tích cực, mức đó đã là chê (2.2).
- **Bỏ khoảng trống 3.5 và 6.5.** Hơn 90% số lần chấm lệch chỉ lệch ±1 bậc (2.1), nên bỏ một mức nửa sao không loại được nhiễu ở biên, chỉ làm mất dữ liệu. Amatriain đề xuất **giảm trọng số** cho rating ở giữa thang thay vì xoá. Nếu muốn, có thể làm điều đó bằng `sample_weight` khi fit tree.

Quy đổi từ thang 5 sao sang thang 10 (nhân 2) là suy luận của nhóm, không phải kết quả trực tiếp của các nghiên cứu trên.

Tác động trên dữ liệu Week 6 synthetic (2000 rating, đã đo):

| Nhãn | Hiện tại | Đề xuất |
| --- | --- | --- |
| `disliked` | 199 | 300 |
| `neutral` | 399 | 399 |
| `liked` | 1402 | 1301 |

Tập dữ liệu vẫn lệch về `liked`, nhưng lớp `disliked` có thêm khoảng 50% mẫu. Điều này giúp macro-F1 ổn định hơn.

**Việc phải sửa đồng bộ:** ngoài `label_for`, phải đổi cả bốn chỗ `>= 7` ở mục 1 thành `>= 8`. Mô tả `"prior rating label liked (>=7)"` trong `build_preference_dataset.py:171` và các fixture test dùng rating 7 cũng phải cập nhật. Nên gom về một hằng số dùng chung (ví dụ `LIKED_MIN_RATING = 8`) để lần sau chỉ phải đổi một chỗ.

### 3.2. Phương án B: nhãn tương đối theo người dùng (khi có dữ liệu thật)

Dựa trên mục 2.4. Với user có ít nhất 10 rating:

```
z = (rating - mean_u) / std_u
liked     nếu z >= +0.5
disliked  nếu z <= -0.5
neutral   còn lại
```

User có ít hơn 10 rating thì dùng phương án A. Cách làm này đòi hỏi tính `mean_u` và `std_u` chỉ từ các rating **trước** thời điểm cần gán nhãn, để không rò rỉ dữ liệu tương lai.

**Chưa nên làm ngay:** trên dữ liệu synthetic hiện tại, trung bình của mọi user nằm trong khoảng 7.5–7.85 (đã đo). Vì vậy phương án B gần như không khác phương án A, mà lại thêm khá nhiều code. Phương án này chỉ đáng triển khai khi có rating của người dùng thật.

## 4. Giới hạn

- Các nghiên cứu ở mục 2.1–2.3 dùng thang 1–5 sao. Việc quy đổi sang thang 0–10 là suy luận.
- Dữ liệu Week 6 là synthetic. Phân phối rating của nó do bộ sinh dữ liệu quyết định, nên không dùng được để kiểm chứng ngưỡng.
- Con số 200% của Netflix đến từ thông cáo của công ty. Một số báo khác ghi "gấp ba lần", với một thử nghiệm khác.

## Tài liệu tham khảo

1. Amatriain, X., Pujol, J. M., & Oliver, N. (2009). I Like It... I Like It Not: Evaluating User Ratings Noise in Recommender Systems. *UMAP 2009*, LNCS 5535, 247–258. https://doi.org/10.1007/978-3-642-02247-0_24 (PDF: https://amatria.in/pubs/umap09.pdf)
2. Hu, N., Zhang, J., & Pavlou, P. A. (2009). Overcoming the J-shaped Distribution of Product Reviews. *Communications of the ACM*, 52(10), 144–147. https://doi.org/10.1145/1562764.1562800
3. Herlocker, J. L., Konstan, J. A., Terveen, L. G., & Riedl, J. T. (2004). Evaluating Collaborative Filtering Recommender Systems. *ACM TOIS*, 22(1), 5–53. https://doi.org/10.1145/963770.963772
4. Koren, Y. (2008). Factorization Meets the Neighborhood: A Multifaceted Collaborative Filtering Model. *KDD 2008*, 426–434. https://doi.org/10.1145/1401890.1401944
5. Netflix (2017). Goodbye Stars, Hello Thumbs. https://about.netflix.com/en/news/goodbye-stars-hello-thumbs
6. Ví dụ về quy ước ≥ 4/5 trên MovieLens: Flow Matching for Collaborative Filtering (2025), https://arxiv.org/abs/2502.07303; A Comparative Study of Recommender Systems under Big Data Constraints (2025), https://arxiv.org/abs/2504.08457
