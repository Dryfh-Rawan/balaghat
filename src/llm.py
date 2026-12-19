"""Zero-shot via OpenRouter (prompt from our Colab notebook). Used only for reports the classifier is unsure about."""
import os, json, re, requests

DEPTS = ['الطرق والحفريات', 'الإنارة', 'النظافة', 'المياه والصرف', 'الحدائق والأرصفة',
         'المخالفات والتشوه البصري', 'خارج الاختصاص']
PROMPT = """أنت نظام يصنّف بلاغات أمانة مدينة الرياض.

اختر القسم من هذي الأقسام فقط:
{depts}

"خارج الاختصاص" = أي شيء مو من شغل الأمانة، مثل: الكهرباء داخل البيت، فاتورة المويه، الجوازات، شبكة الجوال، الإزعاج، المضاربات.

البلاغ عاجل (urgent = 1) إذا فيه خطر مباشر على الناس، مثل:
سلك كهرب مكشوف، حادث، حريق، شيء طايح على الطريق، حفرة عميقة أو حفريات بدون حواجز،
مجاري أو سيول دخلت البيوت، غطاء منهول مفقود، نفايات طبية، خطر على الأطفال.

البلاغ مو عاجل (urgent = 0) حتى لو المواطن كتب "بسرعة" أو معصب أو قال "صار لها شهر"،
إذا ما فيه خطر مباشر.

confidence = رقم من 0 إلى 1، يوضح كم أنت متأكد من إجابتك.

رد بـJSON فقط، بدون أي كلام ثاني، بهذا الشكل:
{{"department": "...", "urgent": 0, "confidence": 0.9}}

البلاغ: {text}"""

def enabled():
    return bool(os.getenv('OPENROUTER_API_KEY'))

def classify(text, model=None, timeout=30):
    key = os.getenv('OPENROUTER_API_KEY')
    if not key:
        return None
    model = model or os.getenv('OPENROUTER_MODEL', 'google/gemini-3.8-flash')
    r = requests.post('https://openrouter.ai/api/v1/chat/completions', timeout=timeout,
                      headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json',
                               'X-Title': 'Balaghat'},
                      json={'model': model, 'temperature': 0,
                            'messages': [{'role': 'user', 'content': PROMPT.format(depts='\n'.join('- ' + d for d in DEPTS), text=text)}]})
    r.raise_for_status()
    content = r.json()['choices'][0]['message']['content']
    m = re.search(r'\{.*\}', content, re.S)
    out = json.loads(m.group(0) if m else content)
    if out.get('department') not in DEPTS:
        return None
    out['urgent'] = int(out.get('urgent', 0))
    out['confidence'] = float(out.get('confidence', 0))
    out['model'] = model
    return out
