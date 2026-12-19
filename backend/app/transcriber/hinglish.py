"""Local, phonetic Hindi spelling for the editable cooking transcript."""
import re
import unicodedata


def _table(chars, values):
    return dict(zip(chars, values.split(), strict=True))


_CONSONANTS = _table(
    "कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
    "k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h",
)
_DOTTED = dict(zip("कखगजडढफय", "q kh gh z d dh f y".split()))
_VOWELS = _table("अआइईउऊऋएऐओऔऑऍ", "a aa i ee u oo ri e ai o au o e")
_SIGNS = _table("ािीुूृेैोौॉॅ", "aa i ee u oo ri e ai o au o e")
_WORDS = dict(pair.split("=") for pair in """
एक=ek दो=do तीन=teen चार=chaar पाँच=paanch पांच=paanch छह=chhe आधा=aadha आधी=aadhi
उसमें=usmein इसमें=ismein धीमी=dheemi धीमे=dheeme थोड़ा=thoda थोड़ी=thodi
बेटा=beta बेटी=beti सा=sa सी=si लेना=lena देना=dena डालना=daalna छान=chhaan
पकाकर=pakaakar उबाल=ubaal मुट्ठी=mutthi चुटकी=chutki ज़रा=zara जरा=zara
बनाने=banane बनाना=banana करो=karo चाहिए=chahiye दाल=daal
मिलाएँ=milaayein डालकर=daalkar छानकर=chhaankar भूनें=bhoonein काटकर=kaatkar
सरसों=sarson तेल=tel गोभी=gobhi धनिया=dhaniya मिर्च=mirch जीरा=jeera लहसुन=lahsun
गिलास=glass कटोरी=katori मिलीलीटर=ml
डेढ़=dedh ढाई=dhai कप=cup चम्मच=chammach चम्मचों=chammachon मिनट=minute ग्राम=gram
किलो=kilo लीटर=litre छोटा=chhota छोटी=chhoti छोटे=chhote बड़ा=bada बड़े=bade
चाय=chai पत्ती=patti अदरक=adrak दूध=doodh पानी=paani चीनी=cheeni शक्कर=shakkar
आटा=atta मक्खन=makhan आलू=aloo प्याज=pyaaz प्याज़=pyaaz टमाटर=tamatar चावल=chawal
दही=dahi पनीर=paneer नमक=namak घी=ghee मसाला=masala इलायची=elaichi हल्दी=haldi
में=mein मैं=main हैं=hain और=aur का=ka की=ki को=ko भी=bhi से=se लिए=liye पर=par
अब=ab फिर=phir पहले=pehle अच्छी=achhi तरह=tarah गरम=garam गर्म=garam करें=karein
डालो=daalo डालें=daalein पकाएँ=pakaayein पकाएं=pakaayein उबालें=ubaalein
उबालो=ubaalo मिलाकर=milaakar परोसें=parosein तक=tak आंच=aanch आँच=aanch
बनाएंगे=banayenge बनाएँगे=banayenge स्वादानुसार=swaad-anusaar नहीं=nahi
""".split())


def _word(match):
    word = unicodedata.normalize("NFC", match.group())
    if word in _WORDS:
        return _WORDS[word]
    parts = []
    i = 0
    while i < len(word):
        char = word[i]
        i += 1
        if char in _CONSONANTS:
            sound = _CONSONANTS[char]
            if word[i:i+1] == "़":
                sound = _DOTTED.get(char, sound)
                i += 1
            parts.append(sound)
            if word[i:i+1] == "्":
                i += 1
            elif word[i:i+1] in _SIGNS:
                parts.append(_SIGNS[word[i]])
                i += 1
            elif i < len(word) or len(word) == 1:
                parts.append("a")
        elif char in "ंँ":
            parts.append("m" if word[i:i+1] and word[i] in "पफबभम" else "n")
        else:
            parts.append(_VOWELS.get(char, _SIGNS.get(char, "h" if char == "ः" else char)))
    return "".join(parts) or word


def to_hinglish(text: str) -> str:
    text = text.translate(str.maketrans("०१२३४५६७८९।॥", "0123456789.."))
    def render(match):
        word = _word(match)
        if match.start() == 0 or text[max(0, match.start()-2):match.start()] in (". ", "! ", "? "):
            return word.capitalize()
        return word

    return re.sub(r"[\u0900-\u0963]+", render, text)
