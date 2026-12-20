#!/usr/bin/env python3
"""Arma el sitio en sitio/.  Uso: python3 armar.py [--previa]
Proyecto nuevo: contenido/<slug>.json + originales/<slug>/*.jpg (en orden) + originales/00_home/NN_poster.jpg (NN = campo "poster")
y sumar el slug a la lista de contenido/sitio.json."""
import json,os,re,shutil,sys
from concurrent.futures import ProcessPoolExecutor
from html import escape as h
from pathlib import Path
from io import BytesIO
R=Path(__file__).resolve().parent; PREVIA='--previa' in sys.argv
ORIG=Path(os.environ.get('ORIGINALES',R/'originales')); IMG=R/'imagenes'; SAL=R/('previa' if PREVIA else 'sitio')
ANCHOS=[800,1600,2560,3840]; CAL={800:84,1600:86,2560:88,3840:90}
def convertir(a):
    from PIL import Image,ImageCms,ImageOps
    Image.MAX_IMAGE_PIXELS=None
    src,base=a; dst=IMG/base; dst.mkdir(parents=True,exist_ok=True); n=src.name[:2]; meta=dst/f'{n}.json'
    if meta.exists(): return
    im=ImageOps.exif_transpose(Image.open(src)); icc=im.info.get('icc_profile'); alfa=im.mode in('RGBA','LA')
    im=im.convert('RGBA' if alfa else 'RGB')
    if alfa and im.getchannel('A').getextrema()[0]==255: im=im.convert('RGB')
    if icc and im.mode=='RGB':
        p=ImageCms.ImageCmsProfile(BytesIO(icc))
        if 'srgb' not in ImageCms.getProfileDescription(p).lower():
            im=ImageCms.profileToProfile(im,p,ImageCms.createProfile('sRGB'),renderingIntent=1)
    W,H=im.size; ws=[w for w in ANCHOS if w<W] or [W]
    if max(ws)<min(W,3840): ws.append(min(W,3840))
    for w in ws: im.resize((w,round(H*w/W)),Image.LANCZOS).save(dst/f'{n}-{w}.webp',quality=CAL.get(w,90),method=5)
    meta.write_text(json.dumps(dict(w=W,h=H,anchos=ws)))
def lista(s):
    o=[]
    for t in s.split(','):
        a,_,b=t.partition('-'); o+=range(int(a),int(b or a)+1)
    return o
def foto(base,n,raiz,sizes,alt,urgente=False):
    m=json.loads((IMG/base/f'{n:02d}.json').read_text()); u=lambda w:f'{raiz}imagenes/{base}/{n:02d}-{w}.webp'
    ws=[w for w in m['anchos'] if not PREVIA or w<=2560]
    return f'<img src="{u(ws[min(1,len(ws)-1)])}" srcset="{", ".join(f"{u(w)} {w}w" for w in ws)}" sizes="{sizes}" width="{m["w"]}" height="{m["h"]}" alt="{h(alt)}"'+(' fetchpriority="high"' if urgente else ' loading="lazy"')+' decoding="async">'
import hashlib
# versión de estilos y script: cambia sola al editarlos, así nadie ve estilos viejos guardados
V='?v='+hashlib.md5((R/'estatico/estilo.css').read_bytes()+(R/'estatico/sitio.js').read_bytes()).hexdigest()[:8]
S=json.loads((R/'contenido/sitio.json').read_text()); PR={s:json.loads((R/f'contenido/{s}.json').read_text()) for s in S['proyectos']}
def url(dest,raiz): return (f'#{dest or "inicio"}' if PREVIA else (raiz+(dest+'/' if dest else '')) or './')
def cabeza(raiz,act=''):
    return f'''<header class="cabeza"><a class="marca" href="{url('',raiz)}">{foto("00_info",1,raiz,"56px","",True)}<span>pista</span></a><a href="{url('info',raiz)}"{' aria-current="page"' if act=='info' else ''}>info y contacto</a></header>'''
def poster(p,i,raiz):
    q=p['poster']; b,n=(q.split('/') if isinstance(q,str) else ('00_home',q))
    return foto(b,int(n),raiz,"(max-width:700px) 92vw, 30vw","Póster de "+p["nombre"],i<4)
def redonda(p): return ' redonda' if p.get('puntas_redondas') else ''
def home(raiz):
    ps=''.join(f'<figure><a href="{url(s,raiz)}"><span class="marco{redonda(p) if isinstance(p["poster"],str) else ""}">{poster(p,i,raiz)}</span><figcaption><span class="gris">#{i}</span>  {h(p["nombre"])}</figcaption></a></figure>' for i,(s,p) in enumerate(PR.items(),1))
    li=''.join(f'<li><a href="{url(s,raiz)}"><span>#{i}</span><span>{h(p["nombre"])}</span><span class="gris">{h(p["datos"]["dirección"])}</span><span class="gris">{h(", ".join(x for x in (p["genero"],p["estado"]) if x))}</span><span class="dur">{h(p["datos"].get("duración",""))}</span></a></li>' for i,(s,p) in enumerate(PR.items(),1))
    return f'''{cabeza(raiz)}<main><h1 class="oculto">PISTA, catálogo de proyectos</h1><div class="posters">{ps}</div><ol class="lista">{li}</ol></main>'''
def info(raiz):
    return f'''{cabeza(raiz,'info')}<main class="ficha"><div><h1 class="rojo">pista, entidad creativa</h1><dl class="datos mail"><dt>mail</dt><dd><a href="mailto:{S["email"]}">{S["email"]}</a></dd></dl></div><div class="prosa">{''.join(f'<p>{h(x)}</p>' for x in S["info"])}<p><a href="{url('',raiz)}">volver al catálogo</a></p></div></main>'''
def proyecto(s,raiz):
    p=PR[s]; ks=list(PR); n=ks.index(s)+1; sig=ks[n%len(ks)]; out=[]; c=0
    if v:=p.get('video'):
        if PREVIA: cont=f'<a href="{"https://vimeo.com/" if v["tipo"]=="vimeo" else "https://youtu.be/"}{v["id"]}" target="_blank" rel="noopener" style="position:absolute;inset:0;display:grid;place-items:center;color:#e6e6e6;text-align:center;padding:1em">ver video: {h(v["titulo"])}</a>'
        else:
            src=f'https://player.vimeo.com/video/{v["id"]}?'+(f'h={v["h"]}&' if v.get('h') else '')+'portrait=0' if v['tipo']=='vimeo' else f'https://www.youtube-nocookie.com/embed/{v["id"]}?rel=0'
            cont=f'<iframe src="{src}" title="{h(v["titulo"])}" loading="lazy" allow="autoplay; fullscreen; picture-in-picture; encrypted-media" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>'
        out.append(f'<div class="video" style="aspect-ratio:{v["ancho"]}/{v["alto"]}">{cont}</div>')
    for g in p['fotos']:
        k=g.get('columnas',1); gr=g.get('grande'); fija=g.get('fija'); x=''
        for m in lista(g['fotos']):
            if fija: x+=f'<div class="fija">{foto(s,m,raiz,f"(max-width:700px) 32vw, {1180//k}px",p["nombre"]+", cartel",False)}</div>'; continue
            c+=1; x+=f'<button class="foto" type="button" aria-label="ampliar fotograma {c}">{foto(s,m,raiz,"94vw" if gr else f"(max-width:700px) {94//min(k,2)}vw, (max-width:1300px) {90//k}vw, {1180//k}px",p["nombre"]+", fotograma "+str(c),c==1 and not v)}</button>'
        out.append(f'<div class="fotos c{k}{" grande" if gr else ""}{" pegadas" if fija else ""}">{x}</div>')
    if p.get('secciones'):
        sin='<br><br>'.join((f'<h2>{h(z["titulo"])}</h2><br>' if z['titulo'] else '')+''.join(f'<p>{h(x)}</p>' for x in z['texto']) for z in p['secciones'])
    else: sin=f'''<h2>{'sobre el proyecto' if s=='forello-verdi' else 'sinopsis'}</h2><br>{''.join(f'<p>{h(x)}</p>' for x in p['texto'])}''' if p['texto'] else ''
    vol=f'<a href="{url("",raiz)}">volver al catálogo</a>'
    return f'''{cabeza(raiz)}<main><div class="ficha"><div><p>proyecto #{n}</p><h1 class="rojo">{h(p['nombre'])}</h1>{f'<p class="gris">{h(p["estado"])}</p>' if p['estado'] else ''}
<dl class="datos">{''.join(f'<dt>{h(k)}</dt><dd>{h(x)}</dd>' for k,x in p['datos'].items())}</dl></div><div class="prosa">{sin}<p class="volver">{vol}</p></div></div>
<div class="galeria{redonda(p)}">{''.join(out)}</div><footer class="pie"><span>siguiente: <a href="{url(sig,raiz)}">#{ks.index(sig)+1} {h(PR[sig]['nombre'])}</a></span>{vol}</footer></main>'''
VISOR='<dialog aria-label="Visor de fotos"><img alt=""><div class="mandos"><button class="anterior" type="button">anterior</button><span class="cuenta" aria-live="polite"></span><button class="siguiente" type="button">siguiente</button><button class="cerrar" type="button">cerrar</button></div></dialog>'
def doc(cuerpo,tit,desc,raiz,extra=''): return f'''<!DOCTYPE html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(tit)}</title><meta name="description" content="{h(desc)}"><meta property="og:title" content="{h(tit)}"><meta property="og:description" content="{h(desc)}"><meta name="theme-color" content="#e6e6e6"><link rel="icon" href="{raiz}favicon.ico?v=2" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="{raiz}favicon.png?v=2"><link rel="apple-touch-icon" href="{raiz}apple-touch-icon.png?v=2"><link rel="stylesheet" href="{raiz}estilo.css{V}">{extra}</head>
<body>
{cuerpo}
{VISOR}
<script src="{raiz}sitio.js{V}"></script></body></html>
'''
if __name__=='__main__':
    tareas=[] if not ORIG.exists() else [(f,d.name) for d in sorted(ORIG.iterdir()) if d.is_dir() for f in sorted(d.iterdir()) if f.suffix.lower() in('.jpg','.jpeg','.png')]
    with ProcessPoolExecutor(2) as ex: list(ex.map(convertir,tareas))
    shutil.rmtree(SAL,ignore_errors=True); shutil.copytree(R/'estatico',SAL)
    for d in IMG.iterdir():
        (SAL/'imagenes'/d.name).mkdir(parents=True,exist_ok=True)
        for f in d.glob('*.webp'):
            if not PREVIA or int(f.stem.split('-')[1])<=2560: os.link(f,SAL/'imagenes'/d.name/f.name)
    paginas={'':(home,S['titulo'],S['descripcion']),'info':(info,'Info/Contacto — PISTA',S['info'][0])}
    for s,p in PR.items(): paginas[s]=(lambda r,s=s:proyecto(s,r),p['nombre']+' — PISTA',(p['texto'] or [p['nombre']+', '+p['datos']['tipo']])[0])
    if PREVIA:
        c=''.join(f'<section data-v="{k or "inicio"}" data-t="{h(t)}"{" hidden" if k else ""}>{f("")}</section>' for k,(f,t,_) in paginas.items())
        ruta='''<script>(()=>{const v=[...document.querySelectorAll('section')],f=()=>{const n=location.hash.slice(1)||'inicio',a=v.find(s=>s.dataset.v===n)||v[0];v.forEach(s=>s.hidden=s!==a);document.querySelector('dialog[open]')?.close();scrollTo(0,0)};addEventListener('hashchange',f);f()})()</script>'''
        (SAL/'index.html').write_text(doc(c+ruta,'PISTA','Vista previa','','<meta name="claude:search" content="Sitio de PISTA, entidad creativa y productora audiovisual: catálogo con seis pósters, una página por proyecto con ficha, sinopsis y fotogramas, y página de info y contacto. Diseño blanco, minimalista, con visor de fotos.">'))
    else:
        for k,(f,t,d) in paginas.items():
            raiz='../' if k else ''; (SAL/k).mkdir(exist_ok=True)
            (SAL/k/'index.html').write_text(doc(f(raiz),t,d,raiz))
        (SAL/'404.html').write_text(doc(cabeza('/')+'<main class="ficha"><div><h1>esta página no existe</h1><p><a href="/">volver al catálogo</a></p></div></main>','PISTA','','/'))
    print('listo',SAL,len(paginas),'páginas')
