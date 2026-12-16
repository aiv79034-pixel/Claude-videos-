# Prompt-padrão 1 — folha do elenco no estilo da referência

**Quando:** história nova (elenco novo a cada história; nunca gente viva; nunca personagem da referência ou de outro
canal). Uma folha só com todos os personagens (o estilo fica igual entre eles).

**Modelo e parâmetros (Higgsfield):** `seedream_5_5`, `aspect_ratio` "16:9" (até 4 personagens) ou "21:9" (5-6),
`resolution` "2k", `count` 2 (escolher a melhor), `use_unlim` false. Custo baixo (poucos créditos).

**Referências de ESTILO (sempre os recortes da referência, nunca o nosso resultado):** `medias` com
`role: "image_references"`:
| media_id (Higgsfield) | arquivo local | o que é |
|---|---|---|
| `2c44cefe-4018-4ad0-97d0-8a9a9fe31df4` | `../../referencias/recortes/menino_frente.png` | o menino da referência, limpo, de frente |
| `b4262790-1860-47d8-8d44-972644a4b67c` | `../../referencias/recortes/policial_frente.png` | o policial da referência, limpo |
| `636eb4b4-d44a-40f6-bd0b-362f2f56e514` | `../../referencias/recortes/diretor_frente.png` | o diretor da referência, limpo |
Se um id não valer mais, subir de novo o arquivo local (`media_upload` → PUT → `media_confirm`).

**Prompt (inglês; preencher os colchetes; sem marca real, sem "Disney"/"Pixar"):**
```text
Character lineup sheet: [N] new characters standing side by side on the same ground line, full body head to toe,
front view, relaxed natural standing pose, hands visible, arms slightly away from the body, plain light gray
background, no text. Exactly the same 2D illustration style as the reference images: thick clean dark outline,
thin tapered inner lines only on folds, flat colors with almost no shading, pink skin with small orange-red blush
dots on cheeks and nose, stubble drawn as short strokes, small eyes with heavy upper eyelids, chunky simplified
anatomical masses, big expressive hands, desaturated colors. Oversized, slightly uneven heads with the small
features crowded toward the middle of the face. From left to right: (1) [idade, época, corpo, rosto, cabelo, UM
traço de memória, roupa com cores]; (2) [...]; ... All [N] clearly different in silhouette, height and color.
```
**Como escrever cada personagem:** silhueta diferente de todos (altura, largura, forma), um traço de memória
(orelhas de abano, nariz que entra antes no quadro, coque alto, óculos grossos), roupa da época com UMA cor de
acento por personagem, e as cores pensadas para o ambiente azul da régua (acentos quentes ou verdes, pouco marrom).

**Exemplos que funcionaram:** Levi (seis, 29/11, aprovado pelo autor) e os testes (quatro, 04/12):
`../../testes/elenco/folha_elenco_a.png`. Depois: recortar cada um (`../../testes/elenco/corte_*.png`, recorte
automático pelo fundo cinza: ver `../workflow.md`, passo 2).
