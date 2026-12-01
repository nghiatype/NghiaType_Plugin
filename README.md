# NghiaType Plugin

**Practical workflow tools for type designers working in FontLab.**  
*Bộ công cụ hỗ trợ quy trình thiết kế và phát triển font trong FontLab.*

![Version](https://img.shields.io/badge/version-2.1.0-49632C) ![FontLab](https://img.shields.io/badge/FontLab-8%20%7C%209%20experimental-555555) ![Languages](https://img.shields.io/badge/UI-English%20%7C%20Vietnamese-555555)

[Download / Tải plugin](https://github.com/nghiatype/NghiaType_Plugin/releases) · [Installation / Cài đặt](#installation--cài-đặt) · [Development log / Nhật ký](DEVLOG.md)

## Overview / Giới thiệu

NghiaType began as the Vietnamese Kerning Assistant and has evolved into an integrated toolkit for Latin and Vietnamese type design. It brings everyday font production tasks into one compact workspace, using FontLab's native workflows wherever possible.

NghiaType khởi đầu từ công cụ hỗ trợ kerning tiếng Việt và phát triển thành bộ công cụ tích hợp cho thiết kế chữ Latin và tiếng Việt. Plugin tập hợp các thao tác sản xuất font thường dùng trong một giao diện thống nhất, tận dụng quy trình native của FontLab.

**Version / Phiên bản:** 2.1.0 · **Release date / Ngày phát hành:** 01 December 2026  
**Primary environment / Môi trường chính:** FontLab 8, Windows, PythonQt. FontLab 9 compatibility is experimental.

## Workspaces / Các module

| Workspace | What it does / Chức năng |
| --- | --- |
| **Kern Sync** | Browse Native kerning classes, propose missing members, cross-check and synchronize OpenType `kern` classes. / Kiểm tra, bổ sung và đối chiếu class kerning Native với OpenType. |
| **Accent Composer** | Build accented alternates and base diacritics using recipes, with Vietnamese stacked-mark support. / Dựng biến thể có dấu, dấu cơ bản và dấu ghép tiếng Việt bằng recipe. |
| **Feature Desk** | Inspect and manage OpenType classes, features and their ordering. / Kiểm tra và quản lý class, feature và thứ tự OpenType. |
| **Language Coverage** | Inspect character repertoires, identify missing glyphs and create selected glyphs with Unicode where available. / Kiểm tra độ phủ ký tự và tạo glyph thiếu, gán Unicode khi có. |
| **Metrics & Anchors** | Inspect and adjust sidebearings and anchors. / Kiểm tra và chỉnh sidebearing, anchor. |
| **Font Audit** | Inspect font naming, vertical metrics and hinting. / Kiểm tra tên font, vertical metrics và hinting. |
| **Variable Check** | Review stored masters, source compatibility, axes and instances; interactively preview glyphs. / Kiểm tra master, khả năng tương thích nội suy, trục và instance; xem trước glyph tương tác. |
| **Reports & Logs** | Review reports, backups and session activity. / Xem báo cáo, sao lưu và nhật ký phiên làm việc. |

## Variable Check — new in 2.1.0 / Điểm mới

Variable Check provides read-only diagnostics for variable font source files. Findings distinguish review items, informational differences and unverified evidence; a finding is not automatically an export error.

| Audit | Scope / Phạm vi |
| --- | --- |
| Master Audit | Stored master-layer inventory / Kiểm kê layer theo master |
| Component Audit | Component relationships, transforms and structural differences / Quan hệ component, phép biến đổi và cấu trúc |
| Interpolation Audit | Stored-layer and native compatibility evidence / Dữ liệu tương thích layer và nội suy native |
| Curve Smoothness | Experimental sampling between selected compatible outline masters / Lấy mẫu đường cong thử nghiệm giữa hai master outline tương thích |
| Anchor Audit | Stored anchor consistency / Tính nhất quán của anchor |
| Metrics Audit | Width and optional sidebearing checks / Kiểm tra advance width và sidebearing tùy chọn |
| Kerning Audit | Native classes, explicit pairs and reference checks / Kiểm tra class, pair tường minh và tham chiếu kerning |
| Axis & Instance Audit | Axis ranges, default, master and named-instance locations / Phạm vi trục, mặc định, tọa độ master và named instance |

**Axes Profile** adds 1D Tracks and a 2D Map with live glyph previews. Select a master, named instance or custom axis location; enter a Unicode character or glyph name (for example, `ấ`, `acircumflexacute` or `uni1EA5`). Preview scale and baseline are shared across ordinary glyphs, with fitting for exceptional oversized artwork. Composite interpolation remains experimental.

**Axes Profile** cung cấp thanh trục 1D, bản đồ 2D và xem trước glyph trực tiếp tại master, named instance hoặc vị trí trục tùy chỉnh. Có thể nhập ký tự Unicode hoặc tên glyph. Nội suy composite vẫn đang thử nghiệm.

For exported fonts, use an independent validator such as [Fontspector](https://fontspector.com/). Source audits do not establish binary export validity or shaping correctness.

## Installation / Cài đặt

1. Download `NghiaTypePlugin-2.1.0.zip` from [GitHub Releases](https://github.com/nghiatype/NghiaType_Plugin/releases). / Tải bản ZIP chính thức từ Releases.
2. Extract the entire `NghiaType Plugin` folder to a convenient location. / Giải nén toàn bộ thư mục plugin.
3. In FontLab, open the Macro panel and run `NghiaType.py`. If asked for the project root, select the extracted folder. / Mở Macro panel và chạy `NghiaType.py`; chọn thư mục vừa giải nén nếu được hỏi.
4. Keep the companion folders beside the entry script. / Giữ nguyên cấu trúc thư mục bên dưới.

```text
NghiaType Plugin/
├── NghiaType.py
├── locales/
├── modules/
├── Resources/
├── themes/
├── ui/
└── tests/
```

The plugin uses the PythonQt environment in FontLab. Do not run the main script as a standalone desktop application. Back up the font before applying changes and save manually in FontLab after reviewing the results.

Plugin chạy trong môi trường PythonQt của FontLab, không phải ứng dụng Python độc lập. Hãy sao lưu font trước khi Apply và chủ động lưu font sau khi kiểm tra kết quả.

## Optional resources / Tài nguyên tùy chọn

| Resource | Purpose / Công dụng |
| --- | --- |
| `Resources/Encoding/NghiaType.enc` | Unified, name-based encoding with 1,279 unique glyph names, including Latin, Vietnamese and additional Cyrillic/Greek inventory. / Encoding thống nhất 1.279 tên glyph. |
| `Resources/Recipes/Latin Correction.dat` | 26 optional recipe additions for local FontLab configuration. / 26 dòng recipe bổ sung tùy chọn. |
| `Resources/Recipes/Latin Correction.diff` | Reference for inserting the additions into the existing alias configuration. / Tham khảo vị trí bổ sung recipe. |

The encoding is a viewing preset, not a glyph generator or a shaping guarantee. The full FontLab-derived `alias.dat` is not distributed. Keep your local alias configuration; never replace it with the small correction file. Plugin startup does not require installation of these optional resources, but native recipe results may vary by FontLab configuration.

Encoding là preset hiển thị theo tên glyph, không tự tạo hoặc đổi tên glyph. Bản public không chứa toàn bộ `alias.dat` từ FontLab. Giữ file alias trên máy; không dùng file correction để thay thế toàn bộ alias. Kết quả dựng glyph bằng recipe native có thể phụ thuộc cấu hình từng máy.

See [resource installation instructions](Resources/README.md) and [Google-derived data notes](Resources/GoogleData.md). Third-party notices are in [Resources/Licenses](Resources/Licenses/).

## Workflow and updates / Quy trình và cập nhật

For write-enabled tools, use **Scan → Preview / Review → Apply**. Select the intended targets, inspect proposed changes and verify results. NghiaType does not automatically save or compile your font.

Với các công cụ chỉnh sửa, quét, xem trước và chọn mục cần thay đổi rồi Apply. Kiểm tra kết quả và tự lưu font trong FontLab.

Use **Settings → Check for updates** to check the latest stable GitHub release. The checker reports available versions and opens the release page; it does not download or install updates. A stable `2.1.0` release is newer than its corresponding beta builds.

Vào Settings để kiểm tra cập nhật. Plugin chỉ thông báo phiên bản và mở trang Release, không tự tải hay ghi đè plugin.

## Compatibility and limitations / Tương thích và giới hạn

- **FontLab 8:** primary development target. / Môi trường phát triển chính.
- **FontLab 9:** experimental compatibility. Native kerning writes remain locked when the required API is unavailable; read-only scans and OpenType synchronization are subject to host compatibility. / Hỗ trợ thử nghiệm; khóa ghi kerning Native khi API cần thiết không khả dụng.
- Some guarded writers require preflight checks or a saved test copy. / Một số thao tác ghi cần kiểm tra trước hoặc bản sao đã lưu.
- Variable Check is a source audit; experimental geometry and composite preview are not proof of native interpolation or export correctness. / Audit source không bảo đảm nội suy hay font xuất ra chính xác tuyệt đối.
- Native recipe results depend on local FontLab configuration. / Recipe native phụ thuộc cấu hình FontLab.
- Final packaging was verified offline; it does not establish compatibility with every font, host version, display setting or master structure. / Kiểm tra đóng gói offline không thay thế kiểm thử thực tế với mọi font và cấu hình.

## Development / Phát triển

- [DEVLOG.md](DEVLOG.md) — release history and technical development notes.
- [Migration.md](Migration.md) — historical source migration notes.
- [Resources/README.md](Resources/README.md) — optional resource installation.
- [GitHub Issues](https://github.com/nghiatype/NghiaType_Plugin/issues) — report issues with FontLab version, OS, module, reproduction steps and relevant logs. Please avoid sharing confidential client fonts.

---

Designed and developed by **NghiaType**.  
Built to make everyday type design more efficient.
