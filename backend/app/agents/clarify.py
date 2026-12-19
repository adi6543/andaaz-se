"""Ask about spoken ingredients before estimating anything from a dish name."""
import re

from ..schemas import AmountQuestion
from .quality import UnclearRecipe


class UnclearIngredients(UnclearRecipe):
    def __init__(self, questions):
        super().__init__("Which ingredients did you mean?")
        self.questions = questions


_MISSING_NAME = re.compile(
    r"[\[(](?:inaudible|unclear|unintelligible|unknown(?: ingredient)?|अस्पष्ट)[\])]"
    r"|\?{2,}|_{3,}|(?<!\w)(?:unknown ingredient|inaudible|unclear ingredient|"
    r"अस्पष्ट)(?!\w)|(?:(?<=add )|(?<=mix )|(?<=of ))something\b"
    r"|(?<=\s)\?(?=\s|$|[,.])", re.I
)


def check_ingredient_names(text: str, uncertain: list[str] | None = None):
    """Only ask about words that can be located in the user's transcript."""
    if uncertain is None:
        matches = _MISSING_NAME.finditer(text)
    else:
        words = sorted({s.strip() for s in uncertain if 0 < len(s.strip()) <= 80}, key=len, reverse=True)
        if not words:
            raise UnclearRecipe("Which ingredient did you mean? Check the names in the transcript.")
        pattern = "|".join(map(re.escape, words))
        matches = re.finditer(rf"(?<![\w\u0900-\u0963])(?:{pattern})(?![\w\u0900-\u0963])", text, re.I)
    questions = [{"mention": m.group(), "position": m.start()} for m in matches]
    if questions:
        raise UnclearIngredients(questions)
    if uncertain:
        raise UnclearRecipe("Which ingredient did you mean? Check the names in the transcript.")

# Don't treat the dish name "chai" alone as a mention of tea leaves.
NAMES = {
    "milk": r"milk|doodh|dudh|दूध",
    "water": r"water|paani|pani|पानी",
    "sugar": r"sugar|cheeni|chini|shakkar|चीनी|शक्कर",
    "tea leaves": r"tea (?:leaves|powder)|chai (?:ki )?patti|चाय (?:की )?पत्ती",
    "oil": r"oil|tel|तेल",
    "ghee": r"ghee|घी",
    "rice": r"rice|chawal|chaawal|चावल",
    "flour": r"flour|atta|maida|आटा|मैदा",
    "yogurt": r"yogh?urt|curd|dahi|दही",
    "butter": r"butter|makhan|मक्खन",
    "paneer": r"paneer|पनीर",
    "onions": r"onions?|pyaaz|pyaz|प्याज़?",
    "tomatoes": r"tomato(?:es)?|tamatar|टमाटर",
    "potatoes": r"potato(?:es)?|aloo|आलू",
}
MENTIONS = {
    name: re.compile(r"(?<![\w\u0900-\u0963])(?:" + pattern + r")(?![\w\u0900-\u0963])", re.I)
    for name, pattern in NAMES.items()
}
NUMBER = (
    r"(?:\d+(?:[./]\d+)?|[¼½¾⅓⅔]|a|an|one|two|three|four|five|six|half|quarter|"
    r"ek|do|teen|chaar|paanch|chhe|dedh|dhai|a?adha|a?adhi|एक|दो|तीन|चार|पाँच|आधा|आधी|डेढ़|ढाई)"
)
UNIT = (
    r"(?:pounds?|lbs?\.?|ounces?|oz\.?|pints?|quarts?|gallons?|"
    r"cups?|ml|lit(?:re|er)s?|kg|g|grams?|tsp|tbsp|(?:tea|table)?spoons?|"
    r"glasses|glass|katori|chamm?ach|mutthi|chutki|कप|मिलीलीटर|लीटर|किलो|ग्राम|चम्मच|कटोरी|गिलास|मुट्ठी|चुटकी)"
)
SHARED_AMOUNT = re.compile(
    rf"(?<!\w){NUMBER}\s*{UNIT}\s+each\s+of\s+(?:[\w-]+\s+){{1,3}}and\s+$", re.I)
INFORMAL = re.compile(
    r"(?<!\w)(?:thod[ai](?:[- ]s[ai])?|zara sa|andaaz se|zaroorat ke hisaab se|"
    r"swaad[- ](?:ke )?(?:anusaar|hisaab se)|a little|a pinch of|a handful of|"
    r"थोड़[ाी](?: स[ाी])?|अंदाज़ से|स्वाद अनुसार)(?![\w\u0900-\u0963])", re.I)
AMOUNT = re.compile(
    rf"(?<!\w){NUMBER}\s*(?:(?:bada |bade |chhota |chhote |बड़ा |बड़े |छोटा |छोटे )?{UNIT}\s*)?(?:(?:each\s+)?of\s+)?"
    r"(?:(?:hot|warm|cold|whole|fresh|salted|unsalted|chopped|diced|medium|small|large|mustard|Spanish|red|yellow|white|"
    r"sarson ka|finely chopped|garam|गरम|सरसों का)\s+)?$",
    re.I,
)
AFTER = re.compile(rf"^\s*[:=-]?\s*{NUMBER}\s*{UNIT}(?!\w)", re.I)
BEFORE_SKIP = re.compile(
    r"(?:\b(?:skip|without|no|avoid|bina|remaining|rest of the|to taste|swaad anusaar)|"
    r"बिना|स्वादानुसार|बचा हुआ)\s*$", re.I
)
AFTER_SKIP = re.compile(
    r"^\s*(?:[- ]?free\b|powder\b|tea\b|chai\b|as needed|to taste|nahi|mat\b|नहीं|मत|स्वादानुसार|पाउडर)", re.I
)


def amount_questions(text: str) -> list[AmountQuestion]:
    questions = []
    for name, pattern in MENTIONS.items():
        mentions = list(pattern.finditer(text))
        if not mentions:
            continue
        for match in mentions:
            before = text[max(0, match.start() - 70):match.start()]
            after = text[match.end():match.end() + 50]
            informal = any(not before[m.end():].strip() for m in INFORMAL.finditer(before))
            if (informal or INFORMAL.match(after.lstrip()) or AMOUNT.search(before) or SHARED_AMOUNT.search(before) or AFTER.search(after) or
                    BEFORE_SKIP.search(before) or AFTER_SKIP.search(after)):
                break
        else:
            first = mentions[0]
            questions.append(AmountQuestion(
                ingredient=name, mention=first.group(), position=first.start(),
                countable=name in {"onions", "tomatoes", "potatoes"},
            ))
    return sorted(questions, key=lambda q: q.position)


def check_exclusions(text, ingredients):
    """Block a card if it reintroduces a directly excluded ingredient."""
    for name, pattern in MENTIONS.items():
        for mention in pattern.finditer(text):
            before = text[max(0, mention.start() - 30):mention.start()]
            after = text[mention.end():mention.end() + 35]
            excluded = re.search(r"(?:\b(?:skip|without|avoid|bina|no)|बिना)\s*$", before, re.I)
            excluded = excluded or re.match(r"\s*(?:mat\b|nahi[n]?\b|मत|नहीं)", after, re.I)
            if excluded and any(pattern.search(item.name) for item in ingredients):
                raise UnclearRecipe(f"You said to leave out {name}, but it appeared in the recipe. Check the instruction and try again.")
