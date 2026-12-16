"""Peças comuns das cenas da base de animação: sala, luz, tinta, render e o Ator (personagem da base no plano).
Usado por cena_teste.py (e pelos próximos planos); blocagem_agarrar.py tem a própria cópia, mais antiga."""
import math
import os

import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

import conferir_quadro as CQ
import plano_policial as P
import pose_quadro as PQ
import rig_base as RB
import rosto

AQUI = os.path.dirname(os.path.abspath(__file__))
Z = Vector((0, 0, 1))
CARTEIRAS = [(-1.6, 5.0), (-2.6, 5.0), (-1.6, 6.6), (-2.6, 6.6), (-1.6, 8.2), (-2.6, 8.2),
             (1.9, 5.6), (2.8, 5.6), (1.9, 7.2), (2.8, 7.2), (1.9, 1.4), (2.8, 1.4), (1.9, 3.0), (2.8, 3.0)]


def osso_mundo(arm, nome, cauda=False):
    pb = arm.pose.bones[nome]
    return arm.matrix_world @ (pb.tail if cauda else pb.head)


def montar_cenario(cena, pct=50, carteiras=None):
    """Sala de aula com o sol entrando pelas janelas (a mesma dos planos do policial), câmera e render.
    `carteiras=[]` deixa a sala vazia (estúdio para testes com outros personagens)."""
    sol_dir = Vector((-0.80, 0.25, -0.50))
    sala = P.montar_sala(cena, fundo=10.0, carteiras=CARTEIRAS if carteiras is None else carteiras)
    col = bpy.data.collections.new("personagens")
    cena.collection.children.link(col)
    P.janelas_de_sol(cena, sol_dir, x_parede=3.3, y_ini=-4.0, comp=17.0,
                     vidracas=[(-1.0, 0.0, 0.6, 2.8), (1.0, 2.0, 0.6, 2.8), (4.6, 5.4, 0.6, 2.8), (6.4, 7.0, 0.6, 2.8)])
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy = 4.0
    sol.data.angle = math.radians(3.5)
    sol.rotation_euler = sol_dir.to_track_quat("-Z", "Y").to_euler()
    cena.collection.objects.link(sol)
    mundo = bpy.data.worlds.new("mundo")
    mundo.use_nodes = True
    mundo.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    cena.world = mundo
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cena.collection.objects.link(cam)
    cena.camera = cam
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 36
    cam.data.clip_start = 0.05
    r = cena.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, pct
    cena.view_settings.view_transform = "Standard"
    cena.eevee.taa_render_samples = 16
    r.image_settings.file_format = "PNG"
    r.use_freestyle = True
    return sala, col, cam


def tinta(cena, col, sala):
    P.tinta_por_colecao(cena, col, sala)


def por_camera(cam, pos, olha, lente):
    cam.location = pos
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (olha - pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lente


class Ator:
    """Personagem da base no plano: esqueleto, malha, rosto, conferência, trava do pé."""

    def __init__(self, cena, col, rig, nome, rosto_lado=None, rosto_nome=None, escala=(1, 1, 1), altura=None,
                 escala_maos=1.0, escala_cabeca=1.0, sombra=None):
        self.arm, self.malha, c = RB.carregar(cena, os.path.join(AQUI, rig))
        # sombra do traço do filme: os personagens do Levi (desenho com sombra suave) usam uma sombra mais clara
        sombra = sombra or ("#d2d5ea" if os.path.basename(rig).startswith("levi_") else None)
        if sombra:
            import kit_blender as _K
            for slot in self.malha.material_slots:
                for n in slot.material.node_tree.nodes:
                    if n.type == "VALTORGB":
                        n.color_ramp.elements[0].color = _K.lin(sombra)
        for o in list(c.objects):
            c.objects.unlink(o)
            col.objects.link(o)
        self.nome = nome
        self.malha["ator"] = nome
        s0 = self.arm.scale.x
        if altura:
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ev = self.malha.evaluated_get(dg)
            me = ev.to_mesh()
            zs = [(ev.matrix_world @ v.co).z for v in me.vertices]
            ev.to_mesh_clear()
            s0 *= altura / (max(zs) - min(zs))
        self.arm.scale = (s0 * escala[0], s0 * escala[1], s0 * escala[2])
        bpy.context.view_layer.update()
        nome_rosto = rosto_nome or os.path.splitext(os.path.basename(rig))[0]
        if rosto_lado is None and rosto.tem_camadas(nome_rosto):     # rostos novos: o quadro gravado pelo rosto_base
            import json
            rosto_lado = json.load(open(os.path.join(rosto.PASTA, f"{nome_rosto}_quadro.json")))["lado"]
        self.ctrl = rosto.instalar(self.malha, self.arm, nome_rosto, rosto_lado) if rosto_lado else None
        self.escala_maos, self.escala_cabeca = escala_maos, escala_cabeca
        self.conf = None
        self.plantado = None                      # trava do pé: (pé de apoio, ponto no chão)

    def colocar(self, quadril_xy, rumo):
        self.arm.rotation_mode = "QUATERNION"
        self.arm.rotation_quaternion = Quaternion(Z, rumo)
        bpy.context.view_layer.update()
        q0 = osso_mundo(self.arm, "Hips")
        self.arm.location.x += quadril_xy.x - q0.x
        self.arm.location.y += quadril_xy.y - q0.y
        bpy.context.view_layer.update()
        if self.conf is None:
            self.conf = CQ.Conferencia(self.arm, self.malha, self.nome)

    def aplicar(self, pose):
        PQ.aplicar(self.arm, {"juntas": pose.get("juntas", {}), "maos": pose.get("maos", {})})
        for lado in ("Left", "Right"):
            self.arm.pose.bones[lado + "Hand"].scale = (self.escala_maos,) * 3
        self.arm.pose.bones["Head"].scale = (self.escala_cabeca,) * 3
        bpy.context.view_layer.update()

    def ponto_do_pe(self, lado):
        L = "Left" if lado == "E" else "Right"
        return (osso_mundo(self.arm, L + "Foot") + osso_mundo(self.arm, L + "ToeBase")) / 2

    def travar_pe(self, passo):
        """Trava do pé: o pé de apoio fica no ponto do chão onde pisou; quem anda é a raiz.
        No quadro em que o apoio troca de pé, o pé antigo ainda segura o corpo nesse quadro (a raiz continua
        andando) e só depois o pé novo é plantado onde pousou — antes a raiz parava um quadro a cada passo."""
        if not passo:
            self.plantado = None
            return
        apoio = passo["apoio"]
        if self.plantado is not None:
            lado_ant, ponto_ant = self.plantado
            d = ponto_ant - self.ponto_do_pe(lado_ant)
            self.arm.location.x += d.x
            self.arm.location.y += d.y
            bpy.context.view_layer.update()
            if lado_ant == apoio:
                return
        self.plantado = (apoio, self.ponto_do_pe(apoio).copy())

    def aterrar(self, chao=0.0):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.malha.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        zmin = min((mw @ me.vertices[i].co).z for i, d in enumerate(self.conf.dom) if "Foot" in d or "Toe" in d)
        ev.to_mesh_clear()
        self.arm.location.z += chao - zmin
        bpy.context.view_layer.update()

    def rosto(self, r):
        if self.ctrl and r is not None:
            rosto.pose(self.ctrl, olhar=tuple(r.get("olhar", (0, 0))), piscar=r.get("piscar", 0.0),
                       boca=r.get("boca", 0.0), sobrancelha=r.get("sobrancelha", 0), palpebra=r.get("palpebra"))

    def ponto(self, nome, acima=0.0):
        return osso_mundo(self.arm, nome) + Z * acima

    def bvh(self):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.malha.evaluated_get(dg)
        me = ev.to_mesh()
        vs = [ev.matrix_world @ v.co for v in me.vertices]
        b = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons])
        ev.to_mesh_clear()
        return b
