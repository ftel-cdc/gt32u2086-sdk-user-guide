"""Replace Doxygen's <object> SVG embeds with <img> so diagrams display everywhere (incl. sandboxed hosts)."""
import glob, re, sys
root = sys.argv[1] if len(sys.argv) > 1 else 'build/html'
for f in glob.glob(root + '/*.html'):
    s = open(f, encoding='utf-8').read()
    def rep(m):
        cap = re.search(r'<div class="caption">\s*(.*?)</div>', s[m.end():m.end() + 400], re.S)
        alt = re.sub(r'<[^>]+>', '', cap.group(1)).strip() if cap else ''
        return f'<img src="{m.group(1)}" alt="{alt}"/>'
    n = re.sub(r'<object type="image/svg\+xml" data="([^"]+)"[^>]*></object>', rep, s)
    if n != s:
        open(f, 'w', encoding='utf-8').write(n)

# strip DTD declarations from Doxygen's icon SVGs (not needed for display)
for f in glob.glob(root + '/**/*.svg', recursive=True):
    s = open(f, encoding='utf-8').read()
    n = re.sub(r'<!DOCTYPE[^>\[]*(\[[^\]]*\])?\s*>', '', s)
    if n != s:
        open(f, 'w', encoding='utf-8').write(n)

# write the U+FFFD literal in Doxygen's bundled jquery.js as an escape (same meaning in JS)
for f in glob.glob(root + '/*.js'):
    s = open(f, encoding='utf-8').read()
    if '�' in s:
        open(f, 'w', encoding='utf-8').write(s.replace('�', '\\uFFFD'))

# embed logos and diagrams directly in the pages (data URIs) so they show on any host, even ones that block separate image files
import base64, os
def data_uri(path):
    mime = 'image/png' if path.lower().endswith('.png') else 'image/svg+xml'
    return 'data:' + mime + ';base64,' + base64.b64encode(open(path, 'rb').read()).decode()
cache = {}
for f in glob.glob(root + '/*.html'):
    s = open(f, encoding='utf-8').read()
    def rep(m):
        name = m.group(2)
        p = os.path.join(root, name)
        if not os.path.exists(p):
            return m.group(0)
        if name not in cache:
            cache[name] = data_uri(p)
        return m.group(1) + cache[name] + '"'
    n = re.sub(r'(<img[^>]*?\ssrc=")(logo_gtinx(?:_white)?\.png|[a-z0-9_]+\.drawio\.svg)"', rep, s)
    if n != s:
        open(f, 'w', encoding='utf-8').write(n)

# left menu: chevron arrows (same shape as the contents cards) and tree label "User Guide v1.0"
CHEV = ('<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2l4 4-4 4" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
CHEV_DOWN = CHEV.replace('<path', '<path transform="rotate(90 6 6)"')
# GT32_OPEN_DEPTH: 4 = GT32U2086 SDK > User Guide > PART > chapters visible. 5 would also show the sections.
NAV_OPEN = r'''/* GT32U2086: open the left menu down to the chapters when a page loads */
var gt32NavObj = null, gt32NavOpened = false, GT32_OPEN_DEPTH = 4;
function gt32OpenTree(node, depth)
{
  if (!node || depth <= 0 || !node.childrenData) return;
  if (typeof(node.childrenData) === 'string') {
    var v = node.childrenData;
    getScript(node.relpath + v, function() { node.childrenData = getData(v); gt32OpenTree(node, depth); });
    return;
  }
  if (!node.childrenVisited) getNode(gt32NavObj, node);
  $(node.getChildrenUL()).css({'display':'block'});
  if (node.plus_img) node.plus_img.innerHTML = arrowDown;
  node.expanded = true;
  for (var i in node.children) gt32OpenTree(node.children[i], depth - 1);
}

'''
p = os.path.join(root, 'navtree.js')
if os.path.exists(p):
    s = open(p, encoding='utf-8').read()
    s = s.replace("var arrowDown = '&#9660;';", "var arrowDown = '" + CHEV_DOWN + "';")
    s = s.replace("var arrowRight = '&#9658;';", "var arrowRight = '" + CHEV + "';")
    # menu opens showing every PART and its chapters (chapters stay closed); runs once per page
    if 'gt32OpenTree' not in s:
        s = s.replace("  o.node.plus_img.innerHTML = arrowRight;\n",
                      "  o.node.plus_img.innerHTML = arrowRight;\n  gt32NavObj = o;\n", 1)
        s = s.replace("function selectAndHighlight(hash,n)\n{\n",
                      "function selectAndHighlight(hash,n)\n{\n"
                      "  if (gt32NavObj && !gt32NavOpened) { gt32NavOpened = true; gt32OpenTree(gt32NavObj.node, GT32_OPEN_DEPTH); }\n", 1)
        s = s.replace("function selectAndHighlight(hash,n)\n", NAV_OPEN + "function selectAndHighlight(hash,n)\n", 1)
    open(p, 'w', encoding='utf-8').write(s)
p = os.path.join(root, 'navtreedata.js')
if os.path.exists(p):
    s = open(p, encoding='utf-8').read()
    s = s.replace('[ "GT32U2086 SDK User Guide", "index.html"', '[ "User Guide v1.0", "index.html"')
    open(p, 'w', encoding='utf-8').write(s)
