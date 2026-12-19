"""بلاغات: يقرأ البلاغ ويقرر القسم، عاجل ولا لا، وتلقائي ولا موظف.  التشغيل: python app.py ثم http://127.0.0.1:7860"""
import os, sys, tempfile
for _k in ('NO_PROXY', 'no_proxy'):  # a system proxy must not intercept the local server
    os.environ[_k] = ','.join(filter(None, [os.environ.get(_k, ''), 'localhost,127.0.0.1']))
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'src'))
try:
    from dotenv import load_dotenv; load_dotenv(os.path.join(ROOT, '.env'))
except ImportError:
    pass
import pandas as pd, gradio as gr
from pipeline import Pipeline
from db import Store
from splash import splash_html, SPLASH_CSS, emblem_svg
import analysis
from theme import FONTS_IMPORT, ORANGE, ORANGE_DARK, ORANGE_SOFT, INK, BODY, LINE, PAPER

PIPE = Pipeline(os.path.join(ROOT, 'outputs', 'model.joblib'))
STORE = Store(os.path.join(ROOT, 'data', 'local.db'))
EXAMPLES = ['فيه سلك كهرب مكشوف جنب المدرسة والأطفال يلعبون حوله',
            'الحاوية مليانة من ثلاث أيام والريحة قوية',
            'حفرة كبيرة في الشارع العام وسيارة طاحت فيها',
            'أبغى أجدد جوازي وين أروح؟']


def card(label, value, hot=False):
    cls = 'res hot' if hot else 'res'
    return f'<div class="{cls}"><span>{label}</span><b>{value}</b></div>'


def classify(text):
    text = (text or '').strip()
    if not text:
        return '<div class="cards empty-cards">' + card('الجهة المختصة', '—') + card('عاجل؟', '—') + card('المعالجة', '—') + '</div>'
    d = PIPE.run([text])[0]
    try:
        STORE.insert(dict(d, text=text, channel='الموقع'))
    except Exception as e:
        print('[db]', type(e).__name__, e)
    urgent = bool(d['urgent'])
    return ('<div class="cards">'
            + card('الجهة المختصة', d['department'])
            + card('عاجل؟', 'عاجل' if urgent else 'غير عاجل', hot=urgent)
            + card('المعالجة', 'تلقائي' if d['route'] == 'تلقائي' else 'يحوَّل لموظف')
            + '</div>')


def batch(file):
    path = file if isinstance(file, str) else getattr(file, 'name', None)
    df = pd.read_csv(path or os.path.join(ROOT, 'data', 'test.csv'), encoding='utf-8-sig')
    dec = PIPE.run(df.text.fillna('').astype(str).tolist(), use_llm=False)
    sub = pd.DataFrame({'report_id': df.report_id, 'department': [d['department'] for d in dec],
                        'urgent': [int(d['urgent']) for d in dec],
                        'route': ['auto' if d['route'] == 'تلقائي' else 'human' for d in dec]})
    out = os.path.join(tempfile.mkdtemp(), 'submission.csv')
    sub.to_csv(out, index=False, encoding='utf-8-sig')
    view = pd.DataFrame({'رقم البلاغ': df.report_id, 'البلاغ': df.text, 'الجهة المختصة': sub.department,
                         'عاجل': sub.urgent.map({1: 'نعم', 0: 'لا'}),
                         'المعالجة': sub.route.map({'auto': 'تلقائي', 'human': 'موظف'})})
    n = len(sub)
    summary = (f'<div class="sum"><div><b>{n}</b><span>بلاغ</span></div>'
               f'<div><b>{int(sub.urgent.sum())}</b><span>عاجل</span></div>'
               f'<div><b>{int((sub.route == "auto").sum())}</b><span>تلقائي</span></div>'
               f'<div><b>{int((sub.route == "human").sum())}</b><span>لموظف</span></div></div>')
    return summary, view, out


def bars(rows, pct=False, hot=()):
    """rows: list of (label, value). Simple horizontal bars."""
    top = max(v for _, v in rows) or 1
    out = []
    for k, v in rows:
        w = v / top * 100
        c = ORANGE if k in hot else INK
        val = f'{v * 100:.0f}%' if pct else f'{int(v)}'
        out.append(f'<div class="bar"><span class="bk">{k}</span><span class="bt"><span class="bf" style="width:{w:.1f}%;background:{c}"></span></span><span class="bv">{val}</span></div>')
    return ''.join(out)


def panel(title, body, note=''):
    n = f'<p class="note">{note}</p>' if note else ''
    return f'<div class="panel"><h3>{title}</h3>{body}{n}</div>'


def eda_html():
    e = analysis.eda(ROOT)
    tr, dv, te = e['sizes']
    sizes = (f'<div class="sum"><div><b>{tr}</b><span>تدريب</span></div><div><b>{dv}</b><span>تجربة</span></div>'
             f'<div><b>{te}</b><span>تسليم</span></div><div><b>7</b><span>أقسام</span></div></div>')
    words = [(w, r) for w, n, r, hz in e['words']]
    hot = {w for w, n, r, hz in e['words'] if hz}
    ch = list(e['by_channel'].items())
    ph = [('مع صورة', e['by_photo'].get(1, 0)), ('بدون صورة', e['by_photo'].get(0, 0))]
    d1, d2 = e['empty_district']
    issues = (f'<div class="sum"><div><b>{e["dup_train"]}</b><span>بلاغ مكرر في التدريب</span></div>'
              f'<div><b>{d1}</b><span>بدون حي في التدريب</span></div><div><b>{d2}</b><span>بدون حي في التسليم</span></div>'
              f'<div><b>{e["english_test"]}</b><span>فيها إنجليزي في التسليم</span></div></div>')
    return ('<div class="grid">'
            + panel('البيانات', sizes)
            + panel('عدد البلاغات في كل قسم', bars(list(e['dept_counts'].items())))
            + panel('نسبة العاجل', bars([('التدريب', e['urgent_train']), ('التجربة', e['urgent_dev'])], pct=True),
                    'التجربة فيها عاجل أكثر بمرتين تقريباً.')
            + panel('نسبة العاجل في كل قسم', bars(list(e['urgent_by_dept'].items()), pct=True))
            + panel('وش يميّز البلاغ العاجل؟', bars(words, pct=True, hot=hot),
                    'كلمات الخطر (بالبرتقالي) عاجلة دائماً تقريباً. «بسرعة» و😡 و«صار لها شهر» ما تفرق.')
            + panel('القناة والصورة', bars(ch + ph, pct=True), 'ما تفرق في العاجل.')
            + panel('مشاكل البيانات', issues)
            + '</div>')


def eval_html():
    m = analysis.metrics(ROOT)
    dv, cv = m['dev'], m['grouped_cv']
    z = analysis.ZERO_SHOT_DEV
    head = '<tr><th>الحل</th><th>دقة القسم</th><th>اكتشاف العاجل</th><th>التكلفة</th></tr>'
    rows = (f'<tr><td>Zero-shot بس</td><td>{z["dept_accuracy"]:.0%}</td><td>{z["urgent_recall"]:.0%}</td><td>{z["cost"]}</td></tr>'
            f'<tr class="win"><td>خليط: مصنّف + قواعد + Zero-shot</td><td>{dv["dept_accuracy"]:.1%}</td><td>{dv["urgent_recall"]:.0%}</td><td>{dv["cost"]:g}</td></tr>')
    comp = f'<table class="tbl">{head}{rows}</table>'
    zt = '<tr><th>العتبة</th><th>لموظف</th><th>قسم خطأ</th><th>عاجل فات</th><th>التكلفة</th></tr>' + ''.join(
        f'<tr{" class=win" if t == 0.86 else ""}><td>{t:.2f}</td><td>{h}</td><td>{w}</td><td>{u}</td><td>{c}</td></tr>'
        for t, h, w, u, c in analysis.ZERO_SHOT_TH)
    pick = [r for r in m['threshold_curve'] if r['dept_conf'] in (0.0, 0.5, 0.6, 0.65, 0.7, 0.9)]
    best = m['thresholds']['dept_conf']
    ht = '<tr><th>العتبة</th><th>تلقائي</th><th>التكلفة</th></tr>' + ''.join(
        f'<tr{" class=win" if abs(r["dept_conf"] - best) < 1e-9 else ""}><td>{r["dept_conf"]:.2f}</td><td>{r["auto_rate"]:.0%}</td><td>{r["cost"]:g}</td></tr>'
        for r in pick)
    c = m['costs']
    costs = (f'<div class="sum"><div><b>{c["missed_urgent"]:g}</b><span>عاجل فات</span></div><div><b>{c["wrong_dept"]:g}</b><span>قسم خطأ</span></div>'
             f'<div><b>{c["false_urgent"]:g}</b><span>إنذار كاذب</span></div><div><b>{c["human_review"]:g}</b><span>مراجعة موظف</span></div></div>')
    allc = (f'<div class="sum"><div><b>{cv["cost"]:g}</b><span>طريقتنا</span></div><div><b>{cv["cost_all_auto"]:g}</b><span>كله تلقائي</span></div>'
            f'<div><b>{cv["cost_all_human"]:g}</b><span>كله لموظف</span></div><div><b>{cv["dept_accuracy"]:.0%}</b><span>دقة القسم على صيغ جديدة</span></div></div>')
    return ('<div class="grid">'
            + panel('مقارنة الحلول على بيانات التجربة (124 بلاغ)', comp)
            + panel('عتبة Zero-shot بس', f'<table class="tbl">{zt}</table>', 'أقل تكلفة 34 عند العتبة 0.86. (مراجعة الموظف هنا تكلفتها 1)')
            + panel('تكلفة كل خطأ', costs)
            + panel('عتبة الحل الخليط', f'<table class="tbl">{ht}</table>', f'اخترنا {best:g}: إذا ثقة القسم أقل منها يروح البلاغ لموظف.')
            + panel('النتيجة على صيغ ما شافها قبل', allc)
            + '</div>')


CSS = FONTS_IMPORT + SPLASH_CSS + f"""
body, .gradio-container {{background:{PAPER} !important}}
html, body, gradio-app, .gradio-container .block, .gradio-container .html-container, .gradio-container .prose, .gradio-container .form {{direction:rtl}}
.gradio-container {{direction:rtl; max-width:1000px !important; font-family:'IBM Plex Sans Arabic', Tahoma, sans-serif !important; color:{INK}}}
.gradio-container table, .gradio-container th, .gradio-container td, .gradio-container th *, .gradio-container td * {{letter-spacing:0 !important; font-family:'IBM Plex Sans Arabic', Tahoma, sans-serif !important; text-align:right}}
footer, .show-api, .built-with {{display:none !important}}
textarea, input {{direction:rtl; text-align:right; font-family:'IBM Plex Sans Arabic', Tahoma, sans-serif !important; font-size:17px !important}}
.top {{display:flex; align-items:center; gap:14px; padding:8px 2px 18px; border-bottom:4px solid {ORANGE}; margin-bottom:18px}}
.top svg {{width:52px; height:52px}}
.top b {{display:block; font-family:'Readex Pro', Tahoma, sans-serif; font-size:28px; color:{INK}}} .top small {{color:{BODY}; font-size:14px}}
.cards {{display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin-top:6px}}
.res {{background:#FFFFFF; border:1px solid {LINE}; border-radius:18px; padding:20px 22px; display:flex; flex-direction:column; gap:8px; animation:in .35s ease-out both}}
.res span {{font-size:14px; color:{BODY}}}
.res b {{font-family:'Readex Pro', Tahoma, sans-serif; font-size:24px; color:{INK}}}
.res.hot {{background:{ORANGE_SOFT}; border-color:{ORANGE}}} .res.hot b {{color:{ORANGE_DARK}}}
.empty-cards .res b {{color:#C4C6C9}}
.sum {{display:grid; grid-template-columns:repeat(4,1fr); gap:12px}}
.sum div {{background:#FFFFFF; border:1px solid {LINE}; border-radius:16px; padding:14px 18px}}
.sum b {{display:block; font-family:'Readex Pro', Tahoma, sans-serif; font-size:30px; color:{INK}}} .sum span {{color:{BODY}; font-size:14px}}
button.primary {{background:{INK} !important; color:#FFFFFF !important; border:none !important; font-family:'Readex Pro', Tahoma, sans-serif !important; font-size:17px !important; border-radius:14px !important}}
button.primary:hover {{background:#000 !important}}
.tabs > .tab-nav button, button[role=tab] {{font-family:'Readex Pro', Tahoma, sans-serif !important; font-size:16px !important}}
.up button .wrap {{font-size:0 !important; color:{ORANGE_DARK} !important; gap:6px}}
.up button .wrap .or {{display:none !important}}
.up button .wrap .icon-wrap {{width:30px !important; height:30px !important}}
.up button .wrap::after {{content:'اسحب ملف CSV هنا أو اضغط للرفع'; font-size:15px; font-family:'IBM Plex Sans Arabic', Tahoma, sans-serif; display:block}}
.file-preview td.filename, .file-preview .filename, .file-preview a {{direction:ltr; unicode-bidi:isolate}}
.grid {{display:grid; grid-template-columns:1fr 1fr; gap:14px}}
.panel {{background:#FFFFFF; border:1px solid {LINE}; border-radius:18px; padding:18px 20px}}
.panel h3 {{font-family:'Readex Pro', Tahoma, sans-serif !important; font-size:17px; margin:0 0 12px; color:{INK}}}
.panel .note {{margin:10px 0 0; font-size:14px; color:{BODY}}}
.panel .sum div {{padding:10px 12px}} .panel .sum b {{font-size:24px}}
.bar {{display:grid; grid-template-columns:170px 1fr 46px; align-items:center; gap:10px; padding:5px 0}}
.bk {{font-size:14px; color:{INK}}} .bv {{font-family:'Readex Pro', Tahoma, sans-serif; font-weight:600; font-size:14px; color:{INK}}}
.bt {{height:10px; background:#EEEEEA; border-radius:6px; overflow:hidden; display:flex}} .bf {{height:100%; border-radius:6px; margin-left:auto}}
.tbl, .prose .tbl {{width:100%; border-collapse:collapse; font-size:14.5px; border:none !important; margin:0 !important}}
.tbl th, .tbl td {{border-left:none !important; border-right:none !important; border-top:none !important}}
.tbl th {{text-align:right; color:{BODY}; font-weight:500; padding:6px 8px; border-bottom:1px solid {LINE}}}
.tbl td {{padding:8px; border-bottom:1px solid #F1F1EE}}
.tbl tr.win td {{background:{ORANGE_SOFT}; color:{ORANGE_DARK}; font-weight:700}}
@keyframes in {{from {{opacity:0; transform:translateY(8px)}}}}
@media (max-width:700px) {{ .cards, .sum {{grid-template-columns:1fr 1fr}} .grid {{grid-template-columns:1fr}} }}
"""

GR5 = int(gr.__version__.split('.')[0]) >= 5
THEME = gr.themes.Soft(primary_hue='orange', neutral_hue='gray',
                       font=[gr.themes.GoogleFont('IBM Plex Sans Arabic'), 'Tahoma', 'sans-serif']).set(
    body_background_fill=PAPER, block_radius='16px', input_radius='14px', block_border_color=LINE,
    button_primary_background_fill=INK, button_primary_text_color='#FFFFFF')
_blocks_kw = {} if GR5 else {'css': CSS, 'theme': THEME}
TOP = (f'<div class="top">{emblem_svg(52, colors=(ORANGE, INK, INK))}'
       '<div><b>بلاغات</b><small>أمانة منطقة الرياض</small></div></div>')

with gr.Blocks(title='بلاغات', **_blocks_kw) as demo:
    gr.HTML(splash_html(ROOT))
    gr.HTML(TOP)
    with gr.Tabs():
        with gr.Tab('قدّم بلاغك'):
            text = gr.Textbox(label='وش المشكلة؟', lines=4, max_lines=8,
                              placeholder='مثال: عمود إنارة طايح على الرصيف قدام المدرسة')
            go = gr.Button('أرسل البلاغ', variant='primary', size='lg')
            out = gr.HTML(classify(''))
            gr.Examples(EXAMPLES, text, label='أمثلة')
            go.click(classify, text, out); text.submit(classify, text, out)
        with gr.Tab('ملف التسليم'):
            f = gr.File(label='ملف البلاغات (CSV)', file_types=['.csv'], elem_classes='up')
            run = gr.Button('صنّف الملف', variant='primary', size='lg')
            summ = gr.HTML('')
            dl = gr.File(label='submission.csv', interactive=False)
            table = gr.Dataframe(interactive=False, wrap=True)
            run.click(batch, f, [summ, table, dl])
        with gr.Tab('تحليل البيانات'):
            gr.HTML(eda_html())
        with gr.Tab('الحل والتقييم'):
            gr.HTML(eval_html())

if __name__ == '__main__':
    launch_kw = {'css': CSS, 'theme': THEME} if GR5 else {}
    demo.launch(server_name=os.getenv('HOST', '127.0.0.1'), server_port=int(os.getenv('PORT', 7860)), **launch_kw)
