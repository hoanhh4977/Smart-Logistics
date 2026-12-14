# KHUNG CHUNG XÂY DỰNG DỰ ÁN SMART LOGISTICS

Khung này áp dụng cho các đề tài về vận tải, kho bãi, tồn kho, cảng, nhà ga hàng hóa, logistics đa phương thức và quản lý chuỗi cung ứng. Sinh viên sử dụng cùng cấu trúc bốn chương và cụ thể hóa nội dung theo phạm vi, dữ liệu và cơ chế thông minh của đề tài mình.

Mỗi đồ án cần xác lập một chuỗi nhất quán từ đầu đến cuối:

| Chương | Câu hỏi cần trả lời | Sản phẩm cần có |
|---|---|---|
| 1. Tổng quan và phân tích nghiệp vụ | Hoạt động logistics nào cần cải thiện, vì sao và cải thiện theo tiêu chí nào? | Phạm vi, quy trình hiện tại, quy trình đề xuất, mục tiêu và chỉ số |
| 2. Thiết kế giải thuật và dữ liệu | Hệ thống cần dữ liệu gì, xử lý theo phương pháp nào và tạo kết quả ra sao? | Đặc tả bài toán, thiết kế dữ liệu, phương pháp xử lý, đối chứng và mã giả |
| 3. Lập trình và thực thi | Thiết kế được hiện thực, kiểm thử và chạy lại như thế nào? | Mã nguồn, dữ liệu, ca kiểm thử và hướng dẫn chạy |
| 4. Chạy mô phỏng và đánh giá | Giải pháp đạt mục tiêu đến đâu, trong điều kiện nào và có giới hạn gì? | Kịch bản, demo, số liệu, kết quả so sánh và phân tích giới hạn |

---

## CHƯƠNG 1. TỔNG QUAN VÀ PHÂN TÍCH NGHIỆP VỤ
*Business Analysis*

### 1.1. Bối cảnh, phạm vi và đối tượng nghiên cứu

Xác định hoạt động đang nghiên cứu nằm ở đâu trong quy trình logistics và vì sao hoạt động đó ảnh hưởng đến hiệu quả vận hành. Phạm vi cần đủ cụ thể để có thể thiết kế, lập trình và đánh giá trong thời gian thực hiện đồ án.

Trình bày các nội dung sau:

- **Ranh giới quy trình.** Xác định điều kiện bắt đầu, điều kiện kết thúc và phần nghiệp vụ mà nhóm triển khai.
- **Đối tượng và tài nguyên.** Nêu các thực thể được theo dõi hoặc xử lý, các nguồn lực có giới hạn và quan hệ giữa chúng.
- **Các bên tham gia.** Xác định ai tạo dữ liệu, ai thực hiện công việc, ai có quyền ra quyết định và ai sử dụng kết quả.
- **Điều kiện vận hành.** Nêu quy mô, khoảng thời gian, nguồn dữ liệu khả dụng và các giả định ảnh hưởng đến giải pháp.

Phân biệt trong báo cáo các thông tin có căn cứ khảo sát, các thông tin lấy từ nguồn dữ liệu và các giả định do nhóm đặt ra.

### 1.2. Quy trình hiện tại và vấn đề nghiệp vụ

Mô tả quy trình hiện tại (AS-IS) theo trình tự công việc. Ở mỗi bước quan trọng, chỉ rõ ai thực hiện, dựa vào dữ liệu nào, áp dụng quy tắc gì và tạo đầu ra nào. Ghi nhận các bước đã được hỗ trợ bằng phần mềm hoặc tự động hóa nếu có.

Từ quy trình này, xác định:

- Vấn đề xuất hiện ở bước nào và trong điều kiện nào.
- Có bằng chứng gì cho thấy vấn đề ảnh hưởng đến vận hành.
- Nguyên nhân nào đã có căn cứ và giả thuyết nào cần kiểm chứng thêm.
- Phần nào của vấn đề có thể xử lý trong phạm vi đồ án.
- Quy trình, quy tắc hoặc phương pháp hiện hành nào có thể dùng làm cơ sở so sánh.

Nếu đề tài sử dụng bối cảnh giả lập, hãy phát biểu quy trình hiện tại dưới dạng các quy tắc đủ rõ để triển khai lại trong thực nghiệm.

### 1.3. Giải pháp đề xuất và cơ chế Smart Logistics

Mô tả dữ liệu nào được sử dụng, khi nào hệ thống xử lý, đầu ra được tạo bằng cách nào và đầu ra làm thay đổi công việc nào. Nhóm xác định ít nhất một trụ cột trọng tâm và triển khai đủ sâu để có thể kiểm chứng. Với đề tài kết hợp nhiều trụ cột, làm rõ đầu ra của thành phần này được thành phần kế tiếp sử dụng ra sao.

| Trụ cột | Nội dung cần xác định trong phân tích nghiệp vụ | Bằng chứng cần thu được khi đánh giá |
|---|---|---|
| Dữ liệu thời gian thực | Sự kiện cần tiếp nhận, trạng thái cần cập nhật, người sử dụng thông tin và thời hạn phản hồi | Dấu thời gian, trạng thái trước và sau sự kiện, độ trễ theo phạm vi đo đã công bố |
| Tự động hóa | Điều kiện kích hoạt, quy tắc thực hiện, hành động, quyền phê duyệt và ngoại lệ | Kết quả thực thi đúng quy tắc, cách xử lý khi điều kiện không thỏa hoặc dữ liệu có lỗi |
| Tối ưu hóa động | Quyết định cần cập nhật, mục tiêu, ràng buộc và điều kiện lập lại phương án | Phương án khả thi trước và sau biến động, thay đổi của chỉ số mục tiêu và mức xáo trộn nếu có |
| Dự báo dựa trên AI | Đại lượng cần dự báo, thời điểm dự báo, dữ liệu khả dụng và cách sử dụng kết quả | Chất lượng dự báo so với đối chứng. Nếu có tích hợp ra quyết định, đánh giá thêm tác động đến vận hành |

### 1.4. Mô hình luồng nghiệp vụ

Trình bày luồng AS-IS và TO-BE bằng BPMN, flowchart hoặc bảng quy trình cho phần đơn giản. Sơ đồ TO-BE cần làm rõ những bước sau, tùy theo đề tài:

- Tiếp nhận yêu cầu, sự kiện hoặc tín hiệu kích hoạt theo lịch.
- Đọc và kiểm tra dữ liệu, trạng thái nghiệp vụ.
- Xử lý để tạo thông tin, dự báo, cảnh báo hoặc phương án.
- Phê duyệt, thực thi hoặc bàn giao kết quả.
- Cập nhật trạng thái và ghi nhận kết quả xử lý.
- Chuyển sang nhánh ngoại lệ khi dữ liệu thiếu, điều kiện nghiệp vụ chưa thỏa hoặc hệ thống không tạo được đầu ra hợp lệ.

Sơ đồ nghiệp vụ phải cho người đọc xác định được trách nhiệm của từng tác nhân và thời điểm bàn giao. Các phép tính và bước xử lý chi tiết sẽ được mô tả ở Chương 2.

### 1.5. Mục tiêu, chỉ số và tiêu chí chấp nhận

Xác định mục tiêu theo ba lớp:

- **Mục tiêu nghiệp vụ.** Kết quả vận hành nào cần cải thiện và ai hưởng lợi?
- **Mục tiêu chức năng.** Chương trình phải tạo được những đầu ra hoặc thực hiện được những hành động nào?
- **Tiêu chí chấp nhận.** Điều kiện nào phải thỏa để một lần xử lý hoặc một phương án được xem là hợp lệ?

Với mỗi chỉ số, ghi rõ ý nghĩa, công thức hoặc quy ước đo, đơn vị, đối tượng đo và chiều cải thiện. Chọn chỉ số chính gắn trực tiếp với vấn đề. Chọn thêm chỉ số phụ khi cần giải thích sự đánh đổi giữa chất lượng dịch vụ, thời gian, chi phí, mức sử dụng tài nguyên hoặc tính ổn định của quy trình.

> **Đầu ra Chương 1:** Bài toán có phạm vi, quy trình, mục tiêu và tiêu chí đánh giá xác định được.

---

## CHƯƠNG 2. THIẾT KẾ GIẢI THUẬT VÀ DỮ LIỆU
*Algorithm and Data Design*

### 2.1. Phát biểu bài toán có thể lập trình

Chuyển yêu cầu nghiệp vụ thành một đặc tả xử lý. Tùy loại đề tài, xác định đối tượng cần dự báo, theo dõi, phân loại, cảnh báo, lập kế hoạch hoặc điều khiển.

| Thành phần | Nội dung cần đặc tả |
|---|---|
| Đầu vào | Dữ liệu cần có để bắt đầu xử lý và điều kiện hợp lệ của dữ liệu |
| Trạng thái | Thông tin mô tả tình trạng hiện tại của các đối tượng và tài nguyên, nếu phương pháp phụ thuộc vào trạng thái |
| Điều kiện kích hoạt | Thời điểm, sự kiện hoặc yêu cầu làm phát sinh xử lý |
| Đầu ra | Thông tin, phương án, cảnh báo, quyết định hoặc hành động mà hệ thống phải trả |
| Mục tiêu và tiêu chí | Đại lượng cần dự báo, tiêu chí xếp hạng, chất lượng cần đạt hoặc điều kiện kích hoạt hành động |
| Ràng buộc | Giới hạn bắt buộc về nguồn lực, thời gian, thứ tự, trạng thái hoặc quy tắc nghiệp vụ |
| Ngoại lệ | Tình huống chưa đủ dữ liệu, không đủ điều kiện thực hiện hoặc không tìm được kết quả khả thi |

Với đề tài tối ưu, phân biệt ràng buộc bắt buộc và tiêu chí dùng để lựa chọn giữa các phương án khả thi. Với đề tài dự báo, ghi rõ biến đích và khoảng thời gian dự báo. Với hệ thống xử lý theo sự kiện, xác định cách một sự kiện làm thay đổi trạng thái và tạo hệ quả nghiệp vụ.

### 2.2. Thiết kế dữ liệu

Lập từ điển dữ liệu cho các trường dùng trong phân tích, xử lý và đánh giá. Mỗi trường cần có thông tin phù hợp về tên, ý nghĩa nghiệp vụ, kiểu dữ liệu, đơn vị, nguồn, miền giá trị, thời điểm khả dụng và cách xử lý khi thiếu hoặc sai.

Làm rõ những điểm ảnh hưởng đến tính đúng của chương trình:

- Cách định danh đối tượng và liên kết dữ liệu từ nhiều nguồn.
- Cách chuẩn hóa đơn vị, thời gian và trạng thái.
- Điều kiện để coi một bản ghi hoặc sự kiện là hợp lệ.
- Cách xử lý giá trị thiếu, bản ghi trùng và thông tin mâu thuẫn.
- Dữ liệu nào hệ thống thực sự biết tại thời điểm tạo đầu ra.
- Cấu trúc đầu ra và thông tin cần lưu để truy vết kết quả.

Sinh viên nên trình bày một cấu trúc đầu vào và một cấu trúc đầu ra của chính đề tài mình, đồng thời giải thích các trường trực tiếp chi phối logic xử lý.

### 2.3. Lựa chọn và thiết kế phương pháp xử lý

Giải thích phương pháp được chọn từ các đặc điểm của bài toán. Phương pháp có thể là quy tắc nghiệp vụ, xử lý sự kiện, phương pháp thống kê, mô hình học máy, giải thuật tối ưu hoặc tổ hợp nhiều thành phần.

Phần trình bày cần làm rõ:

- **Lý do lựa chọn.** Phương pháp phù hợp thế nào với mục tiêu, dữ liệu, quy mô và ràng buộc?
- **Cơ chế hoạt động.** Dữ liệu đi qua những bước nào và mỗi bước đóng góp gì vào đầu ra?
- **Thiết lập tham số.** Tham số hoặc ngưỡng nào ảnh hưởng đến kết quả? Nhóm chọn chúng theo nguyên tắc nào?
- **Kiểm tra kết quả.** Hệ thống xác định đầu ra hợp lệ, khả thi hoặc đủ điều kiện thực thi bằng cách nào?
- **Xử lý ngoại lệ.** Hệ thống trả trạng thái gì và cập nhật những dữ liệu nào khi không thể xử lý bình thường?

Nếu dùng thư viện, dịch vụ hoặc mô hình có sẵn, nhóm cần giải thích cách chuyển yêu cầu nghiệp vụ thành đầu vào, cấu hình, quy tắc hoặc ràng buộc của công cụ, và cách chuyển đầu ra của công cụ về kết quả nghiệp vụ.

### 2.4. Thiết kế phương án đối chứng

Chọn cơ sở đánh giá phù hợp với tuyên bố của đề tài. Đối chứng có thể là quy trình hiện tại đã được mô hình hóa, một quy tắc vận hành đơn giản, một phương pháp chuẩn hoặc một cấu hình của hệ thống trước khi bổ sung cơ chế đề xuất.

| Câu hỏi đánh giá | Cơ sở so sánh phù hợp |
|---|---|
| Quy trình vận hành có cải thiện không? | Quy trình hiện hành hoặc chính sách vận hành đối chứng |
| Chất lượng dự báo có cải thiện không? | Phương pháp dự báo cơ sở phù hợp với dữ liệu |
| Phương án có tốt hơn về mục tiêu và vẫn khả thi không? | Quy tắc hoặc giải thuật cơ sở cùng chịu các ràng buộc nghiệp vụ |
| Hệ thống có đáp ứng yêu cầu về xử lý sự kiện hay tự động hóa không? | Tiêu chí chấp nhận và các ca thử. Nếu tuyên bố cải thiện hiệu suất, cần thêm đối chứng vận hành |
| Một thành phần cụ thể đóng góp bao nhiêu? | Hai cấu hình có cùng điều kiện thử nghiệm và khác nhau ở thành phần cần đánh giá |

Mô tả quy tắc của đối chứng đủ rõ để chạy lại. Chốt trước những điều kiện phải giữ giống nhau, đặc biệt là dữ liệu đầu vào, tài nguyên và thông tin khả dụng tại thời điểm xử lý.

### 2.5. Mã giả và logic xử lý

Viết mã giả cho luồng chính và các bước trực tiếp tạo nên cơ chế thông minh. Mã giả cần thể hiện đủ các nội dung phù hợp:

- Tiếp nhận và kiểm tra đầu vào.
- Khởi tạo hoặc đọc trạng thái cần thiết.
- Thực hiện quy tắc, dự báo, tìm kiếm hoặc tính toán.
- Kiểm tra đầu ra theo yêu cầu nghiệp vụ.
- Cập nhật trạng thái, ghi nhật ký và trả kết quả.
- Trả trạng thái tương ứng khi gặp ngoại lệ.

Mỗi bước quan trọng phải có thể nối với một yêu cầu ở Chương 1 và một hàm hoặc mô-đun sẽ hiện thực ở Chương 3. Nhóm nên xây dựng một ca nhỏ xác định trước kết quả mong đợi để kiểm tra lại logic trước khi triển khai toàn bộ chương trình.

> **Đầu ra Chương 2:** Bài toán đã được đặc tả đủ để lập trình, gồm cấu trúc dữ liệu, phương pháp, đối chứng, mã giả và quy tắc xử lý ngoại lệ.

---

## CHƯƠNG 3. LẬP TRÌNH VÀ THỰC THI
*Coding and Implementation*

### 3.1. Công nghệ và môi trường thực thi

Nêu ngôn ngữ, thư viện, công cụ và vai trò của từng thành phần trong chương trình. Lựa chọn công nghệ dựa trên yêu cầu xử lý, đặc điểm dữ liệu và cách trình diễn. Đồ án có thể chạy bằng dòng lệnh, notebook, API hoặc giao diện tương tác, miễn là thể hiện được luồng xử lý và xuất kết quả để kiểm chứng.

### 3.2. Cấu trúc chương trình

Mô tả cách tổ chức những phần mà đề tài thực sự sử dụng:

| Trách nhiệm | Nội dung cần mô tả |
|---|---|
| Tiếp nhận dữ liệu | Nguồn đầu vào, cách đọc và kiểm tra dữ liệu |
| Quản lý trạng thái | Dữ liệu nào được lưu, khi nào được cập nhật và cách truy vết |
| Xử lý cốt lõi | Vị trí hiện thực mô hình, giải thuật hoặc quy tắc nghiệp vụ |
| Điều phối thực thi | Trình tự gọi các thành phần và cách xử lý ngoại lệ |
| Xuất kết quả | Định dạng đầu ra, thông tin giải thích và nhật ký |
| Thực nghiệm | Cách chọn cấu hình, chạy các phương án và tính chỉ số |

Chỉ rõ điểm vào của chương trình và tuyến xử lý từ dữ liệu đến đầu ra. Mức độ chia mô-đun nên tương xứng với quy mô đề tài.

### 3.3. Hiện thực các hàm cốt lõi

Trích và giải thích các đoạn mã quyết định chất lượng đầu ra hoặc thể hiện đặc trưng Smart Logistics. Với mỗi hàm hoặc mô-đun cốt lõi, nêu:

- Trách nhiệm và thời điểm được gọi.
- Đầu vào, đầu ra và điều kiện hợp lệ.
- Quy tắc hoặc bước mã giả được hiện thực.
- Trạng thái thay đổi sau khi thực thi, nếu có.
- Cách trả kết quả khi đầu vào lỗi hoặc khi đầu vào hợp lệ nhưng không thể thực hiện yêu cầu.

Ưu tiên giải thích vì sao chương trình tạo ra kết quả đó, nhất là cách kiểm tra ràng buộc, lựa chọn hành động, xác định ngưỡng hoặc chuyển sang nhánh ngoại lệ.

### 3.4. Chuẩn bị dữ liệu thực nghiệm

Ghi rõ nguồn, phạm vi, cách chọn và cách chuẩn bị dữ liệu theo từng trường hợp.

- **Dữ liệu thực hoặc công khai.** Mô tả nguồn, đơn vị quan sát, thời gian thu thập, phạm vi sử dụng, mức độ đầy đủ và các bước xử lý chất lượng dữ liệu.
- **Dữ liệu giả lập.** Mô tả quy luật sinh, tham số, giới hạn và quan hệ giữa các biến. Lưu cấu hình và seed nếu có yếu tố ngẫu nhiên để có thể tái lập lần chạy.
- **Dữ liệu dùng cho học máy.** Tách dữ liệu trước các bước tiền xử lý cần học tham số. Với dự báo theo thời gian, tổ chức các tập dữ liệu theo trình tự thời gian phù hợp. Giữ tập kiểm tra cho đánh giá cấu hình đã chốt.
- **Dữ liệu dùng cho xử lý động.** Cung cấp thời điểm sự kiện và thứ tự phát lại. Mỗi quyết định chỉ sử dụng thông tin đã khả dụng tại thời điểm xử lý.

### 3.5. Kiểm thử và hướng dẫn tái lập

Lập bảng kiểm thử theo cấu trúc:

| Mã ca thử | Yêu cầu hoặc quy tắc được kiểm tra | Đầu vào và trạng thái ban đầu | Kết quả mong đợi | Kết quả thực tế | Trạng thái |
|---|---|---|---|---|---|
| | | | | | |

Các ca kiểm thử bao phủ luồng thông thường, trường hợp biên và ngoại lệ quan trọng. Kiểm tra cả kết quả trả về và trạng thái sau xử lý đối với các thao tác cập nhật dữ liệu. Với lỗi hoặc giới hạn còn tồn tại, ghi điều kiện xuất hiện và ảnh hưởng đến các lần chạy ở Chương 4.

Cung cấp README ghi cách cài đặt, cách chuẩn bị dữ liệu, cách chạy phương án đề xuất và đối chứng, cách thực hiện ca kiểm thử, tham số cần cung cấp và vị trí kết quả. Người chấm cần có thể chạy lại ít nhất một ca kiểm thử và một kịch bản đánh giá bằng tài liệu này.

> **Đầu ra Chương 3:** Chương trình thực thi được, bộ dữ liệu hoặc công cụ sinh dữ liệu, kết quả kiểm thử và hướng dẫn chạy lại.

---

## CHƯƠNG 4. CHẠY MÔ PHỎNG VÀ ĐÁNH GIÁ
*Demo and Evaluation*

### 4.1. Thiết kế kịch bản đánh giá

Tổ chức kịch bản theo những điều kiện có ý nghĩa với đề tài. Các nhóm kịch bản có thể gồm điều kiện vận hành cơ sở, điều kiện áp lực cao, biến động trong vận hành và ngoại lệ nghiệp vụ hoặc dữ liệu. Lựa chọn kịch bản theo mục tiêu của đề tài và lý giải điều mỗi kịch bản cần kiểm chứng.

Với mỗi kịch bản, ghi rõ:

- Câu hỏi thực nghiệm cần trả lời.
- Dữ liệu, cấu hình, quy mô và trạng thái ban đầu.
- Yếu tố thay đổi và các điều kiện được giữ cố định.
- Phương án được chạy, chỉ số cần đo và điều kiện chấp nhận.
- Số lần chạy và cách tổng hợp nếu kết quả có yếu tố ngẫu nhiên.

Dùng cùng dữ liệu và điều kiện so sánh cho các phương án. Với hệ thống xử lý theo thời gian, bảo đảm các phương án nhận thông tin theo cùng quy tắc khả dụng tại từng thời điểm.

### 4.2. Trình diễn chương trình

Demo cần cho người xem theo dõi được một lần xử lý từ đầu vào đến khi kết quả được sử dụng hoặc ghi nhận.

- Trình bày đầu vào, điều kiện kích hoạt và trạng thái ban đầu.
- Chạy chương trình theo kịch bản đã khai báo.
- Hiển thị kết quả và thông tin trung gian cần thiết để giải thích quyết định.
- Kiểm tra đầu ra theo quy tắc nghiệp vụ hoặc tiêu chí chấp nhận.
- Trình diễn một ngoại lệ quan trọng và trạng thái hệ thống sau khi xử lý.

Nhóm có thể dùng bảng, biểu đồ, nhật ký, bản đồ hoặc giao diện tùy đặc điểm kết quả. Mỗi hình trình bày phải giúp người đọc kiểm tra một nội dung cụ thể.

### 4.3. Báo cáo kết quả định lượng

Trình bày kết quả theo từng kịch bản và chỉ số. Bảng kết quả nên cho thấy giá trị của phương án đối chứng, giá trị của giải pháp đề xuất và mức chênh lệch, nếu có đối chứng.

| Kịch bản | Chỉ số và đơn vị | Đối chứng hoặc tiêu chí chấp nhận | Kết quả giải pháp | Chênh lệch hoặc mức đạt |
|---|---|---|---|---|
| | | | | |

Giữ nhất quán cách tính, mẫu số và phạm vi đo. Báo cáo cả các trường hợp chưa được xử lý, thất bại hoặc bị loại nếu chúng có thể ảnh hưởng đến kết luận. Với nhiều lần chạy, trình bày mức dao động khi kết quả có sự khác biệt đáng kể giữa các lần.

Phân biệt chỉ số kỹ thuật và chỉ số vận hành. Chỉ số kỹ thuật cho biết chất lượng xử lý của chương trình hoặc mô hình. Chỉ số vận hành cho biết tác động đến quy trình logistics trong phạm vi nhóm đã mô phỏng, quan sát hoặc thử nghiệm. Mỗi kết luận cần tương ứng với loại bằng chứng đã thu thập.

### 4.4. Phân tích kết quả và giới hạn

Liên hệ các kết quả quan trọng với mục tiêu ở Chương 1 và lựa chọn thiết kế ở Chương 2. Trả lời các câu hỏi sau:

- Đầu ra có hợp lệ theo các quy tắc và ràng buộc đã công bố không?
- Mục tiêu nào đạt, mục tiêu nào chưa đạt và bằng chứng nằm ở đâu?
- Giải pháp có hiệu quả trong điều kiện nào? Yếu tố nào có thể giải thích kết quả?
- Chất lượng thay đổi thế nào khi dữ liệu, quy mô hoặc điều kiện vận hành thay đổi?
- Có sự đánh đổi nào giữa các chỉ số? Sự đánh đổi đó có phù hợp với mục tiêu nghiệp vụ không?
- Giả định, chất lượng dữ liệu hoặc thiết kế thực nghiệm giới hạn kết luận ở phạm vi nào?

> **Đầu ra Chương 4:** Demo chạy được, kết quả có thể đối chiếu, phân tích hiệu quả và các giới hạn được ghi nhận rõ.

---

## KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

Tổng kết ngắn gọn bài toán đã giải quyết, sản phẩm đã xây dựng, kết quả đã kiểm chứng và phạm vi áp dụng của kết quả. Phạm vi kết luận cần phù hợp với điều kiện đánh giá. Kết quả mô phỏng hỗ trợ kết luận trong các điều kiện đã mô phỏng. Kết quả từ dữ liệu lịch sử và triển khai thực tế cần được mô tả theo phạm vi quan sát tương ứng.

Chọn hướng phát triển từ một giới hạn cụ thể đã phát hiện. Trình bày cần thay đổi gì, vì sao thay đổi đó có ích và dùng phép đo nào để xác nhận cải thiện.

---

## MINH CHỨNG NỘP TRÊN COURSES

| Hạng mục | Minh chứng cần nộp |
|---|---|
| Slide, Tiểu luận | Bốn chương, kết luận, sơ đồ nghiệp vụ, đặc tả, mã giả và bảng kết quả |
| Mã nguồn | Chương trình có điểm vào rõ, thực thi được logic cốt lõi và xuất đầu ra |
| Dữ liệu | Dữ liệu có thể chia sẻ hoặc công cụ sinh dữ liệu, kèm thông tin nguồn và quy tắc chuẩn bị |
| Kiểm thử | Ca kiểm thử, kết quả mong đợi và kết quả thực tế |
| Thực nghiệm | Kịch bản, cấu hình, kết quả chạy, chỉ số và cơ sở so sánh |
