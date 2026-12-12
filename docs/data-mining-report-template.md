# Khung báo cáo phần Data Mining — CineMind

Tài liệu này chọn khung báo cáo cho phần data mining của đồ án CineMind và đưa ra dàn ý chi tiết. Mỗi mục trong dàn ý chỉ ra file hoặc con số trong repo dùng làm bằng chứng.

Quy ước trích dẫn: `[S1]`… là nguồn gốc ở mục 5. Đường dẫn file là tương đối so với gốc repo.

## 1. Khuyến nghị

**Dùng cấu trúc 6 pha của CRISP-DM làm khung chương. Trong pha Data Preparation và Modeling, gọi tên các bước theo KDD (Selection, Preprocessing, Transformation, Data Mining, Interpretation/Evaluation), vì `README.md` (mục "Data mining pipeline (KDD)") đã dùng đúng 5 tên này.**

Lý do:

1. CRISP-DM quy định đầu ra (output) cho từng task, gồm nhiều báo cáo có tên cụ thể: Data Description Report, Data Quality Report, Test Design, Model Assessment, Final Report [S1][S2]. Mỗi output này thành một mục trong báo cáo.
2. KDD chỉ liệt kê bước, không quy định báo cáo [S3]. Dùng KDD làm khung chương sẽ thiếu phần mục tiêu kinh doanh và phần đánh giá theo tiêu chí thành công.
3. CRISP-DM có pha Evaluation tách khỏi Modeling. Pha này đánh giá kết quả theo tiêu chí thành công đã đặt ở đầu dự án [S1]. CineMind có nhiều bằng chứng đánh giá (baseline, CI, shuffled-label, ceiling, ablation), nên cần pha riêng.
4. Ví dụ xuyên suốt trong hướng dẫn CRISP-DM của IBM là một bài toán gợi ý sản phẩm cho cửa hàng trực tuyến (e-retail), có cả phân cụm khách hàng [S2]. Bài toán đó gần với CineMind.

### Bảng so sánh

| Khung | Các bước | Báo cáo quy định | Độ phù hợp với đồ án sinh viên làm recommender |
| --- | --- | --- | --- |
| **CRISP-DM 1.0** [S1][S2] | Business Understanding, Data Understanding, Data Preparation, Modeling, Evaluation, Deployment | Có. Mỗi generic task có output riêng (xem mục 2) | **Cao.** Có sẵn mục cho mục tiêu, dữ liệu, mô hình, đánh giá, triển khai. Có phần Final Report với danh sách nội dung |
| **KDD** (Fayyad và cộng sự, 1996) [S3] | 9 bước trong bài; Hình 1 gộp thành Selection → Preprocessing → Transformation → Data Mining → Interpretation/Evaluation | Không | **Trung bình.** Hợp với giáo trình Data Mining và khớp README. Thiếu phần mục tiêu và tiêu chí thành công |
| **SEMMA** (SAS) [S4] | Sample, Explore, Modify, Model, Assess | Không | **Thấp.** Mô tả theo công cụ SAS Enterprise Miner. Không có bước hiểu bài toán và triển khai |
| **TDSP** (Microsoft) [S5][S6] | Business understanding; Data acquisition and understanding; Modeling; Deployment; Customer acceptance | Có template: Charter, Data Report, Model Report, Final Model Report, Exit Report | **Trung bình.** Template Final Model Report dùng tốt cho chương Modeling. Repo template đã archived; trang Microsoft Learn về TDSP hiện chuyển hướng sang trang khác (xem mục 6) |

## 2. Các khung đã kiểm tra với nguồn gốc

### 2.1. CRISP-DM 1.0

- 6 pha, thứ tự không cố định; các mũi tên chỉ phụ thuộc thường gặp nhất giữa các pha [S1][S2].
- Generic task và output theo Hình 3 của Wirth & Hipp [S1] (đồng tác giả của bản hướng dẫn CRISP-DM 1.0):

| Pha | Task → Output |
| --- | --- |
| Business Understanding | Determine Business Objectives → Background, Business Objectives, Business Success Criteria. Assess Situation → Inventory of Resources; Requirements, Assumptions, and Constraints; Risks and Contingencies; Terminology; Costs and Benefits. Determine Data Mining Goals → Data Mining Goals, Data Mining Success Criteria. Produce Project Plan → Project Plan, Initial Assessment of Tools and Techniques |
| Data Understanding | Collect Initial Data → Initial Data Collection Report. Describe Data → Data Description Report. Explore Data → Data Exploration Report. Verify Data Quality → Data Quality Report |
| Data Preparation | Data Set, Data Set Description. Select Data → Rationale for Inclusion/Exclusion. Clean Data → Data Cleaning Report. Construct Data → Derived Attributes, Generated Records. Integrate Data → Merged Data. Format Data → Reformatted Data |
| Modeling | Select Modeling Technique → Modeling Technique, Modeling Assumptions. Generate Test Design → Test Design. Build Model → Parameter Settings, Models, Model Description. Assess Model → Model Assessment, Revised Parameter Settings |
| Evaluation | Evaluate Results → Assessment of Data Mining Results w.r.t. Business Success Criteria, Approved Models. Review Process → Review of Process. Determine Next Steps → List of Possible Actions, Decision |
| Deployment | Plan Deployment → Deployment Plan. Plan Monitoring and Maintenance → Monitoring and Maintenance Plan. Produce Final Report → Final Report, Final Presentation. Review Project → Experience Documentation |

- Nội dung Final Report theo hướng dẫn của IBM [S2, chương 7, "Producing a Final Report"]: mô tả bài toán kinh doanh ban đầu; quy trình data mining đã dùng; chi phí dự án; các điểm lệch so với kế hoạch; tóm tắt kết quả (mô hình và phát hiện); kế hoạch triển khai; đề xuất cho công việc data mining tiếp theo.
- Data Description Report trong [S2] hỏi về khối lượng dữ liệu (định dạng, số dòng, số cột) và chất lượng (kiểu dữ liệu, thống kê cơ bản của thuộc tính chính).

### 2.2. KDD (Fayyad, Piatetsky-Shapiro & Smyth, 1996)

- Định nghĩa: KDD là quá trình không tầm thường để tìm ra mẫu hợp lệ, mới, có ích và hiểu được trong dữ liệu. Data mining là một bước trong quá trình đó [S3, tr. 40–41].
- 9 bước [S3, tr. 41–42]: (1) hiểu miền ứng dụng và mục tiêu; (2) tạo tập dữ liệu đích; (3) làm sạch và tiền xử lý; (4) rút gọn và chiếu dữ liệu (chọn đặc trưng); (5) chọn loại tác vụ data mining (phân lớp, phân cụm…); (6) phân tích khám phá, chọn mô hình và thuật toán; (7) data mining; (8) diễn giải mẫu tìm được, có thể quay lại bước 1–7; (9) hành động dựa trên tri thức.
- Hình 1 của bài gộp thành 5 khối: Selection, Preprocessing, Transformation, Data Mining, Interpretation/Evaluation [S3]. README dùng đúng 5 khối này.
- Quá trình có tính lặp, có thể có vòng lặp giữa hai bước bất kỳ [S3, tr. 43].

### 2.3. SEMMA (SAS)

- Tài liệu SAS Enterprise Miner 13.1 gọi SEMMA là các bước của quá trình data mining trong SAS Enterprise Miner [S4]: Sample (tạo một hoặc nhiều tập dữ liệu), Explore (tìm quan hệ, xu hướng, bất thường), Modify (tạo, chọn, biến đổi biến), Model (huấn luyện mô hình thống kê hoặc học máy), Assess (đánh giá tính hữu ích và độ tin cậy của kết quả).
- Trang này nói có thể bỏ bước hoặc lặp bước [S4]. SEMMA không quy định báo cáo.

### 2.4. TDSP (Microsoft)

- Template dự án chính thức [S5] có thư mục `Docs/Project` (Charter, Exit Report, System Architecture), `Docs/Data_Report` (DataSummaryReport, Data Definition), `Docs/Model` (Baseline Models, Model Report, FinalReport).
- `Docs/Model/FinalReport.md` [S5] có các mục: Analytic Approach (biến mục tiêu, đầu vào, loại mô hình), Solution Description, Data (nguồn, schema, sampling, selection, thống kê), Features (đặc trưng gốc và dẫn xuất, xếp hạng quan trọng), Algorithm (learner, siêu tham số), Results.
- 5 stage của vòng đời theo kết quả tìm kiếm trên Microsoft Learn [S6]: business understanding, data acquisition and understanding, modeling, deployment, customer acceptance. Chưa đọc được nội dung trang (xem mục 6).

## 3. Dàn ý chi tiết

Khung chương theo CRISP-DM. Tên bước KDD ghi trong ngoặc. Cột cuối là nguồn bằng chứng trong repo.

### Chương 1. Business Understanding (KDD bước 1)

| Mục | Viết gì | Bằng chứng trong repo |
| --- | --- | --- |
| 1.1 Bối cảnh | CineMind là ứng dụng gợi ý phim. Catalog tách khỏi hành vi người dùng | `README.md` mục "Data mining pipeline (KDD)" |
| 1.2 Mục tiêu kinh doanh | Gợi ý Top-5/Top-10 phim mà người dùng chưa xem | `README.md` mục "Hybrid ranking" (`routes.py` chỉ nhận limit 5 và 10) |
| 1.3 Mục tiêu data mining | Bốn bài toán: (a) độ tương đồng nội dung TF-IDF + cosine; (b) phân lớp disliked/neutral/liked bằng Decision Tree; (c) phân cụm người dùng bằng K-means; (d) xếp hạng hybrid. Popularity là baseline, không phải thuật toán mining thứ tư | `README.md` |
| 1.4 Tiêu chí thành công | Phân lớp: macro-F1 trên tập test, phải vượt baseline. Phân cụm: silhouette > 0 và median pairwise ARI ≥ 0.8. Xếp hạng: Precision, Recall, NDCG @5 và @10 | `mining/decision_tree.py` (`classification_metrics`), `mining/kmeans.py:153-155`, `mining/hybrid_ranking.py` (`ranking_metrics`) |
| 1.5 Thuật ngữ, ràng buộc, rủi ro | Định nghĩa nhãn rating. Rủi ro chính: chỉ có dữ liệu synthetic | `docs/rating-label-thresholds.md`, `mining/data/helio-1000-signal/README.md` mục "Limits" |

### Chương 2. Data Understanding (KDD: Selection)

| Mục | Viết gì | Bằng chứng trong repo |
| --- | --- | --- |
| 2.1 Initial Data Collection Report | Nguồn: catalog Kaggle đã làm sạch; snapshot hành vi xuất từ Helio PostgreSQL ngày 2026-12-08 | `mining/data/helio-1000/README.md`, `docs/week6-implementation-plan.md` mục "Data path" |
| 2.2 Data Description Report | 1.000 user, 35.030 rating, 30–40 rating mỗi user, 855 phim được chấm, 0 watch, 0 search. Catalog 8.807 phim | `mining/results/helio-1000/metrics.csv` (section `dataset`), `docs/week5-report.md` |
| 2.3 Data Exploration Report | Phân phối rating theo nhãn: snapshot gốc chỉ có rating 5–10 (0 disliked, 19.113 neutral, 15.917 liked) | `mining/results/helio-1000/metrics.csv` |
| 2.4 Data Quality Report | (a) Không có nhãn disliked trong snapshot gốc. (b) Hai đặc trưng watch có phương sai 0. (c) Seed gốc ghi phần lớn rating của một user cùng một thời điểm, nên tree chỉ còn 4.786 dòng có lịch sử. (d) 9 dòng `rating_value=0` cũ là "No rating" | `mining/data/helio-1000/README.md`, `mining/data/helio-1000-signal/README.md`, `docs/week6-implementation-plan.md` |
| 2.5 Hai bộ dữ liệu dẫn xuất | `helio-1000-signal`: viết lại rating và thời gian từ một "khẩu vị" sinh ra có kiểm soát (2 thể loại thích, 1 thể loại ghét, nhiễu N(0, 0.2)). `helio-1000-balanced`: rải đều 21 mức điểm 0–10 | `mining/data/helio-1000-signal/README.md`, `mining/data/helio-1000-balanced/README.md` |

### Chương 3. Data Preparation (KDD: Preprocessing, Transformation)

| Mục | Viết gì | Bằng chứng trong repo |
| --- | --- | --- |
| 3.1 Select Data (Rationale for Inclusion/Exclusion) | Loại phim user đã xem khỏi tập ứng viên. Loại rating 0 | `mining/hybrid_ranking.py` (`candidate_pool`), `docs/rating-label-thresholds.md` mục 3.1 |
| 3.2 Clean Data (Data Cleaning Report) | Quy tắc làm sạch text, thể loại, thời lượng, trùng lặp; ghi manifest | `mining/data_cleaning.py` (`clean_row`, `clean_rows`, `run`) |
| 3.3 Construct Data: văn bản TF-IDF | Văn bản = `title_clean + description_clean + genres_clean`; lowercase, không stop word, unigram; IDF làm trơn `log((1+N)/(1+df))+1`, chuẩn hoá L2 | `mining/tfidf.py` (`VECTOR_CONFIG`, `fit_tfidf`), `README.md` mục "TF-IDF" |
| 3.4 Construct Data: nhãn | disliked 0.5–4.5, neutral 5–7.5, liked 8–10. Lý do và nghiên cứu hỗ trợ ở tài liệu riêng | `mining/preference_features.py:16-17,53-66`, `docs/rating-label-thresholds.md` |
| 3.5 Construct Data: đặc trưng tree | 6 đặc trưng Week 6 cộng 3 đặc trưng lịch sử (`user_prior_mean`, `genre_prior_mean`, `disliked_genre_affinity`). Chỉ dùng lịch sử trước rating đích | `mining/week5_artifacts.py` (`TREE_FEATURES`), `mining/data/helio-1000-signal/README.md` |
| 3.6 Construct Data: vector user cho K-means | Tỷ lệ thể loại trên các phim đã thích (không trùng) cộng hai số đếm watch `log1p`. Scaler fit trên user đủ điều kiện | `mining/user_behavior_features.py` (`genre_shares`, `build_user_matrix`), `mining/kmeans.py` |
| 3.7 Chia dữ liệu | Chia theo thời gian 60/20/20 (train/validation/test). Bộ signal: 20.418 / 6.806 / 6.806 dòng | `mining/decision_tree.py` (`chronological_split`), `mining/results/helio-1000-signal/metrics.json` (`supports`) |

### Chương 4. Modeling (KDD: Data Mining)

Mỗi thuật toán một mục con, cùng cấu trúc theo output của CRISP-DM: Modeling Technique → Modeling Assumptions → Parameter Settings → Model Description → Model Assessment [S1]. Có thể mượn tiêu đề con của TDSP FinalReport (Analytic Approach, Features, Algorithm, Results) [S5].

| Mục | Viết gì | Bằng chứng trong repo |
| --- | --- | --- |
| 4.1 Test Design | Phân lớp: chia theo thời gian, macro-F1, bootstrap CI 95% với 1.000 lần lấy mẫu lại. Xếp hạng: mốc cắt tại phân vị 80 của thời điểm rating; xếp toàn catalog trừ phim đã xem; tính trên user có ít nhất một phim liked chưa xem trong holdout | `mining/evaluate_helio_1000_signal.py` (`BOOTSTRAP_ROUNDS = 1000`, `bootstrap_ci`), `mining/data/helio-1000/README.md` |
| 4.2 TF-IDF + cosine | Điểm nội dung = cosine giữa phim và trung bình đều của vector các phim đã thích. Ghi rõ ba nơi dùng cosine với công thức khác nhau (offline, đặc trưng tree, chế độ content trên API: `0.8 * cosine + 0.2 * genre score`, decay 30 ngày) | `mining/cosine_similarity.py` (`content_scores`), `README.md` mục "Cosine similarity" |
| 4.3 Decision Tree | Tiêu chí entropy; sinh ứng viên từ đường cắt tỉa CCP; chọn ứng viên có macro-F1 validation tốt nhất; `class_weight="balanced"` trên bộ signal; `predict_liked` trả P(like). Vẽ cây hoặc trích luật | `mining/decision_tree.py:165-221` (`tree_config`, `validation_candidates`), `mining/data/helio-1000-signal/README.md` |
| 4.4 K-means | Thử K ∈ {2, 3, 4}; chọn theo silhouette, rồi theo độ ổn định giữa các seed (median pairwise ARI). Cổng chất lượng: silhouette > 0 và ARI ≥ 0.8 | `mining/kmeans.py:19,142-155` |
| 4.5 Hybrid ranking | Thành phần: popularity 0.50, cluster 0.25, content 0.15, P(like) 0.10. Thiếu thành phần nào thì bỏ và chuẩn hoá lại trọng số | `backend/src/cinemind/recommendations/core.py:14-18`, `mining/hybrid_ranking.py` (`rank_candidates`) |
| 4.6 Model Assessment từng mô hình | Bảng kết quả kỹ thuật của từng mô hình (xem chương 5). Revised Parameter Settings: các thay đổi trong ablation | `mining/results/…` |

### Chương 5. Evaluation (KDD: Interpretation/Evaluation)

| Mục | Viết gì | Bằng chứng trong repo |
| --- | --- | --- |
| 5.1 Phân lớp trên bộ signal | Tree macro-F1 0.611 (CI 0.599–0.622). F1 theo lớp: disliked 0.635, neutral 0.473, liked 0.725. Test 6.806 dòng | `mining/results/helio-1000-signal/metrics.json` (`tree`, `supports.test`) |
| 5.2 So với baseline và đối chứng | Stratified random 0.335 (0.324–0.347); tree học trên nhãn xáo trộn 0.328 (0.318–0.339); majority 0.224 (0.220–0.227). CI của tree không chồng lên CI nào của baseline | `mining/results/helio-1000-signal/metrics.json` |
| 5.3 Trần (ceiling) | Gán nhãn bằng điểm khẩu vị không nhiễu của bộ sinh cho macro-F1 0.709 ở noise 0.2. Tree đạt 86% trần. Trần 0.839 ở noise 0.1, 0.917 ở noise 0.05 | `mining/data/helio-1000-signal/README.md` mục "Ceiling" (chỉ có trong README; xem mục 6) |
| 5.4 Ablation | 0.410 (timestamp gốc, 6 đặc trưng) → 0.424 (rải timestamp) → 0.506 (+ balanced) → 0.595 (+ 3 đặc trưng lịch sử, bản thử) → 0.611 (bản chính thức). Hai dòng giữa đến từ probe tạm, không có file kết quả | `mining/data/helio-1000-signal/README.md` mục "What moved the score" |
| 5.5 Phân lớp trên snapshot gốc | macro-F1 3 nhãn 0.324, 2 nhãn quan sát được 0.486, accuracy 0.497, 968 dòng test. Lý do thấp: không có lớp disliked | `mining/results/helio-1000/metrics.csv` (section `tree`) |
| 5.6 Phân cụm | K=4, silhouette 0.264, median pairwise ARI 0.526, kích thước 498/167/168/167. **Không qua cổng ARI ≥ 0.8** | `mining/results/helio-1000/metrics.csv` (section `cluster`) |
| 5.7 Xếp hạng | 867 user đủ điều kiện. NDCG@10: popularity 0.0378, content 0.0226, hybrid 0.0379. Precision@10: popularity và hybrid cùng 0.0392. Chỉ 1 user có lịch sử liked trước mốc cắt, nên hybrid gần như trùng popularity | `mining/results/helio-1000/metrics.csv` (section `ranking`) |
| 5.8 Đối chiếu với tiêu chí thành công (Assessment w.r.t. Success Criteria) | Đạt: tree vượt mọi baseline trên bộ signal. Chưa đạt: cổng ARI của K-means; hybrid chưa hơn popularity | Các file ở 5.1–5.7 |
| 5.9 Review of Process, List of Possible Actions | Bài học từ ablation (timestamp và cân bằng lớp quan trọng hơn chọn thuật toán). Việc tiếp theo: dữ liệu người dùng thật; nhãn tương đối theo user (Phương án B) | `docs/rating-label-thresholds.md` mục 3.2 |

### Chương 6. Deployment và diễn giải (KDD bước 9)

| Mục | Viết gì | Bằng chứng trong repo |
| --- | --- | --- |
| 6.1 Deployment Plan | Mô hình offline xuất ra JSON fragment (`tree_fragment.json`, `cluster_fragment.json`); API đọc fragment và chấm điểm user đang đăng nhập; API không import scikit-learn | `README.md`, `mining/week6_baseline_export.py`, `docs/week6-implementation-plan.md` |
| 6.2 Diễn giải | Trích luật cây, độ quan trọng đặc trưng, hồ sơ thể loại của từng cụm | Đầu ra của `mining/week6_baseline_export.py` (cần chạy lại; không có trong git) |
| 6.3 Monitoring and Maintenance Plan | `evidence_status=baseline_not_holdout` cho tới khi có holdout đạt; artifact có checksum; input lỗi thì giữ artifact cũ | `docs/week6-implementation-plan.md` |
| 6.4 Hiệu năng phục vụ | Trung vị 754 ms, tối đa 776 ms cho 8 request hybrid Top-10 (máy local) | `docs/week6-implementation-plan.md` mục "Verification boundary" |

### Chương 7. Threats to validity

CRISP-DM không có mục này riêng. Đặt nó sau Evaluation, hoặc gộp vào Review of Process [S1].

1. **Dữ liệu synthetic.** Các số đo chỉ cho thấy pipeline khôi phục được một tín hiệu đã biết, không phải bằng chứng về người dùng thật (`mining/data/helio-1000-signal/README.md`, mục "Limits").
2. **Tính vòng lặp của bộ signal.** Bộ sinh dùng thể loại để tạo rating, và tree dùng đặc trưng thể loại. Điểm cao một phần do thiết kế bộ sinh.
3. **Đặc trưng watch luôn bằng 0** vì snapshot không có watch event (`mining/data/helio-1000-signal/README.md`).
4. **Một seed.** Kết quả signal dùng seed 42 và noise 0.2 (`mining/results/helio-1000-signal/metrics.json`). Bootstrap CI chỉ phản ánh dao động của tập test, không phản ánh dao động giữa các seed.
5. **Tài liệu lệch với code.** `README.md` mục "Decision Tree" ghi nhãn 0–3/4–6/7–10 và ngưỡng liked ≥ 7; code hiện dùng 4.5 và 8 (`mining/preference_features.py:16-17`, `backend/src/cinemind/recommendations/baseline_features.py:35`). Báo cáo phải dùng số trong code.

## 4. Hình và bảng nên có

| # | Hình / bảng | Nguồn dữ liệu |
| --- | --- | --- |
| H1 | Sơ đồ pipeline KDD: 5 bước → file trong repo | Bảng trong `README.md` mục "Data mining pipeline (KDD)"; `docs/cinemind-system-flow.html` |
| H2 | Biểu đồ cột số rating theo nhãn: snapshot gốc, bộ signal, bộ balanced | `mining/results/helio-1000/metrics.csv`, `mining/results/helio-1000-balanced/metrics.csv`, `mining/results/helio-1000-signal/metrics.json` (`labels`) |
| H3 | Biểu đồ macro-F1 kèm thanh CI 95%: tree, stratified, shuffled, majority; đường ngang tại trần 0.709 | `mining/results/helio-1000-signal/metrics.json`; trần từ `mining/data/helio-1000-signal/README.md` |
| H4 | Biểu đồ bậc thang ablation 0.410 → 0.611 | `mining/data/helio-1000-signal/README.md` |
| H5 | Hình cây quyết định đã cắt tỉa (vài tầng đầu) | `tree_fragment.json` từ `mining/week6_baseline_export.py` (cần chạy lại) |
| B1 | Bảng ngưỡng nhãn và lý do | `docs/rating-label-thresholds.md` mục 3.1 |
| B2 | Bảng F1 theo lớp (tree và baseline) | `mining/results/helio-1000-signal/metrics.json` (`f1_by_class`) |
| B3 | Bảng K-means: K, silhouette, ARI, kích thước cụm, cổng đạt/không | `mining/results/helio-1000/metrics.csv` (section `cluster`); `mining/kmeans.py:153-155` |
| B4 | Bảng Precision/Recall/NDCG @5 và @10 cho popularity, content, hybrid | `mining/results/helio-1000/metrics.csv` (section `ranking`) |
| B5 | Bảng trọng số hybrid | `backend/src/cinemind/recommendations/core.py:14-18` |

## 5. Nguồn

- [S1] Wirth, R., & Hipp, J. (2000). CRISP-DM: Towards a Standard Process Model for Data Mining. Hình 3: "Overview of the CRISP-DM tasks and their outputs". https://www.cs.unibo.it/~danilo.montesi/CBD/Beatriz/10.1.1.198.5133.pdf
- [S2] IBM. *IBM SPSS Modeler CRISP-DM Guide* (bản áp dụng cho SPSS Modeler 18.4 trở đi). https://www.ibm.com/docs/en/SS3RA7_18.6.0/pdf/ModelerCRISPDM.pdf
- [S3] Fayyad, U., Piatetsky-Shapiro, G., & Smyth, P. (1996). From Data Mining to Knowledge Discovery in Databases. *AI Magazine*, 17(3), 37–54. https://doi.org/10.1609/aimag.v17i3.1230 (PDF: https://www.kdnuggets.com/gpspubs/aimag-kdd-overview-1996-Fayyad.pdf)
- [S4] SAS Institute. *Getting Started with SAS Enterprise Miner 13.1*, "What Is SAS Enterprise Miner?". https://support.sas.com/documentation/cdl/en/emgsj/66018/HTML/default/n1fio8qutibtuxn1j7hyo6rqw7bj.htm
- [S5] Microsoft. Azure-TDSP-ProjectTemplate (GitHub, archived). https://github.com/Azure/Azure-TDSP-ProjectTemplate ; Final Model Report: https://github.com/Azure/Azure-TDSP-ProjectTemplate/blob/master/Docs/Model/FinalReport.md
- [S6] Microsoft Learn. The Team Data Science Process lifecycle. https://learn.microsoft.com/azure/architecture/data-science-process/lifecycle
- Bản gốc CRISP-DM 1.0: Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., & Wirth, R. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. CRISP-DM Consortium. Chưa mở được bản PDF (xem mục 6).
- Nguồn về ngưỡng nhãn và đánh giá recommender (Amatriain 2009, Hu 2009, Herlocker 2004, Koren 2008): xem danh sách tham khảo trong `docs/rating-label-thresholds.md`.

## 6. Điều chưa kiểm chứng được

1. **Bản gốc CRISP-DM 1.0 (Chapman và cộng sự, 2000) chưa đọc được.** Các bản sao trả 403 (s2.smu.edu), 404 (the-modeling-agency.com) hoặc bị chặn (web.archive.org). Danh sách task/output lấy từ Wirth & Hipp [S1], đồng tác giả của bản gốc. Danh sách nội dung Final Report lấy từ hướng dẫn của IBM [S2]. Hai nguồn này khớp nhau về 6 pha và tên các báo cáo ở pha Data Understanding.
2. **Nơi công bố của Wirth & Hipp [S1]** (hội nghị, số trang) không có trong file PDF đã đọc.
3. **TDSP trên Microsoft Learn.** Ba URL TDSP (overview, lifecycle, lifecycle-acceptance) đều chuyển hướng sang trang "Plan for AI adoption" của Cloud Adoption Framework khi mở. Tên 5 stage và "exit report" chỉ thấy trong kết quả tìm kiếm, chưa đọc được nội dung trang. Repo template [S5] đã archived (cập nhật cuối 2020-08-10).
4. **SEMMA.** Câu "SEMMA là cách tổ chức công cụ của SAS, không phải phương pháp luận" có trong Wikipedia nhưng không có trong trang SAS đã đọc [S4]. Tài liệu này không dùng câu đó.
5. **Trần 0.709 và các bước ablation 0.424/0.506/0.595** chỉ ghi trong `mining/data/helio-1000-signal/README.md`. `metrics.json` không có các số này, và `mining/evaluate_helio_1000_signal.py` không có hàm tính trần. Muốn trích dẫn chắc chắn thì cần chạy lại để có file kết quả.
6. **IMRaD và hướng dẫn báo cáo riêng cho recommender** chưa tìm được nguồn gốc nên không đưa vào bảng so sánh.
