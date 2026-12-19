"""Hand-written knowledge from data exploration (patterns are in normalised form, see textnorm.prep)."""
import re

# Issues that are dangerous by themselves (exposed wires, fire, open excavations, floods...)
HAZARD = {
    'كهرباء/أسلاك مكشوفة': r'سلك|اسلاك|كهرب.*مكشوف|غرفه الكهرباء|ماس كهربا|exposed wire',
    'حريق/دخان': r'تحترق|حريق|دخان|\bنار\b|fire|smoke',
    'حفرية مفتوحة بدون حواجز': r'بدون حواجز|مفتوحه بدون',
    'فتحة/منهول مكشوف': r'منهول|فتحه مكشوفه|مكشوف',
    'شيء طايح/آيل للسقوط': r'طايح|بيطيح|يطيح علي|مايل|للسقوط|سادّه الطريق|ساده الطريق|معلقه علي سلك',
    'حديد بارز/جارح': r'حديد بارز|حديد مكشوف|يجرح',
    'سيول/غرق': r'السيل دخل|للركبه|غرق|علقت|طفحت ودخلت|دخلت البيوت|flood',
    'نفايات طبية': r'طبيه|medical',
    'غاز': r'تسرب غاز|ريحه غاز|gas leak',
    'هبوط خطير': r'هابط بشكل خطير',
}
# Phrases that escalate any issue into an urgent one (an accident happened, people at risk)
ESCALATION = {
    'وقع حادث': r'حادث|accident',
    'خطر على الناس': r'خطر|danger',
    'السيارات تنحرف': r'تنحرف',
    'كاد يطيح طفل': r'كاد يطيح|يطيح فيها|الاطفال حوله|يجرح الاطفال|الاطفال يلعبون',
}
# Weak keyword prior per department (used as a fallback when the classifier is unsure)
DEPT_KEYWORDS = {
    'الإنارة': r'سلك|اسلاك|انار|لمب|عمود نور|اعمد|كشاف|ظلام|اضاءه الشارع|street ?light|lamp',
    'النظافة': r'نفايات|حاوي|زبال|garbage|trash|ميت[هة]?\b|مخلفات|سياره النظافه|ذباب|اثاث',
    'المياه والصرف': r'مويه|مياه|ماسور|صرف|مجاري|منهول|السيل|تسرب|غرق|مستنقع|عداد|water|sewage|flood',
    'الطرق والحفريات': r'حفر|اسفلت|سفلت|مطب|الطريق|ترقيع|pothole|road|asphalt',
    'الحدائق والأرصفة': r'حديق|رصيف|ارصف|ممشي|شجر|زرع|عشب|مرجيح|العاب|tree',
    'المخالفات والتشوه البصري': r'ترخيص|بسطات|تفحط|تفحيط|مهجور|كتابات|تشويه|ورشه|لوحه اعلانيه|محجز|ملحق|بضاعته|مبني قديم|ايل للسقوط',
    'خارج الاختصاص': r'جواز|كهرباء مقطوعه|\bالنت\b|الجوال|مكيف|فاتور|مزعجين|مضاربه|التطبيق|دوام|internet|bill',
}

def _hits(text, table):
    return [name for name, pat in table.items() if re.search(pat, text)]

def urgency_reasons(prepped: str):
    return _hits(prepped, HAZARD) + _hits(prepped, ESCALATION)

def dept_keyword_hits(prepped: str):
    return _hits(prepped, DEPT_KEYWORDS)
