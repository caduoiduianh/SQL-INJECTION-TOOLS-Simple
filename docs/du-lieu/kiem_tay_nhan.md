# Kiểm tra thủ công nhãn theo nguồn

## Kiểm tay ngày 28/12/2026 · PR #44

Long đã gán đủ **150/150 mẫu** trước khi đối chiếu với nhãn nguồn. Có 51 mẫu
được đánh dấu có dấu hiệu SQLi và 99 mẫu không thấy dấu hiệu SQLi. Cả 150 ID
đều khác nhau và nội dung khớp dữ liệu đã kiểm mã băm.

| Nguồn | Tập | Nhãn nguồn | Số mẫu | Long chọn 1 | Long chọn 0 | Bất đồng | Cận trên 95% |
|---|---|---:|---:|---:|---:|---:|---:|
| CSIC 2010 | other_attack | −1 | 50 | 1 | 49 | 1/50 (2%) | 9,14% |
| HttpParams | val | 1 | 50 | 50 | 0 | 0/50 (0%) | 5,82% |
| HttpParams | val | 0 | 50 | 0 | 50 | 0/50 (0%) | 5,82% |

**Mẫu 119** (ID `517decc4ff761cf6b9601fd007fbdc34e5d9b5ac`).
Long chọn 1. Trong phép kiểm này, nhãn −1 của CSIC được quy về 0. Ở trường
`provincia`, điều kiện so sánh đứng ngay sau tên tỉnh, không có dấu ngăn cách
hay dấu đóng chuỗi. Nhóm giữ nhãn nguồn cho mẫu 119 (`provincia=GuadalajaraAND 1=1`): giá trị không đóng chuỗi nên không đổi cấu trúc truy vấn.

Cận trên một phía 95% theo Clopper–Pearson áp dụng cho tỷ lệ bất đồng của
từng nhóm. Một bất đồng chưa đủ xác nhận luật bỏ sót SQLi. Không thấy bất đồng
trong 50 mẫu cũng chưa chứng minh cả nhóm đều đúng. Các nhóm được lấy mẫu
với số lượng bằng nhau nên không suy rộng tỷ lệ gộp cho toàn bộ dữ liệu.

[Cách lấy mẫu và đối chiếu](../../results/kiem_nhan_f09997a.md). Các lần rà dưới đây dùng dữ liệu lịch sử.

### Bổ sung rà SR-BH trên split frozen (22/12/2026)

Đã rà 50 mẫu nhãn 1 và 50 mẫu nhãn 0 lấy không hoàn lại từ `test` của manifest PR #33; seed lần lượt `20261222:srbh:1` và `20261222:srbh:0`. Trong nhóm nhãn 1, hai mẫu chỉ có dấu hiệu ShellShock, không có SQLi, cần chuyển sang nhãn không phải SQLi: `2bc0449086aa75d15e2c20e190b34789e425eb78`, `d948cac5625a8880b2c56cda40a885b6bd77b773`. Một số mẫu chỉ có `NULL`, ngoặc hoặc dấu chấm phẩy đơn lẻ được đánh dấu cần xem lại nhưng chưa tính là lỗi. Trong nhóm nhãn 0, năm mẫu có payload dạng `sleep(15)` trong path đáng xem lại: `37fc5fb936631964fe3ec9e13d1f117082622cc0`, `d9dddd1f52c22a75110ea25c9c744ee13bfde984`, `b605c33065558316c92fb4487fcc80090e3dd967`, `b563774782a9cde895795ac3ec959455333a4b00`, `5570f7b5b05fb198ec8a6681caf75362891997f4`. Chưa kết luận các mẫu này sai vì cần áp dụng thống nhất định nghĩa probe/query context.

Lượt rà này chưa thay thế toàn bộ yêu cầu #5: chưa có bản frozen `other_attack` để lấy mẫu 50 CSIC ngoài SQLi, và các kết quả cũ bên dưới thuộc build trước PR #33. Không dùng những tỉ lệ cũ để báo cáo như kết quả của split frozen mới.

Ngày rà: 18/12/2026  
Nhánh: `long/r1-project-setup`, tạo từ `main` sau merge `feat/du-lieu-sqlidata`.  
Quy tắc: [`quy_tac_gan_nhan.md`](quy_tac_gan_nhan.md), đã chốt theo issue #4 ngày 21/12/2026.

## Kết quả

| Nguồn | Nhãn 1 đã rà | Nghi sai nhãn 1 | Nhãn 0 đã rà | Nghi sai nhãn 0 | Tỉ lệ sai trong mẫu |
|---|---:|---:|---:|---:|---:|
| csic2010 | 50/50 | 0 | 50/50 | 0 | 0/100 (0%) |
| srbh2020 (split `test`, 22/12) | 50/50 | 2 (ShellShock, không phải SQLi) | 50/50 | 5 cần xem lại (`sleep(15)` trong path) | 2/100 sai, 5/100 chưa kết luận |
| httpparams | 50/50 | 0 | 50/50 | 0 | 0/100 (0%) |
| hardneg | N/A (nguồn chỉ sinh nhãn 0) | N/A | 50/50 | 0 | 0/50 (0%) |
| sqli_aug | 50/50 | 0 (1 mẫu nghi ban đầu được xác nhận đúng nhãn) | N/A (nguồn chỉ sinh nhãn 1) | N/A | 0/50 sai; 1/50 đã rà lại (2%) |

Trong 50 mẫu nhãn 1 của `csic2010`, các giá trị có payload dò tìm hoặc cú pháp đổi cấu trúc, như đóng chuỗi rồi thêm điều kiện SQL, lệnh, comment hoặc `waitfor`. 50 mẫu nhãn 0 là request đăng nhập/đăng ký/giỏ hàng bình thường; dấu nháy trong tên/địa danh không bị tính là SQLi. Không thấy mẫu nghi sai.

Trong 50 mẫu nhãn 1 của `httpparams`, payload đều có dấu hiệu đổi cấu trúc khi nối vào truy vấn, như đóng chuỗi rồi thêm `UNION SELECT`, điều kiện `OR`, comment hoặc biểu thức SQL thời gian. Trong 50 mẫu nhãn 0, các giá trị là tên, địa chỉ/email, chuỗi định danh hoặc số thông thường; không thấy dấu hiệu đổi cấu trúc. Không thấy mẫu nghi sai.

`hardneg` chỉ sinh request lành tính (nhãn 0), còn `sqli_aug` chỉ sinh payload SQLi (nhãn 1), nên lấy 50 mẫu của lớp hiện hữu cho mỗi nguồn. Trong mẫu `sqli_aug`, ID `01e414c43e006563bf2b3893d1aec86968a62f7f` có cookie `keyword=2026%60` (giải mã thành `2026\``), thuộc nhóm `aug:dau_nhay_sau_so`. Theo quyết định trong #4 ngày 21/12, backtick sau số được tính là SQLi dò tìm (`subtype=probe`) vì làm biểu thức số lỗi cú pháp. Mẫu này **đúng nhãn**; nghi ngờ ban đầu đã được giải quyết, nên không tính là lỗi.

Đây là rà thủ công một người theo quy tắc hiện có, không chạy payload lên DB. Kết quả 0% chỉ mô tả mẫu ngẫu nhiên này, không chứng minh toàn bộ nguồn không có nhãn sai. Nguồn `httpparams` trong bản dữ liệu này là v0 (khuôn tự sinh từ HttpParamsDataset), không phải đánh giá request HTTP thực tế.

## Dữ liệu và cách lấy mẫu

Workspace ban đầu không có dữ liệu trong `data/processed/`. Bản copy `sandbox/R1` có processed v0 của `httpparams`: 19.304 nhãn 0, 10.576 nhãn 1, 880 nhãn -1. Từ CSIC raw đã có trong bản copy và các adapter sinh mẫu trong `src/sqlidata`, mình dựng thêm `data/processed/` với `csic2010`, `hardneg`, `sqli_aug` (các file chỉ local, không commit). Sau dedup, bộ mới có `csic2010` 14.137 nhãn 0 / 1.488 nhãn 1, `hardneg` 4.640 nhãn 0, `sqli_aug` 1.820 nhãn 1. Không có file raw SR-BH hoặc HttpParams CSV để dựng bản đồng nhất; fixture trong tests không được tính là dữ liệu nguồn.

Chọn ngẫu nhiên không hoàn lại từ JSONL processed. `httpparams`: Python `random.Random(20261218)`, rút nhãn 1 rồi nhãn 0. `csic2010`, `hardneg`, `sqli_aug`: seed riêng `20261218:<source>:<label>`. File mẫu sau rà đã xóa. Danh sách ID của httpparams nằm dưới đây; mẫu nghi sai sqli_aug được định danh ở phần kết quả.

**httpparams, nhãn 1:**

`058946e3ae5e2734d07b999cfa3d3e9e4197e379`, `058eab6d6afee5122dc8f5a7a667c79a6db35a1b`, `07fc8fb51b59ec2059de8050ab3c0c0062bee835`, `09747b6c591b52da369e176c3f4412eba97beb30`, `0d2245cf51231da9ba16c139897229caacb08aa7`, `164b45508c38aa77808181543162e625ac8c02e7`, `174f56fb89b53e8865a811f247130f1d60bd5304`, `1c8717b8058c4922ad2ed34c212f215b952eb500`, `1d46fe1b22001d09271d99d0d8ffe0e82ff63857`, `20c9740555462264653843f3c85220fa02393edd`, `23372ff5f73ef9b30cc725698aea35b7dfb1fa04`, `2db5b7b32a0e92d45e9007cc4da31540a618dbd7`, `2e6077ca1d81e771c99d2f22ac80379f512ec5f2`, `2ecc8e626ff56cb1e00735c434177a11e12c8822`, `3343a35b533287483b5b2afb593cfabf60e82ed5`, `446fde0358f660a7fb0541f2cf4e4e674dc668be`, `4f282ac5007864d661a2cb53e9d74bff1a106ebe`, `50c4f64e689b415a43c96f28492e709c8e72abe6`, `54f8e89255b5161b45399110799eb5b5d36f7707`, `5995f789be462761cc196459539f7a0554a4906c`, `5e7cf299affaf52080facf3dae80f830d202b4ef`, `60e21d893833d2178a7281320ed7738766fe9051`, `6397fb3dbf2966d584696f9dc9004e4ef74236a9`, `6590f9e357873bf9b9da7e25ae3fd058d68719f1`, `66dc139421bc45b12cb6d35204f71c5b66f204e8`, `6e6a0a7d20d1f1680060f826a073ce147d3a6cf4`, `6fc66a528eb4f1ad911b74e8550d0b4cffe59afb`, `72444dced6148fa0d3b8ea358b46032aa924e5bd`, `77a1085c30fded53e21295ec1dc4e50933c17ad6`, `7892d26fa51e724f3b18ece273b2c6e1b0cbca53`, `7b72316556f398f9bd3ba80e3ed92af24c611458`, `8a0d1b4c7d41af17de0285259f18528aaa03dc9d`, `90c611f7392a6476cd7f16b2293e18ba05f561f1`, `9700e575116d2d7a27cf6f43147dbfd0aceeaac3`, `9d0dc25bd697a4c51bcbd2efa12c1c0de93e901d`, `9fd8931cdbe0bbbdbf5d30c65cb3f969009fc48d`, `a079867db81025e9d37504c4bb534a0aa2ddc2aa`, `a5b9c13cb6d46e77d497379aae959ac8d6696cea`, `a7849b8c963d12f0eda9bfd39ce0fb68d7173337`, `a9b962db6c0a5b4c3c5a706e7718f21903d58c5c`, `b1024ba2e016deb0799c0eaeff83319ac103e64d`, `b46343c57579cb7332d03a0aba18726f134bcc86`, `b4bbefa7d4058043e3d71e1d6d730b2063617c32`, `b9c2bd88e274c180f7aa1e9754a529d6f8667898`, `cf66d70f837c457f6c58147b0c3f1c8f2d2ee2ed`, `dad7c355cf58ea06e73994bcb0c108ff3e014876`, `dd6cff1f14f1ac4cf350f5969da333a45b36d4f3`, `e7b76a27b8ceaaad1e63033cd4432d97c1e209ac`, `e9f9d028466e18d0aee3d874b7ba5a04f024616e`, `fb7fa0e04171cc30f9fe0f782892103719daabf7`.

**httpparams, nhãn 0:**

`054e9080f193ed7a46185e9d158b36e73c590d41`, `055faaeb514dcef63166122302b6a2cb31264be6`, `0cc8b0c87da088289a69ac946994ffcfb39ad4db`, `0ef126144b11c215e9d168cf52d89ab6ff45017d`, `0fd5ff7f3a25ea0375cc64d11454852d3ff9256f`, `1572459c83356293cc0e8fe67d7cb5f1441f1d27`, `254cbce6d3094efb90b9a1f640db8abcff0e8ad6`, `261fe0f93327e4272dd37f57d59278c91a21b451`, `2823e9d22be17942c6c414d932012c4ae3e978bd`, `2fa92b71141cfe25f3f12f700fcc42c922d30cf0`, `3eee7e46a3df38b918b5caa35d07f52418b65174`, `4e7ed26f64e9f8a0bf878445e70a877597189e0d`, `50eec7a915e87230ec78a852359a4c9e412c1c72`, `560c239819ffec76d65d8e18009f6914cd1ded1c`, `5b3f7ff2b2eb18258e7fe05aa51990f59362238e`, `5ce98b31aa39852a74f1ed8ea56a59c442f345c7`, `60639aefccb02fe0d591ba31671224bfb2794c65`, `6112134bd7633004ba774d3e57efad5fdffd3f0a`, `62a057391f1a098656be54ff08ab4fd0308f30ad`, `62fb06ec0ada78cf685df4fa92674c82e673f56b`, `65a129b781fb6700e759719b8b441292940367ec`, `66aed5be8df95c423bc065772c498407c5f66325`, `765a18b3be1fc315be021969c720ebcbae3ef9dd`, `76f90ce954098bd07feac6d41eaf6f558e5f72b0`, `7e5aed74b3b83e341a80120dc334d27baa10cc44`, `870a5c807289879ca8f26063a22661830f4644a2`, `9695852647c1fadb09b637736664646eadfe92b7`, `9a13449738edac8063833af9102609dafb348b45`, `9b693588daa0aef282424ad23cd36752a470d056`, `9e00ec5cfacd1103a215c443da962d90ac31d79e`, `a2c8f761d7e06d28da3b800b2bd82e4d27be511d`, `a446005a543c4e00befd8d3c26ebe8e9a6357ef0`, `a5a49cd48f28f0577f39893602ef60562269c0de`, `a75bb1485dce297b93994dfe1c4651501e8b913a`, `ba07fdae5f7f3b998eca11e3c291e957d64a1be9`, `c59a83efc6d937df1c6d0a4aafedc3945b074aab`, `cd7027704e15b4c3852ba912b2140038da5e57cd`, `cea0ebaae65915f67e59dbe2eefb73bc56059a2c`, `d351360155d78ee5c8c246df4d594effd8b70199`, `d9f4e195a5852ccf12acdc9ea87f8854bbc7e695`, `de2da6e105d0f79c4de7d7e27c3439d233089bde`, `e1454638cf06f083b0c0e40df2740677a2efd3ea`, `e78f2a649fefa2b03f8ac85aec9fc137f48699d1`, `e8f974f434a527e80dab0b4561af916fe7e763a7`, `ebdf52338528ecc55fa737d123905651b55afef7`, `ef365ef34510081f5b52b30f349e762caec693de`, `eff216c9eabd01ccb00317c765e3a1060be37cda`, `f30e4acbe020ab6e9bea4f3c30a3c42b2e4a30f9`, `fad30775fbc4a61e37d7b6d696b6976c32bcbbca`, `fdc0b90a8f1184fc571508953db5d4cef4ca9628`.

`hardneg` và `sqli_aug` không có lớp đối nghịch theo thiết kế nên không thể lấy 50 mẫu của lớp không tồn tại. Các tỉ lệ hiện tại mô tả lần rà một người, không phải ước lượng chính xác tuyệt đối. Với SR-BH, còn phải kết luận 5 mẫu nhãn 0 có `sleep(15)` trong path.
