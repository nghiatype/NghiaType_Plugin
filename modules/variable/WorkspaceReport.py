# -*- coding: utf-8 -*-
"""Original Alpha 16 full report formatting, independent of the workspace."""
def format_report(active,audit,result,engines,grouping):
    engine,component,interpolation,midpoint,anchor,metric,kerning,axes=engines
    pending=active.issues(result)
    grouped=grouping.summarize(result) if active in (component,interpolation) else None
    report='Variable Check / '+audit+' | %d glyphs | %d masters | %d review\n'%(result['glyphs'],result.get('total_masters',len(result['masters'])),len(pending))
    report+=('Stored component graph; review is not an export failure. %d component candidates.\n'%result['component_glyphs'] if active is component else ('Stored native compatibility; %d comparisons attempted. Linked component evidence; intentional blank geometry deferred to Master Audit; no midpoint checks.\n'%result['tested_pairs'] if active is interpolation else 'Read-only master layer audit; source Unicode, default layer and .notdef reviews; not export QA.\n'))
    if active is engine and result.get('quick'):
        report='Variable Check / Master Audit (Quick) | %d glyphs | %d masters | %d review\n'%(result['glyphs'],len(result['masters']),len(pending))
        report+='Stored shapes/components only; no ink bounds, component resolution or interpolation. Sparse layers are unchecked, not passed.\n'
        report+='Sparse layer slots unchecked: %d\n'%result['sparse_unchecked']
    if active is midpoint:
        report='Variable Check / Curve Smoothness | %d glyphs | %d masters | %d review\n'%(result['glyphs'],result['total_masters'],len(pending))
        report+='Stored outline pair: %s -> %s | %s\n'%result['edge']
        report+='Pure Python linear samples at 25%, 50%, 75%; no native location or dynamic layer.\n'
        report+='Coverage: %s | eligible tangent samples=%d\n'%(result['stats'],result['checked_nodes'])
        report+='Not full designspace QA; pair need not be adjacent. Master column denotes endpoint B.\n'
    if active in (anchor,metric):
        report='Variable Check / '+audit+' | %d glyphs | %d masters | %d review\n'%(result['glyphs'],len(result['masters']),len(pending))
        report+=('Stored anchor inventory and parity; not shaping or interpolated anchors.\n' if active is anchor else 'Stored widths and sidebearings; encoded Mn/Me and complete named tabular sets; not export metrics.\n')
        if active is metric and 'sidebearing bounds not checked' in result['stats']:
            report+='Quick width scan: sidebearing bounds not checked. Enable Include sidebearings for detailed metrics.\n'
        report+='Coverage: %s\n'%result['stats']
    if active is kerning:
        report='Variable Check / Kerning Audit | %d glyphs | %d masters | %d review\n'%(result['glyphs'],len(result['masters']),len(pending))
        report+='Read-only native classes and explicit pair keys; missing keys are review, not export failure. Pair references checked by name and mode. No effective kerning or outlier checks.\n'
        report+='Default master: %s | Reference: %s\n'%(result['default_master'],result['reference'])
        report+='Coverage: %s\n'%result['stats']
        for m,inv in result['inventory'].items(): report+='Inventory [%s]: %s\n'%(m,inv)
    if active is axes:
        report='Variable Check / Axis & Instance Audit | %d glyphs | %d masters | %d review\n'%(result['glyphs'],len(result['masters']),len(pending))
        report+='Read-only axis metadata and native display locations; no location indexing, copying or mutation. No mapping/STAT/conditional glyph verification.\n'
        report+='Default master: %s | Coverage: %s\n'%(result['default_master'],result['stats'])
        for a in result['axes']: report+='Axis: %s\n'%a
        for m,raw in result['raw_locations'].items(): report+='Location [%s]: %s\n'%(m,raw)
        for n,m,status,e in result['rows']:
            if status=='Instance checked': report+='Instance [%s]: %s\n'%(n,e)
    for m,counts in result['counts'].items(): report+='[%s] %s\n'%(m,', '.join('%s: %s'%x for x in sorted(counts.items())))
    if grouped is not None: report+='\n'+grouping.report(result,grouped)+'\n\nDetailed findings:\n'
    report+='\n'+'\n'.join('%s [%s] %s | %s'%r for r in pending)
    return report
