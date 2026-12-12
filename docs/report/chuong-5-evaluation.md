# Chương 5. Evaluation

Pha thứ năm của CRISP-DM 1.0 có ba task: đánh giá kết quả theo tiêu chí thành công, rà soát lại quy trình, và xác định bước tiếp theo (Wirth & Hipp, 2000). Pha này tương ứng bước Interpretation/Evaluation của KDD. Đây là chương chính của báo cáo, dài khoảng 3 trang.

## 5.1. Phân lớp trên bộ signal

Tập test có 6.806 dòng: 1.479 disliked, 1.892 neutral, 3.435 liked (`mining/results/helio-1000-signal/metrics.json`).

| Mô hình | Macro-F1 | CI 95% |
| --- | ---: | --- |
| **Decision Tree** | **0,611** | 0,599–0,622 |
| Đoán ngẫu nhiên theo tỉ lệ lớp | 0,335 | 0,324–0,347 |
| Cây huấn luyện trên nhãn xáo trộn | 0,328 | 0,318–0,339 |
| Majority class | 0,224 | 0,220–0,227 |

F1 theo lớp của cây: disliked 0,635, neutral 0,473, liked 0,725.

- Khoảng CI của cây không chồng lên khoảng CI của baseline nào, nên mức chênh lệch không phải do may rủi khi lấy mẫu.
- Cây huấn luyện trên nhãn xáo trộn chỉ đạt mức ngẫu nhiên. Điều này cho thấy các đặc trưng không làm lộ nhãn.
- Neutral là lớp khó nhất. Nó nằm giữa hai lớp kia, nên dễ bị nhầm sang cả hai phía.

*Hình đề xuất:* ma trận nhầm lẫn (confusion matrix) của cây trên tập test.

## 5.2. Trần lý thuyết và ablation

**Trần lý thuyết.** Thay mô hình bằng chính điểm gu không có nhiễu của bộ sinh dữ liệu, rồi gán nhãn. Cách này đạt macro-F1 0,709 ở mức nhiễu 0,2. Không mô hình nào vượt được mức này, vì phần còn lại là nhiễu ngẫu nhiên. Cây đạt **86% trần**.

**Ablation**, tức thêm lần lượt từng cải tiến (`mining/data/helio-1000-signal/README.md`):

| Bước | Macro-F1 |
| --- | ---: |
| Timestamp gốc, 6 đặc trưng | 0,410 |
| + Dàn đều timestamp | 0,424 |
| + `class_weight = balanced` | 0,506 |
| + 3 đặc trưng lịch sử rating | 0,611 |

- Dàn đều timestamp chỉ tăng F1 một chút, nhưng tăng số dòng huấn luyện từ 4.786 lên 34.030 và làm khoảng CI hẹp lại khoảng 3 lần.
- Đóng góp lớn nhất đến từ đặc trưng (+0,105) và cân bằng lớp (+0,082), không phải từ thuật toán.

*Lưu ý tái lập:* trần lý thuyết và hai dòng giữa của bảng ablation được đo bằng script thử nghiệm riêng, chưa nằm trong `evaluate_helio_1000_signal.py`.

## 5.3. Phân lớp trên snapshot gốc

| Chỉ số | Giá trị |
| --- | ---: |
| Macro-F1 trên 3 lớp | 0,324 |
| Macro-F1 trên 2 lớp có mặt | 0,486 |
| Accuracy | 0,497 |

Tập test chỉ có 968 dòng (`mining/results/helio-1000/metrics.csv`). Kết quả thấp vì snapshot không có lớp disliked và có quá ít dòng còn lịch sử (Chương 2). Đây là lý do dự án tạo bộ signal.

## 5.4. Phân cụm

| Chỉ số | Giá trị | Tiêu chí | Đạt? |
| --- | ---: | --- | :---: |
| K được chọn | 4 | | |
| Silhouette | 0,264 | > 0 | Đạt |
| Median pairwise ARI | 0,526 | ≥ 0,8 | **Không** |
| Kích thước cụm | 498 / 167 / 168 / 167 | Không có cụm 1 người | Đạt |

Các cụm thay đổi đáng kể khi đổi seed, nên thành phần cluster không đủ ổn định để dùng. Nhiều khả năng nguyên nhân là người dùng synthetic không chia thành các nhóm gu rõ rệt.

## 5.5. Xếp hạng

Đánh giá trên bộ signal (`mining/results/helio-1000-signal/metrics.json`, khóa `ranking`):

- Mốc cắt holdout là phân vị 80 của thời điểm rating. Popularity, K-means và cây chỉ được huấn luyện trên dữ liệu trước mốc này.
- Có 833 người dùng có ít nhất một phim liked chưa xem trong holdout. Trong đó 825 người đã có lịch sử liked trước mốc cắt.
- Mỗi người dùng được xếp hạng trên toàn bộ catalog, trừ những phim đã xem. Cách làm mô phỏng đúng `service.recommend` của API.

| Chế độ | Precision@10 | Recall@10 | NDCG@10 |
| --- | ---: | ---: | ---: |
| Popularity | 0,0026 | 0,0048 | 0,0030 |
| Cluster | 0,0040 | 0,0071 | 0,0050 |
| Content | 0,0107 | 0,0259 | 0,0184 |
| **P(like) (Decision Tree)** | **0,0539** | **0,1245** | **0,0890** |
| Hybrid | 0,0072 | 0,0146 | 0,0096 |

- **Hybrid tốt hơn popularity** (NDCG@10 0,0096 so với 0,0030), nên tiêu chí ở Chương 1 đạt.
- **P(like) tốt nhất**, gấp khoảng 9 lần hybrid. Hybrid đặt trọng số 0,50 cho popularity, trong khi trên bộ này popularity gần như không mang tín hiệu. Lý do là bộ sinh tạo rating từ gu thể loại của từng người, không từ độ phổ biến của phim.
- Giá trị tuyệt đối thấp vì mỗi người dùng chỉ có vài phim liked trong holdout, trên tổng số khoảng 8.800 phim ứng viên.

Thành phần cluster ở đây dùng mô hình K-means fit trên dữ liệu trước mốc cắt, chưa đi qua cổng ARI. Kết quả trên snapshot gốc (chỉ 1/867 người dùng có lịch sử liked) không dùng được để đánh giá, nên không đưa vào bảng.

*Hình đề xuất:* biểu đồ cột NDCG@10 của 5 chế độ.

## 5.6. Đối chiếu với tiêu chí thành công

| Tiêu chí (Chương 1) | Kết quả | Đánh giá |
| --- | --- | --- |
| Cây vượt các baseline, CI không chồng nhau | 0,611 so với tối đa 0,335 | Đạt |
| K-means: silhouette > 0 và ARI ≥ 0,8 | 0,264 và 0,526 | Chưa đạt |
| Hybrid có NDCG@10 cao hơn popularity | 0,0096 so với 0,0030 (bộ signal) | Đạt. Tuy nhiên P(like) đơn lẻ đạt 0,0890 |

## 5.7. Rà soát quy trình và bước tiếp theo

**Bài học:**
- Chất lượng dữ liệu (timestamp, phân bố lớp) ảnh hưởng tới kết quả nhiều hơn việc chọn thuật toán.
- Nên đo trần lý thuyết trước khi đặt mục tiêu cho chỉ số.

**Bước tiếp theo:**
1. Chọn trọng số hybrid trên tập validation thay vì đặt tay. Trọng số hiện tại ưu tiên popularity, trong khi P(like) mạnh hơn nhiều.
2. Thu thập dữ liệu người dùng thật.
3. Thử nhãn tương đối theo từng người dùng (`docs/rating-label-thresholds.md`, mục 3.2).

## 5.8. Hạn chế

- **Dữ liệu synthetic:** kết quả chỉ chứng minh pipeline học lại được một tín hiệu đã biết, không phải hành vi của người dùng thật.
- **Tính vòng lặp:** bộ sinh dùng thể loại để tạo rating, và cây cũng dùng đặc trưng thể loại. Một phần điểm cao đến từ chính thiết kế này.
- **Một seed:** kết quả signal chỉ đo với seed 42 và mức nhiễu 0,2.
- **Đặc trưng lượt xem luôn bằng 0**, vì snapshot không có dữ liệu lượt xem.
