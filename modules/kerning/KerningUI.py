# -*- coding: utf-8 -*-
"""Presentation-only layout adjustment for NghiaType 1.9.5 Kerning Studio.

Reuse the existing Qt widgets, their connections, models, and writer methods.
Do not scan, modify font data, or replace the Native/Cross-check/OT Sync engines.
Import-safe; call install_kerning_layout() once after the Kerning page is built.
"""
from __future__ import print_function


import sys as _nt_locale_sys

def _nt_tr(text):
    live = _nt_locale_sys.__dict__.get('_nghiatype_live_language')
    if live is not None: return live.text(text)
    return _nt_locale_sys.__dict__.get('_nghiatype_ui_messages', {}).get(text, text) if isinstance(text, str) else text

def _nt_ui(obj, method, *args, **kwargs):
    live = _nt_locale_sys.__dict__.get('_nghiatype_live_language')
    return live.call(obj, method, *args, **kwargs) if live is not None else getattr(obj, method)(*args, **kwargs)

def _nt_new(factory, *args, **kwargs):
    live = _nt_locale_sys.__dict__.get('_nghiatype_live_language')
    return live.new(factory, *args, **kwargs) if live is not None else factory(*args, **kwargs)

def _read(obj, name, default=None):
    try:
        value = getattr(obj, name, default)
        return value() if callable(value) else value
    except Exception:
        return default


def install_kerning_layout(shell, page, page_layout, QtCore, QtGui, palette):
    """Adjust only the Kerning workbench's geometry, spacing and Qt styles.

    This never creates/removes class/glyph table items or touches selections.
    The approved 01 Native -> 02 Cross-check -> 03 OT Sync flow is retained.
    """
    if getattr(shell, "_kerning_visual_aligned", False):
        return
    p = palette
    c = shell.components
    surface = p["surfaceContainerLowest"]
    low = p["surfaceContainerLow"]
    background = p["background"]
    outline = p["outlineVariant"]
    purple = p["primary"]
    ink = p["onSurface"]

    # Real structural port of the HTML toolbar: segmented steps on the
    # left, horizontal metric pills + Scan on the right, with a responsive
    # two-row fallback. Reuse the already connected Scan button.
    page_layout.removeWidget(shell.native_metrics_band)
    shell.kerning_header_row.removeWidget(shell.native_scan_button)
    workflow = _read(shell.kerning_workflow_band, "layout")
    workflow.removeWidget(shell.kerning_workflow_segment)
    # Remove the previous expanding spacer, so the toolbar uses all width.
    if _read(workflow, "count", 0):
        workflow.takeAt(0)
    flow_widget = QtGui.QWidget()
    flow = QtGui.QGridLayout(flow_widget)
    workflow.insertWidget(0, flow_widget, 1)
    shell.native_scan_button.setFixedHeight(c.ACTION)
    shell.native_scan_button.setMinimumWidth(92)
    # Keep the existing sync tools before Scan, so Scan is always the last CTA.
    workflow.removeWidget(shell.ot_sync_toolbar)
    action_group = QtGui.QWidget()
    action_row = QtGui.QHBoxLayout(action_group)
    action_row.setContentsMargins(0, 0, 0, 0)
    action_row.setSpacing(8)
    action_row.addWidget(shell.ot_sync_toolbar)
    action_row.addWidget(shell.native_scan_button)
    shell.kerning_toolbar = c.Toolbar(flow, shell.kerning_workflow_segment,
                                      action_group, shell.native_metrics_band, QtCore)
    shell.kerning_toolbar_widget = flow_widget
    shell.native_scan_button.setStyleSheet(shell.theme.master_components({"otPrimary": ["nativeScan"]}))
    shell.native_scan_button.setVisible(True)

    shell.native_top_band.setStyleSheet(
        "QFrame#nativeTopBand{background:%s;border:0;"
        "border-bottom:1px solid %s;}" % (surface, outline)
    )
    _nt_ui(shell.kerning_description, 'setText', 
        _nt_tr("Scan missing kerning-class glyphs, compare with OpenType, then sync.")
    )
    shell.kerning_description.setStyleSheet(
        "color:%s;background:transparent;border:0;font-size:12px;font-weight:normal;" %
        p["onSurfaceVariant"]
    )

    step_band = shell.kerning_workflow_band
    if step_band is not None:
        step_band.setStyleSheet(
            "QFrame#kerningWorkflowBand{background:%s;border:0;}" % background
        )
        band_layout = _read(step_band, "layout")
        if band_layout is not None:
            band_layout.setContentsMargins(c.PAGE, 12, c.PAGE, 0)
    segment = shell.kerning_workflow_segment
    if segment is not None:
        segment.setStyleSheet(
            shell.theme.master_components({"otSegments": ["kerningWorkflowSegment"]})
        )
        segment_layout = _read(segment, "layout")
        if segment_layout is not None:
            segment_layout.setContentsMargins(5, 5, 5, 5)
            segment_layout.setSpacing(5)
    for step in shell.kerning_step_buttons:
        step.setStyleSheet(shell.theme.master_components({"otSegment": ["kerningStep"]}))
    c.segment(segment, segment_layout, shell.kerning_step_buttons, QtGui, shell.theme, shell.ui_font_family)
    c.button_icon(shell.native_scan_button, QtCore, QtGui, shell.system_icon_font_family, '\uE895', '#FFFFFF')
    c.fit_button(shell.native_scan_button, QtGui, shell.theme, shell.ui_font_family, padding=48)
    c.button_icon(shell.native_report_button, QtCore, QtGui, shell.system_icon_font_family, '\uEBE8', p['primary'])
    c.button_icon(shell.kerning_guidance_next, QtCore, QtGui, shell.system_icon_font_family, '\uE72A', '#FFFFFF')

    shell.native_metrics_band.setStyleSheet(
        "QFrame#nativeMetricBand{background:%s;border:0;}" % background
    )
    metrics_layout = _read(shell.native_metrics_band, "layout")
    if metrics_layout is not None:
        metrics_layout.setContentsMargins(0, 0, 0, 0)
        metrics_layout.setSpacing(6)
    for key, card in shell.native_metric_cards.items():
        c.metric(card, _read(card,'layout'), shell.native_metric_titles[key],
                 shell.native_metrics[key], shell.theme, QtGui, shell.ui_font_family)

    guidance_wrap = shell.kerning_guidance_wrap
    if guidance_wrap is not None:
        wrap_layout = _read(guidance_wrap, "layout")
        if wrap_layout is not None:
            wrap_layout.setContentsMargins(c.PAGE, 8, c.PAGE, 0)
    guidance_layout = _read(shell.kerning_guidance_band, "layout")
    c.banner(shell.kerning_guidance_band, guidance_layout, shell.kerning_guidance_copy,
             shell.kerning_guidance_icon, shell.kerning_guidance_title, shell.kerning_guidance_text,
             shell.theme, QtGui, shell.ui_font_family)
    shell.kerning_guidance_other.setFixedHeight(c.ACTION)
    shell.kerning_guidance_next.setFixedHeight(c.ACTION)
    shell.kerning_guidance_other.setMinimumWidth(86)
    shell.kerning_guidance_next.setMinimumWidth(128)
    shell.kerning_guidance_other.setStyleSheet(shell.theme.master_components({'otSecondary':['kerningGuidanceOther']}))
    shell.kerning_guidance_next.setStyleSheet(shell.theme.master_components({'otPrimary':['kerningGuidanceNext']}))
    # Glyph Studio reference: toolbar -> native language filter -> banner -> workspace.
    # Keep the guidance above ALL three workflow pages.
    page_layout.removeWidget(guidance_wrap)
    page_layout.insertWidget(page_layout.indexOf(shell.kerning_tabs), guidance_wrap)

    # Existing class/glyph panels, models, connections and checkboxes stay put.
    # Only ratio, margins, and typography are adjusted.
    work_area = shell.native_work_area
    if work_area is not None:
        work_layout = _read(work_area, "layout")
        if work_layout is not None:
            work_layout.setContentsMargins(c.PAGE, 8, c.PAGE, c.PAGE)
            work_layout.setSpacing(c.SPACE)
    tables = shell.native_tables_layout
    if tables is not None:
        tables.setSpacing(c.SPACE)
        # Existing panels are reparented into a draggable split view.
        tables.removeWidget(shell.native_class_panel)
        tables.removeWidget(shell.native_glyph_panel)
        splitter = QtGui.QSplitter(QtCore.Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(c.WORKSPACE_GAP)
        splitter.addWidget(shell.native_class_panel)
        splitter.addWidget(shell.native_glyph_panel)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 8)
        splitter.setSizes([300, 600])
        tables.addWidget(splitter, 1)
        shell.native_workspace_splitter = splitter

    # The shell builds the selector with shared Components geometry and surface.
    # Do NOT restyle it here: the old 84px cap clipped the 102px two-row grid,
    # and the old white panel stylesheet exposed a ring around the header.
    # Both pane headers already use the same measured height in the builder.
    # Preserve selector_actions' object names, font, dimensions and states.
    shell.native_selection_label.setMinimumHeight(c.CONTROL)
    shell.native_selection_label.setStyleSheet(
        "background:%s;color:%s;border-radius:9px;"
        "padding:4px 8px;font-weight:bold;" %
        (p["primaryContainer"], p["onPrimaryContainer"])
    )
    shell.native_report_button.setFixedHeight(c.ACTION)
    # Keep the scrollable tables shrinkable; never squeeze the header.
    for table in (shell.native_class_table, shell.native_glyph_table):
        table.setFont(shell.theme.native_font(QtGui, shell.ui_font_family, 12))
    shell.native_report_button.setStyleSheet(shell.theme.master_components({"otSecondary":["nativeReport"]}) + "QPushButton#nativeReport{padding:0 12px;font-size:13px;font-weight:normal;}")
    c.fit_button(shell.native_report_button, QtGui, shell.theme, shell.ui_font_family, padding=48)

    shell._kerning_visual_aligned = True
    shell.reflow_kerning_toolbar()
