# O kit: o código da animação cel 3D

Tudo roda no Blender por script, de dentro da pasta `blender/` do projeto:

```bash
blender --factory-startup -b -P <script>.py -- <argumentos>
```

`--factory-startup` abre o Blender sem extensões (mais rápido e sem surpresas). O Blender só solta o que imprime quando
termina: mande a saída para um arquivo de log e leia depois. Variáveis úteis:

| Variável | Para que serve |
|---|---|
| `BLENDER` | caminho do executável do Blender (o `novo_projeto.py` procura sozinho) |
| `DESENHO_BLENDER` | a pasta `blender/` do projeto, para as ferramentas acharem os personagens |
| `DESENHO_REFERENCIA` | a pasta com os quadros da SUA referência de estilo (para `medir_estilo.py` e `lado_a_lado.py`) |
| `DESENHO_FONTES` | a pasta de fontes do sistema (padrão: a do macOS; no Windows `C:\Windows\Fonts\`) |
| `SEM_REVISAO=1` | preparação rápida, sem a conferência longa (só para testar câmera e encenação) |
| `PONTOS="obj1,maos,cabecas,cotovelos"` + `PONTOS_TRECHO="a,b"` | grava na preparação os pontos reais (mãos, rosto, objetos) para medir sem renderizar |
| `SAIDA_RENDER=<pasta>` | renderiza em outra pasta (teste) sem tocar nos quadros do filme |

## Personagem: da pose A ao boneco animável
| Módulo | O que faz |
|---|---|
| `reduzir_glb.py` | reduz o GLB do serviço de 3D e gira de frente |
| `tripo_toon.py` | material toon: cor da textura x (branco na luz, sombra fria na sombra), sem brilho |
| `rig_base.py`, `retarget_hy.py` | rig próprio: corpo do rig automático + mãos de 5 dedos nas juntas marcadas |
| `projetar_desenho.py`, `parear_desenho.py` | projeta o desenho aprovado na textura (o 3D fica igual à folha; imprime o IoU) |
| `repesar_volume.py`, `pesos_volume.py` | pesos pelo volume (o braço não puxa o tronco), ossos de giro, casaco e saia soltos |
| `teste_amplitude.py`, `folha_amplitude.py` | as poses no limite e a medida de rasgo da malha (o `elenco_base.sh` chama os dois) |
| `textura_chapada.py` | usa a textura chapada (`base_anim/desenho/<nome>_chapada.png`) quando ela existe |
| `mao_nova.py` | troca a mão do 3D por uma mão de desenho presa aos ossos (dedos grossos, palma em seções) |
| `rosto_mapa.py`, `rosto_base.py`, `rosto_expressoes.py`, `rosto_camadas.py`, `rosto.py` | o rosto 2D sobre a cabeça 3D: a projeção de frente (UV "rosto"), as camadas (olhos, pupilas, pálpebras, sobrancelhas, bocas) e o controle por quadro |
| `rosto_ajustes.py` | ajustes que nasceram de revisões: faces de baixo do bigode com a projeção do rosto, glabela lisa num tom só, boca sem traço |
| `personagem.py` | `PG.Personagem(cena, col, "nome")`; os personagens vêm de `elenco.json` (`{"nome": ["base_anim/nome.blend", altura_m]}`) |
| `cena_base.py` | `Ator` (carrega o .blend), tinta (traço), câmera |
| `pelo_selecionar.py`, `pelo_branco.py`, `marcar_sem_traco.py` | escolher o pelo pelo desenho; faces sem traço por dentro (barba, cabelo) — cada personagem novo ganha a sua entrada em `marcar_sem_traco.REGRAS` |

## Movimento, mãos e objetos
| Módulo | O que faz |
|---|---|
| `movimento.py` | `MV.Cena(n)`, `cena.ator(p, xy, rumo)`; no ator: `chave(q, pose, dur, antecipa, mola, atraso)`, `andar_ate`, `virar`, `olhar(q, alvo, cruza, peito, tronco)`, `falar`, `camada(q, fn, ate)`, `sem_piscar`, `sem_vida`; `preparar`, `aplicar(quadros, q)` |
| `poses_prontas.py` | poses com alcance (`"alcance": {"E": {"local": [x, y, z], "normal_local": [...]}}`: +X é a esquerda do personagem, −Y a frente, Z a altura do chão); `resolver` faz o IK |
| `pose_quadro.py` | aplica a pose no esqueleto; `PEGADAS` por nome (relaxada, aberta, apoio, pinca, cilindro, punho, chama, aponta); `palma_mundo(arm, lado)` |
| `pegada.py` | mãos chapadas numa mesa (`chapar`, que procura a inclinação e a distância), `com_mao`, `registrar_ponto`, `palmas_local`, `congelar_mao`, `medir_pose`, `registrar_duas_pincas` |
| `molas.py`, `acoes.py`, `plano_movimento_base.py` | molas (balanço de cabelo/roupa), ações curtas prontas, trava do pé |
| `mola_exata.py` | (1.1) mola amortecida pela fórmula exata (mesmo resultado em qualquer fps), o `acompanhamento` (arrasto e passa-e-assenta só quando a junta acelera) e a `inercia` quíntica; `python3 mola_exata.py` roda o autoteste. O `movimento.py` usa os dois nos passes "acompanhamento" e "sem pulo" (`MV.ACOMPANHAMENTO`, `MV.SEM_PULO`, `MV.TRANSICAO`) |
| `medir_suavidade.py` | (1.1) régua de suavidade sem Blender: pulos, trancos, tremidas e solavanco por junta de um `quadros.json`; com dois arquivos, compara antes e depois |
| `objeto_glb.py` | (1.1) objeto de cena de fora do Blender (`.glb` do Sculta) no estilo da casa: chapado com borda dura ou vidro, pai na base (`references/objetos-com-sculta.md`) |
| `conferir_quadro.py`, `refinador.py`, `medir_pele.py` | atravessar outro / o próprio corpo, contato; correção de colisão |
| `objetos_testes.py`, `objetos_levi.py` | objetos de cena prontos (copo, picolé, saco, papéis, moedas, rolo de tecido...) e `texto` (letreiros) |

## Câmera, cenário e luz
| Módulo | O que faz |
|---|---|
| `camera_viva.py` | `CV.trilha(cams, a, b, [pos0, pos1], [olha0, olha1], lente, lente_fim)` e `CV.balanco` (câmera nunca morta) |
| `camera_plano.py` | `CP.Plano(...).tomada(...)`: avisa cabeça cortada, eixo, tamanho |
| `plano_policial.py`, `kit_blender.py` | `mat_chapado(nome, sombra, luz)` (dois tons pela luz), `caixa`, `plano`, `cilindro`, `tinta_por_colecao` (traço por coleção) |
| `cenario_testes.py` | molde de cenário (varanda, laboratório) já na paleta: um sol de borda dura, céu, vidro aceso |
| `cenario_alfaiataria.py` | exemplo de sala com janela, porta e o sol entrando só pelos vãos |

## A cena inteira, a conferência e a montagem
| Módulo | O que faz |
|---|---|
| `opus_linha.py` (exemplo) | **molde** da linha do tempo: grupos (cenas), tomadas, legendas, sons, chicote, desfoque, feixes |
| `opus_filme.py` (exemplo) | **molde** do motor: `preparar` (movimento + câmera + conferência + medidas), `render a:b`, `mascara`, `luz` |
| `testes_linha.py`, `testes_filme.py` | o molde antigo, mais simples (testes de 10 s); o `opus_filme.py` importa peças dele |
| `revisar_animacao.py`, `folhas_revisao.py`, `folha_cega_filme.py` | conferência automática (`revisao.json`, folhas por tomada, quadros piores) e folhas da leitura cega |
| `testes_montar.py`, `opus_montar.py` (exemplo) | a montagem: desfoque por máscara, brilho, grão, feixes, legenda amarela com sombra dura, som sintetizado (`som.py`) |
| `levi_linha.py`, `levi_montar.py`, `matarazzo_bl.py`, `levi_piloto_*` | exemplos de um filme completo (dependências dos moldes; leia como exemplo) |

## Ferramentas (`ferramentas/`)
| Ferramenta | O que faz |
|---|---|
| `projetar.py` | onde um ponto do mundo cai no quadro 9:16 (borda, faixa da legenda) |
| `conferir_camera.py` | confere pela projeção, antes do render, se cada conjunto de pontos fica dentro/fora/acima |
| `buscar_camera.py` | procura a câmera que cumpre as margens |
| `rosto_ang.py` | o rosto contra a lente, quadro a quadro: "encarando a lente" e "> 20° abaixo da linha" (sem nome de ator, usa o primeiro do `pontos.json`) |
| `medir_estilo.py`, `lado_a_lado.py` | números de cor, luz e traço contra a SUA referência; folha nosso x referência |
| `chapar_textura.py`, `mascara_uv.py` | textura chapada (pele lisa, rubor) e correção de uma região (nuca escura) |
| `marcar_maos.py`, `recortar_elenco.py`, `elenco_*.sh` | juntas dos dedos, recortes da folha de elenco, o elenco em lote |
| `bancada_maos.py` | a mão de um personagem em cada pegada pronta, de frente e de lado, com traço (conferir antes da cena) |
| `folha_cega.py` | as folhas da leitura cega: 1 quadro a cada N, 540 px, sem legenda, numerados, em duas folhas |
| `previa_cenario.py`, `render_cena.sh`, `render_testes.sh` | prévia do cenário; render em pedaços paralelos com máscaras e montagem |

## Os comandos de uma cena
```bash
cd <projeto>/blender
# teste rápido de câmera e encenação (sem a conferência longa)
SEM_REVISAO=1 blender --factory-startup -b -P meu_filme.py -- <grupo> preparar 40
# preparação de verdade, com os pontos para medir
PONTOS="maos,cabecas,cotovelos" PONTOS_TRECHO="0,<N>" blender --factory-startup -b -P meu_filme.py -- <grupo> preparar 50
# medir antes de olhar
python3 ../ferramentas/rosto_ang.py render_tripo/opus/<grupo> <ator>
python3 ../ferramentas/conferir_camera.py render_tripo/opus/<grupo> "<ator>:mao.D:dentro:0.08:a-b"
# render a 50% (prévia) e só alguns quadros num teste
blender --factory-startup -b -P meu_filme.py -- <grupo> render 0:<N> 50
SAIDA_RENDER=/tmp/teste blender --factory-startup -b -P meu_filme.py -- <grupo> render 120,150,180 50
```
O `meu_filme.py` nasce de uma cópia do `opus_filme.py` do exemplo (veja `references/molde-do-filme.md`).

## Limites conhecidos
- As fontes da legenda e dos letreiros vêm do sistema (`DESENHO_FONTES`).
- O traço (Freestyle) é proporcional à porcentagem do render: confira sempre na escala final.
- Os moldes vieram de um projeto real e ainda citam os personagens dele; troque os nomes pelos seus em `elenco.json` e no
  roteiro.
