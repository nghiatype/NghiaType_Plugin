# Google Fonts repertoire data

Source: user-supplied main-branch ZIP archives, imported 2026-11-28.
- https://github.com/googlefonts/lang (Apache-2.0)
- https://github.com/googlefonts/glyphsets (Apache-2.0)

See Licenses/ for upstream license and attribution files. The JSON files in
modules/data are derived/modified extracts, not verbatim source distributions.

## Scope
940 modern language/script profiles: 869 Latin, 70 Cyrillic, 1 Greek.
Excluded historical entries and entries without a usable base exemplar.
Language coverage uses base exemplars (including uppercase forms), explicit
marks, numerals, punctuation, NFC equivalents of explicit sequences, and
combining marks from canonical decompositions. Excludes optional auxiliary
exemplars, not_required base characters, control/format characters and dotted
circle notation. Adds shared non-letter GF Latin Kernel characters, space/NBSP,
and the existing NghiaType practical punctuation and locale-currency additions
(including U+20AB for Vietnamese). Vietnamese has 259 required codepoints.
This is a NghiaType profile based on Google data, not an official Google Fonts
certification or proof of shaping, mark positioning or language-specific forms.
Languages without a supplied exemplar are not counted as supported. Language
counts refer to language/script profiles, not necessarily distinct spoken languages.

The seven GF Latin encoded glyphsets are retained separately in GoogleGlyphsets.json
(upstream sets are not assumed to be cumulative). Glyph Studio retains the existing
486 Latin records and adds U+1E72/U+1E73 (dieresis below) with Unicode production
names. New language tags come from exemplar base records; previous tags retain
priority. Only the current engine's ASCII-base, one/two-mark composite scope is
proposed automatically. Non-decomposable letters, multi-glyph sequences, and
unverified recipes remain outside this automatic builder. No kerning data changes.
Existing .enc presets and alias patch are unchanged.

No protobuf, fontTools, or Google Fonts package is needed inside FontLab.

## Fixed Layout / Latin recipe extension
Added the eight remaining GF Latin canonical base+mark combinations: AE/ae with macron or acute, Ezh/ezh with caron, Oslash/oslash with acute. Both Glyph Studio modes can use the corresponding existing base glyph, including Unicode production names. Missing marks remain Review; no new outlines for non-decomposable letters, no change to Vietnamese or kerning writer. FontLab runtime and native naming/writeback for these new families still require testing.

## Shared Latin repertoire (RC1)
Native and OpenType kerning readers now consume GlyphLatin.py, the same 496-record
repertoire used by Glyph Studio. The original 486 records are unchanged. AE,
Oslash and Ezh families use separate base identifiers and their friendly/production
name aliases. Existing class overlap, preflight and writeback rules are unchanged.
The ten additional records were verified with synthetic candidate and suffix tests;
real FontLab scans and apply operations still need verification.
