# NghiaType Plugin

![Version](https://img.shields.io/badge/version-2.2.2-49632C) ![FontLab](https://img.shields.io/badge/FontLab-8%20%7C%209%20experimental-555555) ![Languages](https://img.shields.io/badge/UI-English%20%7C%20Vietnamese-555555)

[English](#english) · [Tiếng Việt](#tiếng-việt) · [Download](https://github.com/nghiatype/NghiaType_Plugin/releases/latest) · [DEVLOG](DEVLOG.md)

## English

**Practical workflow tools for type designers working in FontLab.**

NghiaType started as the Vietnamese Kerning Assistant and grew into a toolkit for Latin and Vietnamese type design. It brings glyph creation, kerning, OpenType editing, language coverage and font quality checks into one workspace, while using FontLab's native workflows wherever possible.

Version **2.2.2** · Released December 6, 2026 · English and Vietnamese UI

### What's new in 2.2.2

- **Kern Sync:** allow unrelated safe Native proposals when conflicting proposals are excluded; preserve OT-only members and exclude individual conflicting additions instead of blocking an entire OT class. Shared OT classes still require agreement across linked Native sides. Existing writeback checks remain in place.
- **Cross-check:** show preserved OT-only members and specific conflict reasons; the detail table expands to use available panel height.
- **Accent Composer / Language Coverage:** use dotless i/j for accents above the letter (`dotlessi+gravecomb` for `igrave`), preserve the dot for below-only accents (`i+dotbelowcomb`), and recognize available dotless aliases. Alternate recipes retain the exact suffix; missing dotless artwork requires review rather than falling back to a dotted base. Existing ligature artwork is not automatically modified.

### Workspaces

| Module | What it helps you do |
| --- | --- |
| Kern Sync | Find missing kerning class members and compare Native and OpenType kerning classes. |
| Accent Composer | Build accented alternates, combining marks, Vietnamese stacked marks and accented ligatures using recipes. |
| Feature Desk | Inspect, compare and edit OpenType classes and features; synchronize accented ligatures and paired classes. |
| Language Coverage | Find missing characters, create glyphs and assign Unicode where available. |
| Metrics & Anchors | Inspect and adjust sidebearings and anchors. |
| Font Audit | Review font naming, vertical metrics and hinting. |
| Variable Check | Inspect multi-master sources and preview glyphs at different axis locations. |
| Reports & Logs | Review reports, backups and session activity. |

### Installation

#### 1. Download and extract

Download `NghiaTypePlugin-2.2.2.zip` from [GitHub Releases](https://github.com/nghiatype/NghiaType_Plugin/releases/latest) and extract the entire folder with 7-Zip. Do not move `NghiaType.py` away from its companion folders.

#### 2. Install the NghiaType encoding in FontLab 8

The encoding is included in the release archive. You can also [download NghiaType.enc separately](https://raw.githubusercontent.com/nghiatype/NghiaType_Plugin/main/Resources/Encoding/NghiaType.enc) (save as `NghiaType.enc`).

1. Close FontLab after saving your work.
2. Locate `Resources/Encoding/NghiaType.enc` in the extracted plugin folder.
3. On Windows, open File Explorer, paste the following path into the address bar and press Enter:

   ```text
   %APPDATA%\FontLab\FontLab 8\Encoding
   ```

4. Copy `NghiaType.enc` into this folder. If you use a custom FontLab user data location, use the `Encoding` subfolder of that location instead. You can check it in FontLab Preferences.
5. Restart FontLab 8, open a font and select **NghiaType** from the Encoding menu in the Font window.

The encoding contains 1,295 unique glyph names, including Vietnamese, Latin and additional Greek and Cyrillic entries. It organizes glyphs by name and makes missing glyphs easier to see. It does not create or rename glyphs, change Unicode mappings or guarantee shaping support. Installing the encoding is recommended for the NghiaType workflow, but is not required to start the plugin.

See [Importing Settings and Shortcuts into FontLab 8](https://help.fontlab.com/fontlab/8/tutorials/calfonts/0.%20Installation%20and%20Set%20Up/00a%20Importing%20Settings%20and%20Shortcuts%20into%20FL%208/), under **Import/Export Recipes, Encoding, and Codepages**, for the default user data folder location.

#### 3. Run the plugin

1. Open a font in FontLab 8.
2. Open the Macro panel and run `NghiaType.py` from the extracted folder.
3. If prompted to select the project root, choose the extracted `NghiaType Plugin` folder.
4. Choose a workspace and start with Scan.

NghiaType runs inside FontLab's PythonQt environment, not as a standalone Python application.

### Optional recipe resources

| File | Purpose |
| --- | --- |
| `Resources/Recipes/Latin Correction.dat` | 26 optional additions to the local FontLab recipe configuration. |
| `Resources/Recipes/Latin Correction.diff` | Reference showing where to insert the additions. |

The public release does not contain the full FontLab-derived `alias.dat`. Keep your existing alias file. If you need the optional corrections, back up your alias file and follow [Resources/README.md](Resources/README.md). Do not replace the full alias file with Latin Correction.dat.

Accent Composer includes its own recipe logic, including Vietnamese stacked marks and `.case` variants. Both joined and underscore-separated stacked mark names are supported; the encoding lists both, and Stacked Marks coverage requires only one spelling per design. In Language Coverage → Stacked Marks, **Either name** counts either spelling and defaults to joined names for missing marks. Select **Without _** or **With _** to display and create that exact spelling, including `.case` variants. Copy glyph names follows the selected naming style. The plugin quotes underscore-containing component names in direct recipes. Native glyph-building results may still vary with the local FontLab recipe configuration.

### Ligature Diacritics (2.2.0)

In Accent Composer, select **Ligature Diacritics** to build Vietnamese accented variants of existing underscore-separated Latin ligatures, such as `A_N`, `T_O` or `a_n.ss01`. Scan, select vowel positions and preview the proposed names and recipes before Apply. The plugin retains the complete ligature as the source component, uses existing designer-placed anchors, preserves suffixes and does not assign Unicode to the new ligatures. Both stacked-mark naming conventions and available `.case` marks are supported.

For example, `Aacute_N` can use `'A_N'+acutecomb`. For horned families, prepare `Ohorn_N` first, then Scan again; `Ohornacute_N` uses `'Ohorn_N'+acutecomb`, retaining the horned source and its advance width. The same applies to U and lowercase forms. Existing artwork is protected.

Kern Sync proposes accented ligatures for classes containing their exact unaccented ligature (including suffix), with existing membership conflict checks. Glyph creation does not write kerning classes or `liga`/`dlig` feature rules automatically. For multiple vowels, the selected position controls the generated name; actual mark placement follows the source anchors. Prepare dotless artwork for lowercase i where needed. No automatic anchor placement or multi-vowel accent combinations are provided.

### Feature Desk — Ligature Sync and Class Sync (2.2.1)

- **Features → liga / dlig → Missing:** propose accented ligature substitutions from existing literal rules, using glyphs already present in the font. Review and Apply selected rules. Complex contextual, class-based, lookup-scoped and generated rules may require manual editing.
- **Classes → Class Sync:** select an ordered class pair and its feature, then preview and append complete Vietnamese glyph pairs in matching order. Existing members, suffixes and feature rules are retained. Missing glyphs and conflicting mappings are skipped or require review.
- At Apply, the plugin opens and selects the native Classes editor when needed. It updates both ordered native classes and synchronizes existing explicit Prefix declarations where necessary; it does not create a Prefix for native-only classes. Compile and save manually after verifying the result.
- Status comparisons recognize equivalent friendly and Adobe production names (e.g. `ehoi` / `uni1EBB`) without renaming glyphs. Naming equivalence is a display heuristic, not proof of design intent, and does not expand Class Sync generation to arbitrary production names.

Designer testing confirmed ligature feature sync, paired `aalt` extension from 15 to 39 members on both sides, updated Prefix after Compile, and the corrected status display. Native-only writeback and failure recovery have not been independently verified in FontLab. If Apply is interrupted, check both classes and Prefix before compiling or saving.

### Variable Check

Version 2.1.0 introduces a dedicated workspace for read-only variable font source diagnostics:

- Master Audit — stored master layers.
- Component Audit — component relationships, transforms and structure.
- Interpolation Audit — stored-layer and native compatibility evidence.
- Curve Smoothness — experimental sampling between selected compatible outline masters.
- Anchor Audit — anchor consistency.
- Metrics Audit — advance widths and optional sidebearing checks.
- Kerning Audit — native classes, explicit pairs and references.
- Axis & Instance Audit — axis ranges, defaults, master and named-instance locations.

Axes Profile provides 1D Tracks, a 2D Map and interactive glyph previews. Select a master, named instance or custom axis location, then enter a glyph name or Unicode character, such as `ấ`, `acircumflexacute` or `uni1EA5`. Composite interpolation previews remain experimental.

Since 2.1.2, glyph previews support sparse master sets and component-based glyphs when FontLab returns no interpolated outlines. Click a master or instance marker to preview its stored location; switch between 1D and 2D without rescanning. The preview retains a stable baseline and scale, with advance width shown below the glyph. Mouse-wheel scrolling no longer changes the axis sliders or dropdown values. Variable Check is disabled when the active font has no variation axes or no font is open.

A review finding is not necessarily an export error. Use an independent validator such as [Fontspector](https://fontspector.com/) for exported fonts.

### Everyday workflow and updates

For tools that edit fonts, use **Scan → Preview / Review → Apply**. Review selected changes, back up your font and save manually in FontLab. Some guarded writers require preflight checks and a saved font; no special filename is required. NghiaType does not automatically save or compile fonts.

To check for updates, open **Settings → Check for updates**. The plugin checks GitHub stable releases. When a newer release has a matching 7z or ZIP asset, **Download** opens the archive download in your browser and **View releases** opens the release notes. If no matching archive is available, you can still open the release page. Updates are installed manually; the plugin never overwrites its own files.

### Compatibility

- **FontLab 8 on Windows:** primary development environment.
- **FontLab 9:** experimental support. Native kerning writes are disabled when the required API is unavailable.
- Native recipe results depend on the local FontLab configuration.
- Source audits and experimental previews do not guarantee interpolation, shaping or export correctness.
- Final packaging was verified offline; compatibility with every font and host configuration has not been established.

### Documentation and support

[Development log](DEVLOG.md) · [Migration notes](Migration.md) · [Resource guide](Resources/README.md) · [Google data notes](Resources/GoogleData.md) · [Third-party notices](Resources/Licenses) · [Report an issue](https://github.com/nghiatype/NghiaType_Plugin/issues)

When reporting an issue, include your FontLab version, operating system, workspace, steps to reproduce and relevant logs. Avoid sharing confidential client fonts.

---

## Tiếng Việt

**Bộ công cụ hỗ trợ quy trình thiết kế và phát triển font trong FontLab.**

NghiaType khởi đầu là công cụ hỗ trợ kerning tiếng Việt, sau đó phát triển thành bộ công cụ dành cho thiết kế chữ Latin và tiếng Việt. Plugin tập hợp các công việc tạo glyph, kerning, chỉnh sửa OpenType, kiểm tra độ phủ ngôn ngữ và chất lượng font trong một giao diện thống nhất, tận dụng các chức năng native của FontLab.

Phiên bản **2.2.2** · Phát hành ngày 06/12/2026 · Giao diện tiếng Anh và tiếng Việt

### Điểm mới trong 2.2.2

- **Kern Sync:** cho phép áp dụng các đề xuất Native hợp lệ khi đề xuất xung đột đã bị loại; giữ nguyên thành viên riêng của OT và chỉ loại từng đề xuất xung đột thay vì khóa cả class. Class OT dùng chung vẫn cần sự đồng thuận của các phía Native liên kết. Giữ nguyên kiểm tra khi ghi dữ liệu.
- **Cross-check:** hiển thị thành viên riêng của OT và lý do xung đột cụ thể; bảng chi tiết tự giãn theo chiều cao panel.
- **Accent Composer / Language Coverage:** dùng i/j không chấm cho dấu phía trên (`dotlessi+gravecomb` cho `igrave`), giữ dấu chấm với dấu chỉ nằm dưới (`i+dotbelowcomb`) và nhận diện alias dotless có sẵn. Recipe alternate giữ đúng hậu tố; thiếu artwork dotless thì cần xem xét, không tự dùng base có chấm. Không tự sửa artwork ligature hiện có.

### Các module

| Module | Công dụng |
| --- | --- |
| Kern Sync | Tìm glyph thiếu trong class kerning, đối chiếu class Native và OpenType. |
| Accent Composer | Dựng biến thể có dấu, dấu combining, dấu ghép tiếng Việt và ligature có dấu bằng recipe. |
| Feature Desk | Kiểm tra, so sánh và chỉnh sửa class, feature OpenType; đồng bộ ligature có dấu và cặp class. |
| Language Coverage | Tìm ký tự thiếu, tạo glyph và gán Unicode khi có. |
| Metrics & Anchors | Kiểm tra và điều chỉnh sidebearing, anchor. |
| Font Audit | Kiểm tra tên font, vertical metrics và hinting. |
| Variable Check | Kiểm tra source nhiều master và xem trước glyph tại các vị trí trục khác nhau. |
| Reports & Logs | Xem báo cáo, bản sao lưu và nhật ký phiên làm việc. |

### Cài đặt

#### 1. Tải và giải nén

Tải `NghiaTypePlugin-2.2.2.zip` tại [GitHub Releases](https://github.com/nghiatype/NghiaType_Plugin/releases/latest), sau đó dùng 7-Zip giải nén toàn bộ thư mục. Không tách riêng `NghiaType.py` khỏi các thư mục đi kèm.

#### 2. Cài encoding NghiaType vào FontLab 8

File encoding đã có sẵn trong gói phát hành. Bạn cũng có thể [tải riêng NghiaType.enc](https://raw.githubusercontent.com/nghiatype/NghiaType_Plugin/main/Resources/Encoding/NghiaType.enc) (lưu với tên `NghiaType.enc`).

1. Lưu công việc đang làm và đóng FontLab.
2. Tìm file `Resources/Encoding/NghiaType.enc` trong thư mục plugin vừa giải nén.
3. Trên Windows, mở File Explorer, dán đường dẫn sau vào thanh địa chỉ rồi nhấn Enter:

   ```text
   %APPDATA%\FontLab\FontLab 8\Encoding
   ```

4. Chép `NghiaType.enc` vào thư mục này. Nếu đã thay đổi vị trí lưu dữ liệu người dùng của FontLab, hãy chép vào thư mục con `Encoding` tại vị trí đó. Có thể kiểm tra đường dẫn trong Preferences của FontLab.
5. Mở lại FontLab 8, mở một font và chọn **NghiaType** trong menu Encoding của cửa sổ Font.

Encoding gồm 1.295 tên glyph không trùng lặp, bao gồm tiếng Việt, Latin và một số glyph Greek, Cyrillic. File giúp sắp xếp glyph theo tên và dễ nhận biết glyph còn thiếu. Encoding không tự tạo glyph, đổi tên glyph, thay đổi Unicode hay bảo đảm khả năng shaping. Nên cài encoding để thuận tiện khi làm việc với NghiaType, nhưng plugin vẫn có thể khởi động nếu chưa cài file này.

Tham khảo [hướng dẫn nhập dữ liệu vào FontLab 8](https://help.fontlab.com/fontlab/8/tutorials/calfonts/0.%20Installation%20and%20Set%20Up/00a%20Importing%20Settings%20and%20Shortcuts%20into%20FL%208/), mục **Import/Export Recipes, Encoding, and Codepages**, để biết vị trí thư mục dữ liệu người dùng mặc định.

#### 3. Khởi chạy plugin

1. Mở một font trong FontLab 8.
2. Mở Macro panel và chạy `NghiaType.py` từ thư mục vừa giải nén.
3. Nếu plugin yêu cầu chọn thư mục gốc, chọn thư mục `NghiaType Plugin`.
4. Chọn module cần sử dụng và bắt đầu bằng Scan.

NghiaType chạy trong môi trường PythonQt của FontLab, không phải ứng dụng Python độc lập.

### Tài nguyên recipe tùy chọn

| File | Công dụng |
| --- | --- |
| `Resources/Recipes/Latin Correction.dat` | 26 dòng công thức bổ sung tùy chọn cho cấu hình recipe của FontLab. |
| `Resources/Recipes/Latin Correction.diff` | Tài liệu tham khảo vị trí chèn công thức bổ sung. |

Bản phát hành công khai không chứa toàn bộ file `alias.dat` có nguồn gốc từ FontLab. Hãy giữ file alias hiện có trên máy. Nếu cần bổ sung công thức, sao lưu alias trước và làm theo [hướng dẫn tài nguyên](Resources/README.md). Không dùng Latin Correction.dat để thay thế toàn bộ alias.dat.

Accent Composer có logic recipe riêng, bao gồm dấu ghép tiếng Việt và biến thể `.case`. Hỗ trợ cả tên dấu ghép viết liền và có dấu gạch dưới; encoding liệt kê cả hai nhưng Stacked Marks chỉ cần một tên cho mỗi thiết kế. Trong Language Coverage → Stacked Marks, **Cả hai kiểu tên (Either name)** tính một trong hai kiểu và mặc định tạo tên viết liền khi còn thiếu. Chọn **Không có _ (Without _)** hoặc **Có _ (With _)** để hiển thị và tạo đúng kiểu tên, bao gồm biến thể `.case`. Copy glyph names sử dụng kiểu tên đã chọn. Plugin thêm nháy đơn khi tham chiếu component có dấu gạch dưới trong recipe trực tiếp. Kết quả dựng glyph native vẫn có thể khác nhau tùy cấu hình recipe của FontLab.

### Ligature Diacritics (2.2.0)

Trong Accent Composer, chọn **Ligature Diacritics** để dựng biến thể có dấu tiếng Việt từ ligature Latin có tên phân cách bằng `_`, ví dụ `A_N`, `T_O` hoặc `a_n.ss01`. Scan, chọn vị trí nguyên âm và xem trước tên glyph, recipe rồi Apply. Plugin dùng toàn bộ ligature làm component nguồn, tận dụng anchor designer đã đặt, giữ hậu tố và không gán Unicode cho ligature mới. Hỗ trợ cả hai kiểu tên dấu kép và dấu `.case` có sẵn.

Ví dụ `Aacute_N` có thể dùng `'A_N'+acutecomb`. Với nhóm dấu râu, tạo và chuẩn bị `Ohorn_N` trước rồi Scan lại; `Ohornacute_N` dùng `'Ohorn_N'+acutecomb`, kế thừa glyph có râu và advance width của nó. Áp dụng tương tự cho U và chữ thường. Artwork có sẵn được bảo vệ.

Kern Sync đề xuất biến thể có dấu vào class chứa đúng ligature gốc (kể cả hậu tố), giữ kiểm tra xung đột membership. Tạo glyph không tự ghi class kerning hay rule feature `liga`/`dlig`. Nếu ligature có nhiều nguyên âm, vị trí được chọn quyết định tên glyph; vị trí dấu thực tế vẫn theo anchor nguồn. Designer chuẩn bị artwork dotless i khi cần. Không tự đặt anchor hay tạo tổ hợp dấu trên nhiều nguyên âm cùng lúc.

### Feature Desk — Ligature Sync và Class Sync (2.2.1)

- **Features → liga / dlig → Missing:** đề xuất rule ligature có dấu dựa trên rule trực tiếp và glyph đã tồn tại trong font. Xem trước và Apply các rule đã chọn. Rule contextual, dùng class, lookup hoặc feature tự sinh phức tạp có thể cần chỉnh thủ công.
- **Classes → Class Sync:** chọn cặp class có thứ tự và feature tương ứng, xem trước rồi thêm các cặp glyph tiếng Việt đầy đủ theo cùng thứ tự. Giữ thành viên cũ, hậu tố và rule feature. Bỏ qua glyph thiếu; ánh xạ xung đột cần xem xét.
- Khi Apply, plugin tự mở và chọn class trong bảng Classes gốc nếu cần. Cập nhật cả hai class native và đồng bộ khai báo Prefix tường minh đã có; không tạo Prefix cho class native-only. Kiểm tra kết quả rồi chủ động compile và lưu.
- Status nhận diện tên thân thiện và tên Adobe production tương đương (ví dụ `ehoi` / `uni1EBB`), không đổi tên glyph. Đây là quy tắc đối chiếu hiển thị, không phải bằng chứng tuyệt đối về ý đồ thiết kế; chưa mở rộng sinh cặp Class Sync cho mọi tên production.

Designer xác nhận Ligature Sync hoạt động, hai class `aalt` tăng từ 15 lên 39 thành viên, Prefix cập nhật sau Compile và Status đã sửa. Chưa kiểm chứng riêng writer native-only và cơ chế khôi phục lỗi trên FontLab. Nếu Apply bị ngắt, kiểm tra cả hai class và Prefix trước khi compile/save.

### Variable Check

Phiên bản 2.1.0 bổ sung module kiểm tra source variable font, không ghi thay đổi vào font:

- Master Audit — các layer theo master.
- Component Audit — quan hệ, phép biến đổi và cấu trúc component.
- Interpolation Audit — dữ liệu tương thích layer và nội suy native.
- Curve Smoothness — lấy mẫu đường cong thử nghiệm giữa các master outline tương thích được chọn.
- Anchor Audit — tính nhất quán của anchor.
- Metrics Audit — advance width và sidebearing tùy chọn.
- Kerning Audit — class native, pair tường minh và tham chiếu kerning.
- Axis & Instance Audit — phạm vi trục, giá trị mặc định, tọa độ master và named instance.

Axes Profile cung cấp thanh trục 1D, bản đồ 2D và xem trước glyph tương tác. Chọn master, named instance hoặc vị trí trục tùy chỉnh, sau đó nhập ký tự Unicode hoặc tên glyph, ví dụ `ấ`, `acircumflexacute` hoặc `uni1EA5`. Xem trước nội suy composite vẫn là tính năng thử nghiệm.

Từ phiên bản 2.1.2, Glyph Preview hỗ trợ tập master thưa (Sparse Masters) và glyph ghép component khi FontLab không trả về outline nội suy. Bấm trực tiếp marker master hoặc instance để xem trước tại tọa độ đã lưu; chuyển giữa 1D và 2D mà không cần quét lại. Preview giữ baseline và tỷ lệ ổn định, hiển thị advance width bên dưới glyph. Lăn chuột không còn tự đổi giá trị slider hoặc dropdown. Variable Check bị vô hiệu hóa khi font hiện tại không có trục biến thiên hoặc chưa mở font.

Mục cần xem xét không nhất thiết là lỗi khi xuất font. Hãy dùng công cụ kiểm tra độc lập như [Fontspector](https://fontspector.com/) để kiểm tra font đã xuất.

### Quy trình sử dụng và cập nhật

Với các công cụ có chức năng chỉnh sửa font, sử dụng **Scan → Preview / Review → Apply**. Kiểm tra các thay đổi đã chọn, sao lưu font và chủ động lưu trong FontLab. Một số thao tác ghi cần kiểm tra trước và font đã lưu; không yêu cầu tên file đặc biệt. NghiaType không tự lưu hay compile font.

Để kiểm tra bản cập nhật, vào **Settings → Check for updates** (Cài đặt → Kiểm tra cập nhật). Plugin kiểm tra bản phát hành ổn định trên GitHub. Khi có phiên bản mới hơn với file 7z hoặc ZIP phù hợp, **Tải xuống** mở liên kết tải gói phát hành trong trình duyệt và **Xem bản phát hành** mở ghi chú phát hành. Nếu chưa có gói phù hợp, bạn vẫn có thể mở trang Release. Việc cài đặt bản cập nhật thực hiện thủ công; plugin không tự ghi đè file của chính nó.

### Tương thích

- **FontLab 8 trên Windows:** môi trường phát triển chính.
- **FontLab 9:** hỗ trợ thử nghiệm; chức năng ghi kerning Native bị khóa khi API cần thiết không khả dụng.
- Kết quả dựng recipe native phụ thuộc cấu hình FontLab trên máy.
- Kiểm tra source và preview thử nghiệm không bảo đảm nội suy, shaping hay xuất font chính xác trong mọi trường hợp.
- Bản đóng gói cuối đã được kiểm tra offline, chưa xác nhận tương thích với mọi font và cấu hình FontLab.

### Tài liệu và hỗ trợ

[Nhật ký phát triển](DEVLOG.md) · [Ghi chú chuyển đổi source](Migration.md) · [Hướng dẫn tài nguyên](Resources/README.md) · [Dữ liệu Google](Resources/GoogleData.md) · [Thông tin bản quyền bên thứ ba](Resources/Licenses) · [Báo lỗi](https://github.com/nghiatype/NghiaType_Plugin/issues)

Khi báo lỗi, vui lòng cung cấp phiên bản FontLab, hệ điều hành, module đang dùng, các bước tái hiện và log liên quan. Không chia sẻ font bảo mật của khách hàng.

---

Designed and developed by **NghiaType**.
