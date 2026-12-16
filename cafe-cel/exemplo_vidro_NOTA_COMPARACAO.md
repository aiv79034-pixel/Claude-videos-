# Opus 5.5 × Gemini 4 Neon: "O vidro que não estilhaça" (30 s)

> A nota original da comparação, como foi entregue. Os caminhos da seção "Arquivos" são do projeto de origem; neste
> pacote, o código está em `exemplos/vidro/` e os pareceres resumidos estão nas regras de `references/`.

## O que foi comparado
- **O mesmo projeto, refeito do zero.** É o curta do vidro laminado que o Neon fez no Antigravity (vídeo final
  v8). O Opus 5.5 (Claude Code, esforço xhigh) refez tudo nesta pasta.
- **Iguais nos dois:** o pedido, a história, o roteiro final do Neon (14 tomadas, os mesmos tempos, legendas e sons),
  os prompts de geração (Seedream 5.5 e Tripo H3.1) e as ferramentas do projeto (rig, rosto 2D, textura chapada,
  motor de cena, montagem).
- **Escrito do zero pelo Opus:** cenário, objetos, encenação, câmeras e acabamento. O código do Neon não foi aberto.
- **O modo do Neon:** o curta dele foi feito no **XHigh**, não no High (o High só entrou nos testes de 10 s
  depois). A comparação é xhigh contra xhigh.
- **Diferença de caminho:** o Neon fez o rig com um script próprio, porque o envio do 3D falhou para ele. Aqui foi o
  rig oficial do projeto (`3d_rigging`).

## Resultado
**Leitura cega comparativa:** um leitor sem contexto viu os dois vídeos como A e B, sorteados, só pelos quadros. Ele
não sabia quem fez qual. Arquivo: `revisao/leitura_cega_AB_final.md`.

| Critério | Opus | Neon |
|---|---|---|
| Movimento | **7** | 5,5 |
| Atuação | **7,5** | 6 |
| Rosto | **7,5** | 6 |
| Mãos | **7** | 5,5 |
| Câmera | **7** | 6,5 |
| Fidelidade dos personagens | 6,5 | **7,5** |
| Clareza só pela imagem | **8** | 6,5 |
| **Média** | **7,2** | **6,2** |

**Juiz de estilo** (semelhança com a referência de estilo, rodada 2, antes do acabamento final): Opus ~5,8 a
100%, Neon 5,7. É empate no estilo, com ganhos e perdas por tomada (`revisao/juiz_estilo_v2.md`).

**Depois da comparação (v3, a pedido do autor):** com a mão da cor do antebraço e a sombra no primeiro plano do
inserto, o juiz deu ~6 ao nosso vídeo e 6,5 ao T11, que antes tinha 5,5 (`revisao/juiz_estilo_v3_mao_bandeira.md`).
São só ajustes de luz e cor: a animação é a mesma da v2. O Neon não teve essa rodada, então a nota de estilo da v3
não entra no empate acima.

## Onde cada um anima melhor, e por quê

**Movimento: Opus.**
- **Física medida.** Os objetos seguem a mão medida no quadro, não uma animação solta. O balão nasce onde a mão
  esbarra, tomba, rola até a beira, cai, quica e para exatamente onde a mão vai pegá-lo.
- **Corpo com peso.** Para pegar o balão, o Édouard dá um passo e agacha de pé chato antes de levantar.
- **No Neon:** o frasco cai pequeno demais para ler e fica em pé no chão, e o agachamento dele fica quase parado por
  2 s, com as pernas amassadas.

**Atuação e rosto: Opus.**
- **Arco do Édouard:** susto, cuidado, ideia, determinação e, no fim, um riso de orgulho de olhos fechados.
- **Arco do Henri:** cético de mãos na cintura, pânico com gota de suor, e o "olha de novo".
- **Olhar:** vai para o objeto, porque os alvos do olhar saem dos objetos medidos.
- **No Neon:** o "ops" com as duas mãos para cima no T2 é melhor que o nosso. Mas o Bénédictus fica de cara fechada
  quase o tempo todo, o final lê tenso e ele examina o frasco olhando para o lado.

**Mãos: Opus.** As pegadas são de verdade:
- a pinça no gargalo;
- o martelo deitado na direção do punho, com o cabo passando pelo furo da mão;
- a mão espalmada que testa o vidro sem entrar nele;
- a chapa segura pelas bordas, com o polegar na frente e os dedos atrás.

No Neon, a chapa do fim gira entre dois punhos que não a seguram, e há um círculo fantasma em volta de uma mão (T7).

**Câmera: Opus, por pouco.**
- **Nosso:** ações-chave num tamanho que lê no vertical, closes de baixo quando ele olha para baixo, inserto que mira
  o impacto e chicote entre as cenas.
- **Neon:** tem mais câmera andando (aproximações), mas dois planos-chave são largos demais para o 9:16. No T1 o
  frasco caindo some, e no T13 a chapa vira um tablet.
- **Defeito nosso:** o Henri sai cortado pela borda no plano a dois do T8.

**Fidelidade dos personagens: Neon.**
- **Neon:** o cabelo e as proporções do Bénédictus ficam iguais de plano para plano.
- **Nosso:** o cabelo armado muda de forma conforme o ângulo da câmera (cachos de frente, topete visto de cima), e
  com câmera baixa a cabeça parece menor.

## Custo e processo (Opus)
- **Créditos:** ~61 do Higgsfield (folha 2×, pose A 4×, Tripo 2×, rig 2×).
- **Revisão:** duas rodadas com o revisor de animação e o juiz de estilo, uma leitura cega sem legenda (6,5/10 na
  v2, antes das últimas correções) e a leitura cega A×B final.
- **Regras novas:** 53 achados viraram as regras 485-537 do catálogo (`blender/revisao/catalogo.md`). Os principais:
  - esbarrão lê pela saída da mão;
  - vidro na frente de pele lê "pele dentro do vidro";
  - ferramenta passa pelo furo do punho;
  - peça chata vira com a mão registrada virada;
  - efeito na cabeça vai na pele vista pela câmera;
  - personagem de cabelo alto pede cabeça baixa no máximo 30°;
  - personagem de pálpebra pesada pede olho "aberta" no sorriso;
  - inserto da mão fica do mesmo lado do eixo do plano anterior;
  - etc.
- **Correção depois da leitura A×B (v2):** o leitor viu o martelo "trocar de mão" no inserto do T11, que estava do
  outro lado do eixo do T9. A câmera foi para o lado direito do Édouard e o T11 foi renderizado de novo. As notas da
  tabela são da leitura feita antes dessa correção.
- **O revisor na câmera nova:** aprovou o eixo, mas a câmera nova passou a mostrar grande o que a antiga escondia.
  - No golpe, o punho entrava na quina da chapa e no tampo.
  - Na mão que testa, as pontas do anelar e do mínimo entravam no vidro.
  - A mão de apoio ficava metade fora do quadro.
  - O martelo saía do quadro em 2 quadros.
- **O que foi refeito:**
  - O golpe agora é feito com o cabo deitado. O punho fica 6,5 cm acima da chapa, e a borda da face cai no ponto.
  - A mão que testa subiu 1,8 cm até sair do vidro.
  - A mão de apoio foi para o tampo, ao lado da chapa.
  - A saída do martelo ficou sem mola, e a lente abriu de 30-33 mm para 26,5 mm.
- **Segunda passada do revisor no T11:**
  - o polegar fechado no cabo (a 50% a pega lia mão aberta);
  - o Henri fora da câmera no inserto (a mão dele entrava pela borda);
  - depois do golpe, o martelo só se desloca, sem girar, e fica inteiro no quadro, erguido, enquanto a outra
    mão testa (sair pela borda cruzaria em 1-2 quadros);
  - a mão que testa sobe do tampo e paira antes de descer.
- **Regras novas:** 509-528. Na quarta passada o revisor aprovou o T11, sem nada alto nem médio.
- **Juiz de estilo no T11 novo:** 5,5/10, a mesma nota do antigo.
  - Ganhou no desenho: o martelo lê martelo, a estrela é creme e o enquadramento é o da referência.
  - Perdeu na luz: virou o plano laranja do filme, com o tampo aceso e borrado.
  - Já aplicado: o tampo entrou no foco, e a mancha de luz voltou a ter borda dura.
  - Ficou para a próxima rodada, porque pede render de cor ou mexe em todos os planos do Édouard: a bandeira de
    sombra no primeiro plano e a mão da cor do antebraço (o juiz estima 6,5 a 7 com as duas).
- **v3: os dois ajustes que tinham ficado de fora, aprovados pelo autor.**
  - **A mão da cor do antebraço, em todos os planos do Édouard.** O `mao_nova` só aceita a amostra do antebraço se o
    matiz dela ficar a no máximo 5° do da pele do rosto. A mão do Édouard passou de salmão (#f6b197) para o rosa do
    rosto (#ed9995). No punho, a diferença de matiz mão × antebraço caiu de 11-14° para 0-2°. As mãos do Henri não
    mudaram.
  - **A sombra no primeiro plano do T11.** É uma bandeira invisível para a câmera, a 10 cm do tampo, ligada só no
    inserto. O tamanho saiu do sol da hora dourada, que é o da cena. A área acesa caiu de 38-41% para 10-18% do quadro.
    No quadro inteiro, contra o inserto do 30s da referência:

    | medida | v2 | v3 | 30s |
    |---|---|---|---|
    | valor | 0,79 | 0,52 | 0,53 |
    | azuis | 26% | 49% | 52% |
    | luz quente | 39% | 16% | 21% |

    A legenda passou a ficar sobre azul.
  - **Tudo foi renderizado de novo, e cada quadro foi comparado com o da v2.**
    - Nos planos com o Édouard, só a mão muda: 0,1-1,2% do quadro, 8,9% no close do susto.
    - T3, T6 e T10 ficaram idênticos pixel a pixel.
    - A conferência automática deu os mesmos achados da v2, item por item: 126 e 207.
  - **Dois estados velhos apareceram nessa comparação, e os dois foram tratados.**
    - Na v2, as trincas do frasco do T3 ao T5 eram de um render anterior a uma correção que só tinha sido refeita no
      macro T6. A correção agora liga só no T6, e o v3 mantém o que a leitura cega viu.
    - Os 8 primeiros quadros do T12 eram de antes da reforma do T11. O Henri olhava para onde o martelo estava antes.
      Agora ele olha para onde o martelo fica, e a máscara de foco desses quadros foi refeita, porque a cabeça abria o
      close borrada.
  - **Revisor de animação.** Aprovou na segunda passada. As duas correções foram a máscara do T12 e uma lasca aguda de
    tampo aceso que a bandeira deixava à frente da chapa (a bandeira virou um L).
  - **Juiz de estilo.** O T11 foi de 5,5 para 6,5, e o vídeo para ~6. A mão nova ficou mais perto da referência em
    todos os planos, e nenhum plano piorou.
  - **Regras novas:** 529-537.

## O que ainda falta no nosso
- O cabelo muda de forma entre os ângulos (o principal ponto a favor do Neon).
- O Henri fica cortado pela borda no T8.
- No apoio, as pontas dos dedos ficam 2 cm abaixo do tampo (mãos apoiadas no T5 e no T7).
- No T5, o punho fica por cima do gargalo, e o gargalo passa na frente dos dedos.
- A película só lê como âmbar por dentro do vidro (vale para os dois vídeos).
- **Alto e antigo (já estava na v2), apontado pelo revisor na v3:** no fim do T4 e começo do T5 (vídeo 187-203), a mão
  direita do Édouard entra no corpo da bancada. A mão sai cortada e sobra uma ponta de dedo na borda. A correção é
  apoiar a mão no tampo (regra 364). Ela mexe na animação, então não entrou nesta rodada.
- **Baixos pendentes da v3:**
  - duas manchas salmão da textura do antebraço junto do punho (T2 e T14), que agora contrastam com a mão rosa;
  - o anel de traço no punho (regra 227).
- **Mudanças que o juiz propõe a seguir, em ordem de impacto:**
  1. Rachas da chapa que afinam e se encostam (T11, T13, T14).
  2. Uma fenda na bandeira, para uma faixa de luz cruzar o primeiro plano do T11.
  3. O tampo em foco no T9.
  4. A pele do Édouard no rosa-frio da referência.
  5. O punho.

  Com a 1 e a 2, ele projeta 7,5 para o T11.

## Arquivos
- `video/vidro_opus_30s.mp4`: o nosso vídeo (v3), 1080x1920, 30 s, −16,9 LUFS.
- `video/lado_a_lado_neon_x_opus.mp4`: o lado a lado sincronizado (Neon à esquerda, Opus à direita), com o nosso som.
- `video/drive/`: a v3 comprimida, em partes de 15 s cortadas na passagem entre as duas cenas. A v2 ficou em
  `video/drive/v2/` e a v1 em `video/drive/v1/`. Os vídeos inteiros da v2 estão em `video/v2/`.
- `CAMINHO_DO_NEON.md`, `PLANO.md`, `revisao/`: o caminho do Neon, o nosso plano e todos os pareceres.
- `kit/opus_*.py`: o nosso código (motor, linha do tempo, cenário, objetos, montagem, lado a lado).
