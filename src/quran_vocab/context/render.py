"""Exact source-fragment rendering; source annotations and spacing are never rejoined."""
import html


def context_html(row):
    before=str(row.get('Context Before Arabic',''))
    target=str(row.get('Context Target Arabic',''))
    after=str(row.get('Context After Arabic',''))
    return html.escape(before)+'<span class="context-target">'+html.escape(target)+'</span>'+html.escape(after)
