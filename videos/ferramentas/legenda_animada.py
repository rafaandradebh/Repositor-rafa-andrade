import re, sys
S = """0.28|4.55|Ah, Belo Horizonte, uma cidade inventada pra gente se sentir em casa.
4.76|8.01|Sabe aquela expressão: "fulano, de tão gente boa, se não existisse,
8.22|9.29|teria que ser inventado"?
9.72|11.43|BH é exatamente assim.
11.70|14.28|Um lugar onde montanhas abraçam a cidade, café
14.46|15.63|tem cheiro de aconchego
16.06|18.06|e pão de queijo é um patrimônio afetivo.
18.26|19.79|Essa expressão é pra dizer:
20.15|21.80|o mundo seria pior sem você.
22.04|24.20|E por isso, você teve que ser inventada
24.60|26.44|pra levar sorrisos, leveza,
26.68|28.20|gentilezas e memórias
28.40|29.83|pra quem cruzasse seu caminho.
30.17|31.82|Sabe como é que BH foi inventada?
32.06|34.35|Um monte de gente se reuniu na cozinha da avó
34.52|35.63|no almoço de domingo.
35.90|39.40|Uma falação danada e nasceu a receita perfeita.
39.83|41.99|Uma generosa dose de hospitalidade mineira,
42.55|47.02|uma pitada de simplicidade, muita gentileza e talentos, muitos talentos.
47.26|48.65|Acrescente um cadinho de ladeira,
48.86|51.15|queijo pra tudo que é gosto e doce de leite
51.32|52.17|pra adoçar a vida.
52.66|54.47|E não pode esquecer do ingrediente misterioso,
54.78|56.49|aquele capaz de fazer num único dia
56.66|59.66|um calor danado, chuva torrencial, ventania
59.83|61.29|e o frio de rachar à noite.
61.62|63.79|Mas claro que toda cidade precisa de alma.
64.02|65.55|Coloque música nas esquinas,
65.72|66.70|arte nas paredes,
67.03|71.53|cultura nos encontros, agito em fevereiro e uma generosa porção de botecos.
72.47|74.95|Misture tudo com carinho e deixe descansar por alguns anos.
75.19|77.71|O suficiente pra nascerem amizades, amores
77.91|80.30|e memórias que a gente carrega pra vida inteira.
80.73|82.12|Está criada Belo Horizonte.
82.46|83.72|Pros íntimos, BH.
84.09|84.68|Pode entrar,
84.86|86.09|o café acabou de passar
86.23|88.07|e o pão de queijo acabou de sair do forno.
88.54|89.71|Não vai fazer desfeita, né?"""
def ts(t):
    t=max(0,t); h=int(t//3600); m=int(t%3600//60); s=t%60
    return f"{h}:{m:02d}:{s:05.2f}"
words=[]
for line in S.splitlines():
    a,b,txt=line.split("|"); a=float(a); b=float(b)
    ws=txt.split()
    wt=[len(re.sub(r'[^\w]','',w))+1.5 for w in ws]; tot=sum(wt); t=a
    for w,x in zip(ws,wt):
        d=(b-a)*x/tot; words.append([w,t,t+d]); t+=d
    words[-1].append("END")  # pause after segment
# chunk: max 3 words / 18 chars, break after punctuation or segment end
chunks=[]; cur=[]
for w in words:
    cur.append(w)
    txt=" ".join(x[0] for x in cur)
    brk = len(w)>3 or re.search(r'[,.:?!"]$',w[0]) or len(cur)>=3 or len(txt)>=15
    if brk:
        strong = len(w)>3 or re.search(r'[,.:?!"]$',w[0])
        if not strong and len(cur)>1 and len(re.sub(r'[^\w]','',w[0]))<=3:
            chunks.append(cur[:-1]); cur=[w]
        else:
            chunks.append(cur); cur=[]
if cur: chunks.append(cur)
Y="&H1AE1FF&"; W="&HFFFFFF&"
head=r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,4.5,3,2,90,90,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev=[]
for i,c in enumerate(chunks):
    cs=c[0][1]; ce=c[-1][2]
    nxt=chunks[i+1][0][1] if i+1<len(chunks) else ce+0.6
    ce=min(nxt, ce+0.35) if len(c[-1])>3 else nxt
    for j,w in enumerate(c):
        ws=w[1] if j>0 else cs
        we=c[j+1][1] if j+1<len(c) else ce
        parts=[]
        for k,x in enumerate(c):
            col=Y if k==j else W
            parts.append(f"{{\\1c{col}}}{x[0]}")
        pop = r"{\fscx92\fscy92\t(0,90,\fscx100\fscy100)}" if j==0 else ""
        ev.append(f"Dialogue: 0,{ts(ws)},{ts(we)},Cap,,0,0,0,,{pop}"+" ".join(parts))
open(sys.argv[1],"w").write(head+"\n".join(ev)+"\n")
srt=[]
for i,line in enumerate(S.splitlines(),1):
    a,b,t=line.split("|")
    f=lambda x:f"{int(float(x)//3600):02d}:{int(float(x)%3600//60):02d}:{int(float(x)%60):02d},{int(round(float(x)%1*1000)):03d}"
    srt.append(f"{i}\n{f(a)} --> {f(b)}\n{t}\n")
open(sys.argv[2],"w").write("\n".join(srt))
print(len(chunks),"chunks")
