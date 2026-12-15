#!/usr/bin/env python3
"""Assemble the single self-contained main.tex from parts/ and floats/.

A line `%%FLOAT:name` in a part is replaced by floats/name.tex.
"""
import pathlib, re, sys
root = pathlib.Path(__file__).parent
order = ['00_preamble', '01_abstract', '02_intro', '03_related', '04_coupling', '05_couplet',
         '06_representation', '07_design', '08_conclusion', '09_statements', '10_appendix']
out, used = [], []
for name in order:
    text = (root / 'parts' / f'{name}.tex').read_text()
    def sub(m):
        used.append(m.group(1))
        return (root / 'floats' / f'{m.group(1)}.tex').read_text().rstrip('\n')
    out.append(re.sub(r'^%%FLOAT:(\w+)[ \t]*$', sub, text, flags=re.M).rstrip('\n') + '\n')
dup = {u for u in used if used.count(u) > 1}
if dup: sys.exit(f'float placed twice: {dup}')
main = '\n'.join(out)
if '\\end{document}' not in main: main += '\n\\end{document}\n'
(root / 'main.tex').write_text(main)
print('floats placed:', used)
