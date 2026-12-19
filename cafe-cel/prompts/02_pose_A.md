# Prompt-padrão 2 — pose A de cada personagem (para o 3D e o rig)

**Modelo:** `seedream_5_5` em lote (`generate_image_batch`), `aspect_ratio` "3:4", `resolution` "2k", 2 pedidos por
personagem (escolher o de braços mais perto de 45° para baixo e dedos mais separados).

**Referências (nesta ordem):** 1) o recorte do personagem na folha de elenco (subir: `media_upload`); 2)
`06064b4b-b727-479f-bfc3-cf5795600c39` (pose A do menino, layout de pose); 3) `95aca35e-7bd7-492d-ab26-cf3fbd4c4157`
(`../../referencias/recortes/policial_apose_tinta.png`, pose A em tinta).

```text
Redraw the character from image 1 as a front-view character turnaround in a neutral A-pose, matching the pose
layout of images 2 and 3, in exactly the same flat 2D ink illustration style as image 1 (same thick clean outline,
flat colors, blush dots, stubble strokes). Same character: [a mesma descrição da folha de elenco]. Standing straight
facing the viewer, feet about shoulder width apart, both arms straight and angled down about 45 degrees away from
the body, symmetrical, hands well away from the body [saia: "from the skirt and the apron"; jaleco/casaco: "from the
coat and the hips"; "The coat sleeves follow the arms."], hands open and relaxed with the five fingers slightly
spread apart so every finger is separated, palms facing down. Holding nothing. Full body from the top of the head
to the soles of the shoes, centered, with margin. Plain light gray background, no text.
```
**Por quê cada pedaço:** braços longe do corpo = o rig automático não cola a mão na coxa (falhou com o policial em
28/11); dedos separados = a marcação automática das juntas (`marcar_maos.py`) acha as cinco pontas; "holding nothing"
= o Tripo não funde objeto na mão; fundo liso = o Tripo não cola fundo no modelo.
