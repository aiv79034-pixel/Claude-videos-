"""Régua de suavidade do movimento: lê o quadros.json de uma cena preparada (movimento.Cena.preparar) e mede, por
personagem e por junta, o que a revisão chama de "pulo", "tranco" e "tremida". Roda com python3 puro (sem Blender).

    python3 medir_suavidade.py render_tripo/opus/opus_teste/quadros.json
    python3 medir_suavidade.py antes/quadros.json depois/quadros.json      # compara duas versões
    python3 medir_suavidade.py quadros.json --json medidas.json              # grava as medidas

O que mede (graus por quadro, 24 q/s; cada eixo de cada junta é uma série):
  - pulo: o mesmo critério da conferência automática (revisar_animacao.py, categoria pulo_junta): aceleração
    > 9°/q² com a junta andando > 60% da velocidade máxima dela (movimento.VEL_MAX);
  - tranco: aceleração > 5°/q² em qualquer velocidade (a junta muda de ritmo de repente);
  - tremida: a velocidade troca de sinal três vezes em 6 quadros com amplitude > 0,4° (vai-e-volta);
  - solavanco: a média da terceira diferença (jerk). Movimento liso tem solavanco baixo; o número só vale para
    comparar duas versões da mesma cena.
Junta em contato (lado em `contato` no quadro) entra na contagem, mas aparece separada: tranco num contato pode ser
de propósito (a mão que bate no objeto para de uma vez).
"""
import json
import sys

VEL_MAX = {"quadril": 6, "coluna1": 6, "coluna2": 6, "peito": 7, "pescoco": 10, "cabeca": 12, "clavicula": 6,
           "braco": 18, "antebraco": 22, "mao": 24, "coxa": 16, "canela": 22, "pe": 18, "dedo_pe": 10,
           "dedo": 26, "polegar": 26}
PULO_ACEL, PULO_VEL, TRANCO_ACEL, TREMIDA_AMPL = 9.0, 0.6, 5.0, 0.4


def tipo_de(nome):
    """O mesmo que pose_quadro.tipo_de, sem importar o Blender."""
    base = nome.split(".")[0]
    if base in VEL_MAX:
        return base
    if base.startswith("polegar"):
        return "polegar"
    if base.startswith(("indicador", "medio", "anelar", "minimo")):
        return "dedo"
    return base.rstrip("0123456789")


def _lado(nome):
    return nome[-1] if nome[-2:] in (".E", ".D") else None


def medir(quadros):
    """{ator: {"pulos": [...], "trancos": n, "trancos_contato": n, "tremidas": n, "solavanco": x, "por_tipo": {}}}"""
    out = {}
    for ator, fr in quadros.items():
        n = len(fr)
        nomes = sorted(set().union(*[set(f["juntas"]) for f in fr]))
        pulos, trancos, trancos_c, tremidas, jerk_soma, jerk_n = [], 0, 0, 0, 0.0, 0
        por_tipo = {}
        for nome in nomes:
            t = tipo_de(nome)
            lado = _lado(nome)
            serie = [f["juntas"].get(nome, [0, 0, 0]) for f in fr]
            pt = por_tipo.setdefault(t, {"trancos": 0, "pulos": 0, "solavanco": 0.0, "n": 0})
            for e in range(3):
                s = [v[e] for v in serie]
                for q in range(1, n - 1):
                    d1, d2 = s[q] - s[q - 1], s[q + 1] - s[q]
                    acel = d2 - d1
                    contato = lado is not None and lado in (fr[q].get("contato") or [])
                    if abs(acel) > PULO_ACEL and abs(d2) > PULO_VEL * VEL_MAX.get(t, 14):
                        pulos.append({"q": q, "junta": nome, "eixo": "xyz"[e], "acel": round(acel, 1),
                                      "contato": contato})
                        pt["pulos"] += 1
                    if abs(acel) > TRANCO_ACEL:
                        if contato:
                            trancos_c += 1
                        else:
                            trancos += 1
                            pt["trancos"] += 1
                for q in range(2, n - 1):
                    j = (s[q + 1] - 3 * s[q] + 3 * s[q - 1] - s[q - 2])
                    jerk_soma += abs(j)
                    jerk_n += 1
                    pt["solavanco"] += abs(j)
                    pt["n"] += 1
                for q in range(6, n):
                    jan = [s[i] - s[i - 1] for i in range(q - 5, q + 1)]
                    trocas = sum(1 for a, b in zip(jan, jan[1:]) if a * b < 0 and max(abs(a), abs(b)) > TREMIDA_AMPL)
                    if trocas >= 3:
                        tremidas += 1
        for pt in por_tipo.values():
            pt["solavanco"] = round(pt["solavanco"] / max(pt["n"], 1), 4)
            del pt["n"]
        out[ator] = {"pulos": pulos, "trancos": trancos, "trancos_contato": trancos_c, "tremidas": tremidas,
                     "solavanco": round(jerk_soma / max(jerk_n, 1), 4), "por_tipo": por_tipo}
    return out


def _resumo(m):
    return (f"pulos {len(m['pulos']):3d} | trancos {m['trancos']:4d} (+{m['trancos_contato']} em contato) | "
            f"tremidas {m['tremidas']:4d} | solavanco {m['solavanco']:.4f}")


def main(args):
    grava = None
    if "--json" in args:
        i = args.index("--json")
        grava = args[i + 1]
        args = args[:i] + args[i + 2:]
    medidas = [medir(json.load(open(p))) for p in args]
    if len(medidas) == 1:
        for ator, m in medidas[0].items():
            print(f"{ator:16s} {_resumo(m)}")
            for p in m["pulos"][:12]:
                print(f"    pulo q{p['q']:03d} {p['junta']}.{p['eixo']} {p['acel']:+.1f}°/q²"
                      + (" (contato)" if p["contato"] else ""))
    else:
        a, b = medidas[0], medidas[1]
        for ator in a:
            if ator not in b:
                continue
            print(f"{ator}")
            print(f"  antes  {_resumo(a[ator])}")
            print(f"  depois {_resumo(b[ator])}")
            for t in sorted(set(a[ator]["por_tipo"]) | set(b[ator]["por_tipo"])):
                pa, pb = a[ator]["por_tipo"].get(t, {}), b[ator]["por_tipo"].get(t, {})
                if pa.get("trancos", 0) or pb.get("trancos", 0) or pa.get("pulos", 0) or pb.get("pulos", 0):
                    print(f"    {t:10s} trancos {pa.get('trancos', 0):3d} -> {pb.get('trancos', 0):3d}   "
                          f"pulos {pa.get('pulos', 0):2d} -> {pb.get('pulos', 0):2d}   "
                          f"solavanco {pa.get('solavanco', 0):.4f} -> {pb.get('solavanco', 0):.4f}")
    if grava:
        json.dump(medidas if len(medidas) > 1 else medidas[0], open(grava, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:])
