from lifeE_ed import ed
def cut(t,a,b,new):
    p=f'lifeE_{t}.txt'; s=open(p,encoding='utf8').read()
    i=s.index(a); j=s.index(b,i); open(p,'w',encoding='utf8',newline='\n').write(s[:i]+new+s[j:])
cut('family','# engaged |','# partner |','''# aunt | /ɑːnt/ | AHNT (US: ANT) | A2
= noun | L | sister of your parent, or uncle's wife | The sister of your mother or father, or the wife of your uncle. | خالہ، پھوپھی، چچی، ممانی | My aunt always sends us mangoes from Multan. | cheerful middle-aged woman handing a basket of mangoes to her nieces
i One English word covers khala, phupho, chachi and mumani. "Auntie" is the warm form for your own aunt. Calling a woman you do not know "Auntie" is respectful in Pakistan, but in the West it tells her that she looks old.
c my favourite aunt; an aunt on my mother's side; aunts and uncles; visit my aunt
p my aunt; Aunt/Auntie + name (Auntie Sara)
t "Thank you, aunty" to a shopkeeper or a friend's mother abroad → just "Thank you", or use the name she gives you.
a Tell me about one of your aunts. What is she like?

# on my mother's side | /ɒn maɪ ˈmʌð.əz saɪd/ | on my MUTH-uz side | B1
= adverb | F | from my mother's family | Belonging to your mother's part of the family. | ننھیال کی طرف سے | My cousins on my mother's side all live in Quetta. | young woman surrounded by her mother's sisters and their children
i Because English has only one word for each kind of aunt, uncle and cousin, this short phrase does the job when the side matters. Most listeners do not need it, so add it only if it helps the story.
c an uncle on my mother's side; on my father's side; relatives on both sides
p a relative ON my mother's/father's side
t "My maternal uncle" is correct but sounds like a legal paper → "my uncle on my mother's side" or "my mum's brother".
a Which side of your family do you see more often?

# family tree | /ˌfæm.əl.i ˈtriː/ | fam-lee TREE | B1
= noun | F | plan of family members | A drawing that shows all the people in a family and how they are connected. | شجرۂ نسب | My uncle has drawn our family tree back to 1850. | grandfather and child looking at old family photographs on a table
i Tracing it is a popular hobby in Britain and America. Having yours in your head, as many families in South Asia do, impresses people.
c draw a family tree; trace your family tree; our family tree goes back to
p IN your family tree
t "Our shajra" → "our family tree".
a How far back does your family tree go?

''')
cut('children','# playground |','# swing |','''# climbing frame | /ˈklaɪ.mɪŋ ˌfreɪm/ | KLY-ming fraym | B2
= noun | L | bars for children to climb on | A structure of bars and ropes that children climb on. | بچوں کے چڑھنے کا جھولا، کلائمبنگ فریم | She got to the top of the climbing frame and couldn't get down. | children climbing on metal bars and ropes in a park
i Parents stand below and pretend to be calm. Americans say "jungle gym" or "monkey bars".
c play on the climbing frame; fall off the climbing frame; the top of the climbing frame
p ON the climbing frame
t The "b" in "climb" is silent: "clim-bing" → "KLY-ming".
a Were you a careful child or one who climbed everything?

''')
cut('children','# Time for bed. |',"# She's just tired.",'''# Is he sleeping through the night? | | | B1
= phrase | L | ask if a baby wakes at night | You ask new parents if their baby sleeps all night without waking. | کیا یہ رات بھر سوتا ہے؟ | "Is he sleeping through the night?" "I wish! He's up every two hours."
i The classic question to new parents. It shows sympathy, but skip the advice unless they ask for it. "I wish!" means "No, sadly".
c Are you getting any sleep?; He's up every two hours.; I wish!
p sleep through (the night)
t "Is he sleeping the full night?" → "Is he sleeping through the night?"
a Ask new parents two kind questions and offer one small piece of help.

''')
ed('children',[("a temper tantrum; a toilet tantrum","a temper tantrum; a toddler's tantrum"),("slide across the ice; a slide door","slide across the ice"),
("c play hide-and-seek; a game of hide-and-seek","c play hide-and-seek; a game of hide-and-seek; hide-and-seek in the dark")])
p='lifeE_friends-dating.txt'; L=open(p,encoding='utf8').read().split('\n')
k=next(i for i,l in enumerate(L) if l.startswith('# settle down')); L[k+1],L[k+2]=L[k+2],L[k+1]
open(p,'w',encoding='utf8',newline='\n').write('\n'.join(L))
ed('friends-dating',[('t "We are common in hobbies" → "We have the same hobbies in common" → better: "We\'ve got a lot in common".','t "Our hobbies are common" → "We\'ve got a lot in common" or "We like the same things". "Common" alone means usual or ordinary.'),
('t Bargain not: "Why you are not free? Come na!" → "No problem, another time." One invitation is enough.','t If the answer is no, do not push: "Why you are not free? Please come!" → "No problem, another time." One invitation is enough.')])
