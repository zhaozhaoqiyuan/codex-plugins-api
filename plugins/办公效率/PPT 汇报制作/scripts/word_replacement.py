import re

def replace_runs(paragraph, needle, replacement):
    """Preserve unaffected runs and use the first matched run's format for inserted text."""
    count = 0
    positions = [m.start() for m in re.finditer(re.escape(needle), paragraph.text)]
    for start in reversed(positions):
        end = start + len(needle)
        spans = []
        cursor = 0
        for run in paragraph.runs:
            spans.append((cursor, cursor + len(run.text), run))
            cursor += len(run.text)
        touched = [(a, b, r) for a, b, r in spans if a < end and b > start]
        if not touched:
            continue
        first_a, _, first = touched[0]
        last_a, _, last = touched[-1]
        prefix = first.text[:start-first_a]
        suffix = last.text[end-last_a:]
        first.text = prefix + replacement + suffix if first is last else prefix + replacement
        if first is not last:
            for _, _, run in touched[1:-1]:
                run.text = ""
            last.text = suffix
        count += 1
    return count
