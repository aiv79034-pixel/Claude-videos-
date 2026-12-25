# Prompt-padrão 3 — limpar um recorte de quadro (quando recriar a partir de um quadro de vídeo)

Só quando a entrada do Tripo é um quadro de vídeo (legenda, fundo cheio, gente atrás). Para elenco novo não precisa
(a folha já vem em fundo liso). Usado em 28/11 nos personagens da referência (estudo; não publicar).

**Modelo:** `nano_banana_2_1`, `resolution` "2k", `aspect_ratio` no formato do personagem (2:3, 4:5).
```text
Edit this frame from a hand-inked 2D cel animation. Keep the [personagem] exactly as drawn: same face, [cabelo],
[roupa com cores], the same pose [descrever], the same black ink lines and flat colors. Remove everything else: the
[legenda amarela], the [quem estiver atrás], the door, the walls, the floor and the light patches. Put him alone,
standing, on a plain flat light-gray background. Show his complete figure from the top of [cabeça] to [pés],
centered, nothing cropped. No text, no shadows on the background.
```
Sem limpar, o Tripo cola a legenda na textura e o fundo no modelo.
