"""Render video frames: one HTML page (board SVG + speaker cards + caption), driven by setFrame(state)."""
from __future__ import annotations

import json
from html import escape

import config
from board import Board

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0}
body{width:%(W)dpx;height:%(H)dpx;background:#e8e8e2;position:relative;overflow:hidden;
     font-family:'Avenir Next','Helvetica Neue',sans-serif;color:#222}
.hdr{position:absolute;top:26px;font:24px 'Chalkboard SE','Marker Felt',sans-serif;color:#8a8a8a}
#boardwrap{position:absolute;left:40px;top:90px;width:1340px;height:940px;display:flex;align-items:center;justify-content:center}
#board{width:100%%;height:100%%;filter:drop-shadow(0 6px 18px rgba(0,0,0,.18))}
#termwin{position:absolute;left:40px;top:110px;width:1340px;background:#fdfdfb;border-radius:14px;overflow:hidden;
         box-shadow:0 6px 18px rgba(0,0,0,.25);display:none}
#termwin .tbar{height:44px;background:#e4e4de;display:flex;align-items:center;gap:9px;padding-left:16px;
         font:600 18px 'Avenir Next',sans-serif;color:#6b6b6b}
#termwin .tbar i{width:14px;height:14px;border-radius:50%%;background:#ff5f57;display:inline-block}
#termwin .tbar i:nth-child(2){background:#febc2e}#termwin .tbar i:nth-child(3){background:#28c840;margin-right:14px}
#termscreen{margin:0;padding:14px 20px;font:%(tfs)dpx/%(tlh)dpx Menlo,Monaco,monospace;white-space:pre;color:#1f1f1f}
#panel{position:absolute;left:1420px;top:110px;width:460px}
.card{display:flex;align-items:center;gap:18px;padding:14px 18px;margin-bottom:16px;border-radius:18px;background:#fff;
      border:4px solid transparent;opacity:.35;transition:none}
.card .av{width:64px;height:64px;border-radius:50%%;display:flex;align-items:center;justify-content:center;
          font:700 34px 'Avenir Next',sans-serif;color:#fff}
.card .nm{font:600 32px 'Avenir Next',sans-serif}
#cap{margin-top:34px;font-size:31px;line-height:1.42;min-height:300px}
#cap.room{font-style:italic;color:#7a7a72}
#title{position:absolute;inset:0;background:#fbfbf8;display:flex;flex-direction:column;align-items:center;justify-content:center;
       text-align:center;font-family:'Chalkboard SE','Marker Felt',sans-serif}
#title .t1{font-size:34px;color:#8a8a8a;margin-bottom:26px}
#title .t2{font-size:92px;color:#1f1f1f;margin-bottom:18px}
#title .t3{font-size:44px;color:#8a8a8a;margin-bottom:60px}
#title .t4{font-size:40px;color:#1f1f1f}
</style></head><body>
<div class="hdr" style="left:44px">%(talk)s</div>
<div class="hdr" style="right:44px">Part %(num)s · %(ptitle)s</div>
<div id="boardwrap"><svg id="board" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %(bw)d %(bh)d" preserveAspectRatio="xMidYMid meet">
<defs id="defs"></defs>%(inner)s<g id="pen" opacity="0"></g></svg></div>
<div id="termwin"><div class="tbar"><i></i><i></i><i></i>%(ttitle)s</div><pre id="termscreen"></pre></div>
<div id="panel">%(cards)s<div id="cap"></div></div>
<div id="title"><div class="t1">%(talk)s</div><div class="t2">Part %(num)s</div><div class="t3">%(ptitle)s</div>
<div class="t4">%(names)s</div></div>
<script>
const ELEMS=%(elems)s;
const NS='http://www.w3.org/2000/svg';
const pen=document.getElementById('pen'), defs=document.getElementById('defs');
document.querySelectorAll('.atext').forEach(t=>{
  const bb=t.getBBox(); const cp=document.createElementNS(NS,'clipPath'); cp.id='c'+t.id;
  const r=document.createElementNS(NS,'rect'); r.setAttribute('x',bb.x-8); r.setAttribute('y',bb.y-8);
  r.setAttribute('height',bb.height+16); r.setAttribute('width',0); cp.appendChild(r); defs.appendChild(cp);
  t.setAttribute('clip-path','url(#c'+t.id+')'); t._bb=bb; t._r=r;
});
function setFrame(st){
  for(const id in ELEMS){
    const e=ELEMS[id], el=document.getElementById(id); const p=Math.min(1,Math.max(0,st.p[id]||0));
    if(e.kind==='text'){ el._r.setAttribute('width',(el._bb.width+16)*p); }
    else { el.style.strokeDashoffset=String(1-p); if(e.fill){ el.style.fillOpacity=String(p>=1?1:0); } }
  }
  if(st.pen && ELEMS[st.pen]){
    const e=ELEMS[st.pen], el=document.getElementById(st.pen); const p=Math.min(1,Math.max(0,st.p[st.pen]||0)); let x,y;
    if(e.kind==='text'){ x=el._bb.x+el._bb.width*p; y=el._bb.y+el._bb.height*0.72; }
    else { const L=el.getTotalLength(); const pt=el.getPointAtLength(L*p); x=pt.x; y=pt.y; }
    pen.setAttribute('opacity','1');
    pen.innerHTML='<g transform="translate('+x+','+y+') rotate(38)"><rect x="-7" y="-92" width="14" height="70" rx="6" fill="#4a4a4a"/>'
      +'<rect x="-7" y="-32" width="14" height="16" fill="'+e.color+'"/><polygon points="-7,-16 7,-16 0,0" fill="'+e.color+'"/></g>';
  } else { pen.setAttribute('opacity','0'); }
  for(const k in st.cards){ const c=document.getElementById('card-'+k); c.style.opacity=st.cards[k]?1:.35;
    c.style.borderColor=st.cards[k]?c.dataset.color:'transparent'; }
  const cap=document.getElementById('cap'); cap.textContent=st.caption||''; cap.className=st.room?'room':'';
  const tw=document.getElementById('termwin'), ts=document.getElementById('termscreen');
  if(st.term!==null && st.term!==undefined){ tw.style.display='block'; if(ts._h!==st.term){ ts.innerHTML=st.term; ts._h=st.term; } }
  else { tw.style.display='none'; }
  document.getElementById('title').style.opacity=String(st.title);
}
</script></body></html>"""


def build_html(board: Board | None, meta: dict) -> str:
    has_board = board is not None
    if board is None:
        board = Board(10, 10)
    term = meta.get("term")          # (cols, rows) when the part shows a terminal
    cols, rows = term if term else (100, 32)
    tfs = int(1300 / (cols * 0.602))
    cards = "".join(
        f'<div class="card" id="card-{k}" data-color="{sp["color"]}"><div class="av" style="background:{sp["color"]}">'
        f'{escape(sp["name"][0])}</div><div class="nm">{escape(sp["name"])}</div></div>'
        for k, sp in config.SPEAKERS.items())
    elems = {e["id"]: {"kind": e["kind"], "color": e["color"], "fill": bool(e.get("fill"))} for e in board.elems}
    names = " & ".join(sp["name"] for sp in config.SPEAKERS.values())
    return PAGE % dict(
        W=config.WIDTH, H=config.HEIGHT, talk=escape(f"{config.TALK_TITLE} · {config.TALK_SUBTITLE}"),
        num=meta["number"], ptitle=escape(meta["title"]), bw=board.w, bh=board.h, inner=board.svg_inner() if has_board else "", ttitle=f"demo — zsh — {cols}×{rows}", tfs=tfs, tlh=int(tfs * 1.28),
        cards=cards, names=escape(names), elems=json.dumps(elems))


class Renderer:
    def __init__(self, board: Board | None, meta: dict):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(executable_path=config.CHROME, headless=True)
        self.page = self._browser.new_page(viewport={"width": config.WIDTH, "height": config.HEIGHT})
        html_path = config.BUILD / "page.html"
        html_path.parent.mkdir(parents=True, exist_ok=True)
        html_path.write_text(build_html(board, meta))
        self.page.goto(html_path.resolve().as_uri())
        self.page.wait_for_timeout(400)

    def frame(self, state: dict, out_path) -> None:
        self.page.evaluate("st => setFrame(st)", state)
        self.page.screenshot(path=str(out_path), type="png")

    def close(self):
        self._browser.close()
        self._pw.stop()
