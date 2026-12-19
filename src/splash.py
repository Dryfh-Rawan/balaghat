"""Opening splash for the Gradio app: an original Najdi-style geometric emblem that blooms, then fades away.
Pure CSS (works on gradio 4 and 5). If assets/logo.png (or .svg) exists, it is shown in the centre instead."""
import base64, math, os

GREEN, DEEP, SAND, GOLD, ROSE = '#2A2F35', '#1F2328', '#FFFFFF', '#F28C28', '#FFFFFF'

def _star(cx, cy, r1, r2, n=8, rot=0.0):
    pts = []
    for i in range(2 * n):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / n + rot
        pts.append(f'{cx + r * math.sin(a):.1f},{cy - r * math.cos(a):.1f}')
    return ' '.join(pts)

def emblem_svg(size=520, petals=16, colors=(GOLD, ROSE, SAND)):
    c = 260
    out = [f'<svg viewBox="0 0 520 520" width="{size}" height="{size}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">']
    # outer petals
    out.append('<g class="sp-ring sp-r1">')
    for i in range(petals):
        a = 360 * i / petals
        col = colors[i % 2]
        out.append(f'<g transform="rotate({a:.1f} {c} {c})"><ellipse cx="{c}" cy="62" rx="20" ry="58" fill="{col}"/>'
                   f'<ellipse cx="{c}" cy="66" rx="7" ry="30" fill="{DEEP}" opacity=".35"/></g>')
    out.append('</g>')
    # ring of small 8-point stars
    out.append('<g class="sp-ring sp-r2">')
    for i in range(12):
        a = 2 * math.pi * i / 12
        x, y = c + 150 * math.sin(a), c - 150 * math.cos(a)
        out.append(f'<polygon points="{_star(x, y, 17, 8)}" fill="{SAND}"/>')
    out.append(f'<circle cx="{c}" cy="{c}" r="122" fill="none" stroke="{GOLD}" stroke-width="4" stroke-dasharray="2 12" stroke-linecap="round"/>')
    out.append('</g>')
    # centre: two overlapping squares (8-point Najdi star) + medallion
    out.append(f'<g class="sp-ring sp-r3"><polygon points="{_star(c, c, 108, 82)}" fill="{GOLD}"/>'
               f'<circle cx="{c}" cy="{c}" r="78" fill="{GREEN}" stroke="{SAND}" stroke-width="5"/>'
               f'<polygon points="{_star(c, c, 46, 22)}" fill="{ROSE}"/>'
               f'<circle cx="{c}" cy="{c}" r="12" fill="{SAND}"/></g>')
    out.append('</svg>')
    return ''.join(out)

def _logo_data_uri(root):
    for name, mime in (('logo.png', 'image/png'), ('logo.svg', 'image/svg+xml'), ('logo.jpg', 'image/jpeg')):
        p = os.path.join(root, 'assets', name)
        if os.path.exists(p):
            return f'data:{mime};base64,' + base64.b64encode(open(p, 'rb').read()).decode()
    return None

SPLASH_CSS = f"""
#sp-overlay {{position:fixed; inset:0; z-index:9999; display:flex; align-items:center; justify-content:center;
  background:{DEEP}; overflow:hidden;
  animation: sp-out .7s ease-in 3.6s forwards; direction:rtl}}
#sp-overlay .sp-tiles {{position:absolute; inset:0; opacity:.10;
  background-image: radial-gradient({SAND} 2px, transparent 2.5px); background-size: 26px 26px}}
#sp-overlay .sp-emblem {{position:absolute; animation: sp-spin 14s linear infinite}}
#sp-overlay .sp-ring {{transform-origin: 260px 260px; transform-box: view-box}}
#sp-overlay .sp-r1 {{animation: sp-bloom 1.1s cubic-bezier(.2,.9,.3,1.2) .15s both}}
#sp-overlay .sp-r2 {{animation: sp-bloom 1s cubic-bezier(.2,.9,.3,1.2) .45s both}}
#sp-overlay .sp-r3 {{animation: sp-bloom .9s cubic-bezier(.2,.9,.3,1.3) .7s both}}
#sp-overlay .sp-card {{position:relative; background:{SAND}; color:{DEEP}; border-radius:22px; padding:26px 46px 22px;
  text-align:center; box-shadow:0 18px 50px rgba(0,0,0,.35); animation: sp-pop .8s cubic-bezier(.2,.9,.3,1.3) 1.25s both}}
#sp-overlay .sp-card h1 {{margin:0; font-family:'Readex Pro', Tahoma, sans-serif !important; font-size:46px; font-weight:800; color:{DEEP} !important; letter-spacing:0}}
#sp-overlay .sp-card .sp-sub {{margin-top:6px; font-size:17px; color:{GREEN} !important; font-weight:600}}
#sp-overlay .sp-card .sp-to {{margin-top:12px; padding-top:10px; border-top:2px dashed {GOLD}; font-size:15px; color:#5B6066 !important}}
#sp-overlay .sp-card img {{max-height:86px; max-width:260px; display:block; margin:0 auto 10px}}
#sp-overlay .sp-skip {{position:absolute; bottom:28px; font-size:13px; color:{SAND} !important; opacity:.7}}
@keyframes sp-bloom {{from {{opacity:0; transform:scale(.2) rotate(-60deg)}}}}
@keyframes sp-pop {{from {{opacity:0; transform:translateY(24px) scale(.85)}}}}
@keyframes sp-spin {{to {{transform:rotate(360deg)}}}}
@keyframes sp-out {{to {{opacity:0; visibility:hidden; pointer-events:none}}}}
"""

def splash_html(root):
    logo = _logo_data_uri(root)
    logo_tag = f'<img src="{logo}" alt="الشعار">' if logo else ''
    return f"""<div id="sp-overlay" role="presentation">
  <div class="sp-tiles"></div>
  <div class="sp-emblem">{emblem_svg(min(640, 620))}</div>
  <div class="sp-card">{logo_tag}<h1>بلاغات</h1>
    <div class="sp-sub">أمانة منطقة الرياض</div>
    </div>
</div>"""
