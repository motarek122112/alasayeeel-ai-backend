import re
import scope_v9a as a
EN = "Sorry, that is outside what I can help with here. I'm the Al Asayel assistant for gifts and printing. Want help choosing a gift or setting up a printing order?"
GULF = "عذراً، هالسؤال برّه تخصصي. أنا مساعد الأصايل للهدايا والطباعة، تبي أساعدك تختار هدية أو ترتب طلب طباعة؟"
EG = "معلش يا فندم، ده برّه تخصصي هنا. أنا مساعد الأصايل للهدايا والطباعة. تحب أساعدك تختار هدية أو نجهز طلب طباعة؟"
def refusal(text):
    t = str(text or "")
    if not a.bad(t):
        return ""
    if not a.AR.search(t):
        return EN
    return EG if a.EGY.search(t) else GULF
