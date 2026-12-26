"""O modelo de sentido acha a conversa certa quando a pergunta usa outras palavras? Só no processador, sem internet.

Uso: python tests/bench/bench_meaning.py    (ambiente do Studio, depois de python studio/meaning.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "studio"))
import numpy as np, meaning, faces
e=meaning.Engine(faces.FOLDER).embed
T=[("quero viajar para Natal em março com a família","Boa ideia, março tem menos movimento."),("o Thor comeu meu sapato","Que cachorro levado!"),("marquei consulta no cardiologista para o dia 10","Certo, dia 10."),("qual a capital da França?","Paris."),("a receita de lasanha da minha avó leva ricota","Deve ficar ótima."),("me explica o que é juros compostos","É juro sobre juro."),("comprei uma furadeira nova","Boa! Qual o primeiro projeto?"),("briguei com meu chefe hoje","Poxa, que chato."),("quem ganhou a copa de 2002?","O Brasil."),("estou lendo Dom Casmurro","Clássico de Machado de Assis."),("o carro está fazendo um barulho estranho","Vale levar ao mecânico."),("a Lara começou a escola nova","Que legal, como ela está?"),("quero aprender violão","Comece com 15 minutos por dia."),("minha conta de luz veio alta","Veja o ar-condicionado e o chuveiro.")]
Q=[("e aquele passeio nas férias?",0),("o que o cachorro aprontou?",1),("quando é meu médico do coração?",2),("como faço aquela massa?",4),("o que eu falei do trabalho?",7),("qual livro eu estava lendo?",9),("e o problema do automóvel?",10),("como a Lara está nos estudos?",11),("aquele instrumento que eu queria tocar",12),("por que estou gastando tanta energia?",13),("que ferramenta eu comprei?",6)]
off=["quanto é doze vezes doze?","liga a luz","que horas são?","me conta uma piada","o que você está vendo?","bom dia","qual a previsão do tempo?","traduz obrigado para inglês"]
for n,f in dict(q=lambda x:x[0],qa=lambda x:x[0]+" "+x[1]).items():
    P=np.array(e([f(t) for t in T])); S=np.array(e([q for q,_ in Q]))@P.T
    r=[int((S[i]>S[i][g]).sum())+1 for i,(_,g) in enumerate(Q)]; O=(np.array(e(off))@P.T)
    print(n,r,"certo",np.round([S[i][g] for i,(_,g) in enumerate(Q)],2)); print("  alheio: max",np.round(O.max(1),2),"acima .42:",(O>.42).sum(),"acima .35:",(O>.35).sum(),"acima .3:",(O>.3).sum())
