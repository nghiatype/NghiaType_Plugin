# Source migration — UI Preview 01

Original archive remains the rollback baseline. This ZIP excludes `.git`, caches, Archive and `NghiaType_1.9.5 pre.py`. No history is deleted from your existing repository. Extract to a separate folder and test first. To migrate an existing Git working tree, retain its `.git` directory and move only the old root runtime files out of the working tree before copying the new layout. Keep old snapshots outside the active scripts folder. Do not overwrite the only tested copy.

## File mapping

- `NghiaType_1.9.5.py` -> `NghiaType.py`
- `NghiaType_Native_Kerning_V2_GUI_Alpha1.py` -> `modules/kerning/NativeUI.py`
- `NghiaType_Native_Core_V2_Alpha1_4_1_SCOPED_GUARDED_FL8(1).py` -> `modules/kerning/NativeCore.py`
- `FontLab_Vietnamese_Kerning_Assistant_v1.py` -> `modules/kerning/KernReader.py`
- `NghiaType_Kerning_Crosscheck_V3_Alpha0_11.py` -> `modules/kerning/Crosscheck.py`
- `NghiaType_OT_Sync_Preview_V3_Alpha0_12.py` -> `modules/kerning/SyncPreview.py`
- `NghiaType_OT_Guarded_Preflight_V3_Alpha0_14.py` -> `modules/kerning/Preflight.py`
- `NghiaType_OT_Guarded_Writer_V3_Alpha0_16.py` -> `modules/kerning/KernWriter.py`
- `NghiaType_Kerning_Layout.py` -> `modules/kerning/KerningUI.py`
- `NghiaType_GlyphStudio_Tab_V2.py` -> `modules/glyph/GlyphUI.py`
- `NghiaType_GlyphStudio_Engine_V2.py` -> `modules/glyph/GlyphEngine.py`
- `NghiaType_OpenTypeStudio_Tab.py` -> `modules/opentype/OpenTypeUI.py`
- `NghiaType_OpenTypeStudio_Engine.py` -> `modules/opentype/OpenTypeEngine.py`

The unused legacy Glyph Studio method in the main shell still references its absent historical unified engine; the live Glyph page uses GlyphUI and GlyphEngine. No new engine is substituted for that unused method.

## UI Preview 02

Keep the whole extracted directory together: `ui`, `themes`, `locales`, `modules`, and `NghiaType.py`. Launch from the new directory, not a cached Preview 01 path. No engine or writer changes. Existing UI strings outside the shell remain in source; future translations and theme switching are not implemented.


## 26.11.2026 — UI Preview 03 (layout correction)

- Sidebar toggle: 204 px expanded / 56 px collapsed, independent of Mini Floating Bar. Current workspace stays live.
- Navigation follows mockup order 01–05; Language Coverage (04) remains disabled, Reports (05) remains a placeholder.
- Kerning uses horizontal metric chips, segmented tabs with responsive toolbar wrapping, existing Scan in toolbar, dedicated selection strip and draggable Native split view.
- Existing text filter retained: the mockup's multilingual and alternate scope data is not implemented by this UI-only patch.
- Preserve the existing Mini and all module engines. Glyph/OpenType module-specific layout and shared theme migration remain pending.
- Syntax and source diff verified; FontLab PythonQt rendering, resizing and actual interaction remain untested here.

## 26.11.2026 — UI Preview 06 (OpenType visual master)

- The accepted OpenType page stylesheet is now the shared visual master in `ui/Theme.py`. Existing OpenType widgets, workflow and palette are retained.
- Resolve the UI and monospace font once for the whole shell; prefer Segoe UI Variable Display / Segoe UI Variable and Cascadia Mono / Consolas on Windows. macOS resolves Qt system fonts. No external font packs. Existing Windows system icons retained; SF Symbols integration remains untested/not implemented.
- Kerning uses the same named segment, panel, button and section-header styles. Its existing contextual actions move to the bottom, all three steps have resizable panels, and Scan stays in the toolbar. Existing selection, safety checks and Apply handlers retained.
- Glyph: mode and Scan toolbar, inline metric counts, separate language filters, resizable family/recipe panes, compact options and Apply in the preview footer. Existing target selection and recipe logic retained.
- Sidebar collapse and mini bar behavior retained. No Language Coverage, Reports engine, theme picker or translation feature added.
- Static validation only; FontLab 8/9 PythonQt runtime and visual comparison still require a real host. Some module-specific state colors remain hardcoded; full theme switching is deferred.
