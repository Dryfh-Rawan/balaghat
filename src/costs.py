"""Business cost model (in 'employee-minutes' units; editable)."""
COSTS = {
    'missed_urgent': 10.0,   # بلاغ خطر ما انتبهنا له: أعلى تكلفة (خطر على الناس)
    'false_urgent': 1.0,     # إنذار كاذب: فرقة تتحرك بدون داعي
    'wrong_dept': 2.0,       # تحويل لقسم خطأ: تأخير وإعادة توجيه
    'human_review': 0.5,     # مراجعة موظف لبلاغ واحد (نفترض أنه يصحح القرار)
}

def total_cost(decisions, y_dept, y_urg, c=COSTS):
    cost = 0.0
    for d, yd, yu in zip(decisions, y_dept, y_urg):
        if d['route'] == 'موظف':
            cost += c['human_review']; continue
        if d['department'] != yd: cost += c['wrong_dept']
        if yu == 1 and d['urgent'] == 0: cost += c['missed_urgent']
        if yu == 0 and d['urgent'] == 1: cost += c['false_urgent']
    return cost
