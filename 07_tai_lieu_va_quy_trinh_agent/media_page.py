"""Offline search, kept outside Remotion public assets."""
import json


def page(rows):
    payload = json.dumps(rows, ensure_ascii=False).replace('<', r'\u003c')
    return r"""<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tra cứu kho phim</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f5ef;color:#173831;font:16px/1.5 system-ui}
main{max-width:1180px;margin:auto;padding:32px 5%}header{display:flex;justify-content:space-between;align-items:center}
h1{font: bold 36px Georgia;margin:12px 0}nav,form{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}
a{color:#126657;text-decoration:none}a:hover{text-decoration:underline}
input,select,button,nav a{font:inherit;border:1px solid #cad6ce;border-radius:8px;padding:10px;background:white;color:#174a41;max-width:100%}
input{flex:1;min-width:215px}button{background:#15594d;color:white;cursor:pointer}
article{background:white;padding:13px 18px;border-bottom:1px solid #e1e7e2;overflow-wrap:anywhere}
article a{font-weight:650}small,p{color:#536962}small{display:block}p{margin:4px 0}
#more{margin-top:12px}#count{margin:12px 0;font-weight:bold}nav a{padding:5px 12px}
</style><main><header><h1>Kho phim</h1><small>YOUTUBE · NỘI BỘ</small></header>
<p>Mở tệp gốc qua liên kết. Chạy <code>./data.sh</code> để cập nhật danh mục.</p>
<nav><a href="01_theo_bo/">Theo bộ</a><a href="02_dung_chung/">Dùng chung</a>
<a href="03_he_thong/">Hệ thống</a><a href="04_chua_phan_loai/">Chưa phân loại</a>
<a href="99_thu_nghiem/">Thử nghiệm</a></nav>
<form id="filters"><input id="q" type="search" placeholder="Tên truyện, lời thoại, giọng đọc, mã cảnh…" aria-label="Từ khóa">
<select id="series" aria-label="Bộ"><option value="">Tất cả các bộ</option></select>
<select id="media" aria-label="Loại"><option value="">Mọi loại</option></select>
<button type="reset">Xóa lọc</button></form>
<div id="count" aria-live="polite"></div><section id="list"></section><button id="more">Xem thêm</button></main>
<script>
const rows=DATA_ROWS;
const el=id=>document.getElementById(id);
const norm=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/[_./-]+/g,' ').replace(/\b(tap|chuong)\s+0+(\d+)\b/g,'$1 $2');
const types={anh_goc:'Ảnh gốc',anh_dung:'Ảnh dựng',giong_doc:'Giọng đọc',nhac:'Nhạc',am_thanh_da_tron:'Âm thanh đã trộn',video_phu_de:'Video và phụ đề',ban_thao:'Bản thảo',bien_tap:'Biên tập',ky_thuat:'Kỹ thuật',xem_thu:'Bản xem',xem_thu_cu:'Bản xem cũ',da_duyet:'Bản duyệt',dang_viet:'Đang viết',dung_chung:'Dùng chung',chua_phan_loai:'Chưa phân loại',he_thong:'Hệ thống',thu_nghiem:'Thử nghiệm'};
for(const [k,v] of Object.entries(types))el('media').add(new Option(v,k));
for(const s of new Set(rows.filter(r=>r[0].startsWith('01_theo_bo/')).map(r=>r[0].split('/')[1])))el('series').add(new Option(s.replaceAll('_',' '),s));
const index=rows.map(r=>norm(r.join(' ')));
let result=[],shown=0;
function node(parent,tag,text){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n}
function append(){
 for(const [dest,src,note] of result.slice(shown,shown+60)){
  const a=node(el('list'),'article',''), path=dest.split('/'), name=path.pop();
  node(a,'small',path.join('  /  ').replaceAll('_',' '));
  node(a,'a',name).href=dest.split('/').map(encodeURIComponent).join('/');
  if(note)node(a,'p',note);
  node(a,'small',src);
 }
 shown+=60;el('more').hidden=shown>=result.length;
}
function search(){
 const query=norm(el('q').value);
 const parts=Array.from(query.matchAll(/\b(tap|chuong)\s+(\d+)\b/g),x=>x[1]+'_'+x[2].padStart(2,'0'));
 const terms=query.replace(/\b(tap|chuong)\s+\d+\b/g,'').trim().split(/\s+/), s=el('series').value, m=el('media').value;
 result=rows.filter(([d],i)=>(!s||d.startsWith('01_theo_bo/'+s+'/'))&&parts.every(p=>d.split('/').includes(p))&&(!m||d.includes(m))&&terms.every(t=>index[i].includes(t)));
 el('count').textContent=result.length+' mục';el('list').replaceChildren();shown=0;append();
}
el('more').onclick=append;el('filters').oninput=search;el('filters').onreset=()=>setTimeout(search);
el('filters').onsubmit=e=>e.preventDefault();search();
</script></html>""".replace('DATA_ROWS', payload)
