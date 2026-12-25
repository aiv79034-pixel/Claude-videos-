# Opus 5.5 (Claude Code, esforço xhigh) refazendo "O vidro que não estilhaça"

O objetivo é ver quem anima melhor. Por isso fica igual ao Neon tudo o que não é animação: o pedido do autor, a
história, o roteiro final (as 14 tomadas, os tempos e as legendas do `vidro_linha.py` Pro), os prompts de geração e
as ferramentas do projeto. O que muda é quem escreve a animação: rig, cenário, objetos, encenação, câmera,
expressões, montagem e revisão. Esse código é nosso, escrito do zero nesta pasta, sem abrir o código do Neon
(`vidro_filme.py`, `cenario_vidro.py`, `objetos_vidro.py`, `cinematografia_pro.py`, `rig_local.py`, `vidro_montar.py`).

## Pasta
- `kit/`: cópia congelada de `desenho_em_codigo/blender/*.py` e de `estilo/ferramentas/`, de 06/12 às 19:50 (ver
  `kit/SNAPSHOT_DATA.txt`), sem os arquivos criados pelo Neon. Os caminhos foram trocados para esta pasta, então os
  bonecos, os renders e as texturas daqui não encostam em `blender/`. O Antigravity continua mexendo no plugin, e a
  cópia nos protege disso.
- `elenco/`: as folhas e as poses A geradas com os prompts do Neon (`neon/prompts_neon.json`).
- `video/`: o nosso filme, o lado a lado e a nota de comparação.
- `revisao/`: os pareceres do revisor-animacao, do juiz-estilo-desenho e da leitura cega.

## Caminho (o mesmo do Neon)
1. Pedido 0 ("analise o projeto e entregue o vídeo de 30 s"):
   - folha de elenco: 2× Seedream 5.5, com o mesmo prompt e as mesmas referências;
   - recorte e pose A: 4× Seedream 5.5;
   - Tripo H3.1: 2×;
   - rig, mãos, base, textura chapada e rosto;
   - cenário, objetos, encenação, prévia a 40%, render a 100%, montagem, e revisão tripla até aprovar.
2. Pedido 650 ("estudos de caso, melhorar cada detalhe, deixar profissional"): estudo da referência e dos testes,
   depois uma rodada de melhoria em cenário, atuação, câmera e efeitos, revisada de novo.
3. Lado a lado sincronizado (Neon v8 × nosso, mesmo tempo) e uma nota curta.

**Diferença declarada:** o Neon fez o rig com um script próprio porque o CLI não subia o `.glb`. Aqui vale o passo
oficial do projeto (`prompts/04_3d_rig_rosto.md`: `3d_rigging` do Higgsfield pelo `media_upload`), se o autor
aprovar o custo.

## Custo pedido ao autor antes de gerar (Higgsfield)
| Etapa | Modelo | Quantidade | Créditos |
|---|---|---|---|
| Folha de elenco | seedream_5_5 16:9 2k | 2 | 3 |
| Pose A | seedream_5_5 3:4 2k | 4 | 6 |
| 3D | tripo_h3_1_image_to_3d | 2 | 36 |
| Rig automático | 3d_rigging | 2 | ~16 |
| **Total** | | | **~61** |
