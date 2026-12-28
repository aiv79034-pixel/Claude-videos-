"""words.json (whisper) + the approved script -> captions.json: short chunks with the script's spelling."""
import json,re,difflib
W=json.load(open('projects/uclmap/audio/words.json'))
C="""When a Champions|League team loses,|it loses|its land, too.|There are only|nine teams left,|and not one of them|is English.|Here's how it works.|On day one,|every team gets|all the land closest|to its stadium.|Then they play|the real games,|and if you lose,|the team that beat you|takes everything|you've got.|After one round,|sixteen teams|already have nothing.|Then Paris|goes on a run.|They beat Man City,|then they beat|Barcelona,|and nobody|has beaten them yet.|Atlético beats|Man United,|and Bayern|beats Atlético,|so now Bayern|is almost as big|as Paris.|And then Bayern|loses to Lille.|Lille had nothing,|and one win|gets them Munich.|Real Madrid|has won every|single game.|They beat Inter,|they beat Arsenal,|so now they own|Milan,|Rome,|and London.|Dortmund has|the most of all,|a fifth of Europe.|But Barcelona's|is the weirdest one,|because they've got|Birmingham,|Bruges,|and most of Turkey,|but they don't|have Barcelona.|Paris has Barcelona.|And the English teams?|Man City,|Arsenal,|Liverpool,|Man United.|Zero.|And it isn't over.|Real Madrid|plays LASK|in January,|so if they lose|that one,|London goes to|a team|from Austria.|So who ends up|with all of Europe?|Find your city|on the map,|because I want to know|whose land|you live on.""".split('|')
n=lambda s:re.sub(r'[^a-z0-9]','',s.lower().replace('é','e')); toks=[(n(w),i) for i,c in enumerate(C) for w in c.split()]
a=[t for t,_ in toks]; b=[{'9':'nine','16':'sixteen','wanna':'want'}.get(n(w),n(w)) for w,_,_ in W]; T=[None]*len(a)
for m in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks():
    for k in range(m.size): T[m.a+k]=W[m.b+k][1]
print('unmatched',[(a[i]) for i in range(len(a)) if T[i] is None],len(a),len(b))
st=[]
for i,c in enumerate(C):
    q=[T[j] for j,(_,k) in enumerate(toks) if k==i]; assert q[0] is not None,c; st.append(q[0])
O=[dict(s=c,t0=round(max(0,st[i]-.05),2),t1=round(min(st[i+1]-.05 if i+1<len(C) else W[-1][2]+.5,9e9),2)) for i,c in enumerate(C)]
json.dump(O,open('projects/uclmap/captions.json','w'),ensure_ascii=False); print(len(O),'shortest',sorted((round(o['t1']-o['t0'],2),o['s']) for o in O)[:5])
