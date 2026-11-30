import re
CODE = "كود(?![ ]*(خصم|الخصم|تخفيض))|برمج|بايثون|بايسون|جافاسكريبت|سكريبت|خوارزمي|فيبوناتشي|python|javascript|html|css|sql|fibonacci|algorithm|leetcode|debug|react|(write|give|show).{0,20}code"
MATH = "معادلة|المعادلة|حل المسأل|solve|equation|integral|derivative|تكامل|تفاضل|[0-9]*x *[+-] *[0-9]+ *="
OTHER = "عاصمة|capital of|who invented|who discovered|مين اخترع|مين اكتشف|من اخترع|من اكتشف|الحرب العالمية|world war|الجاذبية|التمثيل الضوئي|photosynthesis|أعراض|اعراض|symptom|تشخيص|diagnos|جرعة|dosage|محامي|lawsuit|essay|homework|صداع|اعالج|علاج|دواء|مغص|ضغط الدم|نظرية|فيزياء|كيمياء|رياضيات|ناتج [0-9]|استثمر|bitcoin|تاريخ (الدول|الحرب|مصر|الاسلام|الإسلام|العرب)"
BAD = re.compile("(" + CODE + "|" + MATH + "|" + OTHER + ")", re.I)
GIFT = re.compile("هدي|gift|present", re.I)
STRONG = re.compile("python|javascript|fibonacci|فيبوناتشي|بايثون|(write|give|show).{0,20}code|اكتب.{0,12}كود|solve|معادلة|equation", re.I)
def bad(t):
    if not BAD.search(t):
        return False
    return not (GIFT.search(t) and not STRONG.search(t))
EGY = re.compile("ايه|إيه|عايز|عاوز|ازاي|إزاي|ده |دي |كده|طيب|دلوقتي|عشان|مش |بتاع")
AR = re.compile("[" + chr(1536) + "-" + chr(1791) + "]")
EGY = re.compile("ايه|إيه|عايز|عاوز|ازاي|إزاي|ده |دي |كده|طيب|دلوقتي|عشان|مش |بتاع")
AR = re.compile("[" + chr(1536) + "-" + chr(1791) + "]")
