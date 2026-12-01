# NghiaType Plugin

**Practical workflow tools for FontLab / Công cụ hỗ trợ thiết kế font trong FontLab.**

**Version / Phiên bản:** 2.1.0 · **Release date / Ngày phát hành:** 01 December 2026 (01/12/2026)  
**Primary environment / Môi trường chính:** FontLab 8, Windows, PythonQt. FontLab 9 compatibility is experimental.

NghiaType brings kerning, glyph construction, OpenType management, language coverage, metrics and production audits into one workspace, with English and Vietnamese interfaces.

NghiaType tập hợp các công cụ kerning, dựng glyph, quản lý OpenType, kiểm tra độ phủ ngôn ngữ, metrics và kiểm tra kỹ thuật font trong một giao diện thống nhất, hỗ trợ tiếng Anh và tiếng Việt.

## Workspaces / Các module

| Module | Features / Chức năng |
| --- | --- |
| **Kern Sync** | Native classes, cross-check and OpenType `kern` synchronization / Đồng bộ class kerning Native và OpenType. |
| **Accent Composer** | Accented alternates, base diacritics and recipe-based glyph construction / Tạo biến thể có dấu và dựng glyph theo recipe. |
| **Feature Desk** | Inspect and manage OpenType classes and features / Kiểm tra và quản lý class, feature OpenType. |
| **Language Coverage** | Repertoire coverage, missing glyphs, Unicode and native glyph creation / Kiểm tra độ phủ và tạo glyph thiếu. |
| **Metrics & Anchors** | Review and adjust sidebearings and anchors / Kiểm tra và chỉnh sidebearing, anchor. |
| **Font Audit** | Font naming, vertical metrics and hinting inspection / Kiểm tra tên font, vertical metrics và hinting. |
| **Variable Check** | Stored-master and interpolation checks, interactive Axes Profile and glyph preview / Kiểm tra master, nội suy và xem trước glyph theo trục biến thiên. |
| **Reports & Logs** | Language reports, backups and session logs / Báo cáo ngôn ngữ, sao lưu và nhật ký. |

## Installation / Cài đặt

1. Download `NghiaTypePlugin-2.1.0.zip` from [GitHub Releases](https://github.com/nghiatype/NghiaType_Plugin/releases).
2. Extract the entire `NghiaType Plugin` folder. Keep `modules`, `ui`, `locales`, `themes` and `Resources` beside `NghiaType.py`.
3. In FontLab, open the Macro panel and run `NghiaType.py`. If asked for the project root, select the extracted folder.
4. Back up your font before using write operations. Save the font manually after reviewing the result.

Tải ZIP từ Releases, giải nén toàn bộ thư mục, giữ nguyên cấu trúc và chạy `NghiaType.py` trong Macro panel của FontLab. Sao lưu font trước khi chỉnh sửa; plugin không tự lưu font.

## Optional resources / Tài nguyên tùy chọn

- `Resources/Encoding/NghiaType.enc`: unified encoding with 1,279 glyph names; optional installation in the FontLab Encoding folder.
- `Resources/Recipes/Latin Correction.dat` and `.diff`: optional recipe additions, not a replacement for the local FontLab alias file.
- The full vendor-derived `alias.dat` is **not included** in the public archive. Keep your own FontLab alias configuration. Native recipe results can vary by installation.

Xem [Resources/README.md](Resources/README.md) để biết cách cài encoding và bổ sung recipe. Không cần thay thế `alias.dat` mặc định để mở plugin; khả năng tự dựng một số glyph bằng recipe native phụ thuộc cấu hình FontLab.

## Updates / Cập nhật

Open **Settings → Check for updates** to check the latest stable GitHub release. The checker reports available versions and opens the release page; it does not download or install updates automatically. A stable `2.1.0` release is newer than `2.1.0-beta.35` for the checker.

Vào Settings để kiểm tra bản phát hành chính thức. Plugin chỉ thông báo và mở trang Release, không tự tải hoặc ghi đè plugin.

## Compatibility and limits / Tương thích và giới hạn

- FontLab 8 is the primary target. FontLab 9 Native kerning writes remain locked when the required API is unavailable; Scan, Cross-check and OpenType Sync remain available subject to host compatibility.
- Some guarded writers require a saved test copy and preflight checks. No automatic font Save or Compile.
- Variable Check is a source audit, not export validation or proof of shaping compatibility. Interpolated composite preview remains experimental.
- This release preserves the Beta 35 runtime code and UI. Offline tests and packaging checks do not replace actual FontLab testing, particularly with different fonts, masters, DPI settings or local recipes.

FontLab 8 là môi trường chính; FontLab 9 vẫn đang thử nghiệm. Native Writer bị khóa khi API cần thiết không khả dụng. Các báo cáo audit không bảo đảm font xuất ra tương thích hoàn toàn. Nên lưu bản sao font và kiểm tra kết quả trước khi lưu.

## Development / Phát triển

See [DEVLOG.md](DEVLOG.md) for the full development history, [Migration.md](Migration.md) for historical migration notes and [Resources/README.md](Resources/README.md) for optional resources. Third-party Google data notices are in `Resources/Licenses`.
