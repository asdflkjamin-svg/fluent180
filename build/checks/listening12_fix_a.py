"""Corrections to listening12_a.py after comparing it with the captions."""
from pathlib import Path
p = Path(__file__).parent / "listening12_a.py"; t = p.read_text(encoding="utf8")
def r(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
def cut(start):
    """remove one accent note (a whole line)"""
    global t
    L = [x for x in t.split("\n") if x.strip().startswith('"' + start)]
    assert len(L) == 1, start
    t = t.replace(L[0] + "\n", "")
r("a professional recorded voice in standard southern British English, slow, with a pause at each new page.", "a clear recorded voice in standard British English, reading a prepared text about one page of the form at a time.")
r("R is silent before a consonant or a pause: 'turnover', 'your', 'forward', 'earlier year'. It returns before a vowel, as in 'number of'.", "In this kind of English R is silent before a consonant or a pause: 'turnover', 'forward', 'year'. It returns before a vowel, as in 'number of'.")
r("There is no 'please' because these are instructions, not rudeness.", "That is normal for instructions and not rude.")
r("After that the pages follow in order: what the business is called and does, when its year ends, how you count your money, what came in and what went out.", "The pages then follow in order: the business and its dates, the way you count money, what came in and what went out.")
r(" It is dry but typical: every noun is a term, and a missed one can cost you money.", " It is dry, but every noun matters.")
r("Meanwhile a dry voice from behind the camera makes fun of everybody. Nothing serious is at stake, and that is why the panic is so enjoyable. You will learn more kitchen verbs here than from a recipe.", "Meanwhile a dry voice from off camera makes fun of everybody. Nothing serious is at stake, and that is why the panic is so enjoyable.")
cut("'-ish' and '-y' make"); r("Implied: do not blame me.\"", "'-ish' and '-y' make words vague: '150-ish', 'a ketchupy type thing'.\"")
r("The story begins after about 20 seconds of introduction.", "The story begins within the first half minute, after a short introduction.")
r(" The language is simple, but the old polite forms are worth copying once, and the lesson about good humour under pressure is still useful at any job interview.", " The language is simple, but the lesson about good humour under pressure is still useful.")
r("I was inside for days.", "I was in here for days.")
cut("'You just need to go, get lost'"); r("Implied: I know this is absurd.", "The flat voice is the joke, even in a pretend insult such as 'get lost'.")
r('("incur or charge a fee", "to incur = to have to pay; to charge = to ask for payment", "فیس لگنا / وصول کرنا")', '("charge a fee", "ask for payment for a service", "فیس وصول کرنا")')
cut("'This is the bit to look at'"); r("'say' here means 'let us imagine'.", "'say' here means 'let us imagine'. 'The bit to look at' = the part to look at. 'AED' is the code for the dirham.")
r(" He exaggerates a little for fun, and he says so.", " He says himself that he slips between two voices.")
cut("H may vanish"); r("Compare Dublin and Liverpool.", "Some people there also drop or add H, he says: 'going 'ome', 'an hoffer'.")
r(" If you also change your voice between home and work, you will understand him.", "")
r("a weight off your shoulders\", \"Implied", "a weight lifted off your shoulders\", \"Implied"); r("'a weight off your shoulders'", "'a weight lifted off your shoulders'")
cut("'I would never have thought'"); r(" The talk is gentle, and it mentions suicide.", ""); r("a fear that arrived for no reason, and a moment when he almost stopped playing", "a fear without a reason, and a moment when he almost stopped")
cut("Irish grammar:"); r("Rural Tipperary: TH is a T or D made on the teeth, 'dat', 'anyting', 'the tird'.", "Rural Tipperary: TH is often a T or D: 'dat', 'anyting', and 'thigh' sounds like 'toy' or 'tie'.")
r("I'll find out at the next training.", "I wouldn't tell lies to anyone.")
r(" The jokes are rude in a warm, old-fashioned way. Catch the people first and the football second.", " Catch the people first and the football second.")
r("Luisito Comunica, creator's own English channel", "Luisito On English, creator's own channel")
r("It's less than a dollar.", "That's less than a dollar."); r("You eat the whole thing.", "And you eat them, the whole thing.")
cut("He says 'the tortilla' first"); r("The context decides.", "Spanish names keep their Spanish sound: 'placero', 'chapulines'.")
r("a lively", "a lively", 0); r(" This is a good model for you: a confident speaker with an accent.", " He is a good model for you.")
cut("Final sounds are cut:"); r("'Though' at the end of a sentence means 'but'", "'Know what I'm saying?' shrinks to 'yamsayin?'. 'Though' at the end of a sentence means 'but'")
r("A group of famous young American streamers visit a restaurant where the cook is also an entertainer.", "A group of famous young American streamers learn a style of cooking in which the cook is also an entertainer.")
r("Which vegetable dish shape do they build to make fire? A ... (one word)", "Which shape do they build on the grill to make a flame? A ... (one word)")
r("a tower of onions that turns into fire", "a little volcano with a flame")
p.write_text(t, encoding="utf8", newline="\n")
