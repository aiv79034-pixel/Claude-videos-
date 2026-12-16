"""Acha a câmera de um plano 9:16 pela conta (a mesma do projetar.py), em vez de tentativa e render: varre posições,
miras e lentes e devolve as melhores para o que tem de aparecer, ficar fora da faixa da legenda e ler grande.
Regra 302 do catálogo (r19: pessoa e objeto lado a lado; de 1,85 m a cena ficou pequena).

    python3 buscar_camera.py config.json [quantas]

config.json:
{
  "x": [-1.8, -0.6, 0.05], "y": [2.5, 3.3, 0.05], "z": [1.3, 1.9, 0.05],     # faixas da posição (início, fim, passo)
  "olha": [[-0.40, 3.90, 1.00], [-0.34, 3.90, 1.08]],                       # miras candidatas
  "lentes": [24, 27, 30, 33],
  "dentro": {"cabeca": [[-0.70, 4.25, 1.52], [-0.50, 4.25, 1.52], [-0.60, 4.25, 1.75]], "etiqueta": [...]},
  "margem": {"cabeca": 0.06, "etiqueta": 0.05},                            # fração da borda (padrão 0,04)
  "acima_da_legenda": [[-0.70, 3.91, 0.931], [-0.50, 3.91, 0.931]],         # até 58% da altura (padrão)
  "ler": {"etiqueta": [[-0.238, 3.859, 1.065], [-0.034, 3.587, 1.065]], "cabeca": [[-0.70, 4.25, 1.52], [-0.50, 4.25, 1.52]]},
  "peso_ler": {"etiqueta": 1.0, "cabeca": 0.5},                              # quanto cada largura conta na nota
  # (regra 345) chaves opcionais para insertos com gente perto:
  "fora": {"mao_direita": [[-0.42, 4.30, 1.00], [-0.34, 4.36, 0.85]]},      # pontos FORA do quadro...
  "margem_fora": {"mao_direita": 0.08},                                     # ...com esta folga além da borda
  "esferas_fora": [[[-0.10, 4.36, 1.60], 0.11, 3]],                         # [centro, raio m, folga em graus]: cabeça
  "paredes": {"alvo": [-0.18, 3.98, 0.95], "altura": 0.075, "folga_x": 0.034, "folga_y": 0.076},
                                    # sombra da parede interna (altura/tan do ângulo) menor que a folga até o objeto
                                    # em X (divisórias) e em Y (paredes da frente/fundo)
  "plano_anterior": [[0.24, 4.80, 1.76], [-0.05, 4.05, 1.25]], "angulo_min": 30   # pos e mira do plano antes
}
Saída: nota, larguras (fração da largura do quadro) e a posição, a mira e a lente; cole na `camera_viva.trilha`.
"""
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from projetar import proj  # noqa: E402


def faixa(a, b, passo):
    n = int(round((b - a) / passo))
    return [round(a + i * passo, 4) for i in range(n + 1)]


def _fora_ok(cfg, pos, olha, L):
    """(regra 345) Pontos fora do quadro com folga, esferas (cabeça) fora pelo raio angular, a sombra das paredes
    internas de uma caixa/gaveta menor que a folga até o objeto revelado e o ângulo mínimo com o plano anterior."""
    import math
    for nome, pts in cfg.get("fora", {}).items():
        m = cfg.get("margem_fora", {}).get(nome, 0.05)
        for p in pts:
            u, v = proj(p, pos, olha, L)
            if -m <= u <= 1 + m and -m <= v <= 1 + m:
                return False
    if cfg.get("esferas_fora"):
        th = math.atan(18.0 * 9 / 16 / L)
        tv = math.atan(18.0 / L)
        for c, r, folga in cfg["esferas_fora"]:
            u, v = proj(c, pos, olha, L)
            d = math.dist(pos, c)
            ar = math.degrees(math.asin(min(1.0, r / d)))
            eu = math.degrees(math.atan(abs(u - 0.5) * 2 * math.tan(th))) - math.degrees(th)
            ev = math.degrees(math.atan(abs(v - 0.5) * 2 * math.tan(tv))) - math.degrees(tv)
            if max(eu, ev) < ar + folga:
                return False
    pa = cfg.get("paredes")
    if pa:
        a = pa["alvo"]
        dx, dy, dz = a[0] - pos[0], a[1] - pos[1], a[2] - pos[2]
        hor = math.hypot(dx, dy)
        if dz >= 0:
            return False
        sombra = pa["altura"] * hor / -dz
        if sombra * abs(dx) / max(hor, 1e-6) > pa.get("folga_x", 9) or sombra * abs(dy) / max(hor, 1e-6) > pa.get("folga_y", 9):
            return False
    if cfg.get("plano_anterior"):
        p0, o0 = cfg["plano_anterior"]
        da = [o0[i] - p0[i] for i in range(3)]
        db = [olha[i] - pos[i] for i in range(3)]
        cosang = sum(x * y for x, y in zip(da, db)) / math.sqrt(sum(x * x for x in da)) / math.sqrt(sum(x * x for x in db))
        if math.degrees(math.acos(max(-1.0, min(1.0, cosang)))) < cfg.get("angulo_min", 30):
            return False
    return True


def buscar(cfg, quantas=12):
    teto = cfg.get("teto_legenda", 0.74)   # (plugin) a faixa da legenda amarela começa a 74%
    margem = cfg.get("margem", {})
    pesos = cfg.get("peso_ler", {})
    melhores = []
    for x, y, z in itertools.product(faixa(*cfg["x"]), faixa(*cfg["y"]), faixa(*cfg["z"])):
        pos = (x, y, z)
        for olha in cfg["olha"]:
            for L in cfg["lentes"]:
                try:
                    ok = True
                    for nome, pts in cfg.get("dentro", {}).items():
                        m = margem.get(nome, 0.04)
                        for p in pts:
                            u, v = proj(p, pos, olha, L)
                            if not (m <= u <= 1 - m and m <= v <= 1 - m):
                                ok = False
                                break
                        if not ok:
                            break
                    if not ok:
                        continue
                    if any(proj(p, pos, olha, L)[1] > teto for p in cfg.get("acima_da_legenda", [])):
                        continue
                    if not _fora_ok(cfg, pos, olha, L):
                        continue
                    larg = {}
                    for nome, (p1, p2) in cfg.get("ler", {}).items():
                        a, b = proj(p1, pos, olha, L), proj(p2, pos, olha, L)
                        larg[nome] = abs(a[0] - b[0])
                except ZeroDivisionError:
                    continue
                nota = sum(pesos.get(k, 1.0) * v for k, v in larg.items())
                melhores.append((nota, larg, pos, tuple(olha), L))
    melhores.sort(key=lambda m: -m[0])
    return melhores[:quantas]


def main():
    cfg = json.load(open(sys.argv[1]))
    quantas = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    for nota, larg, pos, olha, L in buscar(cfg, quantas):
        ls = " ".join(f"{k} {v * 100:.0f}%" for k, v in larg.items())
        print(f"nota {nota:.3f} | {ls} | pos {pos} olha {olha} {L} mm")


if __name__ == "__main__":
    main()
