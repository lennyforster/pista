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
S=json.loads((R/'contenido/sitio.json').read_text()); PR={s:json.loads((R/f'contenido/{s}.json').read_text()) for s in S['proyectos']}
def url(dest,raiz): return (f'#{dest or "inicio"}' if PREVIA else (raiz+(dest+'/' if dest else '')) or './')
def cabecera(raiz,act): return f'''<header><div class="caja"><p class="grande"><a href="{url('',raiz)}">{S['titulo']}</a></p><a href="{url('info',raiz)}"{' aria-current="page"' if act=='info' else ''}>Info/Contacto</a></div></header>'''
def home(raiz):
    ps=''.join(f'<figure class="sube"><a class="foto" href="{url(s,raiz)}" aria-label="{h(p["nombre_home"])}">{foto("00_home",p["poster"],raiz,"(max-width:767px) 82vw, 21vw","Póster de "+p["nombre_home"],i<4)}</a><figcaption class="num">{i}</figcaption></figure>' for i,(s,p) in enumerate(PR.items(),1))
    li=''.join(f'<li><span>{i}. <a href="{url(s,raiz)}">'+(f'<span class="compu">{h(p["nombre_home"])}</span><span class="celu">{h(p["nombre_home_celu"])}</span>' if 'nombre_home_celu' in p else h(p['nombre_home']))+f'</a></span><span class="credito compu">{h(p["credito_home"])}</span><span class="celu"> / {h(p["credito_home_celu"])}</span></li>' for i,(s,p) in enumerate(PR.items(),1))
    return f'<main class="home"><div class="caja"><h1 class="catalogo">Catálogo</h1><div class="posters">{ps}</div><ol class="lista">{li}</ol></div></main>'
def info(raiz):
    return f'<main><div class="caja"><h1 class="grande">{"<br>".join(map(h,S["info"]))}</h1><p class="grande correo"><a href="mailto:{S["email"]}">{S["email"]}</a></p>{foto("00_info",1,raiz,"12vw","Logo de PISTA: una luna con cara").replace("<img","<img class=logo")}</div></main>'
def proyecto(s,raiz):
    p=PR[s]; t=p['titulo'].replace('\n',' '); out=[]
    if v:=p.get('video'):
        if PREVIA: cont=f'<a href="{"https://vimeo.com/" if v["tipo"]=="vimeo" else "https://youtu.be/"}{v["id"]}" target="_blank" rel="noopener" style="position:absolute;inset:0;display:grid;place-items:center;color:#fff;text-align:center;padding:1em">▶ Ver video: {h(v["titulo"])}</a>'
        else:
            src=f'https://player.vimeo.com/video/{v["id"]}?portrait=0' if v['tipo']=='vimeo' else f'https://www.youtube-nocookie.com/embed/{v["id"]}?rel=0'
            cont=f'<iframe src="{src}" title="{h(v["titulo"])}" loading="lazy" allow="autoplay; fullscreen; picture-in-picture; encrypted-media" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>'
        out.append(f'<div class="con-video"><div class="video" style="aspect-ratio:{v["ancho"]}/{v["alto"]}">{cont}</div></div>')
    def gal(g,fs,c,cls):
        sz=f'(max-width:767px) {82//c}vw, {62//c}vw'
        return f'<div class="galeria {"ancha " if g.get("separacion")=="ancha" else ""}{cls}" style="--c:{c}">'+''.join(f'<button class="foto sube" type="button" aria-label="Ampliar foto {n}">{foto(s,n,raiz,sz,f"{t}, fotograma {n}")}</button>' for n in lista(fs))+'</div>'
    for g in p['galerias']:
        if 'fotos_celu' in g or 'columnas_celu' in g: out+= [gal(g,g['fotos'],g['columnas'],'compu'),gal(g,g.get('fotos_celu',g['fotos']),g.get('columnas_celu',g['columnas']),'celu')]
        else: out.append(gal(g,g['fotos'],g['columnas'],''))
    return f'''<main class="proyecto"><div class="caja"><div class="ficha"><div><h1>{h(p['titulo'])}</h1><ul>{''.join(f'<li>{h(x)}</li>' for x in p['ficha'])}</ul></div><div class="texto">{''.join(f'<p>{h(x)}</p>' for x in p['texto'])}<a class="volver" style="--n:{p.get('lineas_antes_de_volver',6)}" href="{url('',raiz)}">Volver atrás</a></div></div>{''.join(out)}</div></main>'''
VISOR='<dialog aria-label="Visor de fotos"><button class="cerrar" type="button" aria-label="Cerrar"><svg viewBox="0 0 30 30"><path d="M10 10l10 10M20 10L10 20"/></svg></button><button class="anterior" type="button" aria-label="Anterior"><svg viewBox="0 0 30 30"><path d="M17 9.5L11.5 15l5.5 5.5"/></svg></button><button class="siguiente" type="button" aria-label="Siguiente"><svg viewBox="0 0 30 30"><path d="M13 9.5l5.5 5.5-5.5 5.5"/></svg></button><img alt=""></dialog>'
def doc(cuerpo,tit,desc,raiz,extra=''): return f'''<!DOCTYPE html>
<html lang="es-AR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(tit)}</title><meta name="description" content="{h(desc)}"><meta property="og:title" content="{h(tit)}"><meta property="og:description" content="{h(desc)}"><link rel="icon" type="image/png" href="{raiz}favicon.png"><link rel="stylesheet" href="{raiz}estilo.css">{extra}</head>
<body>
{cuerpo}
{VISOR}
<script src="{raiz}sitio.js"></script></body></html>
'''
if __name__=='__main__':
    tareas=[(f,d.name) for d in sorted(ORIG.iterdir()) if d.is_dir() for f in sorted(d.iterdir()) if f.suffix.lower() in('.jpg','.jpeg','.png')]
    with ProcessPoolExecutor(2) as ex: list(ex.map(convertir,tareas))
    shutil.rmtree(SAL,ignore_errors=True); shutil.copytree(R/'estatico',SAL)
    from PIL import Image
    n=IMG/'00_info/01-800.webp'; Image.open(n).resize((96,96),Image.LANCZOS).save(SAL/'favicon.png')
    for d in IMG.iterdir():
        (SAL/'imagenes'/d.name).mkdir(parents=True,exist_ok=True)
        for f in d.glob('*.webp'):
            if not PREVIA or int(f.stem.split('-')[1])<=2560: os.link(f,SAL/'imagenes'/d.name/f.name)
    paginas={'':(home,S['titulo'],S['descripcion']),'info':(info,'Info/Contacto — PISTA',S['info'][0])}
    for s,p in PR.items(): paginas[s]=(lambda r,s=s:proyecto(s,r),p['titulo'].replace('\n',' ')+' — PISTA',(p['texto'] or [p['titulo']])[0])
    if PREVIA:
        c=''.join(f'<section data-v="{k or "inicio"}" data-t="{h(t)}"{" hidden" if k else ""}>{cabecera("",k)}{f("")}</section>' for k,(f,t,_) in paginas.items())
        ruta='''<script>(()=>{const v=[...document.querySelectorAll('section')],f=()=>{const n=location.hash.slice(1)||'inicio',a=v.find(s=>s.dataset.v===n)||v[0];v.forEach(s=>s.hidden=s!==a);document.querySelector('dialog[open]')?.close();scrollTo(0,0)};addEventListener('hashchange',f);f()})()</script>'''
        (SAL/'index.html').write_text(doc(c+ruta,'PISTA','Vista previa','','<meta name="claude:search" content="Sitio de PISTA, entidad creativa y productora audiovisual: catálogo con seis pósters, una página por proyecto con ficha, sinopsis y fotogramas, y página de info y contacto. Diseño blanco, minimalista, con visor de fotos.">'))
    else:
        for k,(f,t,d) in paginas.items():
            raiz='../' if k else ''; (SAL/k).mkdir(exist_ok=True)
            (SAL/k/'index.html').write_text(doc(cabecera(raiz,k)+f(raiz),t,d,raiz))
        (SAL/'404.html').write_text(doc(cabecera('/','')+'<main><div class="caja"><h1 class="grande">Esta página no existe.</h1></div></main>','PISTA','','/'))
    print('listo',SAL,len(paginas),'páginas')
