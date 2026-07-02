"""Visual theme gallery builder.

Emits a standalone HTML page showing theme swatch cards with mood/typography
filter buttons — so a human can *see* the 400 tone-and-manner options and
pick one interactively instead of reading IDs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from .themes import MOODS, TYPOGRAPHIES, filter_themes

_PAGE = """<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>bookforge テーマギャラリー ({count}件)</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans","Yu Gothic UI",sans-serif;
  background:#eef0f5;color:#1a2033;padding:24px}}
h1{{font-size:20px;margin-bottom:4px}}
.sub{{color:#6b7290;font-size:12px;margin-bottom:16px}}
.filters{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}}
.filters b{{font-size:11px;color:#6b7290;align-self:center;margin-right:2px}}
.fbtn{{border:1px solid #d5d9e4;background:#fff;border-radius:999px;padding:4px 12px;
  font-size:12px;cursor:pointer;font-family:inherit}}
.fbtn.on{{background:#1e2a5e;color:#fff;border-color:#1e2a5e}}
.count{{font-size:12px;color:#6b7290;margin:10px 0}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}}
.tcard{{border-radius:10px;overflow:hidden;border:1px solid #d5d9e4;background:#fff;
  cursor:pointer;transition:transform .1s,box-shadow .1s}}
.tcard:hover{{transform:translateY(-2px);box-shadow:0 6px 18px rgba(20,26,46,.15)}}
.sw{{display:flex;height:52px}}
.sw span{{flex:1}}
.spec{{padding:8px 10px}}
.spec .nm{{font-size:12px;font-weight:800}}
.spec .id{{font-size:10px;color:#8a90a8;font-family:ui-monospace,Menlo,monospace;margin-top:2px}}
.spec .aa{{margin-top:6px;font-size:13px;border-radius:6px;padding:6px 8px}}
.copied{{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);
  background:#1e2a5e;color:#fff;padding:8px 18px;border-radius:999px;font-size:13px;
  opacity:0;transition:opacity .2s;pointer-events:none}}
.copied.show{{opacity:1}}
</style>
</head>
<body>
<h1>🎨 bookforge テーマギャラリー</h1>
<div class="sub">カードをクリックすると theme id をコピー。mood × 書体で絞り込み。</div>
<div class="filters" id="fMood"><b>MOOD</b></div>
<div class="filters" id="fTypo"><b>書体</b></div>
<div class="count" id="count"></div>
<div class="grid" id="grid"></div>
<div class="copied" id="copied">copied!</div>
<script>
var THEMES={themes_json};
var MOODS={moods_json};
var TYPOS={typos_json};
var mood="", typo="";
function btn(host,val,label){{
  var b=document.createElement('button');b.className='fbtn';b.textContent=label;
  b.onclick=function(){{
    if(host.id==='fMood'){{mood=(mood===val)?'':val}}else{{typo=(typo===val)?'':val}}
    render();
  }};
  b.dataset.val=val;host.appendChild(b);return b;
}}
var fm=document.getElementById('fMood'),ft=document.getElementById('fTypo');
Object.keys(MOODS).forEach(function(k){{btn(fm,k,MOODS[k]+' ('+k+')')}});
Object.keys(TYPOS).forEach(function(k){{btn(ft,k,TYPOS[k]+' ('+k+')')}});
function render(){{
  [].slice.call(document.querySelectorAll('#fMood .fbtn')).forEach(function(b){{
    b.classList.toggle('on',b.dataset.val===mood)}});
  [].slice.call(document.querySelectorAll('#fTypo .fbtn')).forEach(function(b){{
    b.classList.toggle('on',b.dataset.val===typo)}});
  var g=document.getElementById('grid');g.innerHTML='';
  var shown=THEMES.filter(function(t){{
    return (!mood||t.mood===mood)&&(!typo||t.typo===typo)}});
  document.getElementById('count').textContent=shown.length+' / '+THEMES.length+' 件';
  shown.forEach(function(t){{
    var c=t.colors;
    var d=document.createElement('div');d.className='tcard';
    d.innerHTML='<div class="sw">'
      +'<span style="background:'+c.brand_deep+'"></span>'
      +'<span style="background:'+c.brand+'"></span>'
      +'<span style="background:'+c.accent+'"></span>'
      +'<span style="background:'+c.bg+'"></span>'
      +'<span style="background:'+c.ink+'"></span></div>'
      +'<div class="spec"><div class="nm">'+t.name+'</div>'
      +'<div class="id">'+t.id+'</div>'
      +'<div class="aa" style="background:'+c.paper+';color:'+c.ink
      +';border:1px solid '+c.line+'">Aa あア亜 <b style="color:'+c.brand
      +'">見出し</b> <code style="color:'+c.accent+'">code</code></div></div>';
    d.onclick=function(){{
      navigator.clipboard&&navigator.clipboard.writeText(t.id);
      var cp=document.getElementById('copied');
      cp.textContent='copied: '+t.id;cp.classList.add('show');
      setTimeout(function(){{cp.classList.remove('show')}},1200);
    }};
    g.appendChild(d);
  }});
}}
render();
</script>
</body>
</html>
"""


def build_gallery(mood: Optional[str] = None, typo: Optional[str] = None) -> str:
    """Build the gallery HTML string (optionally pre-filtered)."""
    themes = filter_themes(mood=mood, typo=typo)
    slim: List[dict] = [{
        "id": t["id"], "name": t["name"], "mood": t["mood"], "typo": t["typo"],
        "colors": t["colors"],
    } for t in themes]
    moods_jp = {k: v["jp"] for k, v in MOODS.items()}
    typos_jp = {k: v["jp"] for k, v in TYPOGRAPHIES.items()}
    return _PAGE.format(
        count=len(slim),
        themes_json=json.dumps(slim, ensure_ascii=False),
        moods_json=json.dumps(moods_jp, ensure_ascii=False),
        typos_json=json.dumps(typos_jp, ensure_ascii=False),
    )


def gallery_file(out_path: str, mood: Optional[str] = None,
                 typo: Optional[str] = None) -> str:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_gallery(mood=mood, typo=typo), encoding="utf-8")
    return str(out)
