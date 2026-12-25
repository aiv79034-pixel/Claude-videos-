# Revisão: "O vidro que não estilhaça" refeito pelo Opus 5.5

Curta vertical de 30 s (1080×1920, 24 q/s), dois grupos de 360 quadros, linha "desenho em código" (Blender 5.2 por
script, toon com rosto 2D). Mesmo roteiro, mesmos tempos e mesmas legendas do vídeo final do Neon (comparação entre os
dois modelos); a encenação, as câmeras, os objetos e o cenário são do Opus.

## Onde está cada coisa
- Código da cena: `kit/opus_filme.py` (motor), `kit/opus_linha.py` (tomadas, legendas, sons), `kit/opus_cenario.py`
  (laboratório de Paris, 1903), `kit/opus_objetos.py` (frasco, caderno, caneta, chapa laminada, calços, estrela, gota).
- Conferência automática: `kit/render_tripo/opus/<grupo>/revisao/` (revisao.json, folhas por tomada, piores quadros,
  roteiro.md).
- Quadros renderizados: `kit/render_tripo/opus/<grupo>/q###.png`.
- Personagens: `opus_edouard` (1,82 m, alto e magro, cabelo escuro armado, bigode, colete verde-azulado, gravata
  vermelha) e `opus_henri` (1,58 m, baixo e gordo, careca com tufos ruivos, bigode ruivo, camisa azul-aço, avental
  mostarda). Folha aprovada: `elenco/folha_b.png`; pose A: `elenco/apose_*.png`.
- Catálogo de defeitos: `regras/catalogo.md` do projeto (no projeto original, 484 regras na época); as regras gerais
  estão em `references/` da skill `animacao-cel-3d`.

## As tomadas
Grupo `opus_acidente` (luz da tarde):
- T1 0-56 geral: Édouard escreve no caderno, estica a mão esquerda com pressa para o vidro de reagente e o dorso da mão
  esbarra no balão (q38), que tomba e rola devagar para a beira. Legendas "Um dia, Bénédictus" / "derrubou um frasco".
- T2 56-84 close: o susto (ele vê o balão rolar até a beira). "no laboratório."
- T3 84-138 inserto rente ao chão: o balão cai (q87), estrela de impacto e tremor, racha inteiro e não solta caco.
  "O vidro rachou inteiro," / "mas não soltou".
- T4 138-190 médio 3/4: um passo, agacha, pega o balão pelo gargalo com a esquerda (q160) e ergue. "um caco."
- T5 190-252 close: examina o balão na luz, gira, a ideia (q224). "Por dentro, havia" / "uma película seca".
- T6 252-298 macro: a película âmbar por dentro do vidro rachado. "de plástico."
- T7 298-360 médio: pousa o balão na bancada (q316), a decisão; chicote para cima (353-360). "Ele prensou esse filme".

Grupo `opus_teste` (hora dourada):
- T8 0-62 dois: Édouard assenta a chapa laminada nos calços (q28); Henri, de mãos na cintura, balança a cabeça.
  "entre duas chapas" / "de vidro."
- T9 62-114 médio: pega o martelo deitado (q82) e ergue. "Bateu com o martelo."
- T10 114-144 close: o pânico do Henri, gota de suor.
- T11 144-206 inserto: a martelada (q160), estrela, as trincas crescem, a mão esquerda testa a chapa (q190).
  "Rachou de novo," / "sem estilhaçar."
- T12 206-244 close: o Henri olha de novo (q218). "Em 1909," / "patenteou".
- T13 244-306 dois de perfil, a janela do fundo entre eles: Édouard ergue a chapa inteira, Henri aponta.
  "o vidro laminado." / "É o vidro que segura".
- T14 306-360 close final: ele apresenta a chapa de pé para a câmera e sorri. "o para-brisa até hoje."
