"""Arabic text normalisation + template-noise removal for municipal reports."""
import re

GREETINGS = [r'السلام عليكم[،,]?', r'مرحبا[،,]?', r'الله يعطيكم العافية[،,]?', r'لو سمحتوا', r'يا أمان[ةه]',
             r'@أمانة_الرياض', r'بلاغ:']
TAILS = [r'الله يعافيكم', r'وشكر[ًا]*ا?', r'بليز بسرعة', r'ياليت تتحركون', r'وش دوركم\S*', r'ولا أحد تحرك',
         r'صار لها شهر', r'من (أمس|يومين|أسبوع|الصبح|شهرين)']
LOC = r'(بالشارع العام في|قدام بيتي في|عند مسجد حي|جنب مدرس[ةه]|في حي|بحي)\s+(ال\S+|\S+)(\s+(لبن|البيضاء))?'
EMOJI = re.compile('[\U0001F300-\U0001FAFF☀-➿]')

def normalize_ar(t: str) -> str:
    t = re.sub('[إأآ]', 'ا', t)
    t = t.replace('ة', 'ه').replace('ى', 'ي')
    t = re.sub('[ً-ْـ]', '', t)  # tashkeel + tatweel
    return t

def core(t: str) -> str:
    """Strip greetings, locations, time phrases, emojis -> the complaint itself."""
    t = EMOJI.sub(' ', str(t))
    t = re.sub(LOC, ' ', t)
    for p in GREETINGS + TAILS:
        t = re.sub(p, ' ', t)
    t = re.sub(r'[؟?!،,.]+', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def prep(t: str) -> str:
    return normalize_ar(core(t)).lower()
