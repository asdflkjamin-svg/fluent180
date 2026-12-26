import json
p='lifeD_job-hunting.txt';s=open(p,encoding='utf8').read()
i=s.index('# reference |');j=s.index('# shortlist |')
s=s[:i]+'''# referee | /ˌref.əˈriː/ | ref-uh-REE | B2
= noun | L | person who recommends you | A person who knows you and writes to an employer about your character and work. | حوالہ دینے والا شخص، ریفری | I've put my old manager down as a referee. | older manager in an office writing a letter by hand beside a window
= noun | L | person who controls a match | A person who makes sure that players follow the rules in a sport. | میچ کا ریفری | The referee gave a penalty in the last minute. | man in black shorts blowing a whistle on a green football field
i Always ask the person before you give their name. It is about honesty, not influence, so family members are not accepted in Britain.
c give the names of two referees; act as a referee; ask someone to be your referee; contact your referees
p a referee FOR somebody; put somebody down AS a referee
t "Do you have any reference in this company?" (someone powerful who can help) is "sifarish" → "Do you know anybody there?" Abroad a "reference" is an honest letter about your work, written by a referee.
a Whom would you choose as a referee, and what would they say about you?
s reference = the letter that this person writes; umpire = the same job in cricket and tennis

'''+s[j:]
L=s.split('\n')
for h in ('# weakness |','# turn down |'):
    k=next(k for k,x in enumerate(L) if x.startswith(h)); L[k+1],L[k+2]=L[k+2],L[k+1]
k=next(k for k,x in enumerate(L) if x.startswith('# apply |')); L[k+2],L[k+3]=L[k+3],L[k+2]
open(p,'w',encoding='utf8',newline='\n').write('\n'.join(L))
