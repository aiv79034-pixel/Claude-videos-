"""Refinador automático (base de animação): corrige sozinho o que a conferência acusa, quadro a quadro, e grava no
próprio quadro o que mudou e por quê (lista "refino"). O autor não precisa apontar colisão por colisão.

Regras (uma volta por vez, até 6 voltas ou até nada visível sobrar):
  braço, antebraço ou mão atravessando o outro personagem
      - a mão que encosta de propósito (alcance num ombro, numa arma): fecha menos os dedos e sobe a palma 1 cm
      - braço com alcance: o alvo sai 2 cm + a profundidade na direção que tira o braço de dentro, e o braço
        contorna mais longe (raio +2 cm)
      - braço livre: ganha um alcance que leva a mão para fora, na mesma direção
  corpo (quadril, coluna, pescoço, cabeça, pernas) atravessando o outro
      - quem se mexe se afasta (o personagem marcado "fixo" não sai do lugar): profundidade + 1 cm, no chão
  braço ou mão dentro do próprio corpo
      - sem alcance: abre o braço 6° e leva 4° à frente; com alcance: o alvo sai do corpo
  junta fora da faixa anatômica: volta para o limite
  rasgo visível: não tem correção de pose (é o rig); fica no relatório
"""
from mathutils import Vector

import pose_quadro as PQ

CORPO = ("Hips", "Spine", "neck", "Head", "UpLeg", "Leg", "Foot", "Toe")
CONTATO = ("ombro_dir", "arma", "arma:punho", "arma:telha")


def pontuar(*rels):
    """Quanto de colisão visível sobra (para ficar com a melhor volta, não com a última)."""
    t = 0.0
    for rel in rels:
        for it in rel["itens"]:
            if it["tipo"] in ("atravessa", "proprio"):
                t += it.get("fundo", 0.0) * (it.get("n", 1) ** 0.5)
            elif it["tipo"] == "contato":
                t += 100.0 * it.get("folga", 0.0)      # a mão sair do que segura é o pior erro
    return t


def _lado(osso):
    if osso.startswith("Left"):
        return "E"
    if osso.startswith("Right"):
        return "D"
    return None


def _e_braco(osso):
    return any(k in osso for k in ("Arm", "Hand")) and "UpLeg" not in osso


def _e_corpo(osso):
    return not _e_braco(osso) and any(k in osso for k in CORPO)


def _registrar(chave, texto):
    chave.setdefault("refino", [])
    if texto not in chave["refino"]:
        chave["refino"].append(texto)


def corrigir(itens, chave, ator, F, L, fixo=False, outro_move=None):
    """Aplica as regras aos itens da conferência de `ator` (um Ator da blocagem) na `chave` dele.
    `outro_move`: (chave, ator) do outro personagem, quando este é fixo e é o outro que tem de se afastar.
    Devolve quantas correções fez."""
    n = 0
    chave.setdefault("alcance", {})
    feitos_corpo = False
    proprio_feito = set()
    for it in sorted(itens, key=lambda x: -x.get("fundo", 0)):
        tipo, osso = it["tipo"], it.get("osso", "")
        e = Vector(it.get("empurra", (0, 0, 1)))
        fundo = it.get("fundo", 0.0)
        if tipo == "atravessa" and _e_braco(osso) and fixo and outro_move is not None:
            # o braço do personagem fixo (que segura a arma) entra no outro: quem sai é o outro
            ch2, _ = outro_move
            d = -e
            d.z = 0
            if d.length > 1e-6:
                d.normalize()
                passo = fundo + 0.01
                fr, es = ch2.get("aproxima", [0.0, 0.0])
                ch2["aproxima"] = [round(fr + d.dot(F) * passo, 3), round(es + d.dot(L) * passo, 3)]
                _registrar(ch2, f"o braço do outro entrava nele ({osso}) -> afastado {passo * 100:.0f} cm")
                n += 1
            continue
        if tipo == "atravessa" and _e_braco(osso):
            lado = _lado(osso)
            al = chave["alcance"].get(lado)
            if al and al.get("alvo") in CONTATO and "Hand" not in osso:
                al["raio"] = round(al.get("raio", 0.075) + 0.02, 3)      # o alvo fica; só o braço contorna
                _registrar(chave, f"braço {lado}: entrava em {it['outro']} -> contorno mais largo (mão no alvo)")
            elif al and al.get("alvo") in CONTATO and "Hand" in osso:
                m = chave.setdefault("maos", {}).setdefault(lado, {})
                m["fecha"] = round(max(0.0, m.get("fecha", 0.0) - 0.12), 2)
                al["folga"] = round(al.get("folga", 0.0) + 0.01, 3)
                _registrar(chave, f"mão {lado}: dedos afundavam em {it['outro']} -> fecha {m['fecha']}, palma +1 cm")
            elif al:
                d = Vector(al.get("desvio", (0, 0, 0))) + e * (fundo + 0.02)
                al["desvio"] = [round(x, 3) for x in d]
                al["raio"] = round(al.get("raio", 0.075) + 0.02, 3)
                _registrar(chave, f"braço {lado}: entrava em {it['outro']} -> alvo desviado e contorno mais largo")
            else:
                p, _ = PQ.palma_mundo(ator.arm, lado)
                chave["alcance"][lado] = {"alvo": "livre", "ponto": [round(x, 3) for x in p + e * (fundo + 0.03)]}
                _registrar(chave, f"braço {lado}: entrava em {it['outro']} -> mão levada para fora")
            n += 1
        elif tipo == "atravessa" and _e_corpo(osso) and not feitos_corpo:
            if fixo and outro_move is not None:
                ch2, _ = outro_move
                d = -e
                alvo_ch = ch2
            elif not fixo:
                d = e
                alvo_ch = chave
            else:
                continue
            d.z = 0
            if d.length < 1e-6:
                continue
            d.normalize()
            passo = fundo + 0.01
            fr, es = alvo_ch.get("aproxima", [0.0, 0.0])
            alvo_ch["aproxima"] = [round(fr + d.dot(F) * passo, 3), round(es + d.dot(L) * passo, 3)]
            _registrar(alvo_ch, f"corpo encostava ({osso}, {fundo * 100:.0f} cm) -> afastado {passo * 100:.0f} cm")
            feitos_corpo = True
            n += 1
        elif tipo == "proprio":
            lado = _lado(osso)
            if lado is None or lado in proprio_feito:
                continue
            proprio_feito.add(lado)                                  # uma correção por braço por chamada
            al = chave["alcance"].get(lado)
            if al and al.get("alvo") in CONTATO:
                al["evitar_corpo"] = True                                # a mão fica; o cotovelo sai do corpo
                _registrar(chave, f"braço {lado}: entrava no próprio corpo -> cotovelo por fora (mão no alvo)")
            elif al:
                d = Vector(al.get("desvio", (0, 0, 0))) + e * (fundo + 0.02)
                al["desvio"] = [round(x, 3) for x in d]
                _registrar(chave, f"braço {lado}: entrava no próprio corpo -> alvo para fora")
            else:
                j = chave.setdefault("juntas", {})
                b = list(j.get(f"braco.{lado}", [0, 0, 0]))
                b[0] += 4
                b[1] += 6
                j[f"braco.{lado}"] = [round(x, 1) for x in b]
                _registrar(chave, f"braço {lado}: entrava no próprio corpo -> abre 6° e vai 4° à frente")
            n += 1
    # junta fora da faixa: volta para o limite
    j = chave.get("juntas", {})
    for nome, ang in list(j.items()):
        lim = PQ.LIMITES.get(PQ.tipo_de(nome))
        if not lim:
            continue
        novo = [min(max(a, lo), hi) for a, (lo, hi) in zip(ang, lim)]
        if novo != list(ang):
            j[nome] = novo
            _registrar(chave, f"{nome}: fora da faixa -> no limite")
            n += 1
    return n
