# NghiaType Plugin — Development Log / Nhật ký phát triển

This document preserves the historical development record, from Vietnamese Kerning Assistant through the current modular plugin. Earlier alpha and beta notes describe their own snapshots, not necessarily the behavior of the current release.

Tài liệu giữ nguyên lịch sử phát triển từ Vietnamese Kerning Assistant đến plugin đa module hiện tại. Các ghi chú Alpha/Beta phản ánh từng giai đoạn, không nhất thiết là hành vi của bản hiện hành.

## 06 December 2026 — NghiaType Plugin 2.2.2

**Maintenance release — scoped kerning conflicts and dotless recipes. / Bản bảo trì — xử lý xung đột kerning và recipe dotless.**

### English

- Native Sync no longer blocks unrelated safe selections solely because other proposals were excluded. OT Sync preserves existing OT-only members, excludes individual same-side conflicts and retains shared-side agreement, parser and preflight checks. Existing native and OT writers remain unchanged from the test baseline.
- Cross-check reports preserved OT-only members and specific conflict reasons; the detail table fills available vertical space.
- Accent Composer and Language Coverage explicitly resolve dotless i/j for above-mark recipes, preserve dots for below-only marks, support aliases and exact alternate suffixes, and require source artwork instead of silently using dotted bases. Selected Auto Layers with equivalent dotted-base recipes can be offered for correction; manually drawn glyphs remain protected from this base replacement. Ligature artwork is not automatically altered.
- Designer accepted the OT conflict test and dotless recipe test. Runtime coverage is limited to the reported checks; exhaustive multi-master, alias, ligature and FL9 testing is not established.
- Promote the accepted DotlessRecipeTest without engine changes. Release tag: `v2.2.2`; asset: `NghiaTypePlugin-2.2.2.zip`.

### Tiếng Việt

- Native Sync không khóa lựa chọn hợp lệ chỉ vì đề xuất khác đã bị loại. OT Sync giữ thành viên riêng của OT, chỉ loại đề xuất xung đột cùng phía; giữ kiểm tra class dùng chung, parser và preflight. Giữ nguyên writer từ bản test.
- Cross-check hiển thị thành viên OT được giữ lại và lý do xung đột cụ thể; bảng chi tiết giãn theo chiều cao còn lại.
- Accent Composer và Language Coverage dùng i/j không chấm khi ghép dấu trên, giữ chấm khi chỉ ghép dấu dưới, hỗ trợ alias và hậu tố alternate chính xác. Thiếu artwork nguồn thì không tự dùng base có chấm. Cho phép chọn sửa recipe Auto Layer tương đương đang dùng base có chấm; bảo vệ artwork vẽ tay khi thay base. Không tự sửa artwork ligature.
- Designer đã chấp nhận bản OT conflict và dotless recipe. Chưa xác nhận toàn bộ trường hợp nhiều master, alias, ligature và FL9.
- Chốt từ DotlessRecipeTest, không sửa engine. Tag `v2.2.2`; gói `NghiaTypePlugin-2.2.2.zip`.

## 06 December 2026 — OT conflict scope and Cross-check panel (2.2.2 test)

- Preserve existing OT-only members; their presence is advisory, not a class-wide lock. Shared OT classes may add only members agreed by every linked Native side. Exclude individual same-side conflicts against the complete parsed OT inventory and other simultaneous proposals; missing side evidence and parser errors remain blockers. Preflight still independently validates overlap, live snapshots and append-only FEA changes. No writer changes.
- Show preserved OT-only members and specific blocked-glyph reasons in the sync inspector/report. Remove fixed 260 px Cross-check detail table limit; use available vertical panel space.
- Offline: 394 tests passed (8 added), including a synthetic reproduction of 38 Native / 29 OT / 12 additions / 3 preserved members. Actual font and PythonQt layout not tested. Retain public metadata 2.2.1 for this local 2.2.2 test package.
- Tiếng Việt: giữ glyph riêng của OT, chỉ loại glyph xung đột hoặc không được cả hai phía Native xác nhận; giữ các kiểm tra preflight và writer. Bảng Cross-check giãn theo chiều cao panel. Chưa kiểm tra trực tiếp trong FontLab.

## 06 December 2026 — Native conflict scope (2.2.2 test)

- Native scan already excludes conflicting same-side membership proposals. Do not globally block unrelated safe selections solely because excluded proposals exist. Preserve the selection allowlist, actual scan/selection errors, selected-conflict rejection, live snapshot/token checks, FL8-only single-master writer and readback. The integrated preview distinguishes excluded proposals from errors. No changes to FontLab writing operations, OpenType sync or other modules.
- Designer report: 208 available memberships, 5 excluded proposals, zero scan issues, 13 selected A memberships. The former global guard incorrectly rejected the selection. Runtime validation pending.
- Tiếng Việt: bỏ khóa Apply toàn cục do đề xuất đã bị loại; vẫn chặn lỗi dữ liệu thực tế, lựa chọn xung đột và thay đổi snapshot. Không thay đổi writer. Bản thử nghiệm giữ metadata 2.2.1.

## 06 December 2026 — NghiaType Plugin 2.2.1

**Feature release — Ligature Sync and paired Class Sync. / Bản cập nhật — đồng bộ ligature và cặp class OpenType.**

### English

- Feature Desk proposes missing Vietnamese accented ligature substitutions in authored literal `liga` and `dlig` features. Class Sync extends existing paired substitution classes with complete glyph pairs in matching order, preserving existing rules and custom suffixes.
- Automatically activate the native Classes panel at Apply; write both native memberships, synchronize existing explicit Prefix declarations where needed, and verify ordered readback. Attempt restoration on failure; this is not an atomic host transaction. No automatic compilation or save.
- Correct class index widths, custom suffix alignment and Adobe production-name status comparisons without renaming glyphs. Status matching does not change Auto Align or class proposal policy.
- Designer reported `liga`/`dlig` working, both native aalt classes extended from 15 to 39 members with corresponding Prefix visible after Compile, and the final Adobe Name Status Test working. Native-only writeback, interrupted-write restoration, and exhaustive save/reopen and shaping checks have not been separately confirmed. No further runtime tests requested for this promotion.
- Release promotion changes only version metadata and documentation from the final Adobe Name Status Test. Release tag: `v2.2.1`; asset: `NghiaTypePlugin-2.2.1.7z`.

### Tiếng Việt

- Feature Desk đề xuất rule ligature có dấu còn thiếu trong `liga`/`dlig` trực tiếp. Class Sync thêm cặp glyph đầy đủ vào hai class cùng thứ tự, giữ nguyên rule và hậu tố.
- Tự mở và chọn Native Classes khi Apply; ghi cả hai class, đồng bộ khai báo Prefix đã có khi cần và kiểm tra thứ tự. Thử hoàn nguyên nếu lỗi, không phải giao dịch nguyên tử. Không tự compile/save.
- Sửa chiều rộng cột số thứ tự, cảnh báo hậu tố tùy chỉnh và tên Adobe production; không đổi tên glyph, Auto Align hay logic đề xuất cặp.
- Designer xác nhận liga/dlig hoạt động, hai class aalt tăng từ 15 lên 39, Prefix hiển thị tương ứng sau Compile, bản Adobe Name Status Test cuối hoạt động. Chưa xác nhận riêng native-only, khôi phục khi ghi lỗi, hoặc kiểm tra đầy đủ save/reopen và shaping. Không yêu cầu designer test lại khi chốt bản này.
- Chỉ cập nhật metadata và tài liệu từ bản test cuối. Tag `v2.2.1`; gói `NghiaTypePlugin-2.2.1.7z`.

## 06 December 2026 — Adobe production-name status (local 2.2.1 test)

- Designer reported warnings when comparing classes in an imported OTF using Adobe production names (e.g. `uni1EBB`, `uni1EF4`), and the feature-list warning could persist even when the linked badge showed Aligned. Display-only `aalt` comparison now uses the shared Latin name repertoire to recognize equivalent friendly and Unicode production stems, retaining case, tone, ordered ligature components and different suffixes. Only unique candidate mappings are recognized; arbitrary generated names or ambiguous candidates remain uncertain. Independent feature evidence retains priority.
- Use the same display policy in the Features list, linked alignment badge, Classes comparison and Validation. No changes to Class Sync proposals, Native + Prefix writer, Auto Align, glyph names or font data. Other legitimate parser warnings remain visible.
- Tiếng Việt: nhận diện tên Adobe `uniXXXX` / `uXXXX` và tên thân thiện khi đánh giá trạng thái aalt. Giữ nguyên tên thực trong font, phân biệt hoa thường và dấu; đồng nhất kiểm tra hiển thị giữa Features, Classes và Validation. Không thay đổi writer hoặc Auto Align.
- Offline: 382 unit tests passed (8 new alias/status cases). Imported OTF UI remains to be checked in FontLab. Internal version remains 2.2.0.

## 06 December 2026 — Class comparison status (local 2.2.1 test)

- Designer confirmed that the Native + Prefix writer extended both native classes from 15 to 39 members, and both Prefix declarations showed the extended membership after manual Compile. Feature Desk listed 39 included mappings with no missing candidates. Class Compare nevertheless displayed manual-review icons for valid `.001` alternates.
- For display only, the `aalt` mapping check now recognizes a unique alternate with the same exact glyph stem and a different suffix (including custom suffixes and ligatures). Independent feature evidence retains priority. Ambiguous, unrelated or misordered names remain reviewable. Both Classes comparison directions and the Features linked-alignment badge share the check. Naming is a heuristic, not proof of design intent; Auto Align retains its stricter independent-evidence rule.
- Tiếng Việt: sửa cảnh báo đối chiếu tên alternate `.001` và hậu tố tùy chỉnh trong Classes/Features. Không thay đổi Class Sync writer, Auto Align, Prefix, kerning hoặc tính năng khác.
- Offline: 374 unit tests passed, including 8 new display-status regressions. FontLab runtime display still requires designer verification. Internal version remains 2.2.0.

## 06 December 2026 — Native + Prefix class transaction (local 2.2.1 test)

- Designer confirmed by manual FontLab testing that classes with explicit PREFIX declarations require both native and FEA edits; native-only classes do not. The exported TAN WAVERLY test FEA contained a 39-member `@aalt` and 15-member `@aalt2` after the interrupted writer, despite subsequent native 15/15 readback. The font compiled again after the designer repaired the explicit Prefix.
- Class Sync and the shared native membership writer now preflight both target memberships and any existing literal Prefix declarations, commit all native memberships first, then synchronize only existing target class bodies with `fgOTLayout.set_prefix()` if required. No class declarations are added to native-only fonts, unrelated feature code is retained, and no automatic compile or save is performed. Check final ordered native, package, and Prefix readback; attempt restoration of touched memberships and explicit Prefix on any failure, including a mutation followed by an exception. A failed restoration is reported explicitly; this is not an atomic FontLab transaction.
- Special case: the user's API log exposed six complete identical disabled classes blocks while the exported FEA contained a single explicit OT class block. When the entire Prefix consists of identical complete blocks repeated once per feature, send a single block to the common-prefix setter, allowing the known repeated API view on readback. This serialization assumption remains unverified on FL8; nonidentical blocks and unrelated text are not collapsed. Existing native panel activation is preserved.
- Expand the class index column from 38 to 64 pixels in Compare and Edit order. Class Sync preview reports Native only / Native + Prefix per class. Existing pair recognition, feature sync, kerning and other workspaces are unchanged.
- Tiếng Việt: ghi đủ hai class native rồi đồng bộ các khai báo Prefix đã tồn tại; không tự tạo Prefix cho class native-only. Kiểm tra thứ tự và thử khôi phục khi lỗi. Chỉ rút gọn view Prefix lặp khi toàn bộ block trùng và số lần lặp bằng số feature. Bản này chưa được kiểm chứng thực tế trong FontLab. Tăng chiều rộng cột số thứ tự lên 64 px.
- Offline: 366 tests passed, including 16 new fake-host transaction/Prefix cases. Internal version remains 2.2.0 for runtime testing; not a stable release.

## 06 December 2026 — Native class row refresh (local 2.2.1 test)

- Designer reported `Cannot identify one visible native class list with the selected row.` The previous writer inferred the class list from exactly one selected item, including after commit. Resolve the known FL8 `listClasses` widget by its unique visible target row instead; allow an empty selection only when the current row and verified editor agree. Locate the next target independently of the old selection. Reject ambiguous rows, a mismatching current row or other selected rows before editing or signal commit.
- After successful native/package/FEA readback, no longer require the old editor or selection to survive a native UI refresh. Keep the snapshot verification, repeated-mirror checks and pending-text protection. No changes to class proposals, feature rules, other workspaces, compile or save.
- Tiếng Việt: dùng danh sách native `listClasses` đã xác minh trong probe, không phụ thuộc vào đúng một dòng được highlight; vẫn kiểm tra dòng hiện hành và editor trước khi ghi. Sau khi readback dữ liệu thành công, không báo lỗi chỉ vì UI làm mới. Nếu ghi bị gián đoạn, kiểm tra lại cả hai class trước khi compile/save.
- Offline: 350 tests passed, including 9 simulated row-refresh/selection/commit cases. Exact FontLab runtime cause and integrated fix remain to be verified. Internal version remains 2.2.0.

## 06 December 2026 — Repeated identical FEA class mirrors (local 2.2.1 test)

- Designer's read-only probe reported six identical declarations each for aalt and aalt2, all matching the ordered 15-member native groups. The shared UI membership writer previously required exactly one mirror, rejecting this before editing. Accept one or more active declarations only if every ordered member list matches the native group. Ignore commented-out declarations; compare all other prefix text, mirror count and placement, other groups, feature code, kerning and glyph names after commit. No prefix normalization, deletion, manual FEA writes or retries. Stop on a missing, conflicting or stale mirror.
- Update class membership review guidance to reflect automatic panel activation. Class Sync lists missing-pair details when no additions are available; otherwise report the missing count without the long list. Existing pairing, preview/apply, writer route and other modules remain unchanged.
- Tiếng Việt: chấp nhận nhiều mirror FEA nếu toàn bộ danh sách và thứ tự khớp class gốc; giữ nguyên số khai báo, kiểm tra readback, không tự xóa prefix. Thu gọn report thiếu cặp nếu vẫn có cặp để thêm, bỏ yêu cầu chọn class thủ công.
- Offline: 341 unit tests passed, including 11 mirror regression cases. Actual FL8 post-commit mirror synchronization and paired class writes still need runtime verification. Internal version remains 2.2.0.

## 06 December 2026 — Automatic native Classes activation (local 2.2.1 test)

- Designer's FL8.4.3 Activation Probe V2 confirmed `actionGroupsPanel` opens the hidden native panel, and selecting an existing row in `listClasses` activates the editable membership field with exact package readback. Font snapshot unchanged during the probe; no membership write was attempted by the probe.
- Reuse that path only at Apply, for Class Sync preflight and the shared native membership writer. Do not toggle an already visible panel. Handle an empty editor with a default current row, and verify target selection, membership and snapshots before editing. Keep original commit and readback logic. Stop on a filtered/ambiguous class, pending text, unavailable action or changed font state; manual Classes opening/selection remains a fallback. No automatic compile/save or unrelated UI changes.
- Tiếng Việt: tự mở bảng Classes gốc và chọn class đích khi Apply; giữ nguyên writer và kiểm tra dữ liệu. Nếu bảng đang lọc hoặc có nội dung chỉnh sửa chưa xác nhận, báo lỗi để designer xử lý. Không tự đóng panel, compile hay save.
- Offline: 330 unit tests passed (including 10 simulated activation cases). Integrated writer runtime still needs FontLab testing. Internal version remains 2.2.0.

## 03 December 2026 — Class Sync live inventory and zero-pair diagnostics (test)

- Read the active font again when opening Class Sync, rather than use potentially stale scan data. Report matched base families, existing pairs and missing glyphs on each side, including zero-result previews. No change to pairing or native writer policy. The reported zero-pair case has not been reproduced with the designer's actual font; this test distinguishes stale inventory from absent glyphs or unsupported base mappings.
- Tiếng Việt: đọc lại font khi bấm Class Sync; hiển thị họ glyph và cặp thiếu theo từng phía. Không thay đổi writer hoặc module khác. Chờ xác minh FontLab thực tế.

## 03 December 2026 — Class Sync (local 2.2.1 development test)

- Feature Desk / Classes adds Class Sync for an existing ordered native class-to-class substitution. Expand matching Vietnamese vowel stems or ligature sequences while preserving the case and suffix of each side. Append complete pairs in identical order; existing members and feature text stay unchanged. Skip missing, already mapped, half-present or conflicting pairs; other class references require manual review.
- Preview then Apply using the existing Native Classes panel membership writer. Both classes and UI targets are checked before the first write; each write is verified. Native writes are sequential, not atomic; an interrupted write reports the verified class(es) and requires checking both classes before compile/save. No automatic save, compile, glyph creation or unrelated module changes.
- Tiếng Việt: Class Sync trong Feature Desk / Classes bổ sung các cặp glyph có dấu đã tồn tại vào cả hai class đúng thứ tự, giữ nguyên hậu tố và mã feature. Mở bảng Classes gốc của FontLab, chọn một class và bỏ lọc. Nếu ghi bị gián đoạn, kiểm tra lại cả hai class trước khi compile/save.
- Offline: 317 unit tests passed (including simulated native writer success and failure). Real FontLab UI/writeback and shaping still need validation. Internal version remains 2.2.0.

## 03 December 2026 — Ligature Sync (local 2.2.1 development test)

- Feature Desk now proposes Vietnamese accented ligature substitutions in the existing Missing filter for authored, flat literal `liga` and `dlig` rules. Reuse shared ligature family names and all twelve base vowels; preserve source-token and output suffixes, and match the exact vowel position. Require existing source and destination glyph names. The authored feature takes precedence over name-based discovery for its accented family.
- Preserve existing rule text, comments, other features and the explicit review/Apply workflow. Skip duplicate or conflicting sources, contextual/class/lookup/script-scoped or auto-generated features; use the existing long-first insertion and native feature readback. Check selected glyph names again at Apply. Does not create glyphs, compile or save fonts. No new UI layout or unrelated module changes.
- Tiếng Việt: Feature Desk tự đề xuất rule ligature có dấu còn thiếu trong `liga`/`dlig` dựa trên rule gốc có sẵn. Dùng bộ tên glyph tiếng Việt chung, giữ hậu tố, kiểm tra glyph tồn tại, không ghi đè rule cũ. Xem Missing và chọn Apply; các feature phức tạp cần xử lý thủ công. Không tự compile/save.
- Offline: 305 unit tests passed; FontLab runtime, feature compilation and shaping still require designer validation. Internal version stays at 2.2.0 until release promotion.

## 03 December 2026 — NghiaType Plugin 2.2.0

**Feature release — Ligature Diacritics. / Bản cập nhật — tạo ligature có dấu.**

### English

- Accent Composer adds Ligature Diacritics for Vietnamese vowels in underscore-separated Latin ligatures, preserving the source artwork, suffixes, designer anchors and advance width. Direct recipes quote underscore-containing names, support both stacked-mark spellings and available `.case` marks. New ligatures remain unencoded.
- Horned ligature tone variants inherit the actual horned source: e.g. `Ohornacute_N` uses `'Ohorn_N'+acutecomb`. Prepare missing horned artwork and Scan again before generating tones. Applies to both cases and O/U at any supported position.
- Kern Sync recognizes accented ligature families with an exact existing base and suffix, proposing class membership while retaining conflict checks and explicit Apply. No automatic OpenType feature rules or anchor placement. Multi-vowel selections determine target names; actual placement follows existing anchors; dotless-i artwork must be prepared where needed.
- Designer reported the Ligature Test and Ligature Horn Test working in FontLab. Release promotion changes version metadata and documentation only. Offline: 292 unit tests passed; 75 Python source files compiled; 105 archive files verified. No independent FontLab runtime test of the repackaged release.
- Release tag: `v2.2.0`; asset: `NghiaTypePlugin-2.2.0.7z`.

### Tiếng Việt

- Accent Composer bổ sung Ligature Diacritics, nhận diện nguyên âm tiếng Việt ở mọi vị trí trong tên ligature Latin phân cách bằng `_`. Giữ artwork nguồn, hậu tố, anchor và advance width; thêm nháy đơn khi cần, hỗ trợ hai kiểu tên dấu kép và dấu `.case`. Không gán Unicode cho ligature mới.
- Các biến thể thanh điệu của ligature Ơ/Ư/ơ/ư kế thừa ligature đã có râu. Chuẩn bị artwork có râu rồi Scan lại nếu còn thiếu, không ghi đè artwork có sẵn.
- Kern Sync đề xuất thành viên class theo đúng họ ligature gốc và hậu tố, giữ kiểm tra xung đột và Apply chủ động. Không tự viết rule OpenType hay đặt anchor. Với nhiều nguyên âm, vị trí chọn quyết định tên glyph, dấu vẫn bám anchor nguồn; dotless i cần artwork phù hợp.
- Designer báo hai bản test hoạt động trong FontLab. Gói phát hành chỉ cập nhật metadata và tài liệu. Offline: 292 unit test đạt, 75 file Python hợp lệ và 105 file nén được đối chiếu. Chưa kiểm chứng độc lập runtime gói phát hành.
- Tag phát hành: `v2.2.0`; gói tải: `NghiaTypePlugin-2.2.0.7z`.

## 03 December 2026 — Ligature horn inheritance (local 2.2.0 development test)

- Ligature Diacritics now uses the actual horned ligature as the direct source for all five tone variants of Ohorn, Uhorn, ohorn and uhorn. Preserve the selected vowel position, suffix, mark style and horned source width. If a horned source lacks artwork in any selected master, create/prepare it first and Scan again (same workflow as Base Diacritics). Existing artwork and old recipes are not overwritten. Kern Sync class matching is unchanged.
- Tiếng Việt: các dấu thanh của ligature Ơ/Ư/ơ/ư kế thừa glyph ligature có râu; tạo và chỉnh anchor glyph có râu trước, sau đó Scan lại. Không ghi đè artwork hay recipe cũ.
- Offline: 292 unit tests passed; runtime FontLab for the new horn inheritance path pending. Public version remains 2.1.5.

## 03 December 2026 — Ligature Diacritics (local 2.2.0 development test)

- Accent Composer adds a Vietnamese-only Ligature Diacritics mode. Discover underscore-separated Latin letter sequences, select a vowel position, preview and build unencoded targets from the entire ligature artwork. Preserve suffixes, quote underscore-containing names, use available `.case` marks and both stacked-mark spellings, and resolve artwork separately per master. Verify direct component references and advance width; preserve existing artwork.
- Kern Sync recognizes the accented ligature family only when its exact unaccented base (including suffix) exists. Propose membership in existing classes containing that base; retain same-side conflict checks and explicit Apply. No automatic feature rules or class writes during glyph creation.
- A shared existing attachment anchor determines the actual placement; a selected vowel position determines the generated name, not a new anchor location. Designer prepares dotless-i artwork where needed. This test does not infer words, support multi-vowel combinations in a single target, or rewrite anchors.
- Offline: 288 unit tests passed. FontLab runtime and UI validation pending. The public version remains 2.1.5 during this local test.

## 03 December 2026 — NghiaType Plugin 2.1.5

**Patch release — Stacked Marks naming selection. / Bản cập nhật — chọn kiểu tên dấu kép.**

### English

- Language Coverage → Stacked Marks offers Either name, Without _ and With _ views. Either name counts either spelling toward coverage and defaults to joined names for missing designs. The exact-name views allow creating the selected spelling independently, including `.case` variants. Copy glyph names follows the resolved target.
- Keep the existing encoding, zero-width handling, direct recipe quoting, artwork protection and independent anchor copy fix from 2.1.4. No new single-mark `.case` group, no automatic renaming or saving. The full local alias.dat is not distributed.
- Designer confirmed the Stacked Naming Test in FontLab. Release promotion changes only version metadata and documentation. Offline: 281 unit tests passed; 73 Python source files compiled. No independent FontLab runtime test of the repackaged release.
- Release tag: `v2.1.5`; asset: `NghiaTypePlugin-2.1.5.7z`.

### Tiếng Việt

- Language Coverage → Stacked Marks có ba chế độ Either name, Without _ và With _. Either name tính một trong hai kiểu tên vào độ phủ, mặc định tạo tên viết liền khi thiếu. Hai chế độ tên cụ thể cho phép tạo riêng kiểu tên đã chọn, kể cả `.case`. Copy glyph names lấy đúng tên đích.
- Giữ nguyên encoding, xử lý width bằng 0, nháy đơn trong recipe trực tiếp, bảo vệ artwork và bản sửa Copy Anchor độc lập của 2.1.4. Không thêm nhóm dấu đơn `.case`, không tự đổi tên hoặc lưu font. Không phân phối alias.dat cá nhân.
- Designer xác nhận bản Stacked Naming Test hoạt động trong FontLab. Lượt đóng gói chỉ cập nhật metadata phiên bản và tài liệu. Offline: 281 unit test đạt; 73 file Python hợp lệ. Chưa kiểm chứng runtime độc lập đối với gói phát hành.
- Tag phát hành: `v2.1.5`; gói tải: `NghiaTypePlugin-2.1.5.7z`.

## 03 December 2026 — Stacked Marks naming selector (local test, 2.1.4)

- Restore explicit creation of underscore-separated stacked mark names in Language Coverage. The Either name view retains the existing 16-design coverage logic; Without _ and With _ show exact names and allow building the missing spelling independently. The sidebar continues to count either spelling as one design. Copy glyph names uses the resolved build target. Preserve both naming conventions, zero-width checks, existing artwork, and the tested anchor fix. FontLab UI/build verification pending.

## 03 December 2026 — NghiaType Plugin 2.1.4

**Patch release — Independent anchor copies. / Bản sửa lỗi — sao chép anchor độc lập.**

### English

- Metrics & Anchors creates a fresh native anchor from the resolved coordinates and name rather than using the native pin copy constructor. Preserve anchor/cloud/mark flags and protect existing destination anchors. Dynamic positions remain copied as resolved coordinates. Verify source anchors after Apply.
- The designer confirmed the corrected Copy Anchor workflow: editing another glyph no longer reverts copied anchors, Alt-duplicated anchors can be renamed, and the final save/reopen check was reported OK. The underlying native identity/history mechanism remains unverified.
- Remove the redundant Metrics & Anchors Apply result print to FontLab Output. Retain the in-plugin report, notifications and Reports & Logs entries.
- Existing anchors copied with earlier builds are not automatically repaired. No automatic font save, no changes to the tested anchor engine, encoding, other modules or design system in this release promotion.
- Offline: 279 unit tests passed; 73 Python source files compiled. Release tag: `v2.1.4`; asset: `NghiaTypePlugin-2.1.4.7z`.

### Tiếng Việt

- Copy Anchor tạo đối tượng anchor mới từ tên và tọa độ thực tế, không sao chép toàn bộ đối tượng native. Giữ các cờ anchor/cloud/mark, bảo vệ anchor đích có sẵn, sao chép vị trí động dưới dạng tọa độ và kiểm tra anchor nguồn sau Apply.
- Người dùng xác nhận không còn hiện tượng anchor trở về vị trí cũ khi chỉnh glyph khác, có thể đổi tên anchor nhân đôi bằng Alt và báo kiểm tra lưu/mở lại OK. Nguyên nhân định danh/lịch sử nội bộ của FontLab chưa được xác minh trực tiếp.
- Bỏ dòng in kết quả Apply của Metrics & Anchors ra FontLab Output; giữ báo cáo, thông báo trong plugin và Reports & Logs.
- Không tự sửa anchor được copy từ bản cũ, không tự lưu font, không thay đổi engine anchor đã test, encoding, các module khác hay design system.

## 03 December 2026 — Anchor independence test (local, 2.1.3)

- Designer reports copied anchors reverting when editing another glyph and inability to rename Alt-duplicated anchors. Avoid the native flPinPoint copy constructor for every anchor; allocate from a fresh QPointF and retain the name, resolved coordinates and existing anchor/cloud/mark settings. Dynamic source bindings remain detached. Verify source anchors after Apply. Existing destination names remain protected; no automatic repair of previously copied anchors. Native identity/history involvement is a hypothesis, pending FontLab runtime verification.
- Tạo anchor mới từ tọa độ và tên thay vì sao chép toàn bộ đối tượng native. Không tự sửa anchor đã tạo trước đó; cần test chỉnh, nhân đôi, đổi tên và lưu/mở lại trong FontLab.

## 03 December 2026 — NghiaType Plugin 2.1.3

**Patch release — Vietnamese stacked-mark compatibility and kerning filename requirements. / Bản cập nhật — tương thích dấu kép tiếng Việt và bỏ yêu cầu tên file kerning.**

### English

- Support both joined and underscore-separated Vietnamese stacked mark names in Accent Composer and Language Coverage. Quote literal underscore-containing component names in direct recipes, including suffix variants; retain direct component readback and existing artwork protection.
- Update NghiaType.enc to 1,295 unique names, including both spellings for 16 stacked-mark designs (32 names). Coverage counts either spelling; new missing marks use joined names. No new single-mark `.case` set is added.
- Remove the literal `copy` filename requirement in Kern Sync Native and OpenType workflows. Retain saved-font, confirmation, backup and readback checks; Native writing remains locked on FontLab 9 when the required API is unavailable. No automatic font save or compile.
- Keep the Variable Check, UI, update checker and other functionality of the Kerning Filename Fix snapshot unchanged. The full local FontLab-derived alias.dat remains excluded from the public package.
- Designer-reported FontLab checks confirmed native joined-name construction and plugin underscore-name construction. The final filename-guard changes have not been verified in a live FontLab session in this packaging turn. Offline: 276 tests passed; 72 Python files compiled.
- Release tag: `v2.1.3`; asset: `NghiaTypePlugin-2.1.3.7z`.

### Tiếng Việt

- Hỗ trợ tên dấu kép tiếng Việt viết liền và có dấu gạch dưới trong Accent Composer và Language Coverage. Thêm nháy đơn cho tên component chứa dấu gạch dưới khi gán recipe trực tiếp, bao gồm hậu tố; giữ kiểm tra component và bảo vệ artwork có sẵn.
- Cập nhật NghiaType.enc thành 1.295 tên glyph không trùng, gồm hai cách đặt tên cho 16 thiết kế dấu kép (32 tên). Coverage chỉ cần một kiểu tên; dấu mới còn thiếu dùng tên viết liền. Không bổ sung nhóm dấu đơn `.case` mới.
- Bỏ điều kiện tên file phải chứa `copy` trong Kern Sync Native và OpenType. Giữ yêu cầu font đã lưu, xác nhận, sao lưu và kiểm tra đọc lại; không mở khóa ghi Native trên FontLab 9 khi thiếu API. Không tự lưu hay compile font.
- Giữ nguyên Variable Check, UI, Update Checker và chức năng của snapshot Kerning Filename Fix. Không đóng gói toàn bộ alias.dat cá nhân có nguồn gốc từ FontLab.
- Designer xác nhận recipe native tên viết liền và recipe plugin tên có gạch dưới hoạt động trong FontLab. Chưa kiểm chứng runtime FontLab cho thay đổi điều kiện tên file ở lượt đóng gói này. Offline: 276 unit test đạt, 72 file Python hợp lệ.
- Tag phát hành: `v2.1.3`; gói tải: `NghiaTypePlugin-2.1.3.7z`.

## 02 December 2026 — Kerning filename fix (test)

- Remove the `copy` filename marker from Native and OpenType kerning guards, including legacy script entry points. Saved-file, exact font/master/selection, confirmation, backup, FontLab 8 and readback checks remain. No automatic font save or compile.
- Bỏ yêu cầu tên file chứa `copy` trong Kern Sync; giữ kiểm tra font đã lưu, master, lựa chọn, xác nhận, sao lưu và đọc lại. Không mở khóa ghi Native trên FontLab 9. Giữ nguyên Dual Recipe Test và encoding.
- FontLab runtime verification pending.

## 02 December 2026 — 2.1.2 dual stacked-mark naming (local test)

- Keep both spellings of the 16 unencoded stacked marks in NghiaType.enc (32 names). Stacked Marks coverage counts either spelling, reuses existing slots and defaults to joined names for new missing marks. NativeBuild recognizes both spellings and retains the existing zero-width checks. Direct recipe construction quotes underscore-containing references and checks direct stacked components for both naming conventions. If both populated spellings are available, the letter recipe generators retain their existing underscore-first priority within a suffix.
- Encoding chứa cả hai kiểu tên cho 16 dấu kép (32 tên); Coverage chỉ yêu cầu một kiểu tên cho mỗi dấu, dùng lại glyph đã có và tạo tên viết liền khi chưa có cả hai. Giữ kiểm tra width 0, thêm nháy đơn khi tham chiếu tên có gạch dưới, kiểm tra component trực tiếp cho cả hai kiểu. Không đổi tên hoặc ghi đè artwork hiện có. File alias.dat cá nhân được sửa và cung cấp riêng, không đóng gói vào plugin.
- Offline: 269 tests passed; FontLab runtime verification pending. Public version remains 2.1.2.

## 02 December 2026 — 2.1.2 recipe fix (local test)

- Accent Composer and Language Coverage now quote literal stacked-mark glyph names containing underscores in Legacy recipes, including `.case` and custom suffixes. Quoted source recipes remain readable when remapping alternates. Existing suffix selection and fallback priorities are unchanged.
- Verify direct stacked-mark references after builds. Accent Composer can offer an explicit repair for affected Auto Layers; Language Coverage continues to preserve populated layers. The local FontLab alias.dat remains user-managed and is not included or overwritten.
- Accent Composer và Language Coverage thêm nháy đơn cho tên glyph dấu kép chứa dấu gạch dưới trong recipe Legacy, bao gồm `.case` và hậu tố tùy chỉnh. Đọc được recipe có nháy đơn khi tạo alternate. Giữ nguyên tùy chọn hậu tố và thứ tự fallback.
- Kiểm tra component trực tiếp sau khi dựng. Accent Composer có thể đề xuất sửa Auto Layer bị ảnh hưởng khi người dùng chọn Apply; Language Coverage vẫn giữ layer có artwork. Không đóng gói hay ghi đè alias.dat của FontLab.
- Offline: 266 unit tests passed (including 48 recipe cases per generator in subtests). FontLab runtime still needs verification. Public version unchanged until tested.

## 01 December 2026 — NghiaType Plugin 2.1.2

**Patch release — Sparse master previews, responsiveness and workspace availability. / Bản cập nhật — xem trước Sparse Masters, hiệu năng và trạng thái module.**

### English

- Use an exact stored glyph layer when available; otherwise prefer FontLab native interpolation. If native interpolation returns no outline for a composite, use the glyph's available master locations and component references for an experimental fallback. Missing stored layers alone are not proof of a broken variable font.
- Reuse normalized master locations and numerical interpolation data during preview gestures, coalesce coordinate updates at 50 ms, and avoid redundant outline, node and widget work. Keep the previous frame while calculating a new one; refresh on release.
- Stabilize preview baseline and scale. Move advance width into the canvas below the glyph and retain coordinate chips in the footer.
- Make master and named-instance markers interactive; preserve preview coordinates when switching between 1D Tracks and 2D Map. When Default slice only is off, plot projected locations rather than requiring an exact slice. Disable wheel-driven axis and dropdown value changes while retaining scrolling.
- Improve Font Audit naming previews for fonts with coordinate-based master names and sparse layers, preferring the active font's outlines; retain the default-master and UI-font fallbacks. Align the backup path input and Browse button.
- Disable Variable Check for static fonts and when no font is open, using variation-axis metadata and synchronizing sidebar and mini-bar availability. Unknown metadata does not automatically lock the workspace.
- Preserve the 7z-first release checker, existing font-editing engines and manual font-saving workflow. No automatic font writes are introduced by these preview changes.
- User-reported FontLab checks passed on the tested Google Sans, Google Sans Code, Noto Sans and Roboto Flex fonts after Sparse Preview Test 6. Earlier testing covered Google Sans Flex. These checks do not establish universal compatibility or exact exported-font interpolation equivalence.
- Promote the tested Sparse Preview Test 6 snapshot to public version `2.1.2` without further functional changes. Release asset: `NghiaTypePlugin-2.1.2.7z`; tag: `v2.1.2`.

### Tiếng Việt

- Ưu tiên đọc layer glyph đã lưu khi tọa độ trùng khớp; nếu không, dùng nội suy native FontLab. Khi nội suy composite không trả về outline, dùng tập master thực tế của glyph và tham chiếu component làm phương án dự phòng thử nghiệm. Thiếu layer lưu trực tiếp không đồng nghĩa variable font bị lỗi.
- Tái sử dụng tọa độ master chuẩn hóa và dữ liệu nội suy trong mỗi thao tác preview, gộp cập nhật tọa độ theo khoảng 50 ms, hạn chế đọc outline, node và cập nhật widget trùng lặp. Giữ frame cũ trong lúc tính frame mới, cập nhật lại khi thả chuột.
- Ổn định baseline và tỷ lệ preview. Chuyển advance width vào canvas bên dưới glyph, giữ chip tọa độ ở footer.
- Cho phép bấm marker master và named instance; giữ tọa độ khi chuyển 1D Tracks và 2D Map. Khi tắt Default slice only, hiển thị các vị trí chiếu trên hai trục. Lăn chuột không tự đổi giá trị trục hoặc dropdown nhưng vẫn cuộn được vùng nội dung.
- Cải thiện xem trước tên font trong Font Audit cho font có tên master chứa tọa độ và layer thưa, ưu tiên outline của font đang mở; giữ phương án dự phòng master mặc định và font giao diện. Đồng bộ kích thước ô đường dẫn backup và nút Browse.
- Khóa Variable Check với static font hoặc khi chưa mở font, dựa trên metadata trục biến thiên; đồng bộ sidebar và mini bar. Không tự khóa khi chưa đọc được metadata.
- Giữ Update Checker ưu tiên 7z, các engine chỉnh sửa font và quy trình lưu font thủ công. Thay đổi preview không bổ sung thao tác tự ghi font.
- Người dùng xác nhận các font Google Sans, Google Sans Code, Noto Sans và Roboto Flex đã test PASS sau Sparse Preview Test 6; Google Sans Flex đã được kiểm tra ở các lượt trước. Kết quả không bảo đảm tương thích mọi font hoặc nội suy chính xác tuyệt đối như font đã xuất.
- Chuyển snapshot Sparse Preview Test 6 sang phiên bản chính thức `2.1.2`, không thay đổi thêm chức năng. File phát hành: `NghiaTypePlugin-2.1.2.7z`; tag: `v2.1.2`.

Offline release checks: 260 unit tests passed; 70 Python files compiled. / Kiểm tra đóng gói offline: 260 unit test đạt, 70 file Python hợp lệ.

## 01 December 2026 — NghiaType Plugin 2.1.1

**Patch release — Update Checker UX / Bản cập nhật nhỏ — trải nghiệm kiểm tra cập nhật.**

- After a newer stable release is detected, show a primary Download action when the official version-matched 7z or ZIP archive is available. Keep the secondary View releases action. / Khi phát hiện bản ổn định mới có 7z hoặc ZIP đúng phiên bản, hiển thị nút Tải xuống chính và giữ nút Xem bản phát hành.
- Use the uploaded GitHub release asset from the configured repository; if the expected archive is unavailable, retain the release page action. Browser download only, no automatic installation. / Dùng asset đã tải lên đúng repository; nếu chưa có gói phù hợp, vẫn mở được trang phát hành. Chỉ tải qua trình duyệt, không tự cài đặt.
- Keep the 2.1.0 font engines, workspaces, palettes and layout unchanged outside the update controls. Preserve the separate English and Vietnamese README sections and encoding installation guide. / Giữ nguyên engine, các module, bảng màu và layout ngoài cụm cập nhật; giữ README tách riêng Anh–Việt và hướng dẫn cài encoding.
- Promote the public version and Macro label to `2.1.1`. Release asset: `NghiaTypePlugin-2.1.1.7z`; tag: `v2.1.1`. / Cập nhật phiên bản và nhãn Macro.

- Prefer the official `.7z` release asset; accept `.zip` as a fallback. / Ưu tiên gói `.7z`, hỗ trợ `.zip` dự phòng.

- Offline verification: 238 unit tests passed, including update asset matching and settings action callbacks with widget doubles. Actual FontLab rendering and browser download remain to be verified. / 238 unit test offline đạt; chưa kiểm chứng giao diện FontLab và tải qua trình duyệt thực tế.

## 01 December 2026 — NghiaType Plugin 2.1.0

**Milestone: stable release package, based on Beta 35. / Cột mốc: bản phát hành chính thức dựa trên Beta 35.**

### Release summary / Tổng quan

- Consolidate the existing production workspaces — Kern Sync, Accent Composer, Feature Desk, Language Coverage, Metrics & Anchors, Font Audit, and Reports & Logs — with the new Variable Check workspace. / Tập hợp các module sản xuất font hiện có cùng Variable Check.
- Retain the existing modular source structure, shared UI components, EN/VI localization, themes and font write engines. / Giữ cấu trúc module, giao diện dùng chung, bản dịch, theme và engine ghi font.
- Promote the Macro label and public version to `2.1.0`. / Chuyển nhãn Macro và phiên bản thành `2.1.0`.

### Variable Check

- Eight source audit modes: Master, Component, Interpolation, Curve Smoothness, Anchor, Metrics, Kerning, and Axis & Instance. / Tám chế độ kiểm tra source.
- Stored-layer and native compatibility evidence, grouped findings, master and glyph filters, and All / Review / Info views. / Dữ liệu kiểm tra layer, nhóm kết quả, bộ lọc master/glyph và các nhóm trạng thái.
- Cooperative GUI-thread scanning, progress reporting and cancellation; complete report data remains available when displayed results are capped. / Quét theo đợt trên luồng GUI, hiển thị tiến trình và hỗ trợ hủy; báo cáo giữ dữ liệu đầy đủ.
- Axes Profile: 1D Tracks, interactive 2D Map, stored master and named-instance selection, custom coordinates and live glyph previews. / Thanh trục 1D, bản đồ 2D, lựa chọn master/instance, tọa độ tùy chỉnh và xem trước glyph.
- Unicode/glyph-name input, shared em scale and baseline, experimental composite interpolation fallback. / Nhập Unicode hoặc tên glyph, tỷ lệ và baseline nhất quán, nội suy composite thử nghiệm.

### UI and reliability / Giao diện và độ ổn định

- Shared two-row selector headers, common All/Clear actions, unified slider styling and reduced preview clutter. / Đồng bộ header hai hàng, nút chọn, slider và tinh giản preview.
- Treat missing or blank OpenType `kern` data as an expected not-compared state instead of leaving stale synchronization results. / Xử lý trường hợp chưa có feature kern mà không giữ kết quả đối chiếu cũ.
- Restore the Accent Composer selector width binding after the Beta 29 startup regression; remove the legacy Native header post-install override in Beta 35. / Khắc phục lỗi khởi động do biến chiều rộng và đoạn ghi đè header Native.

### Packaging and distribution / Đóng gói và phân phối

- GitHub repository target: `nghiatype/NghiaType_Plugin`; stable tag: `v2.1.0`; release asset: `NghiaTypePlugin-2.1.0.zip`. / Tên repo, tag và file phát hành.
- The stable-only update checker treats the final `2.1.0` version as newer than `2.1.0-beta.35`; it reports updates and opens release pages, without downloading or installing files. / Updater nhận bản chính thức mới hơn Beta 35, không tự cài.
- Retain `NghiaType.enc` (1,279 unique glyph names), the 26-line optional Latin Correction and its diff, plus third-party Google data notices. / Giữ encoding, recipe bổ sung và thông báo nguồn dữ liệu.
- Exclude the full local FontLab-derived `alias.dat` and Python caches from public packaging. / Không phát hành toàn bộ alias gốc và cache Python.

### Verification and known limits / Kiểm chứng và giới hạn

- Original stable package: 224 offline unit tests passed; 70 Python files passed syntax validation, according to the release packaging record. / Bản đóng gói chính thức đã qua 224 unit test offline và kiểm tra cú pháp 70 file Python theo hồ sơ đóng gói.
- FontLab 8 on Windows remains the primary environment; FontLab 9 Native kerning writes are locked when the required API is absent. / FontLab 8 là môi trường chính; khóa ghi kerning Native trên FL9 khi thiếu API.
- Source audit findings are advisory, and composite interpolation remains experimental. / Kết quả audit cần được xem xét; nội suy composite vẫn thử nghiệm.
- Offline checks do not substitute for real FontLab runtime testing; native recipe behavior with a stock alias configuration and final DPI-specific rendering remain unverified independently. / Chưa xác minh độc lập toàn bộ hành vi recipe với alias mặc định và giao diện trên các DPI thực tế.
- Font Save/Compile remains manual. No runtime engine or UI changes are introduced by this documentation revision. / Người dùng chủ động Save/Compile; lần cập nhật tài liệu không đổi engine hoặc UI.

### Original release packaging note / Ghi chú đóng gói ban đầu

Official release package based on Beta 35. The runtime UI, font engines, localization, themes and repertoire data are unchanged. Promote the public version and Macro label to `2.1.0`; retain the exact existing stable-release endpoint (`nghiatype/NghiaType_Plugin`) so installed previews can discover the release. Public packaging omits the full local FontLab-derived `Resources/Recipes/alias.dat` and Python caches, while retaining the encoding and optional Latin Correction. Refresh the public README and resource installation notes. Offline verification only; live FontLab and GitHub publication are not performed by the packaging process.

## 2.1.0 Alpha 04 — Stored Interpolation Compatibility (30/11/2026)

- Component and Interpolation Audit share a fresh read-only inventory within an interpolation scan; Master Audit remains unchanged. Native compatibility is now owned by Interpolation Audit and includes outline glyphs. Component Audit checks mixed layers and linear transform parity. Interpolation Audit includes linked structural evidence and reports sparse layers as unverified/review; no midpoint geometry yet.
- No source writes, no auto export, no workers touching FontLab objects. Runtime verification and performance measurements pending.

## 30 November 2026 — 2.1.0 Alpha 03.1

- Component Audit now groups findings by glyph, prioritizes structural and native compatibility findings, and expands to per-master evidence. Category, master and search filters; Copy report keeps all raw findings.
- Suspected structural sources and dependent compatibility glyphs use the union of observed stored component references. Relationships are not proven causes; dependency lists span all masters regardless of filters.
- Prefer the documented `flPackage.defaultMaster` when it matches the master inventory and the glyph has a readable stored layer there. Fall back to the first readable stored layer, reporting each reference; no source modifications.
- Existing Master Audit and write engines unchanged. FL8/FL9 runtime UI and reference selection require verification.

## 30 November 2026 — 2.1.0 Alpha 03

- Add read-only Component Audit within Variable Font QA; existing Master Audit unchanged. Inspect stored layers only, resolve explicit master references, report nested chains, cycles, missing glyphs, transforms, structure differences and native strong compatibility. Sparse/unknown results are review, not certified export failures.
- Regression context: FL8 round-trip of Glyphs-built CDA Independence VAR reported the same 30 non-matching glyphs under Keep all / Decompose all and nonspacing import ON/OFF. Root cause not yet verified; no source repair. FL9 export unavailable in user test.
- No changes to stable writers. Mock tests and syntax validation; native host verification pending.

# 30/11/2026 — 2.1.0 Alpha 02

- Move Master Audit into standalone Variable Font QA workspace before Reports & Logs; restore Language Coverage UI from 2.0.0.
- Distinguish stored and interpolated artwork, blank width checks and unresolved or empty interpolation results.
- No explicit source writes; abort if observed glyph inventory or state changes during interpolation.
- Native full compatibility audit and Fontspector integration remain planned. FL8/FL9 runtime pending.

# 30/11/2026 — 2.1.0 Alpha 01

- Added read-only MasterParity engine and Language Coverage report dialog, EN/VI.
- Stable-only update checker accepts installed alpha version identifiers; stable release of the same version is an upgrade.
- No writer changes. FL8/FL9 runtime verification pending.

# NghiaType Development Log / Nhật ký phát triển

This log records the Kerning Studio milestones, release-level changes, and safety constraints. It is intended to accompany [README.md](README.md).

Tài liệu ghi lại những cột mốc phát triển Kerning Studio, thay đổi theo từng phiên bản và các nguyên tắc an toàn. Đọc cùng với [README.md](README.md) để có đầy đủ bối cảnh.

## 23 November 2026 — Glyph Studio 1.9.5 UI milestone / 23.11.2026

**Status: Glyph Studio UI/UX provisionally approved in FontLab 8; wider engine coverage still requires real-font validation.**  
**Trạng thái: Tạm chốt giao diện và workflow Glyph Studio trên FontLab 8; chưa xem toàn bộ khả năng của engine là đã kiểm chứng.**

### Completed today / Kết quả hôm nay

- Separated **Glyph Studio tab UI** (`NghiaType_GlyphStudio_Tab_V2.py`) from **Glyph Studio engine** (`NghiaType_GlyphStudio_Engine_V2.py`), with one main GUI entry point. Existing Kerning Studio logic was retained.  
  Tách **UI của tab Glyph Studio** khỏi **engine Glyph Studio**, giữ một GUI chính và không viết lại logic Kerning Studio đã hoạt động.
- Refined the visual system against an **interactive HTML reference** and screenshots from FontLab 8: compact mode tabs, balanced controls, native/system icons, cleaner family rows, aligned dropdowns and buttons, and consistent sizing with Kerning Studio.  
  Tinh chỉnh giao diện theo **HTML tương tác** và ảnh chụp FontLab 8: chuyển chế độ gọn, nút đồng đều, icon hệ thống, danh sách family rõ ràng, đồng bộ kích thước với Kerning Studio.
- Made **Scan → review/select → Apply** easier to understand: show a useful empty state before selection, distinguish pre-scan from completed results, show actionable targets, and report **All set** only when the scan finds no pending or review items.  
  Làm rõ luồng **Scan → xem/chọn → Apply**: hướng dẫn khi chưa chọn family, phân biệt trạng thái chưa quét với đã hoàn tất, tập trung vào target cần xử lý; chỉ báo **All set** khi đã quét và không còn mục cần tạo hoặc xem lại.
- Improved the display of already-matching recipes and the explanation of **REVIEW** results, including potential recipe aliases such as `dotbelow` / `dotbelowcomb`.  
  Cải thiện cách nhận diện và giải thích recipe đã khớp hoặc cần xem lại, gồm những tên mark có thể là alias như `dotbelow` / `dotbelowcomb`.
- Added or expanded code paths for **Base Diacritics**, language-group recipe proposals, mark-style choices (`.case`/standard), selectable targets, and multi-family planning. These are implementation milestones, not a claim of full FontLab runtime coverage.  
  Bổ sung/mở rộng mã cho **Base Diacritics**, nhóm ngôn ngữ, cách chọn mark (`.case`/standard), chọn target và multi-family; chưa xem đây là chứng nhận tương thích toàn bộ trên FontLab.
- Added an optional **Kerning visual layout companion** (`NghiaType_Kerning_Layout.py`) so the existing Kerning workflow can share the Glyph Studio visual language without rewriting its writer.  
  Thêm module **Kerning Layout** chỉ phụ trách trình bày để giao diện đồng bộ, không viết lại writer Kerning.

### Verification and boundaries / Kiểm chứng và giới hạn

- The user reviewed the evolving UI directly in **FontLab 8**, and accepted the compact mode tabs and overall visual direction.  
  Giao diện đã được xem và tinh chỉnh trực tiếp trong **FontLab 8**; đã tạm thống nhất bố cục và định hướng chung.
- Earlier **Glyph Studio Alpha 09** successfully created 22 E/E.001-related glyphs with readback PASS for 11/11 targets. This is earlier verified evidence, not a new end-to-end test of all features today.  
  Kết quả đã có từ **Alpha 09**: tạo 22 glyph liên quan nhóm E/E.001, readback PASS 11/11 target; không đồng nghĩa mọi chức năng mới đều đã kiểm chứng.
- FontLab runtime behavior for multi-master, all languages/aliases, mark placement, UI repaint after Apply, and every new engine branch remains to be confirmed where relevant.  
  Còn cần xác minh những trường hợp multi-master, các nhóm ngôn ngữ/alias, vị trí dấu, cập nhật Font Window và các nhánh engine mới khi sử dụng thực tế.
- No automatic Save/Compile. Preserve existing hand-drawn glyphs, avoid arbitrary Apply locks, and allow users to rescan after partial operations.  
  Không tự Save/Compile; tôn trọng glyph đã vẽ tay, tránh khóa Apply vô lý, cho phép quét lại để tiếp tục sau thao tác một phần.
- Keep stable modules and historical `.py` files unchanged for now; reorganize into `modules/<feature>/` only after the features stabilize.  
  Chưa dọn hoặc thay đổi các module/file cũ đã ổn định; chỉ tổ chức lại thành thư mục module khi các tính năng đã vững.

### Next / Việc tiếp theo

- Prioritize **OpenType Studio**: clear feature/class inspection, missing/extra glyph detection, ordering and references, then a practical editing workflow.  
  Ưu tiên **OpenType Studio**: đọc class/feature trực quan, tìm glyph thiếu/thừa, kiểm tra thứ tự và tham chiếu, sau đó mới mở rộng thao tác sửa.
- Later revisit existing modules for broader glyph/recipe support and **Specific-first Native Kerning** proposals. The Specific-first rules are ideas under review, **not implemented or released yet**.  
  Sau đó mở rộng hỗ trợ recipe/glyph và cân nhắc **Specific-first Native Kerning**; đây mới là đề xuất, **chưa phải chức năng đã triển khai**.
- When shipping a stable release, use a clear main entry point such as `NghiaType_1.9.5.py`; companion filenames remain as expected by imports.  
  Khi phát hành ổn định, dùng tên file GUI chính đơn giản như `NghiaType_1.9.5.py`; giữ đúng tên các module mà GUI import.

---

## 1.9.5 — 20 November 2026 / 20.11.2026

**Status: Kerning Studio workflow finalized.**  
**Trạng thái: Hoàn thiện quy trình làm việc của Kerning Studio.**

### Added and refined / Hoàn thiện giao diện

- Completed the three-step **Native classes → Cross-check → OpenType sync** workflow.  
  Hoàn thiện quy trình ba bước **Native classes → Cross-check → OpenType sync**.
- Simplified workspace lists: clear glyph names, compact `Left` / `Right` and `+N` capsules, and subtle row dividers.  
  Tinh giản danh sách: làm nổi bật tên glyph, gom nhãn `Left` / `Right` và số lượng `+N` vào capsule, thêm đường chia nhẹ giữa các hàng.
- Improved Cross-check hierarchy: **In sync** has a green background and white text, while **Differs** and review warnings use distinct colors.  
  Làm rõ mức độ ưu tiên trong Cross-check: **In sync** nền xanh chữ trắng; **Differs** và các cảnh báo dùng màu riêng, dễ nhận biết.
- Separated shared-class explanations into **dedicated warning cards**.  
  Đưa lý do class OpenType dùng chung vào **khung cảnh báo riêng**, tránh lẫn trong một đoạn mô tả dài.
- Locked selections use a system icon and disabled/muted controls. Locked table surfaces stay white rather than forming a square pink overlay.  
  Khi khóa lựa chọn, giao diện dùng icon hệ thống, vô hiệu hóa và làm mờ vùng chọn; nền bảng vẫn trắng, không tạo mảng hồng hình vuông.
- Removed redundant table headings, duplicate status messages, bottom notes, and the **NATIVE + OPENTYPE** chip.  
  Loại bỏ hàng tiêu đề thừa, thông báo trạng thái trùng lặp, ghi chú dưới thanh Close và chip **NATIVE + OPENTYPE**.
- Added the stable subtitle **“Keep your Native and OpenType kerning classes in sync.”**  
  Sử dụng câu giới thiệu cố định **“Keep your Native and OpenType kerning classes in sync.”**
- Retained contextual **Report / Details / FEA details** controls for technical information.  
  Giữ báo cáo kỹ thuật trong các nút **Report / Details / FEA details** đúng ngữ cảnh.

### OpenType confirmation and backup UX / Xác nhận và sao lưu

- **Changed the order:** explain the operation in a confirmation dialog **before** the Save As picker appears.  
  **Đổi thứ tự UX:** hiển thị hộp thoại giải thích và xác nhận **trước khi** mở cửa sổ chọn nơi lưu.
- The backup is explicitly a separate **OpenType `kern` `.fea` file**, not a font save operation.  
  Nói rõ đây là **file backup `.fea` của tính năng OpenType `kern`**, không phải lưu file font.
- Users choose a **new backup destination** after confirming; the guarded writer then handles the update.  
  Người dùng chọn **nơi lưu bản backup mới** sau khi xác nhận; sau đó bộ ghi dữ liệu có bảo vệ mới được phép tiếp tục.
- Canceling either confirmation or file selection stops the operation without adding glyphs.  
  Hủy ở một trong hai cửa sổ sẽ dừng thao tác và **không thêm glyph**.
- Kept acknowledgment, fresh preflight, exact readback, and manual font Save.  
  Giữ nguyên xác nhận bắt buộc, kiểm tra an toàn mới nhất, đọc lại kết quả chính xác và lưu font bằng tay.

### Reliability fixes carried into 1.9.5 / Các lỗi đã khắc phục

- Kept **Scan again** in the main guidance banner, preventing a duplicate floating button after a completed round.  
  Giữ **Scan again** trong khung hướng dẫn chính, không để nút quét bị trôi lên góc trên sau khi hoàn thành workflow.
- Preserved completed OpenType results until the user deliberately starts a new Native scan.  
  Giữ kết quả OpenType đã hoàn thành cho đến khi người dùng chủ động quét Native lại.
- Prevented verified readback rows from becoming editable selections.  
  Không cho các hàng kết quả đã xác minh quay lại trạng thái chỉnh sửa.
- Fixed secondary-dialog **Close** callbacks that received PythonQt's `clicked(False)` argument incorrectly.  
  Sửa lỗi nút **Close** do PythonQt truyền tham số `clicked(False)` không phù hợp với `accept()`.
- Removed the unused Qt `?` title-bar hint in report and confirmation dialogs.  
  Bỏ dấu `?` không có tác dụng cạnh nút đóng ở các hộp thoại.
- Fixed duplicated/overlapping status capsules by rendering one badge per result cell.  
  Sửa tình trạng capsule chồng chữ hoặc xuất hiện hai lần trong cùng ô kết quả.
- Avoided opacity effects that previously painted old table contents over another tab.  
  Bỏ hiệu ứng làm mờ gây lỗi nội dung bảng cũ bị vẽ đè lên tab khác.

### Safety boundaries retained / Nguyên tắc an toàn giữ nguyên

- **Native V2:** retains its scanner, planner, guarded writer, and live safety recheck before changes.  
  **Native V2:** giữ nguyên bộ quét, lập kế hoạch và bộ ghi an toàn; luôn kiểm tra lại dữ liệu đang mở trước khi thêm glyph.
- **Cross-check:** is read-only; comparing never grants write permission.  
  **Cross-check:** chỉ đọc; kết quả đối chiếu không tự cấp quyền ghi dữ liệu.
- **OpenType sync:** requires eligible selections, matching preflight, a new `.fea` backup path, FontLab 8 copy-only guarded writing, and readback.  
  **OpenType sync:** chỉ ghi khi lựa chọn hợp lệ, preflight khớp, có nơi lưu backup `.fea` mới, đúng bản COPY FontLab 8 và xác minh kết quả sau khi ghi.
- **No automatic Save or Compile.** Unverified or possibly partial writes produce **DO NOT SAVE**.  
  **Không tự Save hoặc Compile.** Nếu kết quả không xác minh được hoặc có nguy cơ ghi một phần, giao diện sẽ báo **DO NOT SAVE**.
- Shared and ambiguous classes cannot be force-synced automatically.  
  Class dùng chung hoặc không xác định rõ không được tự ép đồng bộ.

### Verification / Kiểm thử

- Nine offline regression suites passed in the development workspace, including selection locking, cancellation of both confirmation stages, Native re-scan, row and capsule rendering logic, round-completion state, and the backup-dialog sequence.
  
  Đã vượt qua chín bộ kiểm thử offline, bao gồm khóa lựa chọn, hủy ở cả hai bước xác nhận, quét lại Native, trạng thái hàng/capsule, kết thúc workflow và thứ tự hộp thoại backup.
- The FontLab/PythonQt rendering and full end-to-end font-writing flow must still be exercised on a **disposable FontLab 8 test copy** when moving the release to a different environment.
  
  Khi chuyển bản phát hành sang môi trường khác, vẫn cần kiểm tra hiển thị PythonQt và luồng ghi font thực tế bằng **bản COPY thử nghiệm trong FontLab 8**.

## 1.9.4 Beta — 18–20 November 2026 / 18–20.11.2026

**Focus: UI/UX refinement and consolidated Kerning Studio shell.**  
**Trọng tâm: tinh chỉnh UI/UX và gom ba bước vào một giao diện Kerning Studio.**

- Consolidated Native classes, Cross-check, and OpenType sync into one desktop workflow.  
  Gom Native classes, Cross-check và OpenType sync vào một workflow chung.
- Introduced contextual guidance, action states, separate reports, and read-only summaries.  
  Bổ sung hướng dẫn theo trạng thái, hành động rõ ràng, cửa sổ report riêng và tóm tắt chỉ đọc.
- Refined colors, class labels, checkboxes, list spacing, window layout, and feedback using the Material 3 light theme.  
  Tinh chỉnh màu sắc, nhãn class, checkbox, khoảng cách, bố cục và thông báo theo Material 3 light theme.
- Added **Check → Lock → Confirm** for Native and independent OpenType preflight safeguards.  
  Hoàn thiện quy trình **Kiểm tra → Khóa → Xác nhận** của Native và kiểm tra độc lập của OpenType.
- Verified fresh-scan behavior after OpenType sync to avoid stale **Add glyphs** actions.  
  Kiểm tra việc quét vòng mới sau OpenType sync để tránh nút **Add glyphs** cũ còn xuất hiện.

## Earlier development milestones / Các cột mốc trước đó — November 2026

- Developed and tested **Native Kerning V2** operations for existing FontLab groups.  
  Phát triển và thử nghiệm **Native Kerning V2** với các nhóm kerning có sẵn trong FontLab.
- Built read-only **Native ↔ OpenType `kern`** Cross-check with kerning-side awareness.  
  Xây dựng Cross-check **Native ↔ OpenType `kern`** ở chế độ chỉ đọc và có phân biệt hai phía kerning.
- Added selective OpenType preview, safety preflight, `.fea` backup, and exact readback for FontLab 8 copies.  
  Bổ sung xem trước OpenType có chọn lọc, kiểm tra an toàn, backup `.fea` và đối chiếu kết quả chính xác trên bản COPY FontLab 8.
- Kept the GUI shell separate from the V1/V2/V3 engines.  
  Tách giao diện khỏi các engine V1/V2/V3 để việc sửa UI không vô tình thay đổi phần xử lý dữ liệu quan trọng.
- Investigated FontLab 9; guarded Native/OT writes remain **experimental**.  
  Nghiên cứu FontLab 9; thao tác ghi Native/OpenType có bảo vệ vẫn ở mức **thử nghiệm**.

## Known limits / next review / Giới hạn và hướng phát triển

- **FontLab 9 writing** requires additional implementation and tests.  
  Cần tiếp tục nghiên cứu và kiểm thử khả năng **ghi dữ liệu trên FontLab 9**.
- Complex `.fea` syntax and compiled GPOS lookups remain outside guaranteed Cross-check coverage.  
  Cross-check chưa bảo đảm hỗ trợ cú pháp `.fea` phức tạp hoặc lookup GPOS đã biên dịch.
- Re-test using a fresh copy after upgrading FontLab or companion engines.  
  Nên kiểm tra lại trên bản COPY sạch khi nâng cấp FontLab hay thay đổi các engine đi kèm.

---

**Release principle:** Never let a prettier interface weaken permission checks, backups, user confirmation, or readback.  
**Nguyên tắc phát hành:** Giao diện đẹp hơn không được đánh đổi bằng việc giảm kiểm tra an toàn, bỏ backup, bỏ xác nhận hoặc bỏ xác minh kết quả.


## 26.11.2026 — 1.9.5 UI Preview 01

- Reorganized runtime modules; short filenames, unchanged engine implementations.
- Replaced Restore strip with Mini Floating Bar. Existing workspace widgets are reused.
- Default shell target 1200 x 760; minimum retained 1180 x 650 until host testing.
- Existing history above is retained verbatim; old filenames are historical.
- Pending: FontLab 8/9 UI smoke test and subsequent module layout refinement.

## 26.11.2026 - 1.9.5 UI Preview 02

- Preview 01 smoke test accepted by user.
- Shared Tropical tokens and compact component helpers; English shell label dictionary as groundwork for future localization.
- Compact Kerning metrics, guidance, table spacing and inspector; sidebar spacing reduced. Existing widget bindings and writer logic preserved.
- Mini actions and geometry unchanged. No new language or report engines.
- Pending real FontLab smoke/regression testing; Glyph and OpenType layout refinement remain separate.


## 26.11.2026 — UI Preview 03 (layout correction)

- Sidebar toggle: 204 px expanded / 56 px collapsed, independent of Mini Floating Bar. Current workspace stays live.
- Navigation follows mockup order 01–05; Language Coverage (04) remains disabled, Reports (05) remains a placeholder.
- Kerning uses horizontal metric chips, segmented tabs with responsive toolbar wrapping, existing Scan in toolbar, dedicated selection strip and draggable Native split view.
- Existing text filter retained: the mockup's multilingual and alternate scope data is not implemented by this UI-only patch.
- Preserve the existing Mini and all module engines. Glyph/OpenType module-specific layout and shared theme migration remain pending.
- Syntax and source diff verified; FontLab PythonQt rendering, resizing and actual interaction remain untested here.

## 26.11.2026 — UI Preview 04 (OpenType visual master)

- The accepted OpenType page stylesheet is now the shared visual master in `ui/Theme.py`. Existing OpenType widgets, workflow and palette are retained.
- Resolve the UI and monospace font once for the whole shell; prefer Segoe UI Variable Display / Segoe UI Variable and Cascadia Mono / Consolas on Windows. macOS resolves Qt system fonts. No external font packs. Existing Windows system icons retained; SF Symbols integration remains untested/not implemented.
- Kerning uses the same named segment, panel, button and section-header styles. Its existing contextual actions move to the bottom, all three steps have resizable panels, and Scan stays in the toolbar. Existing selection, safety checks and Apply handlers retained.
- Glyph: mode and Scan toolbar, inline metric counts, separate language filters, resizable family/recipe panes, compact options and Apply in the preview footer. Existing target selection and recipe logic retained.
- Sidebar collapse and mini bar behavior retained. No Language Coverage, Reports engine, theme picker or translation feature added.
- Static validation only; FontLab 8/9 PythonQt runtime and visual comparison still require a real host. Some module-specific state colors remain hardcoded; full theme switching is deferred.


## UI Preview 05 — 26 November 2026

- Corrections based on FontLab screenshots of Preview 04. Kerning guidance is above the filter and workspace, as in the HTML.
- Reuse OpenType component styles; one native UI family; explicit pixel-sized text roles; retain separate system icon and monospace families.
- Fix clipped Kerning tabs and Glyph language chips, align Glyph panels, use the same badge layout for planned module 04, refine Mini typography.
- All eight engine/core/reader/writer files byte-identical to Preview 04. No writer changes. Python syntax and stylesheet generation checked; actual FontLab render, SF Symbols, and regression testing not verified. Multi-language Kerning engine still out of scope.

## UI Preview 06 — 2026-11-26
- Fit segmented controls to bold text metrics; no ignored widths.
- Glyph toolbar: inline metrics and Scan; stack when narrow.
- Validation: side-by-side Checks and Diagnostic Results, FEA filters on two rows.
- Render missing Windows system icons as pixmaps; readable fallback.
- Eight engine/core/reader/writer files unchanged. FontLab runtime not tested.

## UI Preview 07 — 26 November 2026

- Shared component geometry: header 72, segment 48 / tab 36, Scan 36, metrics 36, banner minimum 60 logical px (expands for wrapped text).
- Kerning and Glyph use the same toolbar reflow; navigation and Scan stay on row 1 while metrics alone wrap.
- Validation has an independent vertical splitter between checks/diagnostics and FEA output. Three primary FEA filters match the HTML (All, Lookups, Features); the earlier group filters remain in a dropdown. No global writer added.
- Existing OpenType visual master, native fonts and icon families retained.
- Source syntax, shared toolbar logic with test doubles and engine-file hashes checked. Actual PythonQt/FontLab rendering and writer regression remain unverified.

## UI Preview 08 — 26 November 2026

- Shared navigation now uses an explicit local visual-master style, regular/bold text measurements, extra horizontal clearance and a minimum rather than a fixed maximum width.
- Kerning: compact metrics beside Scan when space permits; redundant Selected chips hidden; search and All/Clear restored to Browse classes; Native list row spacing increased.
- Validation: separate tinted panel headers, neutral left-aligned category rows with state icons, compact FEA header/filters and single-line source-block list. Existing category and group filtering, code copy and jump actions retained.
- UI-only changes; actual FontLab/PythonQt rendering and regression testing still required.

## UI Preview 09 — 26 November 2026

- Refresh reference: five updated HTML mockups supplied 26 November.
- Shared navigation: joined, white segmented control; fixed common height, same text weight in all states, text-based minimum widths. Sidebar: full primary selected row, unboxed numerals, compact font context with actual glyph count when available.
- Kerning: retain search in Browse classes, 36 px rows, remove redundant toolbar counts; keep scan-specific counts and existing handlers. Glyph: retain only Pending and Review in toolbar, outline-style language filters; retain real recipe results.
- Validation: 3:9 category/detail layout, trailing count and status per category, diagnostic status/action row, three FEA filters. Granular feature-group filters remain accessible via right-click on the FEA list. FEA source order is not represented as shaping execution order.
- No new engine, writer, language coverage, backup/restore, or global compile functionality. No mock data inserted. Native system typography/icons and Mini behavior retained.
- Validation performed: Python AST parsing and archive integrity, changed-file review, byte comparison of all unchanged engine/core/reader/writer modules. FontLab/PythonQt visual, DPI, interaction, and writer regression tests remain unverified in this environment.

## UI Preview 10 — 26 November 2026

- Unified segmented control height, overall width, equal-width cells, and horizontal padding across the three Studios. System font metrics establish the shared width; the active state fills its cell.
- Native workspace: remove redundant header hints (retained as hidden compatibility labels); align panel header heights and keep search in Browse classes.
- OpenType Classes: remove Compare/Grid switcher and Grid rendering. Keep ordered-member table for unpaired classes and existing compare/editor for paired classes.
- Validation: remove underlying duplicate table text, keep one rendered description, size rows to wrapped text, constrain severity badges.
- Static syntax and byte comparison against Preview 09 only. Real FontLab/PythonQt render and DPI remain unverified.

## UI Preview 11 — 26 November 2026

- Glyph Base Letters dropdown now reads All / Uppercase / Lowercase; index-based All and case filtering unchanged.
- OpenType Features: compact counted header, separated order-action strip, small buttons and a single-row Linked Classes callout. Mapping details remain in the tooltip; navigation to Classes remains available as a compact action.
- Feature title and Remove grouped; search moved beside the title/summary, filter chips shown when useful. Descriptions use the supplied refreshed HTML. No change to scan counts or writer logic.
- Static checks only; real FontLab rendering remains unverified.


## UI Preview 12 — 26.11.2026

UI-only: unified OpenType action height (36 logical px), single-line feature title and metadata with full-text tooltips, one-line class pair bar with dividers, ASCII sidebar separator and live FontLab version display (host metadata / Windows executable resource fallback; unknown build is not guessed). Base Diacritics retains All / Uppercase / Lowercase from Preview 11. Engines and writers unchanged. FontLab runtime / DPI and Windows version-resource fallback still require host verification.


## UI Preview 13 — 26.11.2026

- OpenType action controls: matching fixed widget and QSS content heights (36 px outer); remove conflicting zero minimum height.
- Restore rounded feature filter pills; use explicit styles rather than clearing the local style. Match search to action height.
- Preserve Compare-only class view from Preview 10; no engine or writer changes.
- Static verification only; FontLab rendering remains to be checked.


## UI Preview 14 — 26.11.2026

- Cross-check: remove vertical item padding only for audit rows, reserve 36 logical px and vertically center status badges.
- OpenType Classes: flush pair bar and comparison table/header to the panel edge, preserve internal padding and full-width dividers. Edit table follows the same edge alignment.
- Sidebar and OpenType metadata: middle-dot separators via Unicode escape, not literal encoded bytes.
- Static checks only; actual FontLab rendering remains unverified. No engine/writer changes.


## UI Preview 16
- Shared 36px rows / 13px system UI text; plain Cross-check status; Glyph and OpenType table typography; diagnostic-first Validation and collapsible FEA.
- UI only; FontLab runtime verification pending.

## UI Preview 17

- Validation: left-column summary and check filters, right-column scrollable diagnostic rows.
- Native warning icon U+E7BA, retain tick for Passed; information uses info icon.
- Existing validation records, navigation actions and FEA controls retained. No engine changes.
- Static syntax checks only; FontLab visual verification pending.


## UI Preview 19

- Remove redundant FEA summary row; retain ordering metadata in the heading tooltip. Prefix/source, Copy All FEA and filter behavior unchanged.
- Glyph family list: remove duplicate inner border; preserve five-column layout and read source/alternate from their respective columns for selection and counts.
- UI-only changes; FontLab runtime and visual verification pending.

## UI Preview 20

- Remove the FEA Output workspace from Validation; diagnostic results use the available height. Individual feature and lookup source inspection remains in Features.
- Remove colored backgrounds and borders from notification icons in all three Studios; preserve native symbols and semantic colors.
- Enable white / Tropical surfaceContainerLow alternating rows in Kerning, Glyph and OpenType data views; retain selection colors.
- UI-only; 16 Python files pass static syntax checks. FontLab rendering and runtime behavior remain unverified.

## UI Preview 21

- Features: use native tick/warning/info icons for row status; retain exact status and rule-type details in tooltips and internal selection data.
- Replace feature-header Remove with Sort in Classes for detected native class pairs; route to the existing Classes comparison view.
- Edit mode: per-feature trash icon, with existing removal confirmation and writer; prefix and lookup rows remain pinned.
- Existing Auto Sort scope, engine, and writer unchanged. Static checks only; FontLab PythonQt rendering and mouse interactions require runtime testing.


## UI Preview 22

- OpenType browse lists: white rows, selection and hover retained; data tables retain alternating backgrounds.
- Validation category selection is exclusive and repainted before diagnostics rebuild; browse tags update only when their selection state changes.
- Shared combo popup uses opaque white surfaces and rounded items, with a square outer popup to avoid black corner artifacts.
- UI-only. FontLab PythonQt rendering requires runtime verification.


## UI Preview 23

- Linked Classes shows the selected class substitution as inline FEA (with a tooltip for long mappings).
- Manual substitution authoring is not implemented in this build. Engine and writer unchanged.


## UI Preview 24

- Validation count badges share the selected/idle styling used by Classes.
- Shared Lookups: separate browser and detail pane, selected type badge, references above the table, existing edit action above and FEA actions in the footer.
- Existing lookup writers and manual substitution authoring scope unchanged. Static checks only.


## UI Preview 25

- Shared Lookups: edge-to-edge rule table with full-width separators, padded header/footer only.
- Used in and Edit lookup share a single toolbar; explicit white viewport and link body remove inherited gray surfaces.
- Existing functionality and writers unchanged. Runtime appearance requires FontLab verification.


## UI Preview 26 — Add Substitution (27.11.2026)

- OpenType Features: Add rule opens a searchable inventory of existing glyphs, including unencoded glyphs. Source accepts glyph names or Unicode text; optional target suggestions are based on existing names.
- Supports flat single, ligature, alternate, and one-marked-glyph contextual substitutions, within supported feature types. Class-based, generated, scoped lookup and complex/mixed rule blocks are not edited through this picker.
- New rules stay pending until Apply; use right-click to remove pending rules. FEA Block previews the draft. Scan resets pending edits. Apply uses the existing scoped feature writer and readback. No glyph creation, auto-save or auto-compile.
- Offline validation: Python syntax and synthetic FEA parse / conflict cases. FontLab PythonQt interaction and real writeback still require testing.


## UI Preview 27 — Edit / Remove rules

Right-click supported literal substitutions to edit with Glyph Picker or stage removal. Undo change before Apply; FEA Block previews the draft. Class-based and complex scopes remain protected. Select all missing appears only when candidates exist. Existing scoped feature writer retained; no auto-save. Static and isolated engine tests passed; FontLab runtime not verified.


## UI Preview 28 — Rule interaction polish

- Rule context menu uses system icons, muted hover and red Remove action. Staged removal disables the row and hides its status icon; right-click Undo remains available.
- Add/Edit dialog uses a split glyph inventory and rule fields, with source/substitute insertion columns and FEA preview. Existing supported types and writer unchanged.
- FontLab runtime verification pending.


## UI Preview 29 — Linked selector and menu polish

- Shorten the Linked label and elide closed class selectors using font metrics. Full names and keys remain unchanged; hover shows the full name.
- Rule context menu: 44 px action height, 14 px text, 18 px system icons, increased padding.
- Suggest target uses Segoe Fluent U+E794. No engine or writer changes. FontLab rendering not yet verified.


## UI Preview 30 — Feature descriptions and ccmp

- Context menu uses 52 px rows, 15 px UI text, 20 px system icons and more padding.
- Short descriptions for known OpenType features, including size, ccmp, mark and mkmk.
- Glyph Picker adds Multiple substitution and enables literal Ligature/Multiple rules in flat ccmp features. Existing glyphs only. Preserve source order; reject duplicate/conflicting rules and overlapping composition prefixes. Class-based, generated and scoped/lookup-based features remain protected. Existing feature writer unchanged.
- FontLab runtime rendering and actual writeback require verification.


## UI Preview 31 — Add Feature and Stylistic Set names

- Compact context menu (42 px rows, 14 px text, 18 px system icons).
- Add Feature uses the shared dropdown and optional ss01–ss20 name field.
- Names are serialized as featureNames metadata with the first rule/class mapping Apply. Flat named stylistic sets remain editable after Scan.
- FontLab runtime and export verification pending.


## UI Preview 32 — Dialog title bars

- Remove the unused context-help (?) button from plugin-owned dialogs, including Add/Edit substitution, FEA Block, lookup editor, input, confirmation and report dialogs. Keep native title bars and close buttons.
- Share dialog preparation via Components.py. Native OS file pickers and standard message boxes retain their normal platform chrome.
- No engine, writer or layout changes. FontLab runtime verification pending.


## UI Preview 33 — Contextual picker and native captions

- Context sequence arranged Before / Source / After, active-field picker and FEA preview. Glyph names and Text mode retained; class expressions remain unsupported by the existing manual rule engine.
- Main window requests native minimize/maximize/close; Windows 11 DWM caption/text colors reset to system defaults when a native handle is available. Mini bar unchanged.
- No engine/writer changes. Actual FontLab / Windows render and focus handling require host testing.


## UI Preview 34 — Picker examples and native window frame

- Show matching source/target examples for Single, Ligature, Multiple, Alternate and Contextual; source examples follow Glyph names / Text mode. Context fields show optional examples.
- Remove the Windows 11 DWM color override; preserve native title bar flags and mini bar. Native caption size is controlled by the host/OS; no custom frame added.
- No engine or writer changes. FontLab runtime verification pending.


## UI Preview 35 — Rule preview and advisory presentation

- Replace the Glyph names / Text dropdown with a joined segmented control. Remove Active labels and redundant contextual hint; preserve focus outline and existing glyph picker logic.
- Show rounded glyph-sequence chips for all five substitution types, using an explicit choice separator for Alternate.
- Present editorial source-order suggestions and uncertain-only class comparisons as informational suggestions; retain warning/error icons for actual findings and incomplete checks. Counts and actions remain available.
- No engine or writer changes. FontLab runtime verification pending.

## UI Preview 36 — Latin repertoire

Extended the existing candidate readers and recipe planner, without replacing the Native/OT kerning or glyph build/write primitives. Regional groups now use curated language-letter sets rather than Unicode block boundaries. All Latin includes supported canonical decompositions in the selected Latin blocks; manual drawings remain protected. Language tags are ISO-style language labels, not country codes or a claim of full language coverage. Non-decomposing letters such as ø, ł, ß and æ require separate design decisions. Native kerning proposals are suggestions, not automatic membership assignments.

Local checks: 17 Python sources parsed; previous 134 Vietnamese codepoint mappings and 12 Vietnamese vowel recipe candidate families preserved; mock Unicode detection, suffixed kerning membership, side conflict blocking, representative Latin recipes and group filters passed. No live FontLab test performed. Actual glyph encoding, anchor placement, alias resolution, UI rendering and writeback must be tested in FontLab before release.


## UI Preview 37 — Inline language tags and palette assets

- Kerning and Glyph Studio: hide the standalone language column; render compact tags beside glyph names (alternate column in Glyph Studio to preserve native checkboxes). Actual glyph names remain available for selection and clipboard. Up to two tags plus overflow count; full membership in tooltip.
- Sidebar and mini bar: reserve 04 Script Builder, 05 Language Coverage, 06 Reports & Logs; new module engines not implemented in this preview.
- Store the five original Material Theme Builder JSON exports unchanged alongside Tropical. Settings/theme switching and full translation are pending; existing active Tropical remains unchanged.
- No engine/writer changes. Runtime verification in FontLab is pending.

## UI Preview 38 — Counted language filters

- Glyph Studio shows repertoire counts derived from shared Latin records (134 Vietnamese, 66 Western Latin, 106 Central European, 11 Turkish, 486 All Latin). Groups overlap; counts are not buildable-recipe totals.
- Native classes in Kerning Studio now has matching language chips with live proposal membership counts. Filtering affects the class and glyph lists, not the snapshot or writer. The initial filter is All Latin; class checks and All are scoped to the selected language group, existing selections persist, and Clear clears all selections. Cross-check and OpenType sync remain full-font workflows.
- Removed the Workflow Modules caption and preserved sidebar module order in both rail modes.
- Shared language-chip styling uses current palette tokens. Syntax and simulated scope/selection tests passed; FontLab host UI and writeback are not tested here.


## UI Preview 38.1 — Startup hotfix

Rename the shell theme dictionary to `theme_colors` and update its Glyph Studio consumer to avoid collision with QWidget.palette (QPalette) in PythonQt. No engine, writer, layout or filter changes. Static and isolated regression checks passed; live FontLab startup not verified.


## UI Preview 39 — 27.11.2026

- Baseline: Preview 38.1, user confirmed startup.
- Enabled Script Builder and Language Coverage in the sidebar and Mini Bar.
- New shared repertoire: 16 categories and 38 starter language letter sets. Live Unicode inventory and active-master shape inspection; no font writes.
- Script Builder: subset selection, counts, preview and copy missing glyph names. Language Coverage: language/script filters, sample text, populated/empty/missing/unknown status, copy missing names.
- Starter coverage is not a language support certification; some HTML presets, glyph cards, encoded slot writer, recipes, Reports & Logs and Settings remain pending.
- Python syntax and mocked inventory tests passed; PythonQt UI/runtime not verified. Existing Studio engines and writers unchanged.


## UI Preview 39.1
- Repertoire reads assigned Unicode from fgFont, layer status separately; failed reads do not become missing glyphs.
- Sidebar Settings button opens local palette preview only. Theme/language switching remains pending.
- Syntax and simulated split-object inventory checks passed; real FontLab testing pending.


## UI Preview 40 — 27.11.2026
- User confirmed live scan in Preview 39.1: Source Serif 4, 920 encoded characters; Vietnamese 186/186 populated.
- Script Builder: script cards with distinct selection, counts, search, subset checklist with top All/Clear and persistent subset selection.
- Language Coverage: glyph cards, Missing/All counts, sample text panel and complete state. Character previews use system font, not actual font outlines.
- Read-only; encoded glyph creation remains disabled pending live verification of Unicode assignment. Settings unchanged.
- Static syntax and repertoire status checks passed. PythonQt rendering not tested.


## UI Preview 40.1 — Stable coverage layout
- Coverage language rail fixed at 280 logical px; Coverage column fixed at 78 px, Language fills the remaining space and elides. Right panel expands independently of sample/card text. Fallback character samples use spaces for wrapping.
- Builder count tooltip clarifies all configured subsets, not language support. No repertoire, engine, or writer changes.
- Static syntax checks and repertoire scope checks; FontLab rendering requires host verification.

## UI Preview 41 — repertoire glyph slot writer
- Script Builder and Language Coverage now preview and explicitly apply missing Unicode assignments using the existing flGlyph/addGlyph path and fgGlyph.addUnicode.
- Existing unencoded canonical-name glyphs are listed as Assign Unicode; existing different encodings are skipped. No outline/anchor/recipe edits, no Save. Empty slots do not count as populated.
- Full encoding readback, active document check, partial failure report and re-scan. Font Window refresh uses existing host callback.
- 19 Python files parse. Mock tests: creation, existing unencoded, name conflict, supplementary codepoint, repeat no-op, stale encoding, wrong document, failed readback and retry. FontLab native writeback, master layers, save/reopen and UI not yet tested. Existing Glyph Studio writer unchanged.

## 2.0 RC1 — Source cleanup (28.11.2026)

- Source supplied for this change identifies itself as UI Preview 41, not 42.
- Removed Script Builder sidebar/page, mini navigation and builder-only UI/data.
- Language Coverage remains page 04; Reports & Logs remains page 05 (placeholder). Existing coverage scan, copy and explicit Add missing glyphs are unchanged.
- Resources/Draft 04 bundled unchanged; recipe patch is NOT a replacement alias.dat. No automatic installation or font Save.
- Kerning, Glyph and OpenType modules unchanged. Removed Python cache files from distribution.
- RC1 cleanup only: Settings, Reports, coverage refinements, UI polish and live FontLab regression testing remain pending.


## 2026-11-28 — RC1 browse-state polish

- Match OpenType Features selection palette and outer-edge treatment in Kerning and Glyph left-hand trees, retaining native checkboxes and columns.
- Shared selected/idle capsules for counts, side labels and language tags; preserve semantic status colors.
- Refresh Glyph family counts after invalidation and Scan.
- Python compile verified; FontLab PythonQt rendering and interaction require runtime check (especially tree row corner rendering).

## RC1 UI Fix
- Reserve count columns; stretch class/alternate names instead.
- Exclude candidate discovery from Validation diagnostics and parser finding counts; preserve other checks.
- Python syntax and isolated filter test passed; FontLab runtime pending.

## RC1 UI Spacing
- Add vertical row gaps and matching hover corners to left browse trees.
- Move Native language filters above guidance; hide them on other Kerning steps.
- Preserve engines, columns and existing controls. FontLab runtime pending.


## 2.0 RC1 - Shared Latin and final UI pass (2026-11-28)
- Removed the extra Copy scope layout inset; retained the outer 1px border.
- Both kerning readers use the same 496 Latin records as Glyph Studio.
- Reports: script summary cards, wrapped language chips, two-column backup and activity layout.
- Settings: six palette cards, QSettings persistence, theme loads on reopening Studio.
- English only for now; Vietnamese UI translation is not implemented.
- Backups are manual saved-file copies, not unsaved snapshots or automatic restore.
- Compile and mock Latin/theme tests passed; FontLab runtime and UI visual checks pending.

## RC1 — Stacked Marks (28.11.2026)
- Added a separate Stacked Marks set inside Language Coverage > Mark Nonspacing: the eight Vietnamese stacked combining marks and eight `.case` variants already defined in NghiaType.enc. These are unencoded, name-based glyphs and do not alter Unicode or language totals.
- Explicit two-component AutoLayer recipes use native FontLab mark attachment instead of alias.dat. Zero advance is enforced and exact component/recipe/width readback is checked per master after refresh. Do not independently re-center stacked artwork. Existing populated layers and custom recipes are preserved.
- `.case` prefers case-specific source components only if populated in every master, otherwise uses regular components and logs a placement-review warning. No automatic anchor creation or uppercase geometry adjustment. Missing source components leave editable zero-width blanks; build again after supplying the sources.
- Copy glyph names instead of characters for this set; missing cards have no fake Unicode reference. Coverage remains active-master based; selected builds run on all masters. Single-mark Center/Zero Width, other language sets and other Studio engines are unchanged.
- Local Python parsing and mocked 16-glyph/two-master build, fallback, repeat, missing source/retry, encoding conflict, blank mode and named-inventory tests passed. Live FontLab anchor attachment, AutoLayer persistence and UI remain to be tested. No font Save.

## RC1 — Stacked Marks Build Fix
- Retain original Mark Nonspacing layout (no new top-level tab).
- Create unencoded stacked targets through flGlyph + flPackage.addGlyph, matching Glyph Studio's existing creation path; verify font registration and Unicode.
- Resolve actual combining names (including encoded aliases); accept buildAuto return only as diagnostic when live recipe, components and AutoLayer are verified.
- Do not silently reset failed stacked AutoLayers to blank; report recipe/readback details and allow retry of matching empty recipes. Do not overwrite populated or custom layers.
- Python syntax and mock tests passed; actual FontLab build/anchor placement still requires runtime validation.


## RC2 - Color Theme (2026-11-29)
- Retain the original six palette cards and original color schemes; no Light/Dark/System selector.
- Settings reads the current persisted palette on each opening, validates the name and reports persistence errors. Changing palettes is applied on reopening Studio, with a brief notice after saving.
- All font engines and other UI modules remain byte-identical to RC1 RefreshFix. Static checks only; FontLab 8/9 runtime verification pending.

## RC2 - Live Color Theme (2026-11-29)
- Retain the existing six light palette cards, fonts, icons and Settings layout. Clicking a card immediately repaints the open Studio and saves that theme in QSettings. Done still saves the backup-folder setting and closes Settings; no reopen prompt.
- Repaint existing widget styles, registered native icons, table/list foregrounds and vector previews without rebuilding pages or invoking Scan/Apply. Preserve original stylesheet sources across repeated switches, and exclude palette swatches from recoloring. Newly opened workspaces use the active palette.
- Keep the Glyph Studio local palette current and avoid stale default colors in OpenType controls. All font-writing engines and palette JSON files remain byte-identical to RC2 Color Theme.
- Static compile and mocked six-theme round-trip, icon/item repaint, swatch and draft-state checks passed. Real PythonQt rendering, speed and FL8/FL9 behavior still need testing. Existing legacy styles use RGB-to-role mapping; if a widget is first created in a palette with identical role colors, some subtle accents may require a follow-up visual check.

## RC2 - Backup & Encoding Fix (2026-11-29)
- Based on RC2 Fast Color Theme. Preserve compact Settings and live palette switching.
- Escape all non-ASCII Python string literals for Macro panel compatibility; AST-equivalence checks preserve original text, glyph names, recipes and engine behavior. JSON remains explicitly UTF-8.
- OT kern Apply uses the saved .fea folder automatically, with unique timestamped names and collision suffixes. Manual Save As is retained only when no folder is configured. Invalid folder stops the operation; the existing exclusive-create backup and readback checks remain intact.
- Clear Data deletes only indexed, unchanged .fea files in the selected folder, after confirmation; edited, unrelated and symlinked files are excluded. Report index persistence failures.
- Local compile (24 Python files), JSON validation (12 files), non-shell AST equivalence and filesystem/mocked QSettings tests for naming, invalid folder, registration, cancel and deletion protection passed. Real FontLab 8/9 UI and Apply validation pending. No font Save added.

## RC2 Localization Preview (2026-11-29)
- Cross-check inspector status badge rounded; class counter no-wrap.
- English/Vietnamese UI message catalogs in `locales/`, UTF-8. Language is saved with Done; reopen Studio to apply without altering the current workspace.
- Technical logs, FEA, glyph names, and internal data keys remain unchanged. Some dynamically assembled messages and native Qt dialogs remain in English.
- Validated Python syntax, JSON, message keys, formatting placeholders and source-file hashes for unchanged engines. No live FontLab 8/9 verification.

## 29 November 2026 — RC2 Live Language

- Merge 45 revised Vietnamese values from the second review into the existing Reviewed catalog; keep its added status strings and terminology decisions.
- Settings now displays Language / Ngon ngu and switches immediately, saving the preference without reopening Studio. Existing widget instances, selections and editor content are retained; no scan, apply or font save is triggered.
- UI translation expressions retain their original key and formatting arguments (including English plural suffixes). Bound labels, buttons, tooltips, headers and item text can be rendered again in either language. Technical report fields keep English source expressions where available; raw log and font data remain untouched.
- Local validation: Python and JSON syntax, matching catalog keys/placeholders, mock UI round-trip with plural counts, duplicate Vietnamese labels, item data, combo selections and newly created widgets. Actual FontLab 8/9 rendering, PythonQt bindings and width/overflow still require host testing. Unbound/hardcoded display strings may not switch until their next UI update.

## 29 November 2026 — NghiaType Plugin 2.0.0

- Public product name and version simplified; module display labels updated.
- Merged reviewed EN/VI UI and OpenType feature descriptions. Existing locale keys and settings namespace retained.
- `rclt` title fixed in the UI only; engine feature eligibility unchanged.
- Runtime verification in FontLab 8 and 9 remains pending; this is not a stable-release certification.

## 29 November 2026 — Sidebar icons

- Replace module number badges with native 20 px icons; Metrics & Anchors uses Design (U+EB3C). Preserve navigation order, page IDs, layout and live language/theme. Prefer available Segoe Fluent/MDL2 glyphs with alternate icon and letter fallback.
- Static Python checks and mocked font-coverage selection passed; real FL8/FL9 rendering pending.


### 2.0.0 — Mini floating bar navigation icons
- Reuse the sidebar's resolved Segoe Fluent/MDL2 navigation glyphs, fonts and fallback sizes in MiniUI; remove separate numeric labels.
- Preserve compact layout, navigation order, click routes, active/hover styling, live theme and language tooltips.
- Static and mocked checks only; FontLab runtime display requires confirmation.

### 2.0.0 — Navigation icon font fix
- Remove redundant PythonQt QFontMetrics coverage gate for documented native navigation glyphs. Reuse the installed icon family already used by the sidebar chevron; both sidebar and MiniUI consume the same specs.
- Apply explicit font styling at creation and use PUBLIC_VERSION for the sidebar caption. No engine, theme palette, or locale changes.
- Static and isolated selector tests only; actual Windows FontLab rendering remains to be verified.

### 2.0.0 — Navigation icon optical sizing
- Reduce native navigation glyphs from 20 to 16 logical pixels in both sidebar and Mini Bar using their shared icon specs. Keep existing 26 px label and 27 x 28 px button geometry, native font, icon codes and colors. No glyph stretching or independent scaling.
- Static validation only; visual confirmation at the user’s Windows DPI in FontLab remains pending.

### 2.0.0 — Module headings and bilingual family controls
- Route Accent Composer and Feature Desk headings through the existing locale keys, including Glyph mode changes. Remove redundant auto-save disclaimers from the two Accent Composer header descriptions only.
- Reserve width for both English and Vietnamese All/Clear labels, keep 32 px height, and override inherited secondary-button padding to prevent clipping. No engine or save-policy changes.
- Static and isolated localization checks only; actual FontLab DPI rendering pending.


### 2.0.0 — Feature Desk display
- Standard Feature names and designer-defined names remain unchanged across locales; only descriptions are translated.
- kern can be selected for a read-only explanation; writer state remains empty and editing controls remain unavailable.
- Neutral OpenType scan prompt replaces substitution-only prompt.

### 2.0.0 — Workspace corner consistency (2026-11-29)
- Align Coverage, Metrics & Anchors, Reports & Logs and Accent Composer primary workspace panel radius to the existing Feature Desk / Kern Sync visual master (14 px outer, 13 px inset header/footer corners). Keep straight interior joins.
- Shared standard action buttons: radius 8 px instead of 6 px. Existing shared segmented control remains 8/7 px. No changes to engine, locale, theme colors or layout dimensions.
- Static Python/JSON and archive checks only; visual verification in FontLab 8/9 pending.

### 2.0.0 - Font Audit
- Reports & Logs: new Font Audit view with Vertical Metrics, Font Naming and PostScript Hinting inspection. Read-only, no save, compile or AutoHint execution.
- Vertical metrics use live master ink bounds, report missing reads and propose nonnegative rounded clipping extents. No claim about interpolated instances or shaped mark sequences.
- Source metadata and hint API availability must be verified on both FL8 and FL9. Existing engines unchanged.
- Static syntax/JSON and mocked master scan verified; native UI and API not tested here.

### 2.0.0 — Dedicated Font Audit
- Move audit to its own lazy workspace before Reports & Logs. Seven native sidebar and Mini Bar icons. Mini Scan routes to the read-only audit.
- Naming / Vertical Metrics / Hinting tabs, three summary cards, result tables and contextual notes based on supplied HTML; no demo data.
- Keep native theme, UI fonts, live translation and existing read-only audit engine. No AutoHint execution or font writes.
- Actual FL8/FL9 rendering and API verification pending.

### 2.0.0 — Font Naming specimen report
- Use a scrollable two-column metadata report inspired by the supplied reference, including selectable full values, feature-tag pills, declared language systems and explicit locl languages. Count unique encoded Unicode characters; mark partial reads. Saved filename, format and disk size describe the source file, not the generated binary.
- Draw active-master native outlines for the name only when contour bounds can be verified; otherwise use a clearly labelled UI-font name. No font export, save, shaping or hinting changes.
- Use Segoe Fluent U+E90F for Font Audit in sidebar and Mini Bar. Keep existing Vertical Metrics and Hinting UI. New labels are bound to EN/VI catalogs.
- Static checks and mocked scan tests passed; actual FontLab 8/9 UI and API verification pending.

### 2.0.0 — Font Audit layout refinement
- Smaller naming specimen; explanation moved to tooltip. Bordered, wrapping two-column metadata grid.
- Compact audit toolbar and separate Hint Status / Alignment Zones & Stems tables, aligned to the supplied reference. Vertical Metrics uses explicit headers and row separators.
- Font Audit retains U+E90F for sidebar and Mini Bar. Mini Bar expand/restore uses U+E93A (replacing U+E740). No engine changes; native UI verification pending.

### 2.0.0 — Audit and reports UI consistency
- Put Reports & Logs counters in the Refresh Report toolbar; use the same shared metric chips for Font Audit glyph/master totals.
- Font Audit: use the shared notification banner before the content, remove the surrounding specimen/report card, retain the metadata table, and use flush panel header bands with square inner table headers.
- Preserve the existing scan, calculations, icon assignments, localization, and theme components. Static syntax/archive checks only; native display verification pending.

### 2.0.0 - Audit UI consistency
- Fixed white Naming specimen panel outside the metadata scroll area.
- Feature chips use the same wrapping list style as the language directory.
- Reset column resize modes before assigning widths; consistent Current/Count alignment.
- Inset table content to preserve rounded outer panel borders.
- Mini Expand uses direct system icon font glyph U+E93A; Font Audit remains U+E90F.
- Python/JSON syntax and mocked column sizing checked; FontLab/PythonQt rendering not verified.

### 2.0.0 - Font Audit simplification
- Remove feature chips, language systems and locl display from Naming; preserve metadata and specimen.
- Only Vertical Metrics shows the Knowledge / Kiến thức banner (Segoe U+E82F); scope notes for Naming and Hinting are tab tooltips. Scan failures remain visible in a warning dialog.
- No engine, icon navigation, or version changes. Native rendering not verified.

### 2.0.0 — Font Audit spacing

- Removed the Naming specimen count line and the Vertical Metrics Outline Layers card; the two remaining cards fill the row equally. Hinting retains all three cards.
- Matched audit tables to the existing shared ROW (36 px), ROW_TEXT and PAGE/WORKSPACE_GAP constants, including explicit item size hints and metadata padding. Partial-scan warnings and all audit calculations remain unchanged.
- Static verification only; FontLab runtime display remains to be confirmed.

### 2.0.0 — Shared navigation and glyph picker
- Align Kern Sync header subtitle to the existing 12 px workspace description size used by the other six modules.
- Size shared segmented navigation per caption using both EN and VI font metrics, preserving height and radius. Remove fixed Audit/Reports width overrides; no global minimum based on unrelated groups.
- Metrics & Anchors target picker now groups uppercase, lowercase and other glyphs, with a case filter and case-sensitive Unicode/base-name ordering. Unclassified names stay in Other; search and selection persist across filters. No change to metrics/anchor writes.
- Static syntax/JSON and isolated sort/segment sizing tests passed; actual PythonQt rendering still needs verification.

### 2.0.0 — UI layout regression fixes
- Reserve the segmented frame border plus internal inset; set explicit, consistent QSS content-box dimensions and widget geometry for all seven workspace navbars. Widths are measured from both EN/VI captions, with no shared oversized minimum.
- Feature Desk class search uses a readable, expanding field and localized short placeholder; restore the Kern Sync search minimum width.
- Accent Composer suffix, All and Clear controls share the same 32 px widget height. Replace the conflicting inherited minimum-height rule with matching content-box constraints; allow more room for the suffix label.
- Vertical Metrics and Hinting tables fit their actual rows, with a scrollable parent for multi-master data. Spare workspace height remains outside the panels. Preserve the existing table row spacing and rounded panel inset.
- All processing engines, glyph picker grouping, saved preferences and icon codes retained byte-for-byte where stored in unchanged files. Syntax/catalog validation and isolated geometry tests passed; Windows FontLab/PythonQt visual verification remains pending.


### 2.0.0 — final UI adjustments
- Metrics picker: horizontal case filter buttons, stable selection, suffixes grouped by base letter.
- Shared segmented navigation: remove duplicate inner inset; preserve one-pixel outline.
- Vietnamese completion labels standardized.
- Host rendering requires FL8/FL9 verification.


### 2.0.0 - Font Naming labels
- Rename Font Naming table headers to Property / Value (VI: Thuoc tinh / Gia tri). No layout or engine changes.
- Static validation only; FontLab 8/9 host testing pending.

### 2.0.0 - Font Audit Vietnamese terminology
- Clarify naming metadata, UPM, Windows metrics and PostScript hint status in Vietnamese. Use contextual catalog keys for audit-only headers and labels; keep English display text unchanged.
- Retain Property / Value and the existing layout, engine, and version. Static and catalog checks only; host verification pending.


### 2.0.0 — FL9 stacked mark compatibility test
- FL9-only: try explicit zero advance in stacked mark recipe, verify original ink bounds and component references, fall back to existing width override. Preserve FL8 build path. Final readback still rejects nonzero widths. Existing artwork remains protected; test on fresh missing stacked marks.
- Native kerning FL9 remains locked pending a verified writer; no UI changes.
- Host testing pending.

### 2.0.0 — shared stacked mark width correction (FL8/FL9)
- Apply explicit zero-width AutoLayer recipe on both hosts, even when initial width is zero. Keep anchor placement; use metric expression fallback only with the plain recipe. Preserve component names and ink bounds.
- If a newly built stack loses its width on refresh, make one bounded retry on the fresh layer, then notify and verify again. Existing artwork remains untouched. Log initial width and retry width; final nonzero width remains a failure.
- Native kerning and UI unchanged. FontLab host testing pending.

### 2.0.0 — revised Vietnamese alias and encoding (local test)
- Replace encoding with designer-supplied NghiaType(1).enc and include alias(6).dat unchanged as a local-use resource; no automatic install. Review vendor-derived alias redistribution rights before public release.
- Language Coverage and NativeBuild use the 16 underscore-separated stacked mark names. Case-specific stacks prefer two case marks, then two regular marks, matching the new alias. Accent Composer prefers the new combined names and accepts legacy names for existing artwork. Coverage uses populated combined marks for Vietnamese letters, falling back to the native resolver when unavailable. No glyph rename or existing artwork rewrite.
- Retain shared StackedWidth correction, UI and FL8 Native Writer unchanged; FL9 Native Writer remains locked. Host verification pending.

### 2.0.0 — stacked mark build/readback correction
- User diagnostic: all 16 stacks had nonzero advance and 12 had empty component readback. Direct references can include nested source components in recursive traversal; validate immediate references instead.
- Build explicit zero-advance recipe first, retain generated shapes on failure, and verify after package/glyph refresh with one bounded retry for newly attempted layers. Never report nonzero or empty builds as successful. Do not overwrite existing artwork. Coverage marks populated stacks with nonzero/unreadable advance as Unknown.
- Preserve existing anchor policy, alias and encoding; source anchors and hookabovecomb advance need designer review. No UI or kerning engine changes. Mocked tests only; FontLab build/refresh and persistence still require host verification.

## 30 November 2026 — 2.0.0 Anchor copy fix

- Metrics & Anchors includes mark anchors and resolved latch/expression coordinates, never overwrites existing names, and no longer reports a missing source anchor as matching.
- Anchor Apply may turn AutoLayer off on selected targets with materialized components, with explicit Preview notice and verification of component references, metrics and existing anchors. Sidebearings behavior unchanged.
- Native FontLab 8/9 runtime verification pending.

### 2.0.0 — anchor QPointF binding correction
- Construct resolved static anchors with PythonQt.QtCore.QPointF, rather than two float arguments. Prepare detached pins before disabling target AutoLayer so constructor failures do not modify target layers. Existing static-anchor copy, component checks, sidebearings and other modules unchanged.
- Runtime report: Wrong argument type. QPointF expected. Prior Apply may have disabled target AutoLayer before failing. Rescan before retry. Mock and syntax validation only; FL8/FL9 host verification pending.

### 2.0.0 — editable combining marks and encoded Accent Composer bases
- User confirmed correct zero-width and immediate stacked-mark display after preparing source anchors. Add bilingual preparation note for t / _t (all masters).
- Freeze only newly built, verified nonspacing layers after the existing build and refresh; preserve component references and ink bounds, recheck zero width after notification. No change to existing artwork, ordinary letters or spacing marks.
- Accent Composer assigns Unicode to newly generated base diacritics and optional base sources, using the actual Latin candidate codepoint and FontGate creation/readback. Existing blank base layers can receive the correct unused codepoint; alternate suffix glyphs remain unencoded. Existing Unicode owners are protected.
- UI otherwise unchanged; FL9 Native Writer remains locked. Host verification pending.

### 2.0.0 — mark preparation banner
- Move the existing bilingual mark guidance above the Language Coverage preview in a shared Knowledge banner with Segoe icon U+E82F. Show only for mark profiles; retain existing guidance, theme and language bindings. No engine changes. Host visual check pending.


### Mark notice wording
- Vietnamese notices use "nonspacing"; stacked mark guidance accepts matching custom anchor pairs. No engine or layout changes.

## 30 November 2026 — Base Letters build and horned-base recipes

- Base Letters: synchronize the newly registered Unicode glyph, font maps, layer and package before verifying the generated components. Retry once inside the same Apply only when the target still has the same AutoLayer recipe and no artwork; request glyph-level refresh. Preserve existing artwork and do not save the font.
- Vietnamese horned-letter families: use existing `Ohorn`, `ohorn`, `Uhorn`, `uhorn` (or the equivalent encoded glyph name) as the base for tone variants. If the horned base has no artwork in a selected master, mark its dependent variants REVIEW so the designer can finish the horn join first. Existing drawings and recipes are not replaced. Alternate generation and other modules are unchanged.
- Python/JSON syntax and mocked recipe planning/delayed build tested; real FL8/FL9 Apply and refresh still require verification. The exact runtime cause of the reported first-Apply empty glyph is not established without an engine log.

## 2.1.0 Alpha 05 — Source metadata and blank geometry (30/11/2026)
- FL8 Alpha 04 report: 6,335 attempted stored comparisons; 159 native reviews across exactly the 30 export-warning glyphs, 11 structure reviews, 375 sparse reviews. Default DisplayLight; no midpoint coverage.
- Defer missing-layer geometry for Unicode-confirmed blank spacing/control glyphs only if default stored layer has valid blank width and observed layers have no shapes or inventory faults. Effective blank width/artwork remain Master Audit responsibility; optional soft hyphen not exempted. No claim that missing layers passed interpolation.
- Master Audit adds source duplicate Unicode, default stored layer, .notdef and metadata availability reviews. Explicit noexport tags excluded from duplicate/default metadata checks; unknown tags remain unverified. Component Audit flags direct noexport references as review, not export failure. No automatic source edits.
- New metadata checks use documented flGlyph.tags, need FL8/9 host validation; full export profile, transitive noexport analysis, designspace and midpoint geometry not implemented.


### 2.1.0 Alpha 06 — Experimental Midpoint Geometry

Separate read-only mode; selects one nearest single-axis neighbor of the native default master (prefers weight). Samples compatible pure-outline glyphs at the midpoint using native interpolation. Reviews topology and tangent deviations (endpoints <= 2 degrees, midpoint > 5 degrees; short legs excluded or reviewed). Reports skipped and unverified coverage; not full designspace QA. Existing audit engines and source writers unchanged. Native FL8/FL9 midpoint API requires runtime verification.

### Alpha 06 — LocationFix

FL8 runtime reported non-iterable `flLocation`. Use explicit keys when exposed, otherwise verify axis identifiers (`shortName`, `tag`, `name`) on detached location copies. Construct midpoint by copying the default location and changing only the selected axis; verify all coordinates and original default readback. Reject unsupported, incomplete or anisotropic locations rather than guessing. No font writers or other audits changed. Regression tests simulate legacy non-iterable bindings; actual FL8 geometry scan remains to be verified. Internal version remains 2.1.0-alpha.6 for updater compatibility.


### Alpha 06 — StoredGeometryFix (replaces LocationFix)

FL8 LocationFix crashed natively; exact failing call not established. The stored geometry probe on H / DisplayLight and DisplayMedium completed with 3 contours, 60 nodes per master, 12 shared smooth nodes and unchanged observed package/glyph state. This hotfix removes all native location construction, lookup and dynamic interpolation from Midpoint Geometry. Select two distinct stored masters manually (refresh the list after switching fonts). Check compatible pure outlines using native node reads and pure Python linear t=0.5. Only explicit smooth joins in both endpoints with endpoint turns <=2 degrees are eligible; midpoint >5 degrees or leg <1 font unit is a review, not release failure. Sparse, composite, incompatible and empty layers are skipped and counted. This is a local pairwise estimate, not actual multidimensional interpolation; no claim of full designspace coverage. Full-font runtime still needs verification. Other audits and font writers unchanged; version remains 2.1.0-alpha.6.

### 2.1.0 Alpha 07 — Stored Anchor & Metrics Audit (30/11/2026)

FL8 StoredGeometryFix full-font scan completed: DisplayLight → DisplayMedium, 232 sampled glyphs, 1,560 eligible tangent joins, 186 checked glyphs, one review (`y`, contour 1 / node 16, one-based; 1.68° → 7.51° → 0.84°). 45 sampled glyphs have no eligible joins; skip counters can overlap. This remains pairwise linear evidence, not full designspace validation.

Two separate read-only audit modes reuse stored-layer inventory and established anchor/metric access patterns. Anchor Audit compares stored names against default (or explicitly counted fallback), flags duplicates and unnamed anchors, and reports resolved coordinates without treating normal variation as a fault. No stored anchors is not a shaping pass. Metrics Audit reads width and resolved sidebearings, reviews negative advances and nonzero encoded Mn/Me widths, and checks complete ten-digit `.tf` / `.tnum` naming sets within each master (0.5-unit spread tolerance). Missing stored layers, incomplete named sets, unreadable data and explicit noexport skips are counted; no inference of missing effective layers. Suffixes do not prove feature membership, and zero source width is not a compiled-font check. No vertical clipping, automatic outlier detection, dynamic anchor checks, or shaping yet. No new calls to native location/interpolation APIs. Existing audits and font writers unchanged. 77 automated tests passed, actual FL8/9 runtime of new modes pending.

### 2.1.0 Alpha 08 — Native Kerning Audit (30/11/2026)

Read-only per-master native class membership/mode and explicit pair key comparison using existing NativeCore readers. Default master preferred; unreadable masters reported, not treated as empty. Pair differences are review, not effective kerning or export failures. No native writes, no automatic repair, no interpolated values or outlier checks.

### 2.1.0 Alpha 09 — Axis & Instance Audit (30/11/2026)

FL8 Alpha 08 CDA report: 12 masters read, 95 classes per master, no class parity reviews; 703 grouped explicit-pair coverage reviews (4,841 missing key occurrences relative to DisplayLight; 14,343 common key comparisons; no extra keys). Missing key is not evidence of lost effective kerning.

New independent read-only axis/instance mode inventories native axis identifiers, separate user and design ranges, default master, and named instances. It reads native location display strings only, never iterates, indexes, constructs, copies, or modifies flLocation. Strict parsing accepts explicit complete scalar dict or key=value representations; unsupported or incomplete strings produce Unverified findings and raw evidence. Design-coordinate checks are advisory until host representation is validated. Checks duplicate locations/names, range/default reviews and named master coverage at configured design-range corners (up to 8 axes); sparse corner coverage is not an export failure. No axis-map, STAT, Feature Variations, conditional glyph, or actual extrapolation validation yet. Native FL8/FL9 axis/instance API and display format still require host validation. No changes to previous audit engines or font writers.


### Alpha 09 — LocationFormatFix

FL8 CDA report read all 3 axes, 12 master locations and 42 instance locations, but rejected the native `<flLocation sl=0,sr=10,wt=300>` display wrapper (54 Unverified rows). Accept the exact wrapper and keep strict scalar parsing, axis alias mapping and completeness checks. No native location indexing, mutation, copy or construction added. Reconstructed report test parses 12/12 masters and 42/42 instances, with 8/8 design corners and no reviews under the existing checks. This is an offline replay, not a live host verification. Mapping, coordinate precision, STAT, conditional glyphs and actual interpolation remain outside scope. Internal version unchanged; other engines unchanged.


### 2.1.0 Alpha 10.1 — Source Audit baseline

Alpha 09 LocationFormatFix verified on FL8 CDA: 3 axes, 12/12 master locations, 42/42 named instances, 8/8 design range corners, 0 review in the current metadata checks. User removed the binary-to-binary Export Comparison from the 2.1 scope because new font projects need not have a reference TTF. Restore the verified Alpha 09 LocationFormatFix source-only UI, locales and engines; remove ExportAudit and its tests from the distribution. No source engine or writer changes. Release QA is planned as independent validation of a single exported font, without a reference font or native auto-export requirement. Not yet implemented.


### 2.1.0 Alpha 11.1 — Fontspector guide

Source Audit baseline from Alpha 10.1. No Export Comparison or Release QA report importer. The Variable Font QA footer includes an external link to the official Fontspector web app and a short export-check guide (EN/VI). OpenType checks specification compliance; Universal adds community best practices; Google Fonts is intended for Google Fonts submissions. Export TTF/OTF manually in FontLab, open Fontspector and drop the exported file into the browser. No font or report is transferred by the plugin. No additional dependencies or font writer changes. Browser launch and footer layout require live FontLab verification.

### 2.1.0 Alpha 11.2 — Variable Check

Rename the workspace to Variable Check in EN/VI, sidebar, Mini Bar, report titles and session activity filter. Navigation icon U+F87B; Scan retains U+E895. No audit engine or writer changes. Icon rendering requires live Windows FontLab verification.


### 2.1.0 Alpha 12 — Clearer Variable Check

- Sidebar and Mini Bar use U+E9E9. Clear EN/VI audit descriptions, selected finding labels and status tooltips; raw diagnostic evidence and report keys remain in English.
- Curve Smoothness (formerly Midpoint Geometry) checks 25%, 50%, 75% of a user-selected pair of compatible stored pure-outline masters. Group repeated findings by node and kind; sample count is tangent checks across all three positions, not unique nodes. Linear Python model only; not full FontLab multi-axis interpolation.
- Native Kerning Audit checks whether explicit pair endpoints refer to existing glyphs/classes and recognizes the observed glyphMode/groupMode strings. No effective kerning inference or source changes. Pair differences are hidden by default in the table, counted separately in the summary, toggleable, and retained in the complete report.
- Other source engines and all writers unchanged. 108 offline tests; live FontLab UI, new geometry results and pair reference findings require verification.


### 2.1.0 Alpha 13 — Master Audit performance

Master Audit now defaults to a stored-shape inventory only, without inkBox, location or interpolateInstance calls. Missing non-default stored layers are counted separately as unchecked sparse slots, not passes or errors. Qt single-shot timer batches glyphs on the GUI thread; Cancel discards incomplete results. Active font identity is checked between batches; do not edit or close the font during scans. The table renders at most 500 matching Master Audit rows; filter to narrow, Copy Report retains all review findings and per-master counts. Other engines are unchanged and still synchronous; a native call may still block. Original deep engine retained for offline tests only, no UI deep scan. Matrix, shared cache and axis explorer deferred. Runtime FL8/FL9 validation pending.

### 2.1.0 Alpha 14 — Cooperative Variable Check scans

Alpha 13 Master Audit completed in approximately three seconds according to the user's FL8 Google Sans Flex test (686 glyphs, 390 reconstructed masters, five axes); this is user-observed, not a controlled benchmark. Extend GUI-thread QTimer batches and Cancel to Component, Interpolation, Curve Smoothness, Anchor, Metrics, Kerning and Axis & Instance audits. Preserve original compatibility, geometry, width/ink, class and axis checks; no background native access or dynamic interpolation. Component records contain Python primitives rather than retained layer handles; re-read the current glyph's stored layers for native compatibility and verify observable source state. Stored anchor/metric collection iterates existing master layers and counts absent slots arithmetically; cache Unicode mark classification per glyph; kerning retains validated pair keys instead of unused values; curve scan reuses read shapes. Axis locations remain display-string only; named instances are read in one batch. All eight tables cap rendered Qt items at 500; all review rows and per-master counts remain in Copy Report. Progress is per phase, not an ETA. Cancel discards incomplete scans; active font and observable state checked between timer batches. Do not edit or close the source font during scan: dirty flags cannot detect all changes. One expensive native operation, report formatting or the final table update can still block the UI. No claim of live speedup for additional audits until FL8/FL9 testing. No writer or other module changes. Matrix and Axis Explorer are deferred.

### 2.1.0 Alpha 15 — Scan performance pass
- Component graph terminal fast path and interpolation-only context rows. Native compatibility still checked.
- Metrics defaults to width-only scan in UI; opt in to sidebearing bounds. Reports explicitly identify skipped bounds.
- Native pair keys read without an intermediate sorted snapshot; endpoint validation deduplicated. Axis duplicate search uses a coordinate sweep with the original tolerance.
- Per-phase engine timings, scan wall time and result UI time in Copy Report and console. Timings are diagnostic, not FontLab benchmarks. No native writes.

### 2.1.0 Alpha 15.1 — Scan progress indicator
- Add a slim theme-aware progress bar to all Variable Check modes, using existing per-stage counts. Use indeterminate mode for setup and uncounted axis phases. Hide after completion, cancellation or failure. No fake global percentages or ETA. Existing scan engines and writers unchanged; live FontLab rendering and responsiveness still require verification.


### 2.1.0 Alpha 16 — Matrix & Axis Explorer

Optional views of completed Master Audit and Axis & Instance Audit results. Matrix uses six master columns and 60 glyph rows per page, with glyph search, master filter and all/review/unchecked sparse filters. Cell tooltips show the stored-layer finding; metadata findings remain in the list and report. Axis Explorer lists parsed stored master and named-instance coordinates by selected axis, with optional other-axes-at-design-default filter and 60-row pages. Unparsed coordinates counted separately; no interpolation, graph rendering or inferred master locations. No engine, scan progress or writer changes; runtime PythonQt layout and interaction require testing.


### 2.1.0 Beta 01 — Variable Check workspace

- Three workspaces (Compatibility, Consistency, Axes & Instances); selected engines run sequentially with the existing cooperative Qt timer and cancel. No source font writes.
- Grouped findings by glyph/class; Review/Info/All; sparse, nested/transformed components and stored pair differences are informational. Full engine evidence is retained in Copy report, including original status names.
- Optional Curve Smoothness (explicit master pair), optional sidebearing bounds, optional paged Matrix. Native design-coordinate rails show distinct Master and Instance lanes; near-overlapping markers group multiple coordinates. Clicking a marker filters the location list.
- Axis locations use parsed native display coordinates; user/design ranges are labelled separately. Unknown locations and axis findings remain accessible.
- Results are snapshots; changing workspace clears results. Rescan after editing or changing font. No live FontLab navigation or actual curve preview yet. FontLab runtime and visual layout require testing.


### 2.1.0 Beta 02 — Variable Check navigation

Use the existing shared numbered segmented navigation (Feature Desk / Metrics & Anchors), 36px toolbar actions, and a fixed Scan/Cancel slot. Keep the current selection on repeated clicks. All audit engines, report logic, and other modules unchanged. Native FontLab layout requires verification.

### 2.1.0 Beta 03 — Variable Check scope and Designspace (30/11/2026)

- Compatibility: Master Compatibility runs Master, Component and Interpolation; optional Curve Smoothness retains selected-pair sampling. Consistency: Glyph Consistency runs Anchor and Metric; Kerning Consistency runs native kerning. Four selectors, eight unchanged engines.
- Grouped display deduplicates identical evidence and sparse slots; Unicode metadata is omitted from the compatibility view only; original reports preserved. Transform differences, nested components, sparse slots and explicit pair differences are Info.
- Designspace: existing rails plus a 2D map of actual parsed design coordinates. Choose two axes; remaining axes snap to observed coordinate values or default. Empty slices valid. Marker clusters preserve actual location membership, not inferred combinations. Select marker to filter location table.
- Experimental read-only stored-master preview, exact glyph name and stored pure-outline layer only, Artwork/Outline with node dots. No component resolution, fallback, arbitrary location construction, live native interpolation, or named-instance preview. No source writes.
- Native Qt/PythonQt runtime still requires FL8/FL9 verification. Offline tests validate presentation model, not actual native rendering or runtime performance. Switching groups still clears current result.

### 2.1.0 Beta 04 — Variable Check details polish (30/11/2026)

Compact selector pills, one-row search/master filter, smaller detail typography, grouped identical evidence across masters, localized plain-language explanations with expandable technical evidence. Original reports and engines unchanged. FontLab runtime UI verification pending.


### 2.1.0 Beta 05 — Variable Check workspace polish (30/11/2026)

- Removed the Matrix UI; retained engine data and original report.
- Shared notification banner above workspace, separators, inline Review / + Info and master filters.
- Clean state only after all selected engines finish with no Review findings; Info remains inspectable.
- Designspace: segmented 1D Tracks / 2D Map, selected track highlight, separate location and stored-outline preview panels, coordinate/advance footer. Preview remains read-only, contour-only; no arbitrary interpolation or native Open action.
- No audit engine or writer changes. FontLab runtime UI verification still required.


### 2.1.0 Beta 06 — Shared workspace styling (30/11/2026)

- Variable Check uses the existing OpenType visual-master panel, section header/footer and combo styles; full-width dividers, matching control height and square table headers.
- Removed Include sidebearings from Variable Check. Glyph Consistency uses width-only metrics; existing Metric Audit detailed API and Metrics & Anchors are unchanged.
- Clean workspace state in both panels only after selected engines complete without Review findings.
- Designspace retains its separate location and preview cards, now with consistent section headers/footers. No change to native interpolation capabilities.
- Offline checks only; FontLab runtime layout still requires verification.


### 2.1.0 Beta 07 — Variable workspace layout refinement (30/11/2026)

- Review/Info beside check selectors; Info includes informational findings without hiding Review.
- Corrected table column widths, compact master chips, separated suggestion card with system icon.
- Inset Designspace controls, compact track cards, clearer axes, balanced location/preview stack, native marker icons (EB33, F136, F138, F178).
- Stored-master preview only. No native interpolation or font writes. Existing audit engines and other workspaces unchanged. Runtime visual verification in FontLab still required.

### 2.1.0 Beta 08 — Shared navigation and Designspace tracks (30/11/2026)

- Variable Check secondary segments now reuse the same shared joined navigation helper as Feature Desk, including zero interior layout margins and spacing. Both severity counts are placed before the label. Removed standalone navigation and suggestion dividers; retained panel header/footer boundaries. Inset the Details scroll area to preserve the rounded outer panel edge.
- Designspace: thinner continuous tracks, smaller centered markers without white rectangular backgrounds, hollow Instance ring matching the reference, themed rounded slice slider, simpler 2D frame and dashed default guides. Stored coordinates and filtering unchanged.
- No engine or other module changes. Named Instance and arbitrary interpolation preview remain unavailable. Existing 148 offline tests pass; Windows FontLab/PythonQt visual verification pending.


### 2.1.0 Beta 09 — Designspace spacing and preview footer (30/11/2026)

- Removed the redundant read-only caption and result-count footer (truncation count remains available in the table tooltip). Designspace counters use rounded pills. Native table viewports stop above the lower rounded corners.
- Increased track spacing, lane separation, marker size and legend size; use Segoe Fluent F138 for Instance rings, with a text fallback if unavailable. Larger 2D plot with quarter-grid guides, larger labels, and separate rounded controls for remaining-axis sliders.
- Preview footer displays coordinate chips and ADV, wrapping to additional rows if necessary. Removed the successful stored-outline caption; unavailable/error notices remain visible. No change to preview capability or audit engines.
- Offline checks: 148 unit tests and 58 Python files parsed. Windows FontLab/PythonQt visual verification pending.


### 2.1.0 Beta 10 — Preview width label (01/12/2026)

- Renamed ADV to Width in the Designspace preview footer, with an Advance Width tooltip. Value, layout and audit engines unchanged.


### 2.1.0 Beta 11 — Shared status appearance (01/12/2026)

- Shared semantic status icon and pill helpers across Variable Check, Language Coverage and Feature Desk; existing Glyph and Metrics consumers inherit shared icon rules. Review remains amber, confirmed missing red, completion green, information neutral.
- Variable Check table statuses are icon-only, with tooltips and accessible text. Designspace markers use the same optical bounds and bilingual explanatory tooltips.
- No engine or writer changes. FontLab runtime visual verification remains pending.


### 2.1.0 Beta 12 — Variable workspace visibility hotfix (01/12/2026)

- Fixed a local-variable collision in VariableUI: the legend QHBoxLayout overwrote the Curve Smoothness master-pair QWidget. The visibility callback now targets the widget, with a separate legend layout variable.
- Added an offline regression test for the visibility target after legend construction. No visual, engine or writer changes. FontLab runtime verification pending.

### 2.1.0 Beta 13 — Designspace count row removal (01/12/2026)

- Removed the Axes, Masters and Instances count pills from Designspace, including creation and refresh code. Hide the unused check-control row in Designspace to avoid a blank gap; retain it for Compatibility and Consistency. Scan notifications and reports still retain their counts.
- No engine, writer, theme or other workspace changes. FontLab runtime visual verification pending.

### 2.1.0 Beta 14 — Status alignment and glyph preview (01/12/2026)

- Centered the Status column header and its icon-only cells using transparent centered labels, retaining shared semantic colors and tooltips.
- Added read-only composite preview from native element paths, checking placed element and layer ink bounds. Composite node overlays remain unavailable; unresolved artwork reports an error rather than substituting a master or incomplete path.
- Enabled Named Instance preview on explicit Preview clicks using the existing native instance location and `flGlyph.interpolateInstance(location, False)`. Revalidate the selected instance name and coordinates; no new location construction, location changes, source layer writes, or whole-font interpolation.
- Custom-coordinate interpolation is deferred pending safe host verification. Native API calls and rendering require FL8/FL9 runtime testing. Offline tests use mocked native objects and Qt paths.
- No changes to audit engines or other workspaces.


### 2.1.0 Beta 15 — Designspace preview input and experimental custom locations (01/12/2026)

Preview header now has a dedicated sample/control row with shared 36 px action height, font size and radius. Empty sample shows `e.g. Á, Aacute, uni00C1` (localized); accepts exact existing names, Unicode scalar characters (including NFC-composed input), and single-codepoint production aliases with encoded glyph readback. Enter triggers preview. Named Instance and composite rendering retain Beta 14 behavior. Custom location opens a coordinate dialog using design-coordinate ranges and the selected location as the starting point. Explicit Preview constructs a fresh native `flLocation` from a short-name dictionary, verifies coordinate readback, and requests a temporary layer through `interpolateInstance(location, False)`. No copying or editing existing locations, no font writeback, and no automatic custom preview on slider motion. This API path is experimental: earlier FL8 location-copy/mutation probe crashed, and the fresh dictionary constructor is documented for newer bindings but unverified on FL8/FL9. Test on a saved copy first; native crashes cannot be intercepted by Python. No other audit engines changed.


### 2.1.0 Beta 16 — Designspace glyph input (01/12/2026)

Resolve exact glyph names first, then Unicode characters, production names and bundled Latin aliases against actual source Unicode ownership. If package lookup is unavailable, inspect encoded glyph metadata; reject ambiguous fallback matches and do not strip alternate suffixes. Preview title tooltip includes the resolved glyph name. No changes to interpolation or geometry engines. Offline regression coverage; FontLab runtime verification pending.

### 2.1.0 Beta 17 — Preview geometry and technical details (01/12/2026)

Preview reads native contours independently of stored shape inventory and strict Curve Smoothness metadata. Resolved composite paths remain bounds-checked; no substitute master or source changes. Qt path points are explicitly identified as such when original node metadata is unavailable. Empty native interpolation now reports geometry inventory; native composite resolution still needs runtime verification. Technical details moved to a single header action with a copyable popup for every selected Variable Check finding group. Other workspaces and scan engines unchanged.


### 2.1.0 Beta 18 — Experimental composite interpolation (01/12/2026)

Native outline preview remains unchanged. If native interpolation is empty for a nonblank glyph, resolve stored component-only master layers with matching ordered references, interpolate affine transforms and advance width using FontTools VariationModel, and recursively resolve native source glyph geometry at the same location. Reject missing/ambiguous masters, mixed shapes, fixed layer references, incompatible component lists and cycles. No source writes. The fallback is experimental, not guaranteed identical to native Auto Layer anchor snapping; runtime and geometric comparison pending.


### 2.1.0 Beta 19 — Interactive designspace preview (01/12/2026)

Inline continuous preview sliders in 1D Tracks and 2D Map. Slider movement updates the coordinate label; release commits one native preview request. Exact coordinate entry remains available. Preview coordinates are independent of discrete map slice filters; custom selections remain active through view/filter changes until a location row is selected. No changes to the Beta 18 interpolation or audit engines. Runtime and geometry verification pending.


### 2.1.0 Beta 20 — Live Designspace controls (01/12/2026)

Automatic glyph preview with a 180 ms typing debounce and coalesced 100 ms coordinate updates on the Qt main thread. Removed manual Preview button. 2D Map now accepts click/drag on its plotting area, with a distinct preview cursor; X/Y sliders and duplicate discrete slice sliders removed. One continuous slider remains for each unplotted axis, and the map lists actual stored locations on the current slice (possibly empty). Existing glyph interpolation and audit engines unchanged. Runtime behavior and responsiveness still require FontLab testing.


### 2.1.0 Beta 21 — Designspace preview layout (01/12/2026)

Removed the exact-coordinate dialog and its button; live tracks and interactive 2D Map remain. The location list viewport is sized to three rows plus its header, with item scrolling and a scrollbar. The preview panel receives the remaining vertical space and its scene fits the actual viewport rather than a fixed 2:1 aspect ratio. Baseline, outline/node mode, coordinate chips, width and experimental composite notice remain. No interpolation or audit engine changes. FontLab runtime layout verification pending.


### 2.1.0 Beta 22 — Quiet scans and native designspace icons (01/12/2026)

Removed routine project-root and Variable Check performance stdout messages; timings remain in copied reports and Reports & Logs. Scan failures remain in notifications and logs. Master, Instance and Default markers share Segoe system glyphs without geometric text substitutes, and the live map cursor now uses the Segoe Add glyph rather than a CSS-drawn circle. Existing native font selection prefers Segoe Fluent Icons, with Segoe MDL2 Assets fallback. Chart lines, slider handles, preview paths and audit/interpolation engines unchanged. Runtime icon rendering requires FontLab verification.


### 2.1.0 Beta 23 — Missing kern feature handling (01/12/2026)

Kern Sync Cross-check now treats unavailable OpenType data, absent kern feature or blank kern text as an expected not-compared state. Clear stale results and disable live sync until a successful comparison; display localized guidance without routine traceback or stdout for these cases. Genuine exceptions keep the existing diagnostics. No automatic feature creation, font writes, parser or engine changes. FontLab runtime verification pending.

### 2.1.0 Beta 24 — Variable findings filter (01/12/2026)

Move the shared All / Review / Info segmented control next to glyph search, default to All, and keep the master filter beside the audit selectors. Review and Info are independent filters; All merges findings by glyph/class and prioritizes Review. Counts remain in the notification. Filtered-empty results no longer appear as a clean scan when findings exist. No audit or interpolation engine changes. Host UI verification pending.

### 2.1.0 Beta 25 — Variable Check locale and UI polish (01/12/2026)

Module-scoped EN/VI overrides incorporate the reviewed wording without replacing shared locale keys. Preserve live translation expressions in Checks, preview/scan errors and tooltips; clarify ambiguous technical descriptions. Rename Designspace tab to Axes Profile, hide the Custom location heading and Preview coordinate label, unify axis tags and slider styling, add dashed 2D cursor guides, use U+F8AA, and align Master A/B and Refresh Masters. Accent Composer displays a bounded horizontal master-chip strip (first 12 plus overflow count/full-name tooltip) and fixed-height inspector badge. No audit or interpolation engine changes. 198 offline unit tests and 65 Python AST checks passed; FontLab runtime and visual verification pending.


## 2.1.0 Beta 26 — UI final polish

Single-row Accent Composer family header; aligned ordinary 36 px actions, search fields and shared combo styling across workspaces. Native combo view/model/delegate preserved and popup palette/corners polished (native popup clipping best effort). Variable Check keeps the findings body visible while scanning, uses compact Master filter, centered map axis labels, thinner dashed cursor guides, rounded shared 1D/2D slider groove and full-width guidance footer. Existing Segoe Fluent markers, localization and audit/interpolation/write engines retained. Offline: 202 unit tests pass; 66 Python files compile. FontLab 8/9 runtime and DPI-specific layout require verification.


## 2.1.0 Beta 27 — Targeted UI corrections

Use the Beta 26 baseline. Match the Alternates header to Browse classes (title and selection buttons on the first row; full-width suffix filter on the second). Measure the Master filter against both locales and actual Master names, including dropdown chrome. Keep Font Naming Property/Value headings outside the scrolling data rows. Center Knowledge/What to do system icons vertically. Remove the successful composite interpolation notice from the preview footer; retain its experimental indication in the canvas tooltip. No changes to font writers, audit algorithms, interpolation engines or locale catalogs. Offline tests only; Windows/FontLab visual verification remains necessary.


## 2.1.0 Beta 28 — Layout consistency corrections

Kern Sync Browse classes and Accent Composer Alternates now use the same two-row header geometry and bilingual action widths. Metrics & Anchors moves sidebearing scope and the existing conditional anchor filter above Source glyph. The shared 1D/2D preview slider uses a primary active track and stronger outline. Vertical Metrics uses compact, measured status width, centered status text and balanced distribution of spare column width. No font engine, locale, or native write changes. FontLab runtime and DPI verification pending.

## 2.1.0 Beta 29 — Shared selector controls and rounded slider

- Kern Sync Native, OpenType Sync and Accent Composer now use one shared selector-header builder with an explicit fixed 36 px title row, 8 px spacer and optional fixed 36 px filter row. All/Clear actions share geometry, typography, radius, palette and disabled styling; the same action component is used in Metrics & Anchors.
- Both axis views use the same native slider stylesheet. A single rounded groove and contrasting thumb replace the opaque progress sub-page that could leave square artifacts at the minimum. The filled progress segment is intentionally removed; slider values and signals are unchanged.
- No font engine, writer, locale, or data changes. Offline regression tests exercise the layout and stylesheet contract, not FontLab's rendered UI. Host validation at Windows DPI and both languages remains required.


## 2.1.0 Beta 30 — Accent Composer startup hotfix

Restore the local selector action widths from the existing shared `selector_action_widths` helper before calculating the left pane minimum width. Beta 29 removed the old assignment but left its use in `_make_ui`, causing a startup NameError. No other UI, locale or engine changes. Regression test checks lexical binding and executes the width calculation with a mocked shared helper. Host startup still requires FontLab verification.


### 2.1.0 Beta 31 — selector geometry and axis card interaction

Use the Accent Composer two-row selector layout for Native and shared selection actions. Scope the row style to its widget, insert controls before applying the common 36 px height, remove conflicting QSS height constraints, and preserve a fixed 8 px row gap. Axis cards now accept a left click on the background or non-interactive labels; marker and slider signals remain separate. No audit, interpolation, writer, locale or theme palette changes. Offline tests exercise event handlers and layout construction with stand-ins; Windows/FontLab geometry and click propagation still require runtime validation.


### 2.1.0 Beta 32 — quiet glyph preview and selector spacing

Remove the preview title widget entirely (including Master/Instance names), omit empty-state instructions, and collapse an empty footer. Keep coordinate chips, Width, the input example, Outline, and actual error messages. Non-error geometry notices remain available in tooltips. Shared selector headers reserve explicit upper and lower spacers rather than a collapsible stretch; existing controls retain their height, radius and palette. Offline tests check the source and layout contract; actual FontLab/Windows layout is not verified. No engine or locale edits.


### 2.1.0 Beta 33 — selector header layout

Replace the shared nested fixed-height selector header with one grid layout, using explicit 36px rows, 8px gaps and 10px vertical insets. The grid owns minimum size; the native scrollable tables can shrink vertically instead of competing with the header. No engine, localization or theme changes. Actual FontLab/PythonQt geometry remains to be verified.


### 2.1.0 Beta 34 — selector surface and preview scale

- Match the outer selector panel surface to its header; paint the body separately to remove the white inset.
- Preview uses a shared em scale and baseline, with fit only for exceptional oversized glyphs.
- No audit, interpolation, or writeback engine changes. FontLab runtime verification pending.


### 2.1.0 Beta 35 — Native header post-install override fix

- Remove the legacy KerningUI post-install override that forced 84px headers, replaced the card palette and restyled the selection buttons after shared component construction. Preserve the shared 36px controls, 8px row gap, and header divider.
- Both Native panes use the same measured header height (at least 102px) and matching card/body surfaces. Scrollable tables yield space rather than clipping controls.
- Regression test executes the post-construction installer with mocked widgets and checks that it does not override the selector. No engine, locale, or other workspace changes. Actual FontLab/Windows rendering remains unverified.

