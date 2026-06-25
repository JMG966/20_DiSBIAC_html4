import base64, re
from pathlib import Path

merged_path = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/docs/20260325_DiSBIAC_merged.html')
src_path    = Path('/Volumes/SSD_JMG/00.General/20_DiSBIAC_html4/docs/08_filter_by_radical.html')

decoded = src_path.read_text(encoding='utf-8')

idx_h  = decoded.find('id="pane-help"')
idx_a  = decoded.find('id="pane-about"')

h_open_end = decoded.find('>', idx_h) + 1
h_close    = decoded.rfind('</div>', idx_h, idx_a)

a_open_end = decoded.find('>', idx_a) + 1
# \n  </div>\n</div>\n is the ribbon-tools closing sequence after pane-about
idx_ribbon_seq = decoded.find('\n  </div>\n</div>\n', idx_a)
a_close = idx_ribbon_seq  # chop from here (keeps the \n  </div>\n</div>\n)

print(f"pane-help  inner: [{h_open_end}:{h_close}], len={h_close - h_open_end}")
print(f"pane-about inner: [{a_open_end}:{a_close}], len={a_close - a_open_end}")
print("h_open_end sample:", repr(decoded[h_open_end:h_open_end+60]))
print("a_open_end sample:", repr(decoded[a_open_end:a_open_end+60]))
print("a_close context:  ", repr(decoded[a_close-40:a_close+40]))

# Build modified decoded
# IMPORTANT: decoded[h_close:a_open_end] ends with the pane-about OPENING tag ">".
# decoded[a_close:] starts with "\n  </div>\n</div>\n" (ribbon-tools + ribbon closing).
# The pane-about CLOSING </div> was inside [a_open_end:a_close] and was stripped.
# Without it, the browser uses the ribbon-tools </div> to close pane-about,
# leaving #results-area (and siblings) INSIDE the unclosed #ribbon div.
# Fix: re-inject </div> to properly close pane-about.
d2 = decoded[:h_open_end] + decoded[h_close:a_open_end] + '</div>' + decoded[a_close:]

# Patch history.replaceState pour compatibilité srcdoc iframe (file:// context)
# Simple remplacement par no-op (comme 10_merge.py _prep_filter)
hrs_patch = (
    '<script>'
    'if(typeof history!=="undefined")history.replaceState=function(){};'
    '</script>'
)
d2 = d2.replace('<body>', '<body>' + hrs_patch, 1)

# Remove contenteditable from help-content and about-content
old_h = (' contenteditable="true"\n'
         "       oninput=\"edSave('help')\" onkeydown=\"edKeydown(event,'help')\"")
old_a = (' contenteditable="true"\n'
         "       oninput=\"edSave('about')\" onkeydown=\"edKeydown(event,'about')\"")
d2 = d2.replace(old_h, '')
d2 = d2.replace(old_a, '')

# Verify
ph = d2.find('id="pane-help"')
pa = d2.find('id="pane-about"')
print("\n--- VERIFICATION ---")
print("pane-help  after:", repr(d2[ph:ph+80]))
print("pane-about after:", repr(d2[pa:pa+80]))
print("contenteditable count:", d2.count('contenteditable'))
hc = d2.find('id="help-content"')
print("help-content tag:", repr(d2[hc:hc+80]))

# Encode and patch merged.html
merged_txt = merged_path.read_text(encoding='utf-8')
m = re.search(r'(var _dfpB64=")([^"]+)(")', merged_txt)
if not m:
    print("ERROR: _dfpB64 not found in merged.html")
    raise SystemExit(1)
new_b64 = base64.b64encode(d2.encode('utf-8')).decode('ascii')
new_merged = merged_txt[:m.start(2)] + new_b64 + merged_txt[m.end(2):]
merged_path.write_text(new_merged, encoding='utf-8')
print(f"\nSaved. _dfpB64 length: {len(new_b64)}")
