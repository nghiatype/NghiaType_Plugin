# NghiaType Plugin

![Version](https://img.shields.io/badge/version-2.1.5-49632C) ![FontLab](https://img.shields.io/badge/FontLab-8%20%7C%209%20experimental-555555) ![Languages](https://img.shields.io/badge/UI-English%20%7C%20Vietnamese-555555)

[English](#english) · [Tiếng Việt](#tiếng-việt) · [Download](https://github.com/nghiatype/NghiaType_Plugin/releases/latest) · [DEVLOG](DEVLOG.md)

## English

**Practical workflow tools for type designers working in FontLab.**

NghiaType started as the Vietnamese Kerning Assistant and grew into a toolkit for Latin and Vietnamese type design. It brings glyph creation, kerning, OpenType editing, language coverage and font quality checks into one workspace, while using FontLab's native workflows wherever possible.

Version **2.1.5** · Released December 3, 2026 · English and Vietnamese UI

### Workspaces

| Module | What it helps you do |
| --- | --- |
| Kern Sync | Find missing kerning class members and compare Native and OpenType kerning classes. |
| Accent Composer | Build accented alternates, combining marks and Vietnamese stacked marks using recipes. |
| Feature Desk | Inspect, compare and edit OpenType classes and features. |
| Language Coverage | Find missing characters, create glyphs and assign Unicode where available. |
| Metrics & Anchors | Inspect and adjust sidebearings and anchors. |
| Font Audit | Review font naming, vertical metrics and hinting. |
| Variable Check | Inspect multi-master sources and preview glyphs at different axis locations. |
| Reports & Logs | Review reports, backups and session activity. |

### Installation

#### 1. Download and extract

Download `NghiaTypePlugin-2.1.5.7z` from [GitHub Releases](https://github.com/nghiatype/NghiaType_Plugin/releases/latest) and extract the entire folder with 7-Zip. Do not move `NghiaType.py` away from its companion folders.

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

Phiên bản **2.1.5** · Phát hành ngày 03/12/2026 · Giao diện tiếng Anh và tiếng Việt

### Các module

| Module | Công dụng |
| --- | --- |
| Kern Sync | Tìm glyph thiếu trong class kerning, đối chiếu class Native và OpenType. |
| Accent Composer | Dựng biến thể có dấu, dấu combining và dấu ghép tiếng Việt bằng recipe. |
| Feature Desk | Kiểm tra, so sánh và chỉnh sửa class, feature OpenType. |
| Language Coverage | Tìm ký tự thiếu, tạo glyph và gán Unicode khi có. |
| Metrics & Anchors | Kiểm tra và điều chỉnh sidebearing, anchor. |
| Font Audit | Kiểm tra tên font, vertical metrics và hinting. |
| Variable Check | Kiểm tra source nhiều master và xem trước glyph tại các vị trí trục khác nhau. |
| Reports & Logs | Xem báo cáo, bản sao lưu và nhật ký phiên làm việc. |

### Cài đặt

#### 1. Tải và giải nén

Tải `NghiaTypePlugin-2.1.5.7z` tại [GitHub Releases](https://github.com/nghiatype/NghiaType_Plugin/releases/latest), sau đó dùng 7-Zip giải nén toàn bộ thư mục. Không tách riêng `NghiaType.py` khỏi các thư mục đi kèm.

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
