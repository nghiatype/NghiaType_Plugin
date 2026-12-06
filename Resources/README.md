# NghiaType FontLab Resources — 2.2.1

Standalone resources for Latin and Vietnamese type design. No scripts or plugin required.

## Unified encoding (RC1)

`Encoding/NghiaType.enc` replaces the four earlier NghiaType presets. It contains 1295 unique glyph names. It preserves the Vietnamese preset order (marks, numerals, BHN-style letter families), completes the Vietnamese coverage profile, then adds remaining Latin, Cyrillic and Greek glyphs from the current Google-derived profiles, GF Latin sets and shared recipe repertoire. The original BHN inventory is included; no BHN files are modified. `nbspace` replaces the legacy `nonbreakingspace` spelling. Both `dotbelow` and `dotbelowcomb` are retained deliberately for legacy/native naming compatibility. The encoding is name-based, so fonts with alternative production names may not fill every named cell. It does not create glyphs, rename glyphs, change cmap or guarantee shaping.

## Install encoding

1. Locate the configured FontLab user data folder in Preferences.
2. Copy `NghiaType.enc` into its Encoding subfolder (default FL8 Windows path: `%APPDATA%\FontLab\FontLab 8\Encoding`). Back up the four old NghiaType preset files outside this folder if you want only one entry. Leave your original BHN encoding and alias.dat intact.
3. Restart FontLab and choose NghiaType in the Encoding menu. Use it for viewing, not for renaming glyphs by encoding.

## Recipes — optional Latin Correction

The public archive does not include the full FontLab-derived `alias.dat`. Keep your existing FontLab alias file; the plugin does not install or replace it. The optional 26-line Latin Correction is supplied separately below. Native FontLab recipe availability may vary with your local alias configuration.

The encoding lists both joined and underscore-separated spellings for 16 unencoded Vietnamese stacked mark designs (32 names including `.case` variants). The plugin accepts either spelling and quotes underscore-containing component names in direct recipes. In Language Coverage → Stacked Marks, Either name counts one spelling per design and defaults to joined names for new missing marks. Without _ and With _ display and create the exact selected spelling, including `.case` variants. Copy glyph names follows the resolved target. Existing glyphs are not renamed. For native alias recipes, use joined names with the corresponding local glyphs (e.g. `A+brevecombacutecomb.case`). The designer confirmed a native joined-name recipe and a plugin underscore-name recipe in FontLab 8; this does not establish compatibility for every recipe or FontLab version.


If you already installed the tested NghiaType Alias Latin Correction, no alias changes are necessary. Keep Vietnamese Pilot 4 Legacy and existing designer recipes intact.

For a fresh installation, back up your local alias.dat first. `Recipes/Latin Correction.dat` lists the 26 additional recipe lines only; it is NOT a replacement alias.dat. Insert the lines before existing fallback recipes for each matching glyph, skipping duplicates. `Latin Correction.diff` documents the insertion locations against the supplied alias baseline (line numbers may differ in your file). Restart FontLab. Design the mark components and set anchors before generating composites.

Use your existing Action Set for zero advance width and disabling AutoLayer on combining marks as needed. Keep accented letters linked to their marks.

## Validation

Static validation: unified encoding covers all current profile and GF Latin codepoints through the supplied name mapping; unique glyph names; all legacy preset names retained except the normalized NBSP alias. 26 alias additions, no removed original lines. Latin Correction tested by the designer on FL8; FL9 expected to behave similarly but not independently verified. The designer has used the updated encoding in FontLab; exhaustive native recipe and coverage testing remains incomplete. The full designer-supplied alias is excluded from the public release. The package without that file has been checked offline; native composite creation with the default FontLab alias has not been independently verified.

### Language Coverage profile (RC1)
The plugin uses the original 38 starter alphabets, with common digits, punctuation, space/NBSP, canonical combining marks and selected currency signs. Vietnamese exemplars were checked against [GF Languages vi_Latn](https://github.com/googlefonts/lang/blob/main/Lib/gflanguages/data/languages/vi_Latn.textproto); U+20AB is an explicit NghiaType requirement. The other languages are not verified against the complete GF/CLDR exemplar data. This is character coverage, not shaping or Google Fonts certification. This historical profile is superseded by the Google-derived coverage data. The historical public-resource policy excludes vendor naming/alias source files.
