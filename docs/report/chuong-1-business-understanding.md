# Chương 1. Business Understanding

Pha đầu tiên của CRISP-DM 1.0 (Wirth & Hipp, 2000), tương ứng bước 1 của KDD (Fayyad et al., 1996). Độ dài khoảng 1–1,5 trang.

## 1.1. Bối cảnh và bài toán

- CineMind là ứng dụng gợi ý phim. Catalog Kaggle Netflix gồm 8.807 tựa phim và 42 thể loại (`frontend/public/data/catalog.json`, `docs/week5-report.md`).
- Vấn đề: catalog quá lớn để người dùng tự tìm, còn danh sách "phổ biến" thì giống nhau cho mọi người.
- Mục tiêu: gợi ý Top-5 hoặc Top-10 phim chưa xem cho từng người dùng, mỗi phim kèm lý do.

## 1.2. Mục tiêu data mining

| Bài toán | Kỹ thuật | Tiêu chí thành công |
| --- | --- | --- |
| Tương đồng nội dung | TF-IDF + cosine | Dùng làm thành phần content trong hybrid |
| Dự đoán mức thích (disliked / neutral / liked) | Decision Tree | Macro-F1 vượt các baseline, khoảng CI 95% không chồng lên nhau |
| Nhóm người dùng | K-means | Silhouette > 0, ARI ≥ 0,8 |
| Xếp hạng gợi ý | Hybrid có trọng số | NDCG@10 cao hơn popularity |

Popularity là baseline, không tính là thuật toán mining.

## 1.3. Ràng buộc và rủi ro

- Chỉ có dữ liệu synthetic: 1.000 tài khoản, 35.030 rating (`mining/data/helio-1000/README.md`). Kết quả không khái quát được cho người dùng thật.
- Người dùng mới chưa có lịch sử (cold start). Hybrid tự bỏ thành phần bị thiếu và chuẩn hoá lại trọng số.
- Chỉ được dùng dữ liệu xảy ra trước thời điểm dự đoán. Dữ liệu được chia train/validation/test theo thời gian.

## 1.4. Công cụ

Python và scikit-learn để huấn luyện offline. PostgreSQL, FastAPI và React cho ứng dụng.
