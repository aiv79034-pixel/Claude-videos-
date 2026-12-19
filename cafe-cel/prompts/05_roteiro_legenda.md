# Molde 5 — roteiro, narração e legenda

1. **História verdadeira, checada antes de escrever** (subagente de checagem; ficha em `testes/fatos.md`): só entra na
   narração o que está CONFIRMADO; relato do próprio personagem vai com "contava que"; marca registrada fica fora.
2. **Ordem cronológica** (o autor reprovou flashback), começo-meio-fim, a premissa nos primeiros segundos, o nome dito
   antes de reencontro.
3. **~3,5 palavras por segundo com respiro** (10 s → ~20-22 palavras; 60 s → ~200).
4. **Narrador** em voz off (do autor) ou só legenda. Nunca TTS.
5. **Legenda no estilo da referência:** pedaços de 2 a 4 palavras, ~1 s cada, trocando no ritmo da fala, amarela e
   grossa a ~79% da altura (`blender/testes_montar.py`); a ação e o rosto acima de 74%.
6. **Cada oração vira plano:** sujeito, expressão, ação do corpo, movimento de câmera (prompt original, item 5). Se
   não dá para imaginar alguém fazendo a frase, reescrever.
7. **Planos:** ~1,5-2,3 s; uma ação simples por plano; no máximo 2 personagens; nada de objeto pequeno passando de
   mão em mão; nenhuma tela virada para a câmera; câmera sempre andando; regra dos 180°.
