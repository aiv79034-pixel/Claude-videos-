# Passo-padrão 4 — do desenho em pose A ao personagem pronto para animar

| Etapa | Ferramenta | Parâmetros | Custo | Tempo |
|---|---|---|---|---|
| 3D | Higgsfield `generate_3d`, `tripo_h3_1_image_to_3d` | `medias` = o job da pose A (role image_references), `texture` true, `pbr` false, `texture_quality` "detailed", `geometry_quality` "detailed" | 18 créditos | ~3 min |
| baixar e reduzir | `bash ../ferramentas/elenco_tripo.sh <nome> <url_glb>` | 60 mil faces, gira −90°, prévia toon | — | ~1 min |
| rig automático | `media_upload` do `<nome>_leve.glb` (PUT + `media_confirm` type file) e `generate_3d` `3d_rigging` com `model_url` = a url do upload, `height_meters` (altura do personagem), `enable_animation` false | ~8 créditos | ~2 min |
| mãos | `bash ../ferramentas/elenco_maos.sh <nome> <url_rig> [saia]` | vistas das mãos só na fatia de ±8 cm (`MAO_FATIA`) + `marcar_maos.py` (juntas automáticas) | — | ~1 min |
| conferir mãos | OLHAR `blender/base_anim/<nome>_maos_conferir.png`; corrigir à mão no JSON o que sair fora do dedo (manga larga engana o punho) | — | — | — |
| rig próprio + desenho na textura + pesos + amplitude | `bash ../ferramentas/elenco_base.sh <nome> <apose.png>` (config de pesos em `blender/base_anim/volume/<nome>.json`: `{"cirurgia": false}`; saia longa: `{"saia": {"barra": 0.07, "perna_barra": 0.40, "perna_cintura": 0.12, "perfil": "quadratico"}}`; jaleco/sobrecasaca: `{"casaco": {"barra": 0.30, ...}}`) | — | ~5 min |
| conferir juntas | OLHAR `blender/render_tripo/amplitude_<nome>/folha_amplitude.png` (rasgo vermelho só nas poses extremas que a cena não usa) | — | — | — |
| cabeça | conferir o osso `Head` (o rig automático errou o da mãe do picolé: deitado e com 4 cm, por causa do coque); se errado, endireitar na pose de descanso (os pesos continuam valendo) | — | — | — |
| rosto | `blender -b -P rosto_base.py -- <nome> [lado]` → marcar olhos, sobrancelhas, boca e pele em `rosto_expressoes.MARCAS` (pixels da cara de frente de 1024) → `python3 rosto_expressoes.py <nome>`; OLHAR `rosto/<nome>_conferir.png` | — | — | ~2 min |
| entrar no elenco | `personagem.ELENCO["<nome>"] = ("base_anim/<nome>.blend", altura)` | — | — | — |

Total por personagem: ~26 créditos e ~15 min de máquina (4 em paralelo).
