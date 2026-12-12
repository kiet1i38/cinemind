# Chương 4. Modeling

Pha thứ tư của CRISP-DM 1.0 có bốn task: chọn kỹ thuật, thiết kế kiểm thử, xây dựng mô hình và đánh giá mô hình (Wirth & Hipp, 2000). Pha này tương ứng bước Data Mining của KDD. Chương này mô tả cách xây dựng từng mô hình. Kết quả đo được trình bày ở Chương 5. Độ dài khoảng 2,5 trang.

## 4.1. Thiết kế kiểm thử

| Bài toán | Cách chia dữ liệu | Chỉ số |
| --- | --- | --- |
| Phân lớp | 60/20/20 theo thời gian. Tập validation dùng để chọn cây, tập test chỉ dùng để báo cáo | Macro-F1, F1 theo lớp, CI 95% bằng bootstrap 1.000 lần |
| Phân cụm | Toàn bộ người dùng đủ dữ liệu tại mốc cắt | Silhouette, median pairwise ARI giữa 5 seed |
| Xếp hạng | Mốc cắt tại phân vị 80 của thời điểm rating. Rating sau mốc cắt là holdout | Precision, Recall, NDCG ở K = 5 và 10 |

Cách so sánh của bài toán phân lớp: majority class, đoán ngẫu nhiên theo tỉ lệ lớp, và cây huấn luyện trên nhãn bị xáo trộn. Cây xáo nhãn dùng để kiểm tra rò rỉ dữ liệu: nếu đặc trưng không làm lộ nhãn, cây này phải chỉ đạt mức ngẫu nhiên. Bài toán xếp hạng so với popularity.

## 4.2. TF-IDF và cosine similarity

**Giả định:** hai phim có mô tả và thể loại giống nhau thì người dùng sẽ thích tương tự nhau.

**Cách tính:**

```
profile  = trung bình vector TF-IDF của các phim đã thích, chuẩn hoá L2
content  = cos(profile, phim ứng viên)
```

Cosine được dùng ở ba chỗ với công thức hơi khác nhau:

| Nơi dùng | Công thức | File |
| --- | --- | --- |
| Offline | Trung bình đều các phim đã thích | `mining/cosine_similarity.py` |
| Đặc trưng của cây | Như offline, tính theo từng rating | `baseline_features.py`, `equal_weight_similarity` |
| Chế độ content trên API | Trọng số theo độ mới (giảm dần theo `e^(−tuổi/30 ngày)`) và theo độ mạnh rating, sau đó `0,8 × cosine + 0,2 × điểm thể loại` | `core.py`, `content_similarity_scores` |

## 4.3. Decision Tree

**Giả định:** mức thích một phim phụ thuộc vào gu thể loại, độ tương đồng nội dung và thói quen chấm điểm của người dùng.

**Tham số** (`mining/decision_tree.py`, `tree_config`):

| Tham số | Giá trị | Lý do |
| --- | --- | --- |
| `criterion` | `entropy` | Chọn nhánh theo information gain |
| `min_samples_split` / `min_samples_leaf` | 4 / 2 | Tránh lá quá nhỏ |
| `class_weight` | `balanced` | Lớp liked chiếm 50%; không có trọng số thì cây bỏ qua neutral và disliked |
| `random_state` | 42 | Tái lập được |

**Chọn mô hình:**

1. Tạo các cây ứng viên: cây độ sâu 1, cây độ sâu 3, và một cây cho mỗi giá trị `ccp_alpha` trên đường cắt tỉa cost-complexity.
2. Chọn cây có macro-F1 trên validation cao nhất. Nếu bằng nhau, ưu tiên cây ít lá hơn, rồi cây nông hơn.

**Đầu ra:** lớp dự đoán, và P(like) là tỉ lệ mẫu liked trong lá. Cây được xuất ra JSON để backend duyệt mà không cần scikit-learn (`mining/week6_tree_export.py`, `build_tree_model`).

*Hình đề xuất:* sơ đồ cây hoặc các luật ở vài tầng trên cùng. Muốn có hình này phải chạy lại `mining/week6_baseline_export.py`.

## 4.4. K-means

**Giả định:** người dùng có tỉ lệ thể loại giống nhau trong các phim đã thích thì có gu giống nhau.

**Tham số** (`mining/kmeans.py`):

| Tham số | Giá trị |
| --- | --- |
| Khởi tạo | `k-means++`, `n_init = 10` |
| Số cụm thử | K ∈ {2, 3, 4} |
| Seed để đo độ ổn định | 0, 1, 2, 3, 42 |
| Chọn K | Silhouette cao nhất; nếu bằng nhau thì chọn K nhỏ hơn |

**Cổng chất lượng:** chỉ bật thành phần cluster trong hybrid khi thoả cả ba điều kiện: silhouette > 0, median pairwise ARI ≥ 0,8, và không có cụm nào chỉ một người.

**Đầu ra:** centroid, scaler đã fit, và độ phổ biến của từng phim trong mỗi cụm. Người dùng mới được gán vào centroid gần nhất.

Trên cohort Helio, thuật toán chọn K = 4, với các cụm có 498, 167, 168 và 167 người (`mining/results/helio-1000/metrics.csv`).

## 4.5. Hybrid ranking

**Công thức** (`backend/src/cinemind/recommendations/core.py`, `rank_recommendations`):

```
score(phim) = Σ wᵢ × thành_phầnᵢ / Σ wᵢ    (chỉ cộng những thành phần mà phim có)
```

| Thành phần | Trọng số | Nguồn |
| --- | ---: | --- |
| Popularity | 0,50 | `log1p(số lượt liked) / log1p(max)` |
| Cluster | 0,25 | Độ phổ biến trong cụm của người dùng |
| Content | 0,15 | Cosine ở mục 4.2 |
| P(like) | 0,10 | Decision Tree ở mục 4.3 |

- Mỗi thành phần được giới hạn trong [0, 1], không min-max theo tập ứng viên, để các ngưỡng sinh lý do giữ đúng nghĩa.
- Nếu một phim thiếu một thành phần, trọng số của thành phần đó được chia lại cho các thành phần còn lại.
- **Lý do gợi ý:** content ≥ 0,65 sinh "Similar to titles you rated highly". Cluster ≥ 0,65 sinh "Popular in a similar preference group". Popularity ≥ 0,75 sinh "Popular across the demo cohort".
- API có 5 chế độ: `popularity`, `content`, `cluster`, `p_like` và `hybrid`.
