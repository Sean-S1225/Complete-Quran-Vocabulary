"""01 c2 conversion/names and c4 morphology parser; behavior-preserving extraction."""
import re

conversionTable = {
    # Arabic letters
    "'": "\u0621",  # ء HAMZA
    ">": "\u0623",  # أ ALEF WITH HAMZA ABOVE
    "&": "\u0624",  # ؤ WAW WITH HAMZA ABOVE
    "<": "\u0625",  # إ ALEF WITH HAMZA BELOW
    "}": "\u0626",  # ئ YEH WITH HAMZA ABOVE
    "A": "\u0627",  # ا ALEF
    "b": "\u0628",  # ب
    "p": "\u0629",  # ة TA MARBUTA
    "t": "\u062A",  # ت
    "v": "\u062B",  # ث
    "j": "\u062C",  # ج
    "H": "\u062D",  # ح
    "x": "\u062E",  # خ
    "d": "\u062F",  # د
    "*": "\u0630",  # ذ
    "r": "\u0631",  # ر
    "z": "\u0632",  # ز
    "s": "\u0633",  # س
    "$": "\u0634",  # ش
    "S": "\u0635",  # ص
    "D": "\u0636",  # ض
    "T": "\u0637",  # ط
    "Z": "\u0638",  # ظ
    "E": "\u0639",  # ع
    "g": "\u063A",  # غ
    "_": "\u0640",  # ـ TATWEEL
    "f": "\u0641",  # ف
    "q": "\u0642",  # ق
    "k": "\u0643",  # ك
    "l": "\u0644",  # ل
    "m": "\u0645",  # م
    "n": "\u0646",  # ن
    "h": "\u0647",  # ه
    "w": "\u0648",  # و
    "Y": "\u0649",  # ى ALEF MAKSURA
    "y": "\u064A",  # ي

    # Harakat / diacritics
    "F": "\u064B",  # ً FATHATAN
    "N": "\u064C",  # ٌ DAMMATAN
    "K": "\u064D",  # ٍ KASRATAN
    "a": "\u064E",  # َ FATHA
    "u": "\u064F",  # ُ DAMMA
    "i": "\u0650",  # ِ KASRA
    "~": "\u0651",  # ّ SHADDA
    "o": "\u0652",  # ْ SUKUN

    # Qur'anic / extended Buckwalter characters
    "^": "\u0653",  # ٓ MADDAH ABOVE
    "#": "\u0654",  # ٔ HAMZA ABOVE
    "`": "\u0670",  # ٰ SUPERSCRIPT ALEF
    "{": "\u0671",  # ٱ ALEF WASLA

    ":": "\u06DC",  # ۜ SMALL HIGH SEEN
    "@": "\u06DF",  # ۟ SMALL HIGH ROUNDED ZERO
    '"': "\u06E0",  # ۠ SMALL HIGH UPRIGHT RECTANGULAR ZERO
    "[": "\u06E2",  # ۢ SMALL HIGH MEEM ISOLATED FORM
    ";": "\u06E3",  # ۣ SMALL LOW SEEN
    ",": "\u06E5",  # ۥ SMALL WAW
    ".": "\u06E6",  # ۦ SMALL YEH
    "!": "\u06E8",  # ۨ SMALL HIGH NOON
    "-": "\u06EA",  # ۪ EMPTY CENTRE LOW STOP
    "+": "\u06EB",  # ۫ EMPTY CENTRE HIGH STOP
    "%": "\u06EC",  # ۬ ROUNDED HIGH STOP WITH FILLED CENTRE
    "]": "\u06ED",  # ۭ SMALL LOW MEEM

    # Standard Buckwalter ALEF WITH MADDA.
    # QAC notes this isn't used in the Tanzil XML/JQuranTree encoding,
    # but retaining it makes the converter more complete.
    "|": "\u0622",  # آ

    " ": " ",
}

surahs = '''1 - Al-Fatiha (The opener)
2 - Al-Baqarah (The cow)
3 - Al-Imran (Family of Imran)
4 - An-Nisa (The Women)
5 - Al-Ma'idah (The Table Spread)
6 - Al-Anam (The Cattle)
7 - Al-A'raf (The Heights)
8 - Al-Anfal (The Spoils of War)
9 - At-Taubah (The Repentance)
10 - Yunus (Jonah)
11 - Hud (Hud)
12 - Yusuf (Joseph)
13 - Ar-Ra'd (Thunder)
14 - Ibrahim (Abraham)
15 - Al-Hijr (The Stoneland)
16 - An-Nahl (The Bee)
17 - Al-Isra (The Night Journey)
18 - Al-Kahf (The Cave)
19 - Maryam (Mary)
20 - Ta-Ha (Ta-Ha)
21 - Al-Anbiya (The Prophets)
22 - Al-Hajj (The Pilgrimage)
23 - Al-Mu'minun (The Believers)
24 - An-Nur (The Light)
25 - Al-Furqan (The Criterion)
26 - Ash-Shu'ara (The Poets)
27 - An-Naml (The Ants)
28 - Al-Qasas (The Story)
29 - Al-Ankabut (Spider)
30 - Ar-Rum (The Romans)
31 - Luqman (Luqman)
32 - As-Sajdah (Prostration)
33 - Al-Ahzab (The Confederates)
34 - Saba (Sheba)
35 - Fatir (The Originator)
36 - Ya-Sin (Ya Sin)
37 - As-Saffat (Those Who Set the Ranks)
38 - Sad (The letter Saad)
39 - Az-Zumar (The Troops)
40 - Ghafir (The Forgiver)
41 - Fussilat (Explained in Detail)
42 - Ash-Shura (The Consultation)
43 - Az-Zukhruf (The Ornaments of Gold)
44 - Ad-Dukhan (The Smoke)
45 - Al-Jathiyah (The Crouching)
46 - Al-Ahqaf (The Wind Curved Sandhill)
47 - Muhammad (Muhammad)
48 - Al-Fath (The Victory)
49 - Al-Hujurat (The Private Chambers)
50 - Qaf (Qaf)
51 - Adh-Dhariyat (The Scatterers)
52 - At-Tur (The Mountain)
53 - An-Najm (The Star)
54 - Al-Qamar (The Moon)
55 - Ar-Rahman (The Beneficent)
56 - Al-Waqi'ah (The Inevitable)
57 - Al-Hadid (The Iron)
58 - Al-Mujadila (The Pleading Women)
59 - Al-Hashr (The Exile)
60 - Al-Mumtahanah (She That is to be Examined)
61 - As-Saff (The Ranks)
62 - Al-Jumu'ah (Congregation Prayer)
63 - Al-Munafiqun (The Hypocrites)
64 - At-Taghabun (Mutual Disposession)
65 - At-Talaq (The Divorce)
66 - At-Tahrim (The Prohibition)
67 - Al-Mulk (The Sovereignty)
68 - Al-Qalam (The Pen)
69 - Al-Haqqah (The Reality)
70 - Al-Ma'arij (The Ascending Stairways)
71 - Nuh (Noah)
72 - Al-Jinn (The Jinn)
73 - Al-Muzzammil (The Enshrouded One)
74 - Al-Muddaththir (The Cloaked One)
75 - Al-Qiyamah (The Resurrection)
76 - Al-Insan (The Man)
77 - Al-Mursalat (The Emissaries)
78 - An-Naba (The Tidings)
79 - An-Nazi'at (Those who drag forth)
80 - Abasa (He Frowned)
81 - At-Takwir (The Overthrowing)
82 - Al-Infitar (The Cleaving)
83 - Al-Mutaffifin (The Defrauding)
84 - Al-Inshiqaq (The Sundering)
85 - Al-Buruj (The Mansions of the Stars)
86 - At-Tariq (The Nightcommer)
87 - Al-Ala (The Most High)
88 - Al-Ghashiyah (The Overwhelming)
89 - Al-Fajr (The Dawn)
90 - Al-Balad (The City)
91 - Ash-Shams (The Sun)
92 - Al-Lail (The Night)
93 - Ad-Duha (The Morning Brightness)
94 - Ash-Sharh (The Expansion)
95 - At-Tin (The Fig)
96 - Al-Alaq (The Blood Clot)
97 - Al-Qadr (The Power)
98 - Al-Bayyina (The Evidence)
99 - Az-Zalzalah (The Earthquake)
100 - Al-Adiyat (The Courser)
101 - Al-Qari'ah (The Calamity)
102 - At-Takathur (Vying for increase)
103 - Al-Asr (The Declining Day)
104 - Al-Humazah (The Slanderer)
105 - Al-Fil (The Elephant)
106 - Quraysh (Quraish)
107 - Al-Ma'un (The Small Kindness)
108 - Al-Kawthar (The Abundance)
109 - Al-Kafirun (The Disbelievers)
110 - An-Nasr (The Divine Support)
111 - Al-Masad (The Palm Fiber)
112 - Al-Ikhlas (The Sincerity)
113 - Al-Falaq (The Daybreak)
114 - An-Nas (The Mankind)'''

surahs = [x.split(" - ")[1].split(" (")[0] for x in surahs.split("\n")]

def convert_buckwalter_to_arabic(s):
    return "".join(conversionTable[x] for x in s)
def ParseMorphology(text):
    tags = text.split("|")
    toReturn = {}

    for tag in tags:
        if tag in ["STEM", "PREFIX", "SUFFIX"]:
            toReturn["Entry Type"] = tag
        elif tag in ["Al+", "bi+", "ka+", "ta+", "sa+", "ya+", "ha+", "A:INTG+", "A:EQ+", "w:CONJ+", "w:REM+", "w:CIRC+", \
                "w:SUP+", "w:P+", "w:COM+", "f:REM+", "f:CONJ+", "f:RSLT+", "f:SUP+", "f:CAUS+", "l:P+", "l:EMPH+", "l:PRP+", "l:IMPV+"]:
            toReturn["Prefix Type"] = tag
        elif tag.startswith("PRON:"):
            toReturn["Suffix Type"] = tag[5:]
        elif tag.startswith("POS:"):
            toReturn["Part of Speech"] = tag[4:]
        elif tag.startswith("LEM:"):
            lemma_id = tag[4:]

            match = re.fullmatch(r"(.+?)(\d+)?", lemma_id)

            lemma_buckwalter = match.group(1)
            lemma_discriminator = match.group(2)

            toReturn["Lemma ID"] = lemma_id
            toReturn["Lemma Buckwalter"] = lemma_buckwalter
            toReturn["Lemma"] = convert_buckwalter_to_arabic(lemma_buckwalter)

            if lemma_discriminator is not None:
                toReturn["Lemma Discriminator"] = int(lemma_discriminator)
        elif tag.startswith("ROOT:"):
            toReturn["Root"] = convert_buckwalter_to_arabic(tag[5:])
        elif tag.startswith("SP:"):
            toReturn["Special Group"] = convert_buckwalter_to_arabic(tag[3:])
        elif match := re.fullmatch(r"([123])?([MF])?([SDP])?", tag):
            person, gender, number = match.groups()

            if person:
                toReturn["Person"] = person

            if gender:
                toReturn["Gender"] = gender

            if number:
                toReturn["Number"] = number
        elif tag in ["NOM", "ACC", "GEN"]:
            toReturn["Case"] = tag
        elif tag in ["ACT", "PASS"]:
            toReturn["Voice"] = tag
        elif tag in ["PCPL", "VN"]:
            toReturn["Derived Noun Type"] = tag
        elif tag in ["PERF", "IMPF", "IMPV"]:
            toReturn["Verb Tense"] = tag
        elif re.fullmatch("\([IVX]+\)", tag):
            toReturn["Derived Verb Form"] = tag
        elif tag in ["DEF", "INDEF"]:
            toReturn["Definiteness"] = tag
        elif tag.startswith("MOOD:"):
            toReturn["Verb Mood"] = tag[5:]
        elif tag == "+n:EMPH":
            toReturn["Noon of Emphasis"] = "Y"
        elif tag == "+VOC":
            toReturn["Vocative Suffix"] = "Y"
        else:
            raise ValueError(f"{tag} not found.")

    return toReturn
