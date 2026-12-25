import glob
R = [
("a","Even though large tracts of Europe have fallen or may fall, we","Even though large tracts of Europe… have fallen or may fall… we"),
("c","Here, use this one. — You can keep pen.","Here, use this one. … You can keep pen."),
("d","the light of the Lord","the light of the Lord"),
("d","Please. You can prevent this, Alicent. Do not","Please. You can prevent this, Alicent. … Do not"),
("d","and he quoted Churchill in it himself; you can hear how his short, hard sentences follow day 137.","and in the speech he quotes President Roosevelt. Some months earlier, by video, he had told the British Parliament that Ukraine would fight ‘in the forests, in the fields, on the shores’: an echo of day 137."),
("d","‘Let him speak now or forever hold his peace.’","‘Let him speak now or forever hold his peace.’"),
("e","I’m here to guess what the music might do a week, a month, a year from now. That’s it. Nothing more. And standing here tonight, I’m afraid that I don’t hear a thing. Just silence.","I’m here to guess what the music might do a week, a month, a year from now. … I’m afraid that I don’t hear a thing. Just silence."),
("e"," = nothing. (Shortened slightly.)"," = nothing."),
("e","I was offended when the Leader of the Opposition stood next to a sign that said, ‘Ditch the witch’.","I was offended when the Leader of the Opposition… stood next to a sign that said, ‘Ditch the witch’."),
("e","‘Kindness is the new punk rock’, Superman’s idea in this film, was the slogan of that summer","The film’s idea that kindness may be ‘the real punk rock’ became a slogan of that summer"),
("e","live in the corridor. |","live in corridor. |"),
("e","it was only a hole in the ground.","it were only a hole in ground."),
("e","A useful repair in conversation.","A useful repair in conversation. ‘It were’ and ‘in ground’ are Yorkshire for ‘it was’, ‘in the ground’."),
("e","We used to get up in the morning at half past ten","We used to get up in morning at half past ten"),
("f","You can’t have a curry without naan bread. | Curry","You can’t have a curry without naan bread. | Curry"),
("f","Christine | You can’t have","A neighbour | You can’t have"),
("f","A rule made by a woman who has paid","A rule made by a guest who has paid"),
("f","Christine | No naans","A neighbour | No naans"),
("f","She has heard nothing. |","The guest has heard nothing. |"),
("f","Christine | I’ve phoned","A neighbour | I’ve phoned"),
("f","We see her whole life in one sentence.","We see a whole life in one sentence."),
("f","(Whether she had the authority was seriously examined later; she was found to have acted in good faith, though without the proper power.)","(A long official report later said that she had not really had the authority, but that her action was understandable.)"),
("f","in the light of the Lord.","in light of the Lord."),
("f","He uses the full name eight or nine times in the scene, like a line in a hymn.","He returns to the full name again and again, like a line in a hymn."),
("f","Of all the nonsense I’ve heard you spin, I will","Of all the nonsense I’ve heard you spin… I will"),
("f","‘Do’ adds sincerity. (Shortened.)","‘Do’ adds sincerity."),
("f","Pretty much as advertised. You wouldn’t like it, though. — If","Pretty much as advertised. You wouldn’t like it, though. … If"),
("f","Claire and Fleabag | You look well","A guest and Fleabag | You look well"),
]
for k in "acdef":
    p=f"scenes7_{k}.py"; t=open(p,encoding="utf-8").read()
    for f,a,b in R:
        if f==k and a!=b:
            n=t.count(a); t=t.replace(a,b)
            if n!=1: print(k,n,a[:60])
    open(p,"w",encoding="utf-8",newline="\n").write(t)
