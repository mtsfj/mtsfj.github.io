"""The tall dark building over and around the ramen shop, on the street's right side, as a complete 3D building.

    blender -b --factory-startup -P tools/world/tower_right.py -- [--render DIR] [--only front,close,...] [--no-glb]
        builds it, writes assets/world_parts/tower_right.glb; with --render: DIR/front.png (the painting's camera),
        compare.png (its crop beside the painting's), close.png, back.png and orbit.mp4

build(collection) makes two joined houses standing on X = 4.62 m:
- the tower (depth 8.27 .. 10.46 m): the corner loggia with its glazed wall and railing, the lived-in room behind it, the
  end wall with its two windows, the roof garden (pruned red tree, pine, azalea, planters, parasol, lantern, terrace) and
  a stair hut; under it the ramen shop's bay is left open (X 4.62 .. 7.2, depth 7.83 .. 10.68, up to 4.05 m), its kitchen
  yard behind; what of its ground storey stands where the arcade's rear wing does (X 6.4 .. 10.7, up to 4.3 m) is in
  objects of its own, tower_ground_* (tower_right_ground_* in the glb): hide them when the arcade is there;
- the narrow planked house (10.46 .. 12.50 m): the lit entrance, two storeys of recessed windows, a single-pitch standing
  seam roof; its rooms;
- and what the painting does not show: the back (steel stair, laundry balcony, meters, gas bottles, pipes), the far side.

Axes: x right, y ahead (the depth), z up, in metres, the eye at (0, 0, 1.41); the painting's camera is
tools/zombie_sol.py's model B. Every place on the painted side is a picture point put back on its plane. The upper
storeys are painted small (1.5 m a floor): they are built so, their furniture and garden at that scale (S).
Colours are typed from the painting's own tones; every texture is procedural.
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit                                            # noqa: E402 (the street's camera, dusk and proofs)

ROOT = os.path.dirname(os.path.dirname(HERE))
PX, VX, VY, EYE = 959.5, 700.0, 615.0, 1.41
XR = 4.62                       # the fronts' plane
XB, XBC = 11.0, 10.4            # the backs: the tower's, the narrow house's
DN, DM, DF = 8.273, 10.455, 12.50   # the near end wall, the joint of the two houses, the far wall
G = 0.15                        # the sidewalk
BAY_Z, BAY_X, BAY_D = 4.05, 7.2, (7.83, 10.70)
ZS, ZL = 4.35, 4.449            # the loggia's slab: its underside, its top
ZH, ZC = 5.945, 5.975           # the loggia's window head, its ceiling
ZR = 6.33                       # the coping's top
ROOM_Z = 6.27                   # the living room's ceiling
DECK = 6.36                     # the terrace
S = 0.46                        # the upper storeys' scale
SLOPE = (VY - 66.6) / PX        # the narrow house's roof: its plane runs through the eye, so its top is a level line


def dcol(c, x=XR):
    return PX * x / (c - VX)


def hrow(r, d):
    return EYE + (VY - r) * d / PX


def xcol(c, d):
    return (c - VX) * d / PX


# =====================================================================================================================
# materials: (colour, roughness, metallic, kind, options); the node graphs are procedural (grain along each piece's own
# length, streaks, dirt in the corners, worn edges)
def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


MATS = {
    # the walls
    'boards':     ('34504e', 0.72, 0.0, 'wood', dict(grime=0.45, wear='4c7c97')),
    'boards_c':   ('34485e', 0.72, 0.0, 'wood', dict(grime=0.45, wear='5a86b0')),
    'oldwood':    ('4c5054', 0.8, 0.0, 'wood', dict(grime=0.6, wear='938a7c')),
    'boards_k':   ('063434', 0.7, 0.0, 'wood', dict(grime=0.4, wear='33474e')),
    'panel':      ('343f3e', 0.72, 0.0, 'plaster', dict(grime=0.5, wear='3f5668')),
    'panel_n':    ('2c343a', 0.78, 0.0, 'plaster', dict(grime=0.3, wear='3f5668')),
    'lap':        ('33474c', 0.78, 0.0, 'wood', dict(grime=0.55, wear='5f8a9a')),
    'soffit_n':   ('10171a', 0.9, 0.0, 'wood', dict(grime=0.2)),
    'rail_b':     ('77757e', 0.5, 0.3, 'plaster', dict(grime=0.9, wear='7a4630')),
    'backing':    ('141a26', 0.9, 0.0, 'plaster', dict(grime=0.2)),
    'concrete':   ('5d6370', 0.85, 0.0, 'plaster', dict(grime=0.6, wear='9298a4')),
    'concrete_d': ('323f42', 0.85, 0.0, 'plaster', dict(grime=0.6, wear='6f7c8c')),
    'trim':       ('48566a', 0.55, 0.0, 'metal', dict(grime=0.7, wear='86b0d4')),
    'coping':     ('303d4d', 0.5, 0.0, 'metal', dict(grime=0.6, wear='6c8498')),
    'roofmetal':  ('3a4a63', 0.38, 0.6, 'metal', dict(grime=0.75, wear='8093b0')),
    'shopwood':   ('2a3440', 0.75, 0.0, 'wood', dict(grime=0.3, wear='4c5866')),
    'soffit':     ('4a3a2c', 0.6, 0.0, 'wood', dict(grime=0.3, wear='7a6248')),
    # joinery and metal
    'frame':      ('20222e', 0.4, 0.4, 'metal', dict(grime=0.2, wear='6a6f86')),
    'alu':        ('5a6c80', 0.35, 0.7, 'metal', dict(grime=0.25, wear='a3b3c6')),
    'rail':       ('a69fae', 0.38, 0.35, 'metal', dict(grime=0.6, wear='7a5a4c')),
    'steel':      ('6c7484', 0.4, 0.8, 'metal', dict(grime=0.4, wear='aab2c2')),
    'rust':       ('7a5140', 0.7, 0.4, 'metal', dict(grime=0.6, wear='b98a6a')),
    'accream':    ('8c8570', 0.55, 0.0, 'plaster', dict(grime=0.95, wear='8a5a40')),
    'acgrey':     ('6e747c', 0.5, 0.0, 'plaster', dict(grime=0.9, wear='a0a6ae')),
    'pvc':        ('71757c', 0.5, 0.0, 'plaster', dict(grime=0.9, wear='b4bac8')),
    'black':      ('15161c', 0.5, 0.2, 'metal', dict(grime=0.1, wear='50535e')),
    'tilefloor':  ('8c8678', 0.55, 0.0, 'plaster', dict(grime=0.0)),
    'jamb':       ('8a7c66', 0.7, 0.0, 'plaster', dict(grime=0.5)),
    'doorleaf':   ('12241f', 0.45, 0.0, 'metal', dict(grime=0.3, wear='71808c')),
    'reveal':     ('8a5a34', 0.6, 0.0, 'wood', dict(grime=0.2, wear='b98450', selfl=0.03)),
    'woodframe':  ('b0601e', 0.5, 0.0, 'wood', dict(grime=0.1, wear='d99a58', selfl=0.16)),
    'nail':       ('2c3a40', 0.6, 0.3, 'plain', dict(grime=0.0)),
    'acwhite':    ('a9adb8', 0.45, 0.1, 'plaster', dict(grime=0.9, wear='d5d8e0')),
    # the rooms
    'plaster_in': ('c8a468', 0.9, 0.0, 'plaster', dict(grime=0.1)),
    'plaster_or': ('d09a5c', 0.9, 0.0, 'plaster', dict(grime=0.1)),
    'plaster_hl': ('ecd8b4', 0.9, 0.0, 'plaster', dict(grime=0.0)),
    'plaster_sg': ('a8b494', 0.9, 0.0, 'plaster', dict(grime=0.0)),
    'plaster_bl': ('b4c2c6', 0.9, 0.0, 'plaster', dict(grime=0.0)),
    'plaster_pk': ('e0b892', 0.9, 0.0, 'plaster', dict(grime=0.0)),
    'amber':      ('c29258', 0.9, 0.0, 'plaster', dict(grime=0.0)),
    'cupb':       ('b0926a', 0.6, 0.0, 'plain', dict(grime=0.05)),
    'lantern':    ('5c5440', 0.8, 0.0, 'plain', dict(grime=0.2)),
    'floor':      ('8a5a34', 0.45, 0.0, 'wood', dict(grime=0.15, wear='b98050')),
    'redwood':    ('8a3c2a', 0.4, 0.0, 'wood', dict(grime=0.15, wear='9a5a40')),
    'wood':       ('9a6636', 0.5, 0.0, 'wood', dict(grime=0.15, wear='d09a5c')),
    'darkwood':   ('4a2d1c', 0.5, 0.0, 'wood', dict(grime=0.2, wear='8a5c3a')),
    'orange':     ('b8683a', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'cloth_red':  ('84382e', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'cloth_blue': ('3a5580', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'cloth_white': ('cfcabc', 0.9, 0.0, 'fabric', dict(grime=0.12)),
    'cloth_green': ('5c7a54', 0.9, 0.0, 'fabric', dict(grime=0.15)),
    'tatami':     ('9a9458', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'curtain':    ('e2c8a0', 0.9, 0.0, 'voile', dict()),
    'curtain_g':  ('8fa88c', 0.9, 0.0, 'voile', dict()),
    'curtain_r':  ('c07a5c', 0.9, 0.0, 'voile', dict()),
    'curtain_d':  ('4c5650', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'curtain_n':  ('0c1624', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'ceramic':    ('d8d2c4', 0.25, 0.0, 'plain', dict(grime=0.05)),
    'jar':        ('d9a860', 0.12, 0.0, 'plain', dict(grime=0.0)),
    'clay':       ('a8603a', 0.75, 0.0, 'plaster', dict(grime=0.3, wear='d08a60')),
    'brown':      ('6a4028', 0.7, 0.0, 'plain', dict(grime=0.1)),
    'paper':      ('d6c6a0', 0.9, 0.0, 'plain', dict(grime=0.05)),
    'peach':      ('d8a878', 0.7, 0.0, 'plain', dict(grime=0.0)),
    'skin1':      ('e4b45c', 0.6, 0.0, 'plain', dict(grime=0.0)),
    'skin2':      ('3a2a2c', 0.6, 0.0, 'plain', dict(grime=0.0)),
    'tilew':      ('b8bcc0', 0.25, 0.0, 'plain', dict(grime=0.2)),
    # the garden
    'glass_solar': ('10203c', 0.12, 0.3, 'plain', dict(grime=0.1)),
    'soil':       ('2e221c', 0.95, 0.0, 'plaster', dict(grime=0.3)),
    'bark':       ('4c342a', 0.85, 0.0, 'wood', dict(grime=0.3, wear='7a5a48')),
    'leaf_red':   ('dc3a44', 0.55, 0.0, 'leaf', dict()),
    'leaf_red2':  ('f4686a', 0.55, 0.0, 'leaf', dict()),
    'leaf_core':  ('923040', 0.9, 0.0, 'plain', dict(grime=0.0)),
    'leaf_green': ('33543c', 0.55, 0.0, 'leaf', dict()),
    'leaf_green2': ('55704a', 0.55, 0.0, 'leaf', dict()),
    'leaf_corg':  ('284632', 0.9, 0.0, 'plain', dict(grime=0.0)),
    'needle':     ('3f8a50', 0.6, 0.0, 'leaf', dict()),
    'wainscot':   ('a8845a', 0.8, 0.0, 'plaster', dict(grime=0.1)),
    'leaf_tree':  ('4aa860', 0.5, 0.0, 'leaf', dict()),
    'pink':       ('e0708c', 0.6, 0.0, 'leaf', dict()),
    'parasol':    ('4e5c42', 0.85, 0.0, 'fabric', dict(grime=0.25, wear='8aa582')),
    'moss':       ('33402a', 0.95, 0.0, 'plaster', dict(grime=0.3)),
    'puddle':     ('27323c', 0.03, 0.0, 'plain', dict(grime=0.0)),
    'pebble':     ('6e7078', 0.8, 0.0, 'plaster', dict(grime=0.4)),
    'ceil_dark':  ('28100a', 0.95, 0.0, 'plain', dict(grime=0.0)),
    'recess':     ('0c2630', 0.8, 0.0, 'wood', dict(grime=0.2)),
    'recess2':    ('2c4a4c', 0.75, 0.0, 'plaster', dict(grime=0.3)),
    'night':      ('050f16', 0.8, 0.0, 'wood', dict(grime=0.1)),
    'frameor':    ('8e5630', 0.5, 0.0, 'wood', dict(grime=0.1, wear='b98050')),
    'canvas':     ('b0967a', 0.9, 0.0, 'plain', dict(grime=0.0)),
    'chestwood':  ('b87a48', 0.5, 0.0, 'wood', dict(grime=0.1, wear='c89a6c')),
    'sofa':       ('b4583a', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'sofa_d':     ('a8482c', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'mauve':      ('86686a', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'jarpale':    ('c2a078', 0.3, 0.0, 'plain', dict(grime=0.0)),
    'maroon':     ('702a20', 0.5, 0.0, 'wood', dict(grime=0.1, wear='8a4a3a')),
    'clover':     ('4c2e1c', 0.7, 0.0, 'plain', dict(grime=0.0)),
    'jarglass':   ('d6b892', 0.15, 0.0, 'plain', dict(grime=0.0)),
    'slate':      ('5c5668', 0.9, 0.0, 'fabric', dict(grime=0.1)),
    'roofold':    ('4a4448', 0.7, 0.3, 'plaster', dict(grime=0.8, wear='7a5a48')),
    'rustplate':  ('6e4430', 0.75, 0.3, 'plaster', dict(grime=0.7, wear='b07a58')),
    'signface':   ('8e8a78', 0.6, 0.0, 'plaster', dict(grime=0.8, wear='5a3a2a')),
    # light
    'glass':      ('a8c4d8', 0.03, 0.0, 'glass', dict()),
    'glass_e':    ('26384c', 0.45, 0.0, 'glass', dict(dark='4c5c70')),
    'glass_d':    ('26384c', 0.06, 0.0, 'glass', dict(dark=True)),
    'frost':      ('f8f3ea', 0.13, 0.0, 'frosted', dict()),
    'stain':      ('0c0d10', 0.95, 0.0, 'stain', dict(power=1.0)),
    'stain_f':    ('0c0d10', 0.95, 0.0, 'stain', dict(power=0.45)),
    'stain_r':    ('4e2c1e', 0.95, 0.0, 'stain', dict(power=0.6)),
    'bulb':       ('fff0d8', 0.5, 0.0, 'lit', dict(emit='ffdcb8', power=2.0)),
    'lamp_soft':  ('e8d8bc', 0.8, 0.0, 'lit', dict(emit='ffeccc', power=1.15)),
    'sill_lit':   ('d0a070', 0.5, 0.0, 'lit', dict(emit='b88858', power=0.85)),
    'shade':      ('a8988c', 0.5, 0.0, 'lit', dict(emit='94867a', power=0.40)),
    'paperlamp':  ('5a3418', 0.9, 0.0, 'cloth_lit', dict(emit='e8a654', power=1.2)),
    'glow_warm':  ('ffb060', 0.5, 0.0, 'lit', dict(emit='ffb860', power=1.6)),
    'screen':     ('6ac0d0', 0.4, 0.0, 'lit', dict(emit='58b8d0', power=0.8)),
}


# the painted room's own things: the painting's deeper tones and brown outlines; 'fine': no corner of them dropped in the page
PAINTED = dict(frameor='a0602c', darkwood='4a2a18', canvas='9c8468', clay='c86c34', brown='6a3e22', jarpale='cca878', jarglass='d0aa74', jar='d89c48', peach='d69c64',
               leaf_tree='3c9a4c', needle='2f8a44', clover='5a3820', sofa='a84a28', sofa_d='963c20', maroon='5c2018', chestwood='a8682e', redwood='74301c')
MATS.update({'p_' + k: (PAINTED.get(k, MATS[k][0]), *MATS[k][1:]) for k in ('black', 'brown', 'canvas', 'chestwood', 'clay', 'cloth_red', 'clover', 'darkwood', 'frameor', 'jar', 'jarglass', 'jarpale', 'maroon', 'mauve', 'needle', 'paper', 'peach', 'redwood', 'sofa', 'sofa_d', 'steel')})
MATS['p_line'] = ('55311a', 0.85, 0.0, 'plain', dict(grime=0.0))

WALLS = ('boards', 'boards_c', 'boards_k', 'panel', 'panel_n', 'lap')
LIT = 1.0                         # the lit panes' gain


def _node(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if k.startswith('i_'):
            n.inputs[k[2:].replace('_', ' ')].default_value = v
        else:
            setattr(n, k, v)
    return n


def _mix(nt, fac, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMix')
    n.data_type = 'RGBA'
    n.blend_type = mode
    for sock, v in ((n.inputs['Factor'], fac), (n.inputs['A'], a), (n.inputs['B'], b)):
        if hasattr(v, 'is_output'):
            nt.links.new(v, sock)
        else:
            sock.default_value = v if isinstance(v, (int, float)) else (*v[:3], 1)
    return n.outputs['Result']


def _ramp(nt, fac, a, b, va=0.0, vb=1.0):
    n = nt.nodes.new('ShaderNodeMapRange')
    n.inputs['From Min'].default_value, n.inputs['From Max'].default_value = a, b
    n.inputs['To Min'].default_value, n.inputs['To Max'].default_value = va, vb
    nt.links.new(fac, n.inputs['Value'])
    return n.outputs['Result']


def material(key):
    name = 'tower_' + key
    m = bpy.data.materials.get(name)
    if m:
        return m
    col, rough, metal, kind, o = MATS[key]
    col = hexc(col)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    L = nt.links.new
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    m.diffuse_color = (*col, 1)
    if key.startswith('p_'):
        m['kit_fine'] = True
    if key == 'glass':                                    # (in the page: a breath of the room's amber, not of the sky)
        m['kit_pane'] = (0.20, 0.11, 0.035, 0.03)
    tint = _node(nt, 'ShaderNodeAttribute', attribute_name='tint').outputs['Fac']
    if kind == 'glass':
        out = nt.nodes['Material Output']
        tr = _node(nt, 'ShaderNodeBsdfTransparent')
        tr.inputs['Color'].default_value = (*hexc((o['dark'] if isinstance(o['dark'], str) else '6c7c8c') if o.get('dark') else 'f4f6f8'), 1)
        gl = _node(nt, 'ShaderNodeBsdfGlossy', i_Roughness=rough)
        gl.inputs['Color'].default_value = (0.8, 0.85, 1, 1)
        fr = _node(nt, 'ShaderNodeFresnel', i_IOR=1.5)
        mx = _node(nt, 'ShaderNodeMixShader')
        geo = _node(nt, 'ShaderNodeNewGeometry')              # (no mirror from inside the pane)
        k = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        back = _node(nt, 'ShaderNodeMath', operation='SUBTRACT')
        back.inputs[0].default_value = 1.0
        L(geo.outputs['Backfacing'], back.inputs[1])
        L(_ramp(nt, fr.outputs[0], 0, 1, (0.04 if rough > 0.3 else 0.16) if o.get('dark') else 0.0, (0.25 if rough > 0.3 else 0.85) if o.get('dark') else 0.07), k.inputs[0])
        L(back.outputs[0], k.inputs[1])
        L(k.outputs[0], mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(gl.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs[0])
        return m
    uv = _node(nt, 'ShaderNodeAttribute', attribute_name='UVMap').outputs['Vector']
    pos = _node(nt, 'ShaderNodeNewGeometry').outputs['Position']

    def noise(vec, scale, sc=(1, 1, 1), detail=4.0, w=0.55):
        mp = _node(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = sc
        L(vec, mp.inputs['Vector'])
        n = _node(nt, 'ShaderNodeTexNoise', i_Scale=scale, i_Detail=detail, i_Roughness=w)
        L(mp.outputs[0], n.inputs['Vector'])
        return n.outputs['Fac']

    if kind in ('frosted', 'voile'):                      # etched glass, thin cloth: what stands and shines behind them, blurred
        out = nt.nodes['Material Output']
        tl = _node(nt, 'ShaderNodeBsdfTranslucent')
        tl.inputs['Color'].default_value = (*col, 1)
        if kind == 'frosted':
            other = _node(nt, 'ShaderNodeBsdfRefraction', i_Roughness=rough, i_IOR=1.18)
            other.inputs['Color'].default_value = (*col, 1)
            w = _node(nt, 'ShaderNodeTexWave', i_Scale=9.0, i_Distortion=0.6)
            L(uv, w.inputs['Vector'])
            b = _node(nt, 'ShaderNodeBump', i_Strength=0.25, i_Distance=0.004)
            L(w.outputs['Fac'], b.inputs['Height'])
            L(b.outputs[0], other.inputs['Normal'])
            share = 0.76
        else:
            other = _node(nt, 'ShaderNodeBsdfDiffuse')
            g = noise(uv, 1.0, (160.0, 160.0, 1), 2.0)
            L(_mix(nt, _ramp(nt, g, 0.35, 0.65, 0.3, 0.0), (*col,), tuple(v * 0.6 for v in col)), other.inputs['Color'])
            share = 0.5
        mx = _node(nt, 'ShaderNodeMixShader')
        mx.inputs[0].default_value = share
        L(tl.outputs[0], mx.inputs[1])
        L(other.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs[0])
        return m
    if kind == 'stain':                                   # a run of dirt under a fitting, fading down
        out = nt.nodes['Material Output']
        sep = _node(nt, 'ShaderNodeSeparateXYZ')
        L(uv, sep.inputs[0])
        a = _ramp(nt, sep.outputs['Y'], 0.0, 0.95, 1.0, 0.0)
        n = noise(pos, 1.0, (30.0, 30.0, 1.2), 4.0, 0.6)
        k = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        L(a, k.inputs[0])
        L(_ramp(nt, n, 0.28, 0.82, 0.0, o['power']), k.inputs[1])
        e = _node(nt, 'ShaderNodeMath', operation='PINGPONG')
        L(sep.outputs['X'], e.inputs[0])
        e.inputs[1].default_value = 0.5
        k2 = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        L(k.outputs[0], k2.inputs[0])
        t_ = _node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')      # (it narrows as it runs)
        L(sep.outputs['Y'], t_.inputs[0])
        t_.inputs[1].default_value = -0.30
        L(e.outputs[0], t_.inputs[2])
        L(_ramp(nt, t_.outputs[0], 0.02, 0.36), k2.inputs[1])
        mx = _node(nt, 'ShaderNodeMixShader')
        tr = _node(nt, 'ShaderNodeBsdfTransparent')
        L(k2.outputs[0], mx.inputs[0])
        L(tr.outputs[0], mx.inputs[1])
        L(bs.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs[0])
        bs.inputs['Base Color'].default_value = (*col, 1)
        return m
    if kind in ('lit', 'cloth_lit'):
        e = kit.emit_colour(o['emit'])
        bs.inputs['Emission Color'].default_value = (*e, 1)
        n = noise(pos, 3.0 if kind == 'lit' else 5.0, detail=2.0)
        L(_ramp(nt, n, 0.3, 0.7, 0.8 * o['power'] * LIT, 1.12 * o['power'] * LIT), bs.inputs['Emission Strength'])
        bs.inputs['Base Color'].default_value = (*col, 1)
        if kind == 'cloth_lit':                           # (its folds: brighter where it faces us)
            lw = _node(nt, 'ShaderNodeLayerWeight')
            lw.inputs['Blend'].default_value = 0.35
            if key == 'paperlamp':                        # (a paper globe: its foot dim, its ribs faint)
                sp = _node(nt, 'ShaderNodeSeparateXYZ')
                L(_node(nt, 'ShaderNodeNewGeometry').outputs['Normal'], sp.inputs[0])
                wv = _node(nt, 'ShaderNodeTexWave', i_Scale=7.0, i_Distortion=0.4, bands_direction='Z')
                L(pos, wv.inputs['Vector'])
                mm = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
                L(_ramp(nt, sp.outputs['Z'], -0.95, 0.15, 0.40 * o['power'], 1.08 * o['power']), mm.inputs[0])
                L(_ramp(nt, wv.outputs['Fac'], 0, 1, 0.93, 1.03), mm.inputs[1])
                L(mm.outputs[0], bs.inputs['Emission Strength'])
                return m
            L(_ramp(nt, lw.outputs['Facing'], 0.0, 0.7, 1.05 * o['power'], 0.28 * o['power']), bs.inputs['Emission Strength'])
        return m
    wall = key in WALLS
    dark = tuple(v * (0.66 if wall else 0.62) for v in col)
    light = tuple(min(1, v * k + (0 if wall else 0.004)) for v, k in zip(col, (1.25, 1.36, 1.4) if wall else (1.35,) * 3))
    if wall:
        tint = _ramp(nt, tint, -0.2, 1.3, 0.0, 1.0)
        dark, light = tuple(v * 0.50 for v in col), tuple(v * k for v, k in zip(col, (1.5, 1.6, 1.62)))
    c = _mix(nt, tint, dark, light)
    if wall:
        bs.inputs['Specular IOR Level'].default_value = 0.10
    if key in ('recess', 'recess2', 'ceil_dark', 'night', 'soffit_n'):
        bs.inputs['Specular IOR Level'].default_value = 0.03
    if key in ('trim', 'coping', 'doorleaf', 'concrete_d', 'frame'):
        bs.inputs['Specular IOR Level'].default_value = 0.18
    if wall:                                              # (each board its own age: some greyed, some browner; less so on the street)
        wn = _node(nt, 'ShaderNodeTexWhiteNoise', noise_dimensions='1D')
        mu = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        mu.inputs[1].default_value = 971.0
        L(_node(nt, 'ShaderNodeAttribute', attribute_name='tint').outputs['Fac'], mu.inputs[0])
        L(mu.outputs[0], wn.inputs['W'])
        sx = _node(nt, 'ShaderNodeSeparateXYZ')
        L(_node(nt, 'ShaderNodeNewGeometry').outputs['Position'], sx.inputs[0])
        pr = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        L(_ramp(nt, wn.outputs['Value'], 0.35, 1.0, 0.0, 0.75), pr.inputs[0])
        L(_ramp(nt, sx.outputs['X'], 4.7, 7.2, 0.55, 1.0), pr.inputs[1])
        g0 = sum(col) / 3
        c = _mix(nt, pr.outputs[0], c, (g0 * 1.25, g0 * 1.08, g0 * 0.92))
    bump = None
    if kind == 'wood':
        g = noise(uv, 1.0, (3.0, 70.0, 1), 5.0, 0.6)
        c = _mix(nt, _ramp(nt, g, 0.36, 0.62, 0.24 if key == 'lap' else 0.8 if wall else 0.55, 0.0), c, tuple(v * 0.35 for v in col))
        bump = (g, 0.75 if wall else 0.35)
    elif kind == 'plaster':
        g = noise(pos, 26.0, detail=6.0, w=0.65)
        inside = key.endswith(('_in', '_or'))
        g2 = noise(pos, 2.1, detail=5.0)
        c = _mix(nt, _ramp(nt, g2, 0.35, 0.7, 0.0, 0.35 if inside else 0.16 if key == 'panel_n' else 0.22 if key == 'panel' else 0.55), c, tuple(v * (0.6 if inside else 1.55) + 0.003 for v in col))
        c = _mix(nt, _ramp(nt, g, 0.4, 0.65, 0.22 if inside else 0.14 if key == 'panel_n' else 0.32, 0.0), c, tuple(v * 0.5 for v in col))
        bump = (g, 0.22)
    elif kind == 'metal':
        g = noise(uv, 1.0, (4.0, 34.0, 1), 3.0)
        c = _mix(nt, _ramp(nt, g, 0.3, 0.7, 0.3, 0.0), c, tuple(v * 0.6 for v in col))
        bump = (g, 0.06)
    elif kind == 'fabric':
        g = noise(uv, 1.0, (160.0, 160.0, 1), 2.0)
        c = _mix(nt, _ramp(nt, g, 0.35, 0.65, 0.35, 0.0), c, tuple(v * 0.55 for v in col))
        bump = (g, 0.3)
    elif kind == 'leaf':
        c = _mix(nt, tint, tuple(v * 0.40 for v in col), tuple(min(1, v * 1.6) for v in col))
        bs.inputs['Subsurface Weight'].default_value = 0.0
        L(c, bs.inputs['Base Color'])
        out = nt.nodes['Material Output']                 # (the light comes through them a little)
        tl, mx = _node(nt, 'ShaderNodeBsdfTranslucent'), _node(nt, 'ShaderNodeMixShader')
        L(c, tl.inputs['Color'])
        mx.inputs[0].default_value = 0.28
        L(bs.outputs[0], mx.inputs[1])
        L(tl.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs[0])
        return m
    if wall and key not in ('boards_k', 'panel_n'):                        # the paint gone in flakes, more on the unseen sides and low down
        big = noise(pos, 1.3, detail=3.0)
        fl = noise(uv, 1.0, (5.0, 26.0, 1) if kind == 'wood' else (9.0, 9.0, 1), 6.0, 0.72)
        sepx = _node(nt, 'ShaderNodeSeparateXYZ')
        L(pos, sepx.inputs[0])
        amt = _node(nt, 'ShaderNodeMath', operation='ADD')
        L(fl, amt.inputs[0])
        b2 = _node(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
        L(big, b2.inputs[0])
        b2.inputs[1].default_value = 0.42
        L(_ramp(nt, sepx.outputs['X'], 4.65, 7.0, -0.31, -0.20), b2.inputs[2])
        L(b2.outputs[0], amt.inputs[1])
        hgt = _node(nt, 'ShaderNodeMath', operation='ADD')
        L(amt.outputs[0], hgt.inputs[0])
        L(_ramp(nt, sepx.outputs['Z'], 0.3, 2.2, 0.10, -0.035), hgt.inputs[1])
        k = _ramp(nt, hgt.outputs[0], 0.645, 0.675)
        c = _mix(nt, k, c, hexc('6f6a62') if kind == 'wood' else hexc('6c6058'))
        c = _mix(nt, _ramp(nt, g, 0.35, 0.65, 0.35, 0.0), c, (0.01, 0.012, 0.015))
    grime = o.get('grime', 0)
    if grime:
        st = noise(pos, 1.0, (9.0, 9.0, 0.55), 5.0, 0.6)          # rain streaks run down
        c = _mix(nt, _ramp(nt, st, 0.45, 0.72, 0.0, grime), c, tuple(v * 0.38 for v in col))
        ao = _node(nt, 'ShaderNodeAmbientOcclusion', samples=2, only_local=wall)
        ao.inputs['Distance'].default_value = 0.09
        c = _mix(nt, _ramp(nt, ao.outputs['AO'], 0.35, 0.95, 0.75 * min(1, grime * 1.8), 0.0), c,
                 tuple(v * 0.22 for v in col))
        sep = _node(nt, 'ShaderNodeSeparateXYZ')              # splashed near the ground
        L(pos, sep.inputs[0])
        sp = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        L(_ramp(nt, sep.outputs['Z'], 0.2, 1.0, 0.85, 0.0), sp.inputs[0])
        L(_ramp(nt, noise(pos, 7.0, detail=4.0), 0.3, 0.6, 0.35, 1.0), sp.inputs[1])
        c = _mix(nt, sp.outputs[0], c, hexc('2c3a3c') if wall else tuple(v * 0.4 for v in col))
        ro = _node(nt, 'ShaderNodeMath', operation='ADD', use_clamp=True)
        L(_ramp(nt, st, 0.3, 0.75, max(0.05, rough - 0.12), min(1, rough + 0.18)), ro.inputs[0])
        L(_ramp(nt, tint, 0, 1, 0.14, -0.14), ro.inputs[1])
        L(ro.outputs[0], bs.inputs['Roughness'])
    if o.get('wear'):
        we = _node(nt, 'ShaderNodeAttribute', attribute_name='wear').outputs['Fac']
        n = noise(pos, 14.0, detail=4.0)
        k = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
        L(we, k.inputs[0])
        if wall or key in ('trim', 'coping'):             # (worn in patches, not all along)
            pm = _node(nt, 'ShaderNodeMath', operation='MULTIPLY')
            L(_ramp(nt, n, 0.48, 0.66, 0.0, 0.7), pm.inputs[0])
            L(_ramp(nt, noise(pos, 2.3, detail=3.0), 0.47, 0.62), pm.inputs[1])
            L(pm.outputs[0], k.inputs[1])
        else:
            L(_ramp(nt, n, 0.50, 0.68, 0.0, 0.6), k.inputs[1])
        c = _mix(nt, k.outputs[0], c, hexc(o['wear']))
    L(c, bs.inputs['Base Color'])
    if o.get('selfl'):                                    # (lit by the room behind it)
        bs.inputs['Emission Color'].default_value = (*col, 1)
        bs.inputs['Emission Strength'].default_value = o['selfl']
    if bump:
        b = _node(nt, 'ShaderNodeBump', i_Strength=bump[1], i_Distance=0.008 if wall else 0.004)
        L(bump[0], b.inputs['Height'])
        L(b.outputs[0], bs.inputs['Normal'])
    return m


# =====================================================================================================================
# geometry: pieces gathered into a few meshes; each vertex its own normal, so a chamfered piece shades as a rounded one
def _box_template():
    vid, V = {}, []
    for a in range(3):
        for s in (-1, 1):
            for u in (-1, 1):
                for v in (-1, 1):
                    vid[a, s, u, v] = len(V)
                    V.append((a, s, u, v))

    def at(a, signs):                  # the vertex of the face of axis a at the corner signs (x, y, z)
        return vid[a, signs[a], signs[(a + 1) % 3], signs[(a + 2) % 3]]
    F, W = [], []
    for a in range(3):
        for s in (-1, 1):
            q = [vid[a, s, u, v] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            F.append(q if s > 0 else q[::-1])
            W.append(0)
    for c in range(3):                 # the edges along axis c
        a, b = (c + 1) % 3, (c + 2) % 3
        for sa in (-1, 1):
            for sb in (-1, 1):
                def sg(k):
                    r = [0, 0, 0]
                    r[a], r[b], r[c] = sa, sb, k
                    return r
                q = [at(a, sg(-1)), at(a, sg(1)), at(b, sg(1)), at(b, sg(-1))]
                F.append(q[::-1] if sa * sb > 0 else q)
                W.append(1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                q = [at(k, (sx, sy, sz)) for k in range(3)]
                F.append(q if sx * sy * sz > 0 else q[::-1])
                W.append(1)
    return np.array(V), F, W


BT, BF, BW = _box_template()
BN = np.zeros((24, 3))
BN[np.arange(24), BT[:, 0]] = BT[:, 1]


class Mesher:
    """gathers pieces; flush() makes one object per name"""

    def __init__(self, coll, prefix='tower_'):
        self.coll, self.prefix, self.g = coll, prefix, {}
        self.rng = random.Random(7)

    def add(self, name, V, F, N, UV, mat, tint=None, wear=None):
        q = np.asarray(V, float)
        lo, hi = q.min(0), q.max(0)
        m = (lo + hi) / 2
        inside = name.startswith('room_')
        if (6.34 if inside else 6.0) < m[0] < 10.75 and m[1] < 11.53 and hi[2] < (3.25 if inside else 4.42) and self.prefix == 'tower_':
            name = 'ground_' + name                       # (where the arcade's rear wing stands in the street)
        g = self.g.setdefault(name, dict(v=[], f=[], n=[], uv=[], t=[], w=[], m=[], mats=[], c=0))
        if mat not in g['mats']:
            g['mats'].append(mat)
        V = np.asarray(V, float)
        g['v'].append(V)
        g['n'].append(np.asarray(N, float))
        g['uv'].append(np.asarray(UV, float))
        t = self.rng.random() if tint is None else tint
        g['t'].append(np.full(len(V), t) if np.isscalar(t) else np.asarray(t, float))
        c = g['c']
        g['f'] += [[i + c for i in f] for f in F]
        g['m'] += [g['mats'].index(mat)] * len(F)
        g['w'] += list(wear) if wear is not None else [0] * len(F)
        g['c'] += len(V)

    def box(self, name, x0, x1, y0, y1, z0, z1, mat, c=0.004, rot=None, at=None, tint=None):
        """a chamfered box; rot (a 3 x 3 matrix) turns it round `at` (its centre by default)"""
        lo, hi = np.minimum([x0, y0, z0], [x1, y1, z1]), np.maximum([x0, y0, z0], [x1, y1, z1])
        h, o = (hi - lo) / 2, (hi + lo) / 2
        c = min(c, 0.3 * h.min())
        a, s, u, v = BT.T
        P = np.zeros((24, 3))
        i = np.arange(24)
        P[i, a] = s * h[a]
        P[i, (a + 1) % 3] = u * (h[(a + 1) % 3] - c)
        P[i, (a + 2) % 3] = v * (h[(a + 2) % 3] - c)
        long_ = int(np.argmax(h))
        ax = np.where(a == long_, (a + 1) % 3, long_)
        bx = 3 - a - ax
        off = (self.rng.random() * 50, self.rng.random() * 50)
        UV = np.stack([P[i, ax] + off[0], P[i, bx] + off[1]], 1)
        N = BN
        if rot is not None:
            R = np.array(rot)
            if at is None:
                P, N = P @ R.T + o, BN @ R.T
            else:
                P, N = (P + o - at) @ R.T + at, BN @ R.T
        else:
            P = P + o
        self.add(name, P, BF, N, UV, mat, tint, BW)

    def prism(self, name, poly, axis, a0, a1, mat, tint=None):
        """a polygon (in the two other axes, in order) pushed along an axis from a0 to a1"""
        b, c = [k for k in range(3) if k != axis]
        n = len(poly)
        poly = np.asarray(poly, float)
        area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
        if area < 0:
            poly = poly[::-1]
        flip = axis == 1                 # (x, z) turns the other way round y
        V, F, N, UV = [], [], [], []
        off = self.rng.random() * 30
        for s, a in ((-1, min(a0, a1)), (1, max(a0, a1))):
            k = len(V)
            for p in poly:
                q = [0, 0, 0]
                q[axis], q[b], q[c] = a, p[0], p[1]
                V.append(q)
                m = [0, 0, 0]
                m[axis] = s
                N.append(m)
                UV.append((p[0] + off, p[1]))
            f = list(range(k, k + n))
            F.append(f if (s > 0) != flip else f[::-1])
        for i in range(n):
            p, r = poly[i], poly[(i + 1) % n]
            e = r - p
            nn = np.array([e[1], -e[0]]) / (np.hypot(*e) + 1e-9)
            k = len(V)
            le = np.hypot(*e)
            for a, pt, uu in ((min(a0, a1), p, 0), (min(a0, a1), r, le), (max(a0, a1), r, le), (max(a0, a1), p, 0)):
                q, m = [0, 0, 0], [0, 0, 0]
                q[axis], q[b], q[c] = a, pt[0], pt[1]
                m[b], m[c] = nn
                V.append(q)
                N.append(m)
                UV.append((a + off, uu))
            f = [k, k + 1, k + 2, k + 3]
            F.append(f if not flip else f[::-1])
        self.add(name, V, F, N, UV, mat, tint)

    def tube(self, name, pts, r, mat, seg=8, caps=True, tint=None):
        """a round bar along points; r a radius or one a point"""
        P = [Vector(p) for p in pts]
        n = len(P)
        rr = [r] * n if np.isscalar(r) else list(r)
        T = []
        for i in range(n):
            a = (P[i] - P[i - 1]).normalized() if i else (P[1] - P[0]).normalized()
            b = (P[i + 1] - P[i]).normalized() if i < n - 1 else a
            T.append((a + b).normalized() if (a + b).length > 1e-6 else a)
        up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
        V, N, UV, F = [], [], [], []
        L = self.rng.random() * 30
        for i in range(n):
            s = T[i].cross(up)
            s.normalize()
            u = s.cross(T[i]).normalized()
            up = u
            if i:
                L += (P[i] - P[i - 1]).length
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg
                d = s * math.cos(a) + u * math.sin(a)
                V.append(P[i] + d * rr[i])
                N.append(d)
                UV.append((L, k / seg * 2 * math.pi * rr[i]))
        for i in range(n - 1):
            for k in range(seg):
                q = i * (seg + 1) + k
                F.append([q, q + seg + 1, q + seg + 2, q + 1])
        if caps:
            for i, sg in ((0, -1), (n - 1, 1)):
                k0 = len(V)
                for k in range(seg):
                    V.append(V[i * (seg + 1) + k])
                    N.append(T[i] * sg)
                    UV.append((0, 0))
                f = list(range(k0, k0 + seg))
                F.append(f if sg > 0 else f[::-1])
        self.add(name, [tuple(v) for v in V], F, [tuple(v) for v in N], UV, mat, tint)

    def bar(self, name, p0, p1, r, mat, seg=8, tint=None):
        self.tube(name, [p0, p1], r, mat, seg, True, tint)

    def lathe(self, name, at, prof, mat, seg=20, tint=None, scale=(1, 1, 1), rot=None):
        """a profile [(r, z), ...] (from the bottom outside, up) turned round the vertical at `at`"""
        V, N, UV, F = [], [], [], []
        n = len(prof)
        off = self.rng.random() * 9
        for i in range(n - 1):
            (r0, z0), (r1, z1) = prof[i], prof[i + 1]
            L = math.hypot(r1 - r0, z1 - z0) or 1e-6
            nr, nz = (z1 - z0) / L, -(r1 - r0) / L
            k0 = len(V)
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg
                for r, z in ((r0, z0), (r1, z1)):
                    V.append((r * math.cos(a), r * math.sin(a), z))
                    N.append((nr * math.cos(a), nr * math.sin(a), nz))
                    UV.append((a * max(r0, r1) + off, z))
            for k in range(seg):
                q = k0 + 2 * k
                F.append([q, q + 2, q + 3, q + 1])
        V, N = np.array(V) * np.array(scale), np.array(N)
        if rot is not None:
            R = np.array(rot)
            V, N = V @ R.T, N @ R.T
        self.add(name, V + np.array(at), F, N, UV, mat, tint)

    def ball(self, name, at, r, mat, seg=12, rings=8, noise=0.0, tint=None):
        r = np.array([r, r, r] if np.isscalar(r) else r, float)
        V, F, UV = [], [], []
        ph = [self.rng.random() * 6 for _ in range(6)]
        for i in range(rings + 1):
            t = math.pi * i / rings
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg
                d = np.array([math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)])
                q = 1 + noise * (math.sin(3 * a + ph[0]) * math.sin(2 * t + ph[1]) + 0.6 * math.sin(5 * a + ph[2])
                                 * math.sin(4 * t + ph[3]))
                V.append(d * r * q)
                UV.append((a, t))
        for i in range(rings):
            for k in range(seg):
                q = i * (seg + 1) + k
                F.append([q, q + seg + 1, q + seg + 2, q + 1])
        V = np.array(V)
        N = V / (r ** 2)
        N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
        self.add(name, V + np.array(at), F, N, UV, mat, tint)

    def sheet(self, name, fn, nu, nv, mat, tint=None, thick=0.0):
        """a surface fn(u, v) -> point, u and v from 0 to 1 (both faces when thick)"""
        P = np.array([[fn(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)], float)
        du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
        N = np.cross(du, dv)
        N /= np.linalg.norm(N, axis=2)[:, :, None] + 1e-9
        UV = [(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
        F = [[j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i]
             for j in range(nv) for i in range(nu)]
        t = self.rng.random() if tint is None else tint
        self.add(name, P.reshape(-1, 3), F, N.reshape(-1, 3), UV, mat, t)
        if thick:
            self.add(name, (P - N * thick).reshape(-1, 3), [f[::-1] for f in F], -N.reshape(-1, 3), UV, mat, t)

    def leaves(self, name, at, r, n, size, mats, up=0.0, rough=0.55, shape=1.7, base=None):
        """n folded leaves on an ellipsoid's shell, more on its top; mats: [(material, share)]"""
        rng = np.random.default_rng(self.rng.randrange(1 << 30))
        d = rng.normal(size=(n, 3))
        d[:, 2] += up
        d /= np.linalg.norm(d, axis=1)[:, None]
        r = np.array([r, r, r] if np.isscalar(r) else r, float)
        if base is not None:                              # (a cloud pad: flat under)
            d[:, 2] = np.maximum(d[:, 2], -base)
        lump = 1 + 0.10 * np.sin(d[:, 0] * 7 + d[:, 1] * 5) * np.cos(d[:, 1] * 6 - d[:, 2] * 4)
        P = np.array(at) + d * r * (rng.uniform(0.86, 1.08, n) * lump)[:, None]
        nn = d / r
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        nn = nn + rng.normal(size=(n, 3)) * rough
        nn /= np.linalg.norm(nn, axis=1)[:, None]
        t = np.cross(nn, rng.normal(size=(n, 3)))
        t /= np.linalg.norm(t, axis=1)[:, None]
        b = np.cross(nn, t)
        sz = size * rng.uniform(0.7, 1.3, n)[:, None]
        t, b = t * sz * shape / 2, b * sz / 2
        pick = rng.choice(len(mats), n, p=[m[1] for m in mats])
        lit = np.clip(0.42 + 0.42 * d[:, 2] + rng.normal(size=n) * 0.16, 0.02, 1)
        for k, (mat, _) in enumerate(mats):
            i = np.nonzero(pick == k)[0]
            if not len(i):
                continue
            q = nn[i] * sz[i] * 0.18
            V = np.stack([P[i] - t[i], P[i] - b[i] + q, P[i] + t[i], P[i] + b[i] + q], 1).reshape(-1, 3)
            N = np.repeat(nn[i], 4, 0)
            F = [[4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3] for j in range(len(i))]
            UV = np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (len(i), 1))
            self.add(name, V, F, N, UV, mat, np.repeat(lit[i], 4))

    def text(self, name, body, size, mat, M, depth=0.003, font=None):
        cu = bpy.data.curves.new('t', 'FONT')
        cu.body, cu.size, cu.extrude = body, size, depth
        cu.align_x, cu.align_y = 'CENTER', 'CENTER'
        cu.resolution_u = 3
        if font:
            cu.font = bpy.data.fonts.load(font, check_existing=True)
            cu.size = size * kit._font_scale(cu.font)
        ob = bpy.data.objects.new('t', cu)
        me = bpy.data.meshes.new_from_object(ob)
        V = [M @ v.co for v in me.vertices]
        R = M.to_3x3()
        k = 0
        VV, FF, NN = [], [], []
        for p in me.polygons:
            idx = list(p.vertices)
            VV += [tuple(V[i]) for i in idx]
            NN += [tuple(R @ p.normal)] * len(idx)
            FF.append(list(range(k, k + len(idx))))
            k += len(idx)
        if VV:
            self.add(name, VV, FF, NN, [(0, 0)] * len(VV), mat, 0.6)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        bpy.data.curves.remove(cu)

    def flush(self):
        out = []
        for name, g in self.g.items():
            me = bpy.data.meshes.new(self.prefix + name)
            V, N = np.concatenate(g['v']), np.concatenate(g['n'])
            UV, T = np.concatenate(g['uv']), np.concatenate(g['t'])
            me.from_pydata(V.tolist(), [], g['f'])
            for m in g['mats']:
                me.materials.append(material(m))
            me.polygons.foreach_set('material_index', g['m'])
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
            li = np.zeros(len(me.loops), int)
            me.loops.foreach_get('vertex_index', li)
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV[li].ravel())
            me.attributes.new('tint', 'FLOAT', 'POINT').data.foreach_set('value', T)
            me.attributes.new('wear', 'FLOAT', 'FACE').data.foreach_set('value', np.array(g['w'], float))
            me.update()
            me.normals_split_custom_set_from_vertices(N.tolist())
            ob = bpy.data.objects.new(self.prefix + name, me)
            self.coll.objects.link(ob)
            out.append(ob)
        return out


class Face:
    """a facade's own axes: u along it, o out of it, z up. kind: 'X-' (the street), 'X+' (the back), 'Y-' (the near end),
    'Y+' (the far side)"""

    def __init__(self, K, kind, at):
        self.K, self.kind, self.at = K, kind, at
        self.sg = 1 if kind[1] == '+' else -1

    def p(self, u, o, z):
        q = self.at + self.sg * o
        return (q, u, z) if self.kind[0] == 'X' else (u, q, z)

    def box(self, name, u0, u1, o0, o1, z0, z1, mat, c=0.004, tint=None):
        a, b = self.p(u0, o0, z0), self.p(u1, o1, z1)
        self.K.box(name, a[0], b[0], a[1], b[1], a[2], b[2], mat, c, tint=tint)

    def quad(self, name, u0, u1, o, z0, z1, mat, tint=None):
        """one flat pane facing out, its uv from 0 to 1 (v from the foot up)"""
        P = [self.p(u0, o, z0), self.p(u1, o, z0), self.p(u1, o, z1), self.p(u0, o, z1)]
        n = np.array(self.p(0, 1, 0), float) - np.array(self.p(0, 0, 0), float)
        g = np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[0]))
        f = [0, 1, 2, 3] if np.dot(g, n) > 0 else [3, 2, 1, 0]
        self.K.add(name, P, [f], [n] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], mat, tint)

    def stain(self, u0, u1, z, L, mat='stain', o=0.0235):
        """what runs down the wall from z, L long"""
        if z < ZS + 0.05 and o < 0.03 and (self.kind in ('X+', 'Y+') and self.at < 12 or self.kind == 'Y-' and min(u0, u1) > 7.1):
            o = 0.0365                                    # (over the lapped boards)
        if self.kind == 'X-' or (self.kind == 'Y-' and max(u0, u1) < 6.6 and z > 4):
            mat = 'stain_f'                               # (light on the painted side)
        self.quad('stains', u0, u1, o, z, z - L, mat)

    def tube(self, name, pts, r, mat, seg=8, **k):
        self.K.tube(name, [self.p(*p) for p in pts], r, mat, seg, **k)

    def rot(self):
        """turns a thing lathed round z so that its axis comes out of the facade"""
        n = Vector(self.p(0, 1, 0)) - Vector(self.p(0, 0, 0))
        return np.array(n.to_track_quat('Z', 'Y').to_matrix())

    def disc(self, name, u, o, z, prof, mat, seg=20, tint=None):
        self.K.lathe(name, self.p(u, o, z), prof, mat, seg, tint, rot=self.rot())


def cut(z0, z1, holes):
    """the runs of [z0, z1] left by the holes"""
    runs = [(z0, z1)]
    for a, b in holes:
        nxt = []
        for p, q in runs:
            if b <= p or a >= q:
                nxt.append((p, q))
            else:
                if a > p:
                    nxt.append((p, a))
                if b < q:
                    nxt.append((b, q))
        runs = nxt
    return [r for r in runs if r[1] - r[0] > 0.004]


def clad(F, name, u0, u1, z0, z1, holes, mat, width, back=0.12, gap=0.007, proud=0.018, joint=0.0, top=None,
         backing='backing', jitter=0.0022, nails=True, calm=False):
    """a facade's skin: the wall behind, and boards round the holes (u0, u1, z0, z1); top(u): a sloping head"""
    K = F.K
    us = sorted({u0, u1, *[min(max(h[k], u0), u1) for h in holes for k in (0, 1)]})
    for a, b in zip(us, us[1:]):
        if b - a < 1e-4:
            continue
        m = (a + b) / 2
        hz = [(h[2], h[3]) for h in holes if h[0] < m < h[1]]
        for p, q in cut(z0, z1, hz):
            if top and abs(q - z1) < 1e-6:
                za, zb = top(a) - 0.01, top(b) - 0.01
                P = [(a, p), (b, p), (b, zb), (a, za)]
                ax = 0 if F.kind[0] == 'X' else 1
                K.prism(name, P, ax, F.at, F.at - F.sg * back, backing)
            else:
                F.box(name, a, b, -back, 0, p, q, backing, 0.0005)
    n = max(1, round((u1 - u0) / width))
    ed = np.cumsum([0] + [1 + (K.rng.uniform(-0.28, 0.28) if n > 4 else 0) for _ in range(n)])
    ed = u0 + ed / ed[-1] * (u1 - u0)
    for i in range(n):
        a, b = ed[i] + gap / 2, ed[i + 1] - gap / 2
        inner = [h for h in holes if h[0] < b and h[1] > a]
        parts = sorted({a, b, *[h[k] for h in inner for k in (0, 1) if a < h[k] < b]})
        t = K.rng.random()
        t = 0.5 + (t - 0.5) * 0.60 if calm else 0.5 + (t - 0.5) * 0.95 if F.kind == 'X-' else t if K.rng.random() < 0.85 else K.rng.choice((-0.2, 1.3))
        if F.kind != 'X-' and width < 0.2:
            jitter = 0.0045                               # (the unseen sides: older, sprung boards)
        o = proud + K.rng.uniform(-jitter, jitter)
        for p, q in zip(parts, parts[1:]):
            m = (p + q) / 2
            hz = [(h[2], h[3]) for h in inner if h[0] < m < h[1]]
            zt = min(top(a), top(b)) if top else z1
            for r, s in cut(z0, zt, hz):
                js = [r]
                if joint:
                    z = z0 + joint * (0.35 + 0.65 * ((i * 0.618) % 1))
                    while z < s - 0.12:
                        if z > r + 0.12:
                            js.append(z)
                        z += joint
                js.append(s)
                for e, f in zip(js, js[1:]):
                    old = F.kind != 'X-' and name == 'house_wall' and f - e < 2.3 and K.rng.random() < 0.0       # a board replaced
                    F.box(name, p, q, 0, o, e + 0.0015, f - 0.0015, 'oldwood' if old else mat, 0.004,
                          tint=min(1.3, max(-0.2, t + K.rng.uniform(-0.12, 0.12) * (0.1 if calm else 1))))
            for r, s in cut(z0, zt, hz):
                if nails and q - p > 0.08 and s - r > 0.5 and backing == 'backing' and width > 0.12:
                    for z in np.arange(r + 0.10, s - 0.05, max(0.42, (s - r - 0.2) / max(1, round((s - r) / 0.6)))):
                        for uu in ((p + 0.022, q - 0.022) if q - p > 0.16 else ((p + q) / 2,)):
                            c = np.array(F.p(uu, o + 0.0012, z))
                            V = [np.array(F.p(uu + 0.0072 * math.cos(k * math.pi / 3), o + 0.0002, z + 0.0072 * math.sin(
                                k * math.pi / 3))) for k in range(6)]
                            nn = np.array(F.p(0, 1, 0), float) - np.array(F.p(0, 0, 0), float)
                            fl = np.dot(np.cross(V[0] - c, V[1] - c), nn) > 0
                            K.add('nails', [c, *V], [[0, k + 1, (k + 1) % 6 + 1] if fl else [0, (k + 1) % 6 + 1, k + 1]
                                                     for k in range(6)], [nn] * 7, [(0, 0)] * 7, 'nail', 0.4)
            if top and abs(top(a) - top(b)) > 1e-3:          # the wedge under the sloping head
                lo = 0 if top(a) > top(b) else 1
                P = [(p, zt - 0.003), (q, zt - 0.003), (p if lo == 0 else q, max(top(a), top(b)))]
                ax = 0 if F.kind[0] == 'X' else 1
                K.prism(name, P, ax, F.at, F.at + F.sg * o, mat, t)


def lapped(F, name, u0, u1, z0, z1, holes, mat='lap', h=0.135):
    """weatherboards: each course a wedge lapping the one below, in lengths, a few slipped or split; upright stays over them"""
    K = F.K
    for a, b, hz in [(a, b, [(h_[2], h_[3]) for h_ in holes if h_[0] < (a + b) / 2 < h_[1]])
                     for us in [sorted({u0, u1, *[h_[k] for h_ in holes for k in (0, 1)]})] for a, b in zip(us, us[1:])]:
        for p, q in cut(z0, z1, hz):
            F.box(name, a, b, -0.12, 0, p, q, 'backing', 0.0005)
    n = round((z1 - z0) / h)
    h = (z1 - z0) / n
    ax = 0 if F.kind[0] == 'Y' else 1
    for i in range(n):
        za, zb = z0 + i * h, z0 + (i + 1) * h
        for a, b in cut(u0, u1, [(h_[0], h_[1]) for h_ in holes if h_[2] < zb - 0.01 and h_[3] > za + 0.01]):
            e = [a]
            while b - e[-1] > 2.3:
                e.append(e[-1] + K.rng.uniform(1.0, 1.9))
            e.append(b)
            for p, q in zip(e, e[1:]):
                d, o = K.rng.uniform(-0.005, 0.004), K.rng.uniform(0.028, 0.034)
                t = K.rng.random() if K.rng.random() < 0.85 else K.rng.choice((-0.2, 1.3))
                pts = [(0.0, za + d), (o - 0.003, za + d), (o, za + d + 0.004), (o - 0.020, zb + 0.004), (0.0, zb + 0.004)]
                K.prism(name, [(F.at + F.sg * o_, z) for o_, z in pts], ax, p + 0.0015, q - 0.0015, mat, t)
                for u in (p + 0.03, q - 0.03):
                    F.disc('nails', u, o - 0.003, za + d + 0.03, [(0.006, 0), (0.005, 0.002), (0, 0.003)], 'nail', 6)
    m = round((u1 - u0) / 0.62)
    for i in range(1, m):
        u = u0 + (u1 - u0) * i / m + K.rng.uniform(-0.02, 0.02)
        for p, q in cut(z0, z1, [(h_[2] - 0.05, h_[3] + 0.05) for h_ in holes if h_[0] - 0.09 < u < h_[1] + 0.09]):
            F.box(name, u - 0.018, u + 0.018, 0.006, 0.047, p + 0.004, q - 0.004, mat, 0.004, tint=K.rng.uniform(0.3, 1.1))


def window(F, u0, u1, z0, z1, recess=0.10, sashes=2, frame='frame', reveal='trim', glass='glass', sill=True, fw=0.028,
           name='windows', wall=0.12, bars=0, hood=False, sill_ext=0.04, lock=True, d=0.035, split=None, sd=None, smat='trim', sh=0.024):
    """a window in its hole: the lining, the frame, sliding sashes on two tracks, their glass, the sill, a drip hood"""
    K = F.K
    lt = 0.012
    sd = sd or d * 0.42
    inn = -max(wall, recess + d + 0.02)
    F.box(name, u0, u0 + lt, inn, 0.004, z0, z1, reveal, 0.002)
    F.box(name, u1 - lt, u1, inn, 0.004, z0, z1, reveal, 0.002)
    F.box(name, u0, u1, inn, 0.004, z1 - lt, z1, reveal, 0.002)
    F.box(name, u0, u1, inn, 0.0, z0, z0 + lt, reveal, 0.002)
    a, b, p, q = u0 + lt, u1 - lt, z0 + lt, z1 - lt
    o0, o1 = -recess - d, -recess
    for r in ((a, a + fw, p, q), (b - fw, b, p, q), (a + fw, b - fw, q - fw, q), (a + fw, b - fw, p, p + fw)):
        F.box(name, r[0], r[1], o0, o1, r[2], r[3], frame, 0.003)
    a, b, p, q = a + fw, b - fw, p + fw, q - fw
    sw = fw * 0.8
    w = (b - a) / sashes
    for i in range(sashes):
        s0, s1 = a + i * w - (sw / 2 if i else 0), a + (i + 1) * w + (sw / 2 if i < sashes - 1 else 0)
        if split:
            m = a + (b - a) * split
            s0, s1 = (a, m + sw / 2) if i == 0 else (m - sw / 2, b)
        k = o0 + 0.004 + (sd * 1.1 if i % 2 else 0)
        for r in ((s0, s0 + sw, p, q), (s1 - sw, s1, p, q), (s0 + sw, s1 - sw, q - sw, q),
                  (s0 + sw, s1 - sw, p, p + sw * 1.3)):
            F.box(name, r[0], r[1], k, k + sd, r[2], r[3], frame, 0.002)
        if glass == 'frost':
            F.quad('panes', s0 + sw, s1 - sw, k + sd * 0.5, p + sw, q - sw, glass)
        else:
            F.box('glass', s0 + sw, s1 - sw, k + sd * 0.5, k + sd * 0.5 + 0.003, p + sw, q - sw, glass, 0.0005)
    if lock and sashes > 1:
        w = (b - a) * split if split else w
        F.box(name, a + w - 0.008, a + w + 0.008, o1 - 0.004, o1 + 0.008, (p + q) / 2 - 0.02, (p + q) / 2 + 0.02, 'steel',
              0.002)
    if sill:
        F.box(name, u0 - sill_ext, u1 + sill_ext, -0.01, 0.055, z0 - 0.004 - sh, z0 - 0.004, smat, 0.004)
        if sh > 0.02:
            F.box(name, u0 - sill_ext, u1 + sill_ext, 0.043, 0.055, z0 - 0.042, z0 - 0.026, smat, 0.002)
        F.box(name, u0, u1, -recess, 0.0, z0 - 0.004, z0 + 0.013, smat, 0.002)
        e, L = sill_ext, K.rng.uniform(0.5, 0.9) * min(1.0, 1.2 * (z1 - z0) + 0.2)
        if name == 'windows':
            F.stain(u0 - e, u0 - e + 0.13, z0 - 0.03, L)
            F.stain(u1 + e - 0.13, u1 + e, z0 - 0.03, L * 0.8)
            F.stain(u0, u1, z0 - 0.03, L * 0.55)
    if hood:
        F.box(name, u0 - sill_ext, u1 + sill_ext, 0, 0.075, z1 + 0.012, z1 + 0.026, 'trim', 0.003)
        F.box(name, u0 - sill_ext, u1 + sill_ext, 0.065, 0.075, z1 - 0.004, z1 + 0.014, 'trim', 0.002)
    for i in range(bars):
        z = z0 + (z1 - z0) * (i + 1) / (bars + 1)
        F.tube(name, [(u0 - 0.02, 0.02, z), (u1 + 0.02, 0.02, z)], 0.006, 'alu', 6)
    if bars:
        for u in (u0 + 0.02, u1 - 0.02):
            F.box(name, u - 0.008, u + 0.008, 0.012, 0.028, z0 - 0.0, z1, 'alu', 0.002)


def curtain(K, name, fix, a, b, z0, z1, mat, along='y', folds=9, amp=0.012, gather=0.0):
    """a hung curtain in the plane x = fix (along y) or y = fix (along x)"""
    ph = K.rng.random() * 6

    def fn(u, v):
        w = a + (b - a) * u
        k = amp * (0.35 + 0.65 * v) * (math.sin(2 * math.pi * folds * u + ph) + 0.35 * math.sin(4.7 * math.pi * folds * u))
        z = z1 + (z0 - z1) * v
        return (fix + k, w, z) if along == 'y' else (w, fix + k, z)
    K.sheet(name, fn, folds * 7, 5, mat, 0.55)


def pipe(F, name, pts, r, mat='pvc', clips=True, seg=10):
    F.tube(name, pts, r, mat, seg)
    if clips:
        for (u0, o0, z0), (u1, o1, z1) in zip(pts, pts[1:]):
            L = abs(z1 - z0)
            if L < 0.4:
                continue
            n = max(1, int(L / 0.9))
            for i in range(n):
                z = min(z0, z1) + L * (i + 0.5) / n
                F.stain(u0 - r * 1.6, u0 + r * 1.6, z, 0.28, 'stain_r')
                F.box(name, u0 - r * 1.35, u0 + r * 1.35, 0.0, o0 + r * 1.2, z - 0.009, z + 0.009, 'steel', 0.002)


# =====================================================================================================================
# the building
LOG_D = 9.785                                       # the loggia's far wall
GX = 5.02                                           # its glazed wall
W_LOW = (10.838, 11.665, 3.718, 5.092)              # the narrow house's windows (columns 1081..1109)
W_TOP = (10.838, 11.665, 5.854, 6.949)
W_END = (xcol(1302, DN), xcol(1355.7, DN), hrow(185, DN), hrow(130.7, DN))
W_BATH = (xcol(1390, DN), xcol(1420.7, DN), hrow(140, DN), hrow(119.3, DN))
W_SIDE = (7.55, 8.42, 4.95, 5.72)
W_STORE = (7.7, 8.5, 1.35, 2.05)
D_YARD = (9.35, 10.15, G + 0.06, 2.12)
CT = 7.37


def roofline(y):
    return EYE + SLOPE * y


def skin(F, name, u0, u1, z0, z1, holes, o0, o1, mat):
    us = sorted({u0, u1, *[min(max(h[k], u0), u1) for h in holes for k in (0, 1)]})
    for a, b in zip(us, us[1:]):
        if b - a > 1e-4:
            m = (a + b) / 2
            for p, q in cut(z0, z1, [(h[2], h[3]) for h in holes if h[0] < m < h[1]]):
                F.box(name, a, b, o0, o1, p, q, mat, 0.0005, tint=0.5)


def tower_shell(K):
    FS, FN, FB = Face(K, 'X-', XR), Face(K, 'Y-', DN), Face(K, 'X+', XB)
    n = 'tower_wall'
    log = (DN - 0.1, LOG_D, ZS, ZC)
    clad(FS, n, DN, DM, BAY_Z, ZR - 0.06, [log], 'boards', 0.182, joint=0.0)
    logn = (XR - 0.1, 4.99, ZS, ZC)
    holes = [logn, W_END, W_BATH, W_SIDE]
    clad(FN, n, XR, 7.13, BAY_Z, ZR - 0.06, holes, 'panel_n', 0.43, gap=0.0030, jitter=0.0012, nails=False, calm=True)
    for u in (5.02, 5.46, 5.90, 6.34, 6.77, 7.10):
        for z in np.arange(ZL + 0.12, ZR - 0.1, 0.42):
            if not any(h[0] - 0.08 < u < h[1] + 0.08 and h[2] - 0.08 < z < h[3] + 0.08 for h in (W_END, W_BATH)):
                FN.disc('nails', u, 0.0185, z, [(0.010, 0), (0.008, 0.004), (0, 0.006)], 'nail', 8)
    for u, L in ((5.15, 0.7), (5.78, 0.4), (6.15, 0.9), (6.62, 0.6), (7.0, 0.8)):
        FN.quad('stains', u, u + 0.16, 0.0235, ZR - 0.075, ZR - 0.075 - L, 'stain')
    clad(FN, n, 4.98, 7.13, G + 0.3, BAY_Z, [], 'panel', 0.43, joint=1.45, gap=0.004, jitter=0.002)
    clad(FN, n, 7.13, XB, ZS, ZR - 0.06, [W_SIDE], 'panel', 0.43, joint=0.92, gap=0.009, jitter=0.006)
    lapped(FN, n, 7.13, XB - 0.02, G + 0.3, ZS, [W_STORE, D_YARD])
    back = [(8.62, 9.75, ZL + 0.02, 5.72), (9.98, 10.30, 5.1, 5.6), (8.5, 9.0, 2.35, 2.85)]
    clad(FB, n, DN, DM, ZS, ZR - 0.06, back[:2], 'boards_c', 0.146, joint=1.3, gap=0.009)
    lapped(FB, n, DN + 0.02, DM, G + 0.3, ZS, back[2:])
    FR = Face(K, 'Y+', DM)                                 # the short return past the narrow house
    clad(FR, n, XBC - 0.13, XB, ZS, ZR - 0.06, [], 'boards_c', 0.13, joint=1.3, gap=0.009)
    lapped(FR, n, XBC - 0.13, XB - 0.02, G + 0.3, ZS, [])
    FR.box(n, XBC - 0.02, XBC + 0.07, 0.0, 0.05, G + 0.3, ZR - 0.07, 'trim', 0.006, tint=0.5)          # a flashing in the corner
    FR.box(n, XBC - 0.02, XB + 0.02, 0.0, 0.034, ZS + 0.004, ZL - 0.002, 'concrete_d', 0.006, tint=0.4)
    FR.box(n, XBC - 0.05, XB, -0.12, 0.035, G - 0.1, G + 0.3, 'concrete', 0.006)
    pipe(FR, 'pipes', [(10.86, 0.06, ZR - 0.15), (10.86, 0.06, G + 0.1)], 0.018, 'rust')
    FR.box('fittings', 10.56, 10.74, 0.018, 0.09, 5.30, 5.56, 'steel', 0.008)
    FR.tube('pipes', [(10.65, 0.04, 5.30), (10.65, 0.04, 3.2)], 0.009, 'black', 6)
    FR.stain(10.56, 10.74, 5.30, 0.6, 'stain_r')
    # the sheets' cover battens on the unseen sides, each screwed at its ends
    for F, a, b, hz in ((FN, 7.13, XB, [W_SIDE, W_STORE, D_YARD, (8.95, 9.75, 4.2, 5.35), (7.7, 8.8, 2.7, 3.5), (9.9, 10.4, 5.0, 5.5)]),):
        nb = round((b - a) / 0.55)
        for i in range(1, nb):
            u = a + (b - a) * i / nb
            for z0, z1 in cut(
                    ZL, ZR - 0.07, [(h[2] - 0.06, h[3] + 0.06) for h in hz if h[0] - 0.07 < u < h[1] + 0.07]):
                F.box(n, u - 0.022, u + 0.022, 0.016, 0.034 + 0.003 * K.rng.random(), z0 + 0.004, z1 - 0.004, 'panel', 0.006)
                for z in (z0 + 0.05, z1 - 0.05):
                    F.disc('nails', u, 0.0365, z, [(0.009, 0), (0.007, 0.003), (0, 0.004)], 'steel', 8)
                if K.rng.random() < 0.6:
                    F.stain(u - 0.03, u + 0.03, z0 + 0.06, 0.05 + 0.3 * K.rng.random(), 'stain_r', 0.040)
    # corners: folded metal angles
    for x, y, z0, sx, sy in ((XR, DN, ZC, 1, 1), (XB, DN, G + 0.3, -1, 1), (XB, DM, G + 0.3, -1, -1)):
        ox, oy = x - sx * 0.0225, y - sy * 0.0225
        z1 = ZR - 0.076
        K.box(n, ox, ox + sx * 0.032, oy, oy + sy * 0.009, z0, z1, 'panel', 0.003, tint=0.45)
        K.box(n, ox, ox + sx * 0.009, oy, oy + sy * 0.032, z0, z1, 'panel', 0.003, tint=0.45)
    # the plinth
    for F, a, b in ((FN, 5.0, XB), (FB, DN, DM)):
        for i in range(int((b - a) / 0.6) + 1):
            u = a + 0.6 * i
            if u < b - 0.02 and not (F is FN and D_YARD[0] - 0.3 < u < D_YARD[1] - 0.3):
                F.box(n, u + 0.002, min(b, u + 0.6) - 0.002, -0.12, 0.035, G - 0.1, G + 0.3, 'concrete', 0.006)
    FN.box(n, D_YARD[0] - 0.05, D_YARD[1] + 0.05, -0.12, 0.3, G - 0.1, G + 0.06, 'concrete', 0.01)
    # the slab band round the near end, at the balcony's height
    for i in range(9):
        a, b = 4.99 + i * 0.7, min(XB, 4.99 + (i + 1) * 0.7)
        if b > a:
            FN.box(n, a + 0.001, b - 0.001, 0.0, 0.034, ZS + 0.004, ZL - 0.002, 'concrete_d', 0.006, tint=0.4)
    for a, b in ((DN, 9.36), (9.36, DM)):
        FB.box(n, a + 0.001, b - 0.001, 0.0, 0.034, ZS + 0.004, ZL - 0.002, 'concrete_d', 0.006, tint=0.4)
    FS.box(n, LOG_D + 0.02, DM - 0.06, 0.0, 0.026, ZS + 0.02, ZS + 0.04, 'trim', 0.003)
    # an edge strip under the loggia, down to the shop (the painting's lit upright at column 1279)
    FN.box(n, 4.978, 5.004, 0.0, 0.026, BAY_Z, ZS, 'panel', 0.004)
    # the floors, and the bay's ceiling
    K.box('structure', XR + 0.02, XB - 0.1, DN + 0.02, DM, 4.31, ZS + 0.0, 'concrete_d', 0.01)
    K.box('structure', 5.0, XB - 0.1, DN + 0.1, DM, ZS, ZL - 0.02, 'concrete_d', 0.01)
    K.box('structure', XR + 0.1, XB - 0.1, DN + 0.1, DM, ROOM_Z + 0.02, ZR, 'concrete', 0.01)
    skin(Face(K, 'X-', BAY_X), 'structure', DN, 10.70, G, BAY_Z, [], -0.12, 0, 'concrete')
    for y in (DN + 0.1, 10.5):
        K.box('structure', BAY_X - 0.14, BAY_X, y - 0.1, y + 0.1, G, BAY_Z, 'concrete', 0.012)
    K.box('structure', BAY_X, XB - 0.1, DN + 0.05, DM, G - 0.1, G + 0.04, 'concrete', 0.01)
    # the coping: lengths with joints, a drip edge under its lip
    def cope(x0, x1, y0, y1, along):
        L = (x1 - x0) if along == 'x' else (y1 - y0)
        m = max(1, round(L / 0.735))
        for i in range(m):
            a, b = i * L / m + 0.002, (i + 1) * L / m - 0.002
            r = (x0 + a, x0 + b, y0, y1) if along == 'x' else (x0, x1, y0 + a, y0 + b)
            K.box('coping', *r, ZR - 0.058, ZR, 'coping', 0.007, tint=0.5 + 0.2 * (i % 2))
    cope(XR - 0.032, XR + 0.15, DN - 0.032, DM, 'y')
    cope(XR + 0.151, XB + 0.032, DN - 0.032, DN + 0.15, 'x')
    cope(XB - 0.15, XB + 0.032, DN + 0.151, DM + 0.02, 'y')
    K.box('coping', XR - 0.018, XR + 0.02, DN - 0.018, DM, ZR - 0.074, ZR - 0.056, 'black', 0.002)
    K.box('coping', XR - 0.018, XB, DN - 0.018, DN + 0.02, ZR - 0.074, ZR - 0.056, 'black', 0.002)
    for k in range(5):
        K.box('coping', XR - 0.026, XR + 0.0, DN + 0.3 + k * 0.42, DN + 0.31 + k * 0.42, ZR - 0.07, ZR - 0.05, 'steel', 0.002)
    # the cowl on the corner (columns 1237..1247)
    K.box('coping', 4.642, 4.752, DN + 0.02, DN + 0.16, ZR, ZR + 0.045, 'coping', 0.01, tint=0.3)
    K.tube('coping', [(4.642, DN + 0.09, ZR + 0.04), (4.752, DN + 0.09, ZR + 0.04)], 0.032, 'coping', 14, tint=0.4)


def runs(K):
    """the rain's marks under the copings, the slab bands and the balconies"""
    r = K.rng
    for F, a, b, z in ((Face(K, 'Y-', DN), 6.6, XB, ZR - 0.07), (Face(K, 'Y-', DN), 6.6, XB, ZS), (Face(K, 'X+', XB), DN, DM, ZR - 0.07),
                       (Face(K, 'X-', XR), DN, DM, ZR - 0.07), (Face(K, 'X-', XR), 10.5, DF, 5.42), (Face(K, 'X-', XR), 10.5, DF, 7.21),
                       (Face(K, 'Y+', DF), XR, XBC, 5.42), (Face(K, 'Y+', DF), XR, XBC, 3.21), (Face(K, 'Y+', DF), XR, XBC, 8.45),
                       (Face(K, 'X+', XB), DN, DM, ZS - 0.01)):
        u = a + 0.1
        front = F.kind == 'X-'
        while u < b - 0.3:
            w = r.uniform(0.08, 0.34)
            if not (front and z > 6 and u < DM and False):
                F.stain(u, min(b, u + w), z, r.uniform(0.18, 0.5) if front else r.uniform(0.35, 1.1))
            u += w + (r.uniform(0.5, 1.5) if F.kind == 'Y+' or front else r.uniform(0.15, 0.6))


def end_wall_things(K):
    FN = Face(K, 'Y-', DN)
    runs(K)
    window(FN, *W_END, recess=0.022, frame='alu', glass='glass_e', wall=0.12, sill_ext=0.045, fw=0.022, reveal='coping', smat='coping', sh=0.013)
    curtain(K, 'curtains', DN + 0.17, W_END[0] - 0.02, W_END[0] + 0.15, W_END[2] - 0.03, W_END[3] + 0.02, 'curtain_g', 'x', 6)
    curtain(K, 'curtains', DN + 0.17, W_END[1] - 0.10, W_END[1] + 0.02, W_END[2] - 0.03, W_END[3] + 0.02, 'curtain_g', 'x', 6)
    window(FN, *W_BATH, recess=0.05, sashes=1, frame='alu', glass='frost', wall=0.12, sill_ext=0.03, fw=0.018)
    u, z = xcol(1435.5, DN), hrow(123.5, DN)            # the bathroom's round vent
    FN.disc('fittings', u, 0.0, z, [(0.052, 0.0), (0.052, 0.02), (0.044, 0.03), (0.0, 0.03)], 'alu', 20)
    FN.disc('fittings', u, 0.03, z, [(0.036, 0.0), (0.030, 0.016), (0.0, 0.018)], 'coping', 18)
    for k in range(3):
        FN.box('fittings', u - 0.03, u + 0.03, 0.045, 0.05, z - 0.018 + k * 0.014, z - 0.011 + k * 0.014, 'black', 0.001)
    a, b, p, q = xcol(1310.5, DN), xcol(1325.5, DN - 0.09), hrow(294.0, DN - 0.05), hrow(282, DN)   # the kitchen's hood
    K.prism('fittings', [(DN - 0.02, q), (DN - 0.05, q), (DN - 0.09, p + 0.035), (DN - 0.09, p), (DN - 0.02, p)], 0, a, b,
            'concrete_d', 0.35)
    FN.box('fittings', a - 0.012, b + 0.012, 0.0, 0.024, p - 0.01, q + 0.012, 'concrete_d', 0.003)
    for k in range(3):
        FN.box('fittings', a + 0.01, b - 0.01, 0.03 + k * 0.022, 0.04 + k * 0.022, p - 0.004, p + 0.004, 'black', 0.001)
    FN.box('fittings', a - 0.014, b + 0.014, 0.0, 0.0195, p - 0.014, q + 0.014, 'panel_n', 0.003, tint=0.3)
    FN.stain(a, b, p - 0.02, 0.5)
    FN.stain(xcol(1435.5, DN) - 0.04, xcol(1435.5, DN) + 0.04, hrow(123.5, DN) - 0.05, 0.55, 'stain_r')
    # past the painting's edge: a lit room, its unit, the yard door
    window(FN, *W_SIDE, recess=0.06, frame='alu', sill_ext=0.05, bars=0, hood=True)
    curtain(K, 'curtains', DN + 0.17, W_SIDE[0], W_SIDE[0] + 0.25, W_SIDE[2] - 0.02, W_SIDE[3] + 0.02, 'curtain', 'x', 6)
    curtain(K, 'curtains', DN + 0.17, W_SIDE[1] - 0.22, W_SIDE[1], W_SIDE[2] - 0.02, W_SIDE[3] + 0.02, 'curtain', 'x', 5)
    ac_unit(FN, 9.0, 4.62, bracket=True)
    shutter(FN, *W_STORE)
    steel_door(FN, *D_YARD, pane=False)
    lamp_wall(FN, D_YARD[0] - 0.22, 2.05)
    pipe(FN, 'pipes', [(10.72, 0.07, ZR - 0.1), (10.72, 0.07, G)], 0.034)
    pipe(FN, 'pipes', [(6.86, 0.065, ZR - 0.2), (6.86, 0.065, G + 0.12), (6.86, 0.13, G + 0.04)], 0.028, 'coping')
    FN.box('pipes', 6.78, 6.94, 0.02, 0.14, ZR - 0.22, ZR - 0.1, 'coping', 0.012)
    FN.box('pipes', 6.80, 6.92, 0.03, 0.13, ZR - 0.27, ZR - 0.22, 'coping', 0.012)
    # a cable run and its boxes, a louvre, a patch of ribbed sheet, an old enamel sign and its lamp
    FN.tube('pipes', [(7.2, 0.035, 5.95), (7.2, 0.035, 4.05), (7.36, 0.035, 3.9), (8.9, 0.035, 3.9), (9.0, 0.035, 3.8), (9.0, 0.035, 2.75)], 0.010, 'black', 6)
    FN.box('fittings', 7.12, 7.28, 0.018, 0.09, 4.12, 4.36, 'steel', 0.008)
    FN.box('fittings', 8.92, 9.08, 0.018, 0.08, 2.55, 2.76, 'acwhite', 0.008)
    FN.stain(7.12, 7.28, 4.12, 0.7, 'stain_r')
    for k in range(7):
        FN.box('fittings', 9.95, 10.35, 0.02, 0.05 - 0.002 * (k % 2), 5.10 + k * 0.045, 5.135 + k * 0.045, 'alu', 0.004)
    for r in ((9.93, 9.955, 5.07, 5.44), (10.345, 10.37, 5.07, 5.44), (9.93, 10.37, 5.07, 5.095), (9.93, 10.37, 5.415, 5.44)):
        FN.box('fittings', r[0], r[1], 0.015, 0.062, r[2], r[3], 'alu', 0.004)
    FN.stain(9.95, 10.35, 5.07, 0.6)
    for i in range(18):
        u = 5.55 + i * 0.056
        FN.tube('patch', [(u, 0.022, 2.25), (u, 0.022, 3.35)], 0.016, 'rustplate', 6, tint=0.3 + 0.4 * (i % 3) / 2)
    FN.box('patch', 5.52, 6.54, 0.012, 0.024, 2.24, 3.36, 'rustplate', 0.003)
    for r in ((5.49, 6.57, 2.21, 2.25), (5.49, 6.57, 3.35, 3.39), (5.49, 5.53, 2.21, 3.39), (6.53, 6.57, 2.21, 3.39)):
        FN.box('patch', r[0], r[1], 0.012, 0.052, r[2], r[3], 'oldwood', 0.005)
    for z in (2.42, 3.18):
        FN.box('patch', 5.44, 5.56, 0.018, 0.058, z - 0.03, z + 0.03, 'steel', 0.004)
    FN.box('patch', 6.46, 6.58, 0.03, 0.062, 2.78, 2.82, 'steel', 0.004)
    for z in (2.32, 2.8, 3.28):
        for i in range(0, 18, 3):
            FN.disc('patch', 5.578 + i * 0.056, 0.030, z, [(0.010, 0), (0.006, 0.006), (0, 0.007)], 'steel', 8)
    FN.stain(5.6, 6.5, 2.25, 0.9, 'stain_r')
    FN.box('fittings', 7.75, 8.75, 0.03, 0.055, 2.78, 3.42, 'signface', 0.008)
    for r in ((7.73, 8.77, 2.76, 2.79), (7.73, 8.77, 3.41, 3.44), (7.73, 7.76, 2.76, 3.44), (8.74, 8.77, 2.76, 3.44)):
        FN.box('fittings', r[0], r[1], 0.02, 0.07, r[2], r[3], 'rust', 0.004)
    M = lambda x, z: Matrix.Translation((x, DN - 0.056, z)) @ Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()
    K.text('fittings', '桜荘', 0.24, 'cloth_blue', M(8.25, 3.19), 0.001, FONT())
    K.text('fittings', '空室あり', 0.12, 'cloth_red', M(8.25, 2.90), 0.001, FONT())
    FN.tube('fittings', [(8.25, 0.02, 3.62), (8.25, 0.16, 3.72), (8.25, 0.30, 3.66)], 0.010, 'black', 8)
    K.lathe('fittings', (8.25, DN - 0.30, 3.56), [(0.085, 0), (0.08, 0.02), (0.02, 0.09), (0, 0.10)], 'black', 18)
    K.ball('fittings', (8.25, DN - 0.30, 3.575), 0.035, 'bulb', 12, 8)
    FN.stain(7.76, 8.74, 2.76, 0.6, 'stain_r')
    pipe(FN, 'pipes', [(9.1, 0.05, 4.66), (9.1, 0.05, 2.6), (8.9, 0.05, 2.5), (8.9, 0.05, G + 0.02)], 0.018, 'pvc')
    for i, (u, h) in enumerate(((7.42, 0.34), (7.42 + 0.02, 0.34), (7.4, 0.34))):
        crate(K, u, DN - 0.34, G + i * 0.26, ('oldwood', 'darkwood', 'cloth_green')[i], 0.03 * (i - 1))
    for i in range(2):                                    # gas bottles, chained
        gas(K, 8.72 + i * 0.29, DN - 0.2)
    FN.tube('fittings', [(8.55, 0.02, G + 0.8), (8.6, 0.36, G + 0.8), (9.13, 0.36, G + 0.8), (9.18, 0.02, G + 0.8)], 0.006,
            'steel', 6)
    FN.box('fittings', 8.62, 9.1, 0.0, 0.05, G + 1.25, G + 1.33, 'steel')
    FN.tube('pipes', [(8.72, 0.2, G + 1.12), (8.75, 0.06, G + 1.28), (9.02, 0.06, G + 1.28), (9.01, 0.2, G + 1.12)], 0.008,
            'orange', 6)


def crate(K, x, y, z, mat, turn=0.0):
    c, s = math.cos(turn), math.sin(turn)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    at = np.array([x, y, z])

    def b(x0, x1, y0, y1, z0, z1):
        K.box('yard', x + x0, x + x1, y + y0, y + y1, z + z0, z + z1, mat, 0.004, R, at, 0.5)
    b(-0.2, 0.2, -0.14, 0.14, 0, 0.015)
    for k in range(4):
        h = 0.02 + k * 0.058
        b(-0.2, 0.2, -0.15, -0.135, h, h + 0.04)
        b(-0.2, 0.2, 0.135, 0.15, h, h + 0.04)
        b(-0.21, -0.195, -0.15, 0.15, h, h + 0.04)
        b(0.195, 0.21, -0.15, 0.15, h, h + 0.04)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b(sx * 0.205 - 0.012, sx * 0.205 + 0.012, sy * 0.145 - 0.012, sy * 0.145 + 0.012, 0, 0.25)


def gas(K, x, y):
    K.lathe('yard', (x, y, G), [(0.0, 0.0), (0.11, 0.0), (0.12, 0.03), (0.125, 0.06), (0.125, 0.86), (0.1, 0.95), (0.05, 0.99),
                                (0.0, 0.99)], 'acwhite', 24)
    K.lathe('yard', (x, y, G + 0.98), [(0.075, 0.0), (0.075, 0.13), (0.068, 0.13), (0.068, 0.0)], 'steel', 18)
    K.lathe('yard', (x, y, G + 0.99), [(0.02, 0.0), (0.02, 0.09), (0.0, 0.09)], 'rust', 10)
    K.lathe('yard', (x, y, G + 0.4), [(0.1265, 0.0), (0.1265, 0.14)], 'cloth_red', 24)


def ac_unit(F, u, z, bracket=False, w=0.62, h=0.44, d=0.24, n='ac', body='acwhite'):
    o = 0.07
    F.box(n, u, u + w, o, o + d, z, z + h, body, 0.014, tint=0.6)
    F.box(n, u - 0.006, u + w + 0.006, o - 0.004, o + d + 0.006, z + h, z + h + 0.014, body, 0.005, tint=0.75)
    r, cu, cz = h * 0.40, u + w * 0.36, z + h * 0.5
    F.disc(n, cu, o + d + 0.001, cz, [(r, 0.0), (r, 0.004), (0, 0.004)], 'black', 30, 0.2)
    for k in range(5):
        q = r * (0.28 + 0.18 * k)
        F.tube(n, [(cu + q * math.cos(a), o + d + 0.012, cz + q * math.sin(a)) for a in
                   [2 * math.pi * i / 22 for i in range(23)]], 0.0028, 'alu', 4, caps=False)
    for k in range(8):
        a = math.pi * k / 4
        F.tube(n, [(cu + 0.02 * math.cos(a), o + d + 0.013, cz + 0.02 * math.sin(a)),
                   (cu + r * math.cos(a), o + d + 0.012, cz + r * math.sin(a))], 0.0028, 'alu', 4)
    F.disc(n, cu, o + d + 0.008, cz, [(0.034, 0), (0.030, 0.01), (0, 0.012)], 'acwhite', 16)
    F.box(n, u + w * 0.74, u + w * 0.95, o + d, o + d + 0.005, z + h * 0.62, z + h * 0.86, 'alu', 0.002)
    for s in (0.08, w - 0.12):
        F.box(n, u + s, u + s + 0.04, o + 0.01, o + d - 0.01, z - 0.03, z, 'black', 0.004)
        if bracket:
            F.box(n, u + s, u + s + 0.03, 0.0, o + d + 0.03, z - 0.055, z - 0.03, 'steel', 0.003)
            F.tube(n, [(u + s + 0.015, 0.01, z - 0.32), (u + s + 0.015, o + d, z - 0.045)], 0.011, 'steel', 6)
            F.box(n, u + s, u + s + 0.03, 0.0, 0.02, z - 0.35, z - 0.03, 'steel', 0.003)
    if bracket:
        F.stain(u + 0.05, u + 0.16, z - 0.3, 0.7, 'stain_r')
        F.stain(u + w - 0.16, u + w - 0.04, z - 0.3, 0.9, 'stain_r')
    F.tube(n, [(u + w, o + 0.1, z + 0.1), (u + w + 0.05, o + 0.08, z + 0.1), (u + w + 0.07, 0.04, z + 0.16),
               (u + w + 0.07, 0.035, z + 0.7)], 0.018, 'pvc', 8)


def shutter(F, u0, u1, z0, z1, n='doors'):
    """a rolling steel shutter, down: its box, its slats, its guides, its bottom rail and lock"""
    F.box(n, u0, u1, -0.07, -0.05, z0, z1, 'acgrey', 0.002)
    m = round((z1 - z0 - 0.06) / 0.036)
    for i in range(m):
        z = z0 + 0.05 + (z1 - z0 - 0.06) * i / m
        F.tube(n, [(u0 + 0.03, -0.045, z + 0.016), (u1 - 0.03, -0.045, z + 0.016)], 0.0165, 'acgrey', 8, tint=F.K.rng.uniform(0.3, 0.8))
    F.box(n, u0 + 0.02, u1 - 0.02, -0.055, -0.018, z0 + 0.004, z0 + 0.05, 'trim', 0.004)
    for a, b in ((u0, u0 + 0.035), (u1 - 0.035, u1)):
        F.box(n, a, b, -0.07, 0.03, z0, z1, 'trim', 0.004)
    F.box(n, u0 - 0.03, u1 + 0.03, -0.02, 0.12, z1 - 0.02, z1 + 0.13, 'trim', 0.012)
    F.box(n, u0 - 0.04, u1 + 0.04, -0.01, 0.055, z0 - 0.03, z0, 'trim', 0.004)
    F.disc(n, (u0 + u1) / 2, -0.018, z0 + 0.027, [(0.014, 0), (0.012, 0.005), (0, 0.006)], 'steel', 14)
    F.stain(u0, u1, z0 - 0.03, 0.6, 'stain_r')


def louvre(F, u0, u1, z0, z1, n='fittings'):
    """a deep louvre in its frame"""
    F.box(n, u0, u1, -0.10, -0.09, z0, z1, 'black', 0.001)
    for r in ((u0, u0 + 0.025, z0, z1), (u1 - 0.025, u1, z0, z1), (u0, u1, z0, z0 + 0.025), (u0, u1, z1 - 0.025, z1)):
        F.box(n, r[0], r[1], -0.10, 0.035, r[2], r[3], 'trim', 0.004)
    m = max(4, round((z1 - z0 - 0.05) / 0.055))
    for i in range(m):
        z = z0 + 0.03 + (z1 - z0 - 0.06) * i / m
        for o, dz in ((-0.07, 0.036), (-0.045, 0.024), (-0.02, 0.012), (0.005, 0.0)):
            F.box(n, u0 + 0.02, u1 - 0.02, o, o + 0.027, z + dz, z + dz + 0.010, 'acgrey', 0.001, tint=0.4 + 0.1 * (i % 3))
    F.stain(u0, u1, z0, 0.5)


def steel_door(F, u0, u1, z0, z1, n='doors', pane=True):
    for r in ((u0, u0 + 0.05, z0, z1), (u1 - 0.05, u1, z0, z1), (u0, u1, z1 - 0.05, z1)):
        F.box(n, r[0], r[1], -0.11, 0.03, r[2], r[3], 'trim', 0.005)
    h, q0, q1 = z1 - z0, u0 + 0.05 + 0.155, u1 - 0.05 - 0.155
    w0, w1 = z0 + h * 0.695, z0 + h * 0.845
    if not pane:
        F.box(n, q0 - 0.002, q1 + 0.002, -0.068, -0.0305, w0 - 0.002, w1 + 0.002, 'doorleaf', 0.0005, tint=0.8)
        for i in range(5):                                # (a few vent slats pressed in the blind leaf)
            F.box(n, q0 + 0.02, q1 - 0.02, -0.031, -0.020, w0 + 0.02 + i * 0.045, w0 + 0.042 + i * 0.045, 'doorleaf', 0.004, tint=0.95)
    for r in ((u0 + 0.05, q0, z0 + 0.012, z1 - 0.05), (q1, u1 - 0.05, z0 + 0.012, z1 - 0.05), (q0, q1, z0 + 0.012, w0), (q0, q1, w1, z1 - 0.05)):
        F.box(n, r[0], r[1], -0.07, -0.03, r[2], r[3], 'doorleaf', 0.001, tint=0.8)
    F.box(n, u0 + 0.05, u1 - 0.05, -0.1, 0.02, z0 - 0.01, z0 + 0.012, 'steel', 0.003)
    a, b, h = u0 + 0.05, u1 - 0.05, z1 - z0
    for p, q in ((0.08, 0.36), (0.44, 0.60)):
        for r in ((a + 0.09, b - 0.09, z0 + h * p, z0 + h * p + 0.012), (a + 0.09, b - 0.09, z0 + h * q - 0.012, z0 + h * q),
                  (a + 0.09, a + 0.102, z0 + h * p, z0 + h * q), (b - 0.102, b - 0.09, z0 + h * p, z0 + h * q)):
            F.box(n, r[0], r[1], -0.032, -0.022, r[2], r[3], 'doorleaf', 0.003)
    if pane:
        for r in ((q0 - 0.015, q0 + 0.004, w0 - 0.015, w1 + 0.015), (q1 - 0.004, q1 + 0.015, w0 - 0.015, w1 + 0.015), (q0, q1, w0 - 0.015, w0 + 0.004), (q0, q1, w1 - 0.004, w1 + 0.015)):
            F.box(n, r[0], r[1], -0.072, -0.024, r[2], r[3], 'frame', 0.003)
        F.quad('panes', q0, q1, -0.05, w0, w1, 'frost')
    F.disc(n, b - 0.07, -0.03, z0 + h * 0.49, [(0.024, 0), (0.024, 0.008), (0.01, 0.01), (0.01, 0.03), (0.026, 0.04),
                                               (0.026, 0.055), (0, 0.06)], 'steel', 16)
    for k in (0.14, 0.5, 0.86):
        F.tube(n, [(a + 0.004, -0.024, z0 + h * k - 0.045), (a + 0.004, -0.024, z0 + h * k + 0.045)], 0.009, 'steel', 8)


def lamp_wall(F, u, z, n='fittings'):
    F.disc(n, u, 0.02, z, [(0.05, 0), (0.05, 0.015), (0, 0.016)], 'black', 16)
    F.tube(n, [(u, 0.03, z), (u, 0.09, z + 0.03), (u, 0.13, z + 0.0)], 0.009, 'black', 8)
    F.K.lathe(n, F.p(u, 0.13, z - 0.1), [(0.05, 0.05), (0.055, 0.06), (0.02, 0.10), (0.0, 0.105)], 'black', 16)
    F.K.lathe(n, F.p(u, 0.13, z - 0.12), [(0.0, 0.0), (0.03, 0.01), (0.042, 0.04), (0.036, 0.072)], 'bulb', 16)


def loggia(K):
    n = 'loggia'
    # the slab, its lit edge strip, its deck
    K.box(n, XR - 0.022, 5.0, DN - 0.022, LOG_D + 0.02, ZS, ZL - 0.012, 'concrete_d', 0.006, tint=0.6)
    for i in range(6):
        x = XR + 0.035 + i * 0.06
        K.box(n, x, x + 0.054, DN + 0.02, LOG_D, ZL - 0.012, ZL + 0.002, 'soffit', 0.003)
    # the far wall and the near return, in boards
    clad(Face(K, 'Y-', LOG_D), n, XR + 0.02, 5.06, ZL, ZC, [], 'recess', 0.15, gap=0.002, jitter=0.0003, nails=False, proud=0.012, back=0.06)
    clad(Face(K, 'X-', GX - 0.03), n, DN + 0.01, 8.424, ZL, ZC, [], 'recess2', 0.146, nails=False, proud=0.012, back=0.08)
    clad(Face(K, 'Y-', DN), n, 4.99, 5.04, ZL, ZC, [], 'panel', 0.1, back=0.1)
    # the ceiling: thin boards, a cove light along the glass (the painting's warm edge)
    K.box('structure', XR + 0.1, GX + 0.03, DN + 0.05, DM, ZC + 0.012, ROOM_Z + 0.02, 'ceil_dark', 0.004)
    K.box('structure', GX + 0.03, 5.1, DN + 0.05, 8.42, ZC + 0.012, ROOM_Z + 0.02, 'ceil_dark', 0.004)
    K.box(n, GX + 0.0, GX + 0.058, 8.44, LOG_D + 0.2, ZH - 0.030, ZH + 0.002, 'ceil_dark', 0.002)
    for i in range(7):
        x = XR + 0.012 + i * 0.054
        K.box(n, x, x + 0.0535, DN + 0.004, LOG_D, ZC, ZC + 0.014, 'soffit_n', 0.0012, tint=0.5)
    # the glazed wall: wood posts at its ends, a dark head and track, three dark mullions (columns 1207, 1226, 1246)
    F = Face(K, 'X-', GX)
    a, b, zb = 8.472, LOG_D - 0.002, ZL + 0.0
    K.box(n, GX - 0.03, GX + 0.02, a - 0.04, b + 0.0, ZH, ZC, 'night', 0.004)
    F.box(n, a, b, -0.02, 0.012, ZH - 0.026, ZH, 'night', 0.003)
    K.box(n, GX + 0.02, GX + 0.056, a - 0.02, b, ZH - 0.004, ROOM_Z + 0.02, 'ceil_dark', 0.002)
    F.box(n, a, b, -0.05, 0.02, zb, zb + 0.022, 'frame', 0.003)
    F.box(n, a, a + 0.055, -0.012, 0.014, zb + 0.022, ZH - 0.026, 'woodframe', 0.004, tint=0.7)
    F.box(n, b - 0.050, b, -0.012, 0.014, zb + 0.022, ZH - 0.026, 'woodframe', 0.004, tint=0.7)
    mul = [dcol(c, GX) for c in (1245.8, 1225.8, 1206.7)]
    for i, m in enumerate(mul):
        F.box(n, m - 0.0085, m + 0.0085, -0.016 + 0.002 * (i % 2), 0.004, zb + 0.022, ZH - 0.026, 'frame', 0.003, tint=0.1)
        F.box(n, m - 0.019, m - 0.012, -0.004, 0.012, 4.98, 5.10, 'steel', 0.002)
    ed = [a + 0.052, *mul, b - 0.056]
    for p, q in zip(ed, ed[1:]):
        F.box(n, p, q, -0.026, 0.002, zb + 0.022, zb + 0.05, 'frame', 0.003)
        F.box('glass', p, q, -0.014, -0.011, zb + 0.05, ZH - 0.026, 'glass', 0.0005)
    railing(K)


def railing(K):
    """the painting's: square bars, a handrail, a second rail just under it, a low rail, the foot rail on the slab"""
    n = 'railing'
    zt = hrow(211.7, DN)
    z2, z1, z0 = hrow(219.8, DN), hrow(255.6, DN), ZL
    x0, x1, y0, y1 = XR + 0.0, 4.988, DN + 0.0, LOG_D + 0.012
    r = 0.0085
    m = 'rail'
    for (z, h, w) in ((zt, 0.014, 0.011), (z2, 0.008, 0.005), (z1, 0.008, 0.005), (z0 + 0.007, 0.014, 0.011)):
        K.box(n, x0 - w, x0 + w, y0 - w, y1, z - h / 2, z + h / 2, m, 0.004, tint=0.75)
        K.box(n, x0 + w, x1, y0 - w, y0 + w, z - h / 2, z + h / 2, m, 0.004, tint=0.75)
    for x, y in ((x0, y0), (x0, y1 - 0.02), (x1 - 0.008, y0)):
        K.box(n, x - 0.009, x + 0.009, y - 0.009, y + 0.009, z0, zt, m, 0.003, tint=0.8)
        K.box(n, x - 0.024, x + 0.024, y - 0.024, y + 0.024, z0, z0 + 0.008, m, 0.003)
    bars = 21
    for i in range(1, bars):
        y = y0 + (y1 - 0.02 - y0) * i / bars
        K.box(n, x0 - 0.005, x0 + 0.005, y - 0.0048, y + 0.0048, z0 + 0.01, zt, m, 0.002, tint=0.65)
    for i in range(1, 4):
        x = x0 + (x1 - 0.008 - x0) * i / 4
        K.box(n, x - 0.0048, x + 0.0048, y0 - 0.005, y0 + 0.005, z0 + 0.01, zt, m, 0.002, tint=0.65)
    # a towel over the rail, a geranium pot hung inside, slippers on the deck
    K.lathe(n, (4.88, 9.62, ZL), [(0.0, 0), (0.035, 0), (0.046, 0.07), (0.05, 0.07), (0.05, 0.08), (0.042, 0.08), (0.04, 0.06),
                                  (0, 0.06)], 'clay', 16)
    K.leaves('garden_leaves', (4.88, 9.62, ZL + 0.13), (0.055, 0.055, 0.05), 90, 0.022, [('leaf_green', 0.6),
                                                                                        ('leaf_green2', 0.4)], 0.6)
    for k in range(2):
        K.box(n, 4.90, 4.96, 8.62 + k * 0.05, 8.655 + k * 0.05, ZL, ZL + 0.014, 'cloth_blue', 0.006)


def FONT():
    f = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', 'Noto Sans CJK Regular.woff2')
    return f if os.path.exists(f) else None


def rooms_tower(K):
    n = 'room_living'
    x0, x1, y0, y1, z0, zc = GX + 0.05, 8.3, 8.42, 10.22, ZL, ROOM_Z
    YE = 9.615                                          # where the dark boards of the ceiling end (row 130)
    for i in range(24):                                 # the floorboards
        y = y0 + i * (y1 - y0) / 24
        K.box(n, x0 - 0.04, x1, y + 0.001, y + (y1 - y0) / 24 - 0.001, z0 - 0.02, z0, 'floor', 0.002)
    skin(Face(K, 'Y-', y1), n, x0 - 0.05, x1, z0, zc, [], -0.03, 0, 'plaster_in')
    skin(Face(K, 'X-', x1), n, y0, y1, z0, zc, [(8.75, 9.2, z0, z0 + 0.98)], -0.03, 0, 'plaster_in')
    skin(Face(K, 'Y+', y0), n, x0 - 0.05, x1, z0, zc, [W_END, W_BATH, W_SIDE], -0.03, 0, 'plaster_in')
    skin(Face(K, 'X+', x0 - 0.02), n, LOG_D, y1, z0, zc, [], -0.03, 0, 'plaster_in')
    skin(Face(K, 'X+', x0 - 0.01), n, y0, LOG_D, ZH + 0.0, zc, [], -0.03, 0, 'plaster_in')
    K.box(n, x0 - 0.05, x1, YE, y1, zc, zc + 0.02, 'plaster_in', 0.001, tint=0.6)
    for i in range(12):                                 # the wood ceiling by the window (the painting's brown corner)
        y = y0 + i * (YE - y0) / 12
        K.box(n, x0 - 0.05, x1, y + 0.002, y + (YE - y0) / 12 - 0.002, zc, zc + 0.02, 'ceil_dark', 0.002)
    K.box(n, x0 - 0.05, x1, YE - 0.015, YE + 0.015, zc - 0.018, zc + 0.01, 'wood', 0.003)
    K.box(n, x0 - 0.05, x1, y1 - 0.016, y1, zc - 0.026, zc - 0.006, 'frameor', 0.003)       # the moulding
    K.box(n, 5.045, 5.08, LOG_D - 0.03, y1, ZH - 0.004, zc, 'plaster_in', 0.002)            # the wall over the glass, past the loggia
    # the round ceiling lamp (columns 1222..1247, row 142)
    d = 9.87
    lx = xcol(1234.5, d)
    K.lathe(n, (lx, d, zc - 0.05), [(0.0, 0.0), (0.10, 0.004), (0.14, 0.02), (0.147, 0.045)], 'shade', 32, 0.5)
    K.lathe(n, (lx, d, zc - 0.012), [(0.146, -0.002), (0.150, 0.0), (0.150, 0.012), (0.146, 0.012)], 'frameor', 32)

    def X(c):
        return xcol(c, y1)

    def Z(r):
        return hrow(r, y1)
    w = y1
    # the picture (columns 1205..1238, rows 174..201) and its frame
    a, b, p, q = X(1205.2), X(1238), Z(200.6), Z(174.4)
    for r in ((a, b, p, p + 0.022), (a, b, q - 0.022, q), (a, a + 0.022, p, q), (b - 0.022, b, p, q)):
        K.box(n, r[0], r[1], w - 0.03, w, r[2], r[3], 'p_frameor', 0.004, tint=0.7)
        K.box(n, r[0] + 0.006, r[1] - 0.006, w - 0.034, w - 0.02, r[2] + 0.006, r[3] - 0.006, 'p_darkwood', 0.003, tint=0.9)
    for r in ((a - 0.007, b + 0.007, p - 0.007, p + 0.002), (a - 0.007, b + 0.007, q - 0.002, q + 0.007), (a - 0.007, a + 0.002, p, q), (b - 0.002, b + 0.007, p, q),
              (a + 0.020, b - 0.020, p + 0.018, p + 0.026), (a + 0.020, b - 0.020, q - 0.026, q - 0.018), (a + 0.018, a + 0.026, p + 0.02, q - 0.02), (b - 0.026, b - 0.018, p + 0.02, q - 0.02)):
        K.box(n, r[0], r[1], w - 0.0355, w, r[2], r[3], 'p_line', 0.001)
    K.box(n, a, b, w - 0.008, w, p, q, 'p_canvas', 0.001, tint=0.0)
    # (a still life of round tea jars, where the painting groups its round shapes; columns, rows, radius in pixels)
    jars = ((1209.4, 181.8, 2.2, 'p_darkwood', 'p_peach'), (1222.6, 180.4, 2.6, 'p_darkwood', 'p_jarglass'), (1234.4, 182.6, 2.4, 'p_brown', 'p_peach'),
            (1216.0, 181.0, 3.6, 'p_brown', 'p_peach'), (1229.2, 181.8, 3.6, 'p_clay', 'p_jarglass'), (1225.6, 186.4, 2.8, 'p_darkwood', 'p_jar'),
            (1212.0, 189.0, 4.8, 'p_darkwood', 'p_peach'), (1230.9, 190.0, 4.6, 'p_peach', 'p_brown'), (1221.4, 190.6, 4.5, 'p_jar', 'p_brown'),
            (1235.6, 193.6, 2.6, 'p_darkwood', 'p_peach'))
    for k, (cc, rr, rp, m, m2) in enumerate(jars):
        cx, cz, r = X(cc), Z(rr), rp * y1 / PX
        yy = w - 0.008 - 0.0013 * k
        K.ball(n, (cx, yy, cz), (r, 0.012, r * 1.02), m, 20, 10, tint=0.5)
        K.ball(n, (cx, yy - 0.0035, cz + r * 0.30), (r * 0.80, 0.0095, r * 0.42), m2, 16, 8, tint=0.45)                # the glaze run over its shoulder
        for q in (-0.35, 0.05, 0.42):
            K.ball(n, (cx + q * r, yy - 0.006, cz + r * 0.02), (r * 0.10, 0.0085, r * (0.24 + 0.2 * abs(q))), m2, 8, 6, tint=0.45)
        K.box(n, cx - r * 0.5, cx + r * 0.5, yy - 0.010, yy, cz + r * 0.78, cz + r * 1.08, m, 0.004)
        K.box(n, cx - r * 0.6, cx + r * 0.6, yy - 0.006, yy, cz - r * 1.10, cz - r * 0.85, 'p_darkwood', 0.003)
    K.box(n, a + 0.02, b - 0.02, w - 0.012, w, p + 0.02, Z(194.6), 'p_brown', 0.002, tint=0.2)          # the board they stand on
    # the shelf (columns 1198..1237, rows 217..220) and its three glass jars, the clover ornament on its stem
    z = hrow(217.4, w - 0.08)
    K.box(n, X(1198), X(1237), w - 0.085, w, z - 0.032, z, 'p_frameor', 0.004, tint=0.5)
    K.box(n, X(1198) - 0.003, X(1237) + 0.003, w - 0.088, w, z - 0.038, z - 0.030, 'p_line', 0.002)
    for c in (1201, 1234):
        K.box(n, X(c) - 0.006, X(c) + 0.006, w - 0.06, w, z - 0.075, z - 0.032, 'p_frameor', 0.003)
    for c in (1204.8, 1214.8, 1224.4):
        h = (217.2 - 208.4) * y1 / PX
        K.lathe(n, (X(c), w - 0.044, z), [(0, 0), (0.032, 0), (0.034, 0.006), (0.034, h * 0.74), (0.032, h * 0.78)], 'p_jarpale', 20, 0.7)
        K.lathe(n, (X(c), w - 0.044, z + h * 0.77), [(0.035, 0), (0.036, 0.004), (0.036, h * 0.18), (0.033, h * 0.22), (0, h * 0.22)], 'p_jarpale', 20, 0.45)
        K.lathe(n, (X(c), w - 0.044, z + 0.001), [(0.0365, 0), (0.0365, h * 0.26)], 'p_frameor', 20, 0.9)
        for zz, r_ in ((0.004, 0.0355), (h * 0.77, 0.0362), (h * 0.98, 0.0345)):
            K.tube(n, [(X(c) + r_ * math.cos(t * math.pi / 10), w - 0.044 + r_ * math.sin(t * math.pi / 10), z + zz) for t in range(21)], 0.0032, 'p_brown', 6)
        K.box(n, X(c) - 0.017, X(c) + 0.017, w - 0.083, w - 0.078, z + h * 0.34, z + h * 0.58, 'p_jarpale', 0.002, tint=0.95)
    cx, cz = xcol(1237.6, w - 0.045), hrow(206.8, w - 0.045)
    for dx, dz, r in ((0, 0.021, 0.022), (-0.025, -0.006, 0.021), (0.025, -0.006, 0.021), (0, -0.026, 0.017)):
        K.ball(n, (cx + dx, w - 0.045, cz + dz), (r, 0.007, r), 'p_clover', 16, 8, tint=0.6)
    K.box(n, cx - 0.007, cx + 0.007, w - 0.052, w - 0.040, Z(228), cz, 'p_clover', 0.002)
    K.box(n, cx - 0.022, cx + 0.022, w - 0.056, w - 0.0, Z(228.5), Z(222), 'p_clay', 0.006)          # (the stem hangs on under the shelf, to its red clip)
    # the shell on the pale cupboard (columns 1251..1264, rows 183..199)
    zc0 = hrow(196.2, w - 0.07)
    ZF = lambda r: hrow(r, w - 0.16)
    for r in (205.5, 212.5, 233):                          # (the wall's faint boarding under it)
        K.box(n, X(1249), 8.2, w - 0.004, w, Z(r) - 0.003, Z(r) + 0.003, 'plaster_in', 0.001, tint=0.1)
    R0, yy = 7.4 * y1 / PX, w - 0.035
    cx, cz = xcol(1259.6, yy), zc0 + R0 * 1.03
    K.ball(n, (cx, yy, cz), (R0, 0.035, R0), 'p_clay', 30, 12, tint=0.85)
    sp = []
    for i in range(44):
        t = i / 43
        a_, r = 2.9 + t * 11.5, R0 * (0.97 - 0.80 * t)
        sp.append((cx + r * math.cos(a_), yy - 0.030 - 0.010 * t, cz + r * math.sin(a_)))
    K.tube(n, sp, [0.0085 * (1 - 0.45 * i / 43) for i in range(44)], 'p_brown', 7, tint=0.7)
    K.tube(n, [(cx + R0 * math.cos(i * math.pi / 20), yy - 0.012, cz + R0 * math.sin(i * math.pi / 20)) for i in range(41)], 0.0075, 'p_line', 7)
    K.box(n, cx - R0 * 1.24, cx + R0 * 1.05, w - 0.072, w, zc0 - 0.008, zc0 + 0.004, 'p_line', 0.002)
    K.prism(n, [(cx - R0 * 1.24, zc0), (cx + R0 * 1.05, zc0), (cx + R0 * 0.8, zc0 + 0.035), (cx - R0 * 0.75, zc0 + 0.055)], 1, w - 0.07, w - 0.0, 'p_clay', 0.7)
    K.box(n, X(1207.5), X(1245.5), w - 0.006, w, Z(234), Z(220.4), 'wainscot', 0.002, tint=0.5)          # the darker patch of wall under the shelf
    # the long low chest (its pale top at row 242.5, brown to row 253, dark red under it)
    zt, zm = hrow(242.6, w - 0.325), hrow(253.4, w - 0.322)
    xa, xb = X(1190), 7.06
    K.box(n, xa, xb, w - 0.30, w, z0 + 0.02, zm, 'p_redwood', 0.006, tint=0.4)
    K.box(n, xa, xb, w - 0.31, w, zm, zt - 0.018, 'p_chestwood', 0.005, tint=0.4)
    K.box(n, xa - 0.01, xb + 0.01, w - 0.325, w, zt - 0.018, zt, 'p_jarglass', 0.005, tint=0.7)
    K.box(n, xa, xb, w - 0.322, w - 0.30, zm - 0.008, zm + 0.008, 'p_darkwood', 0.003)
    for i in range(9):
        dw = (xb - xa) / 9
        xx = xa + i * dw + 0.006
        for lo, hi, m in ((zm + 0.012, zt - 0.024, 'p_chestwood'), (z0 + 0.04, z0 + 0.04 + (zm - z0 - 0.06) / 2 - 0.006, 'p_redwood'),
                          (z0 + 0.04 + (zm - z0 - 0.06) / 2, zm - 0.014, 'p_redwood')):
            K.box(n, xx, xx + dw - 0.012, w - 0.322, w - 0.308, lo, hi, m, 0.005)
            for r in ((0.012, dw - 0.024, hi - 0.022, hi - 0.012), (0.012, dw - 0.024, lo + 0.012, lo + 0.022)):
                K.box(n, xx + r[0], xx + r[1], w - 0.327, w - 0.320, r[2], r[3], m, 0.003, tint=0.95)
            zz = (lo + hi) / 2
            K.box(n, xx + dw / 2 - 0.03, xx + dw / 2 + 0.018, w - 0.326, w - 0.321, zz - 0.012, zz + 0.014, 'p_black', 0.003)
            K.tube(n, [(xx + dw / 2 - 0.024, w - 0.325, zz), (xx + dw / 2 - 0.02, w - 0.342, zz - 0.008), (xx + dw / 2 + 0.008, w - 0.342, zz - 0.008),
                       (xx + dw / 2 + 0.012, w - 0.325, zz)], 0.0042, 'p_steel', 6)
    # on it, at its far end, the pale box with the little stepped green tree (columns 1196..1207, rows 222..232)
    ty = w - 0.10
    tx = xcol(1201.3, ty)
    tz = lambda r: hrow(r, ty)
    K.box(n, xcol(1191.5, ty), xcol(1206, ty), ty - 0.07, ty + 0.07, zt, tz(233.6), 'p_peach', 0.006, tint=0.8)
    K.box(n, xcol(1192, ty), xcol(1205.5, ty), ty - 0.073, ty - 0.06, tz(235.4), tz(234.6), 'p_cloth_red', 0.002)
    K.lathe(n, (tx, ty, tz(233.6)), [(0, 0), (0.02, 0), (0.024, 0.016), (0, 0.016)], 'p_clay', 14)
    hh_, k_ = tz(221.0) - tz(232.4), ty / PX
    for lo, hi, r in ((0.0, 0.52, 5.9), (0.30, 0.78, 4.5), (0.60, 1.0, 3.0)):               # three skirts, scalloped at their hems
        m_, V, F, N, U = 18, [], [], [], []
        z0_, z1_ = tz(232.4) + lo * hh_, tz(232.4) + hi * hh_
        for j, (q, zz) in enumerate(((0.0, z0_ + 0.012), (0.98, z0_), (0.52, z0_ + 0.5 * (z1_ - z0_)), (0.03, z1_))):
            for i in range(m_):
                a_ = 2 * math.pi * i / m_
                rr = r * k_ * q * (1.0 + (0.07 * (-1) ** i if j == 1 else 0))
                V.append((tx + rr * math.cos(a_), ty + rr * math.sin(a_), zz - (0.008 * (i % 2) if j == 1 else 0)))
                N.append((math.cos(a_), math.sin(a_), 0.55) if j else (0, 0, -1))
                U.append((i / m_, j / 3))
        for j in range(3):
            F += [[j * m_ + i, j * m_ + (i + 1) % m_, (j + 1) * m_ + (i + 1) % m_, (j + 1) * m_ + i] for i in range(m_)]
        K.add(n, V, F, N, U, 'p_needle', 0.62)
    # before it the russet sofa and its mauve cushion (columns 1194..1236, rows 239..253), the low stool with its trays
    sy = 9.86
    c2, r2 = lambda c: xcol(c, sy), lambda r: hrow(r, sy)
    zct = hrow(255.2, sy - 0.20)
    K.box(n, c2(1190), c2(1223), sy, sy + 0.09, z0 + 0.10, r2(241), 'p_sofa', 0.020, tint=0.6)
    K.box(n, c2(1190), c2(1206.4), sy - 0.03, sy + 0.01, r2(256.5), r2(243.0), 'p_sofa', 0.016, tint=0.55)
    K.box(n, c2(1207), c2(1222.6), sy - 0.03, sy + 0.01, r2(256.5), r2(243.4), 'p_sofa_d', 0.016, tint=0.5)
    K.box(n, c2(1223.4), c2(1236), sy - 0.035, sy + 0.05, r2(256.5), r2(240.4), 'p_mauve', 0.022, tint=0.7)
    K.box(n, c2(1189), c2(1237), sy - 0.20, sy + 0.02, z0 + 0.06, zct, 'p_maroon', 0.016, tint=0.5)
    K.box(n, c2(1190), c2(1236), sy - 0.19, sy - 0.01, zct, zct + 0.006, 'p_maroon', 0.012, tint=0.3)
    K.tube(n, [(c2(1224), sy - 0.02, r2(246)), (c2(1229.7), sy - 0.045, r2(239)), (c2(1235.4), sy - 0.02, r2(246))], 0.010, 'p_mauve', 8)     # (a cloth's knot)
    ux0, ux1, uy = c2(1189), c2(1237), sy - 0.20             # its front: a lip, a kickboard, three framed panels with pulls
    K.box(n, ux0 - 0.008, ux1 + 0.008, uy - 0.014, uy + 0.03, zct - 0.010, zct + 0.004, 'p_maroon', 0.005, tint=0.9)
    K.box(n, ux0, ux1, uy - 0.006, uy + 0.01, z0 + 0.06, z0 + 0.10, 'p_darkwood', 0.004)
    zq0, zq1, pw_ = z0 + 0.10, zct - 0.02, (ux1 - ux0) / 3
    for i in range(3):
        xq = ux0 + i * pw_
        for r in ((xq + 0.008, xq + 0.028, zq0, zq1), (xq + pw_ - 0.028, xq + pw_ - 0.008, zq0, zq1), (xq + 0.008, xq + pw_ - 0.008, zq0, zq0 + 0.02),
                  (xq + 0.008, xq + pw_ - 0.008, zq1 - 0.02, zq1)):
            K.box(n, r[0], r[1], uy - 0.010, uy + 0.004, r[2], r[3], 'p_maroon', 0.004, tint=0.9)
        K.bar(n, (xq + pw_ / 2 - 0.02, uy - 0.018, zq1 - 0.045), (xq + pw_ / 2 + 0.02, uy - 0.018, zq1 - 0.045), 0.0045, 'p_steel', 6)
    for i in range(3):                                      # and on its side to the glass
        yq = uy + 0.01 + i * 0.066
        K.box(n, ux0 - 0.006, ux0 + 0.004, yq, yq + 0.06, zq0, zq1, 'p_maroon', 0.004, tint=0.4 + 0.25 * i)
    for cc in (1192, 1234):
        K.box(n, c2(cc) - 0.012, c2(cc) + 0.012, sy - 0.18, sy - 0.15, z0, z0 + 0.07, 'p_darkwood', 0.004)
    hy = 9.87
    c3, r3 = lambda c: xcol(c, hy), lambda r: hrow(r, hy)
    K.box(n, c3(1253.5), c3(1268), hy - 0.06, hy + 0.06, r3(262.5), r3(256.6), 'p_chestwood', 0.005, tint=0.9)
    for cc in (1255, 1266.5):
        K.box(n, c3(cc) - 0.01, c3(cc) + 0.01, hy - 0.04, hy + 0.04, z0, r3(262.5), 'p_darkwood', 0.003)
    for lo, hi, c0, c1, m in ((256.6, 253.6, 1252.5, 1268, 'p_chestwood'), (253.0, 250.4, 1251.8, 1267, 'p_jarglass'), (250.2, 248.6, 1253.6, 1268, 'p_clay'),
                              (248.0, 246.0, 1254.4, 1267, 'p_jarglass'), (245.8, 244.6, 1255.6, 1266, 'p_chestwood')):
        K.box(n, c3(c0), c3(c1), hy - 0.05, hy + 0.05, r3(lo), r3(hi), m, 0.006)
    bw = xcol(1260.5, w - 0.16)
    for j, (r, h) in enumerate(((0.082, 0.026), (0.066, 0.024), (0.050, 0.026))):           # bowls stacked on the chest (rows 236..242)
        K.lathe(n, (bw, w - 0.24, zt + 0.021 * j), [(r * 0.4, 0), (r * 0.94, h * 0.7), (r, h), (r * 0.9, h * 0.9), (0, h * 0.3)],
                ('p_chestwood', 'p_jarglass', 'p_brown')[j], 22)
    # further along: folded quilts
    for j, (h, m) in enumerate(((0.07, 'orange'), (0.065, 'cloth_red'), (0.06, 'cloth_white'))):
        zz = zt + sum((0.07, 0.065, 0.06)[:j])
        K.box(n, 6.55 + 0.012 * j, 6.98 - 0.015 * j, w - 0.29 + 0.01 * j, w - 0.03, zz - 0.004, zz + h + 0.004, m, 0.030, tint=0.8)
    F_ = Face(K, 'Y-', w)
    F_.disc(n, 6.42, 0.0, 5.62, [(0.115, 0), (0.115, 0.022), (0.10, 0.026), (0.098, 0.016), (0, 0.016)], 'darkwood', 32)          # a clock
    F_.disc(n, 6.42, 0.017, 5.62, [(0.097, 0), (0, 0.001)], 'paper', 32)
    for k in range(12):
        a_ = math.pi * k / 6
        F_.disc(n, 6.42 + 0.082 * math.cos(a_), 0.0185, 5.62 + 0.082 * math.sin(a_), [(0.005, 0), (0, 0.001)], 'black', 6)
    for a_, L_, r_ in ((2.2, 0.05, 0.005), (0.5, 0.072, 0.0035)):
        F_.tube(n, [(6.42, 0.021, 5.62), (6.42 + L_ * math.cos(a_), 0.021, 5.62 + L_ * math.sin(a_))], r_, 'black', 5)
    for u0_, u1_, z0_, z1_, m_ in ((6.72, 7.02, 5.42, 5.82, 'cloth_blue'), (7.10, 7.28, 5.52, 5.76, 'clay')):                     # two prints
        F_.box(n, u0_, u1_, 0, 0.018, z0_, z1_, 'darkwood', 0.004)
        F_.box(n, u0_ + 0.018, u1_ - 0.018, 0.017, 0.0195, z0_ + 0.018, z1_ - 0.018, 'paper', 0.001)
        F_.box(n, u0_ + 0.045, u1_ - 0.045, 0.019, 0.0205, z0_ + 0.05, z0_ + 0.05 + 0.4 * (z1_ - z0_), m_, 0.001)
        F_.disc(n, (u0_ + u1_) / 2 + 0.03, 0.0205, z1_ - 0.11, [(0.03, 0), (0, 0.001)], 'cloth_red', 20)
    F_.box(n, 6.58, 6.62, 0, 0.012, 4.90, 5.18, 'paper', 0.002)
    for j, (h, m) in enumerate(((0.035, 'paper'), (0.10, 'paper'), (0.165, 'clay'))):                                              # the boxes' labels, cords
        K.box(n, 6.60, 6.72, w - 0.2865 + 0.01 * j, w - 0.279 + 0.01 * j, zt + h - 0.016, zt + h + 0.016, m, 0.001)
        K.box(n, 6.86, 6.872, w - 0.2885 + 0.01 * j, w - 0.279 + 0.01 * j, zt + h - 0.030, zt + h + 0.030, 'darkwood', 0.001)
    # the rest of the room: a low table on its rug, cushions, a bookcase, a door, a bed
    cx, cy = 6.35, 9.58
    K.box(n, cx - 0.55, cx + 0.55, cy - 0.30, cy + 0.30, z0, z0 + 0.008, 'cloth_red', 0.003)
    K.box(n, cx - 0.52, cx + 0.52, cy - 0.27, cy + 0.27, z0 + 0.008, z0 + 0.011, 'tatami', 0.002)
    K.box(n, cx - 0.26, cx + 0.26, cy - 0.17, cy + 0.17, z0 + 0.15, z0 + 0.172, 'wood', 0.008)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.box(n, cx + sx * 0.23 - 0.014, cx + sx * 0.23 + 0.014, cy + sy * 0.14 - 0.014, cy + sy * 0.14 + 0.014, z0 + 0.01,
                  z0 + 0.15, 'darkwood', 0.004)
        K.box(n, cx + sx * 0.42 - 0.1, cx + sx * 0.42 + 0.1, cy - 0.1, cy + 0.1, z0 + 0.012, z0 + 0.045, 'orange', 0.014)
    K.lathe(n, (cx, cy, z0 + 0.172), [(0, 0), (0.03, 0), (0.045, 0.03), (0.03, 0.055), (0.008, 0.06), (0, 0.072)], 'clay', 16)
    for dx in (-0.12, 0.13):
        K.lathe(n, (cx + dx, cy + 0.04, z0 + 0.172), [(0, 0), (0.014, 0), (0.018, 0.03), (0.015, 0.03), (0.01, 0.006), (0, 0.006)],
                'ceramic', 12)
    bookcase(K, n, 7.35, 8.25, y1 - 0.17, y1, z0, z0 + 0.95, 4)
    K.box(n, 7.45, 8.25, 9.35, 10.1, z0, z0 + 0.12, 'wood', 0.01)
    K.box(n, 7.46, 8.24, 9.36, 10.09, z0 + 0.12, z0 + 0.2, 'cloth_white', 0.025)
    K.box(n, 7.45, 7.98, 9.35, 10.1, z0 + 0.17, z0 + 0.23, 'cloth_blue', 0.025)
    K.box(n, 8.04, 8.2, 9.5, 9.95, z0 + 0.2, z0 + 0.25, 'cloth_white', 0.022)
    F = Face(K, 'X-', x1)
    F.box(n, 8.75, 9.2, -0.03, -0.012, z0, z0 + 0.98, 'wood', 0.003)
    for u in (8.72, 9.2):
        F.box(n, u, u + 0.03, -0.03, 0.015, z0, z0 + 1.0, 'darkwood', 0.003)
    F.box(n, 8.72, 9.23, -0.03, 0.015, z0 + 0.98, z0 + 1.01, 'darkwood', 0.003)
    # on the wall by the glass: a scroll, a switch, hooks with a jacket and a bag, a low shelf with a radio
    F = Face(K, 'X-', 5.86)
    F.box(n, 8.50, 8.68, 0.0, 0.006, 5.12, 5.86, 'cloth_green', 0.002)
    F.box(n, 8.52, 8.66, 0.005, 0.009, 5.22, 5.74, 'paper', 0.002)
    for z in (5.11, 5.87):
        F.tube(n, [(8.485, 0.01, z), (8.695, 0.01, z)], 0.008, 'darkwood', 8)
    F.tube(n, [(8.50, 0.01, 5.875), (8.59, 0.004, 5.95), (8.68, 0.01, 5.875)], 0.0018, 'darkwood', 5)
    F.disc(n, 8.59, 0.0095, 5.58, [(0.045, 0), (0.045, 0.001), (0, 0.0015)], 'cloth_red', 24)
    for k, ch in enumerate('一期一会'):
        K.text(n, ch, 0.052, 'black', Matrix.Translation((5.86 - 0.010, 8.59, 5.485 - k * 0.062)) @ Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_4x4(),
               0.0006, FONT())
    F.box(n, 8.76, 9.20, 0, 0.014, 5.52, 5.56, 'wood', 0.004)
    for k in range(4):
        F.tube(n, [(8.82 + k * 0.105, 0.012, 5.54), (8.82 + k * 0.105, 0.045, 5.53), (8.82 + k * 0.105, 0.05, 5.55)], 0.005, 'steel', 6)
    def coat(u, v, c, hh, ww, ph):                        # a hung cloth: gathered at the hook, folds opening downwards
        f = math.sin(5.2 * math.pi * u + ph) * 0.012 * (0.3 + v) + 0.006 * math.sin(11 * math.pi * u + 2 * ph)
        half = ww * (0.30 + 0.70 * min(1, (v * 5) ** 0.7)) * (1 + 0.10 * v)
        return (5.86 - 0.030 - 0.026 * math.sin(math.pi * u) ** 0.6 - f, c + half * (u - 0.5), 5.545 - hh * v - 0.012 * math.cos(math.pi * (2 * u - 1)) * v)
    F.K.sheet(n, lambda u, v: coat(u, v, 8.86, 0.34, 0.19, 0.4), 30, 14, 'cloth_blue', 0.6, thick=0.004)
    for sx in (-1, 1):
        F.tube(n, [(8.86 + sx * 0.075, 0.03, 5.50), (8.86 + sx * 0.105, 0.045, 5.42), (8.86 + sx * 0.112, 0.04, 5.30), (8.86 + sx * 0.105, 0.045, 5.23)],
               [0.020, 0.024, 0.021, 0.019], 'cloth_blue', 10, tint=0.5)
        F.tube(n, [(8.86, 0.05, 5.53), (8.86 + sx * 0.03, 0.062, 5.50), (8.86 + sx * 0.012, 0.066, 5.42)], [0.008, 0.012, 0.004], 'mauve', 8)
    for k in range(4):
        F.disc(n, 8.862, 0.064, 5.38 - 0.045 * k, [(0.004, 0), (0.004, 0.003), (0, 0.004)], 'ceramic', 8)
    F.K.sheet(n, lambda u, v: coat(u, v, 9.075, 0.24, 0.10, 2.0), 24, 10, 'cloth_white', 0.4, thick=0.004)
    F.K.sheet(n, lambda u, v: coat(u, v * 0.12 + 0.80, 9.075, 0.24, 0.104, 2.0), 24, 3, 'cloth_red', 0.6, thick=0.006)
    F.box(n, 8.60, 9.16, 0, 0.11, 4.80, 4.82, 'wood', 0.004)
    F.box(n, 8.66, 8.80, 0.015, 0.085, 4.82, 4.90, 'redwood', 0.006)
    F.disc(n, 8.70, 0.086, 4.86, [(0.026, 0), (0.026, 0.003), (0.022, 0.005), (0, 0.004)], 'black', 18)
    for k in range(4):
        F.box(n, 8.735, 8.79, 0.085, 0.088, 4.835 + k * 0.008, 4.839 + k * 0.008, 'black', 0.001)
    F.box(n, 8.735, 8.79, 0.085, 0.089, 4.872, 4.89, 'jar', 0.002)
    F.tube(n, [(8.79, 0.03, 4.90), (8.82, 0.03, 5.02)], 0.0016, 'steel', 5)
    for k in range(5):
        F.box(n, 8.88 + k * 0.03, 8.904 + k * 0.03, 0.01, 0.09, 4.82, 4.93 + 0.012 * (k % 3), ('sofa', 'cloth_blue', 'clay')[k % 3], 0.002)
        F.box(n, 8.883 + k * 0.03, 8.901 + k * 0.03, 0.012, 0.088, 4.823, 4.932 + 0.012 * (k % 3), 'paper', 0.0005)
        F.box(n, 8.882 + k * 0.03, 8.902 + k * 0.03, 0.0895, 0.0912, 4.89, 4.898, 'jar', 0.0004)
    F.box(n, 9.23, 9.26, 0, 0.008, 5.02, 5.08, 'ceramic', 0.003)
    for i, (dx, dy, r) in enumerate(((0.10, 0.18, 0.05), (0.10, 0.42, 0.04))):               # a floor plant, a basket
        K.lathe(n, (5.86 - dx, 8.44 + dy, z0), [(0, 0), (r * 0.8, 0), (r, r * 2), (r * 0.9, r * 2), (0, r * 1.7)], ('ceramic', 'wood')[i], 16)
    bush(K, 5.74, 8.62, z0 + 0.09, 0.62, stems=10)
    for r in ((5.86, 5.887, y0, 9.22), (6.913, 6.94, y0, 9.22), (5.86, 6.94, 9.193, 9.22)):
        K.box('room_living', *r, z0, zc, 'plaster_in', 0.002)
    F = Face(K, 'Y+', 9.22)                                # its door to the living room
    F.box('room_living', 6.20, 6.58, 0, 0.012, z0, z0 + 0.98, 'wood', 0.003)
    for r in ((6.17, 6.20, z0, z0 + 1.01), (6.58, 6.61, z0, z0 + 1.01), (6.17, 6.61, z0 + 0.98, z0 + 1.01)):
        F.box('room_living', r[0], r[1], 0, 0.022, r[2], r[3], 'darkwood', 0.003)
    for p, q in ((0.08, 0.44), (0.52, 0.90)):
        F.box('room_living', 6.25, 6.53, 0.010, 0.018, z0 + p, z0 + q, 'chestwood', 0.005)
    F.disc('room_living', 6.235, 0.012, z0 + 0.48, [(0.010, 0), (0.014, 0.012), (0, 0.018)], 'steel', 12)
    frame_on(F, 'room_living', 6.68, 6.88, z0 + 0.7, z0 + 1.0, 'cloth_green')
    K.lathe('room_living', (5.60, 8.72, z0), [(0, 0), (0.07, 0), (0.075, 0.012), (0.012, 0.02), (0.008, 0.72), (0, 0.72)], 'darkwood', 18)          # a standing lamp
    K.lathe('room_living', (5.60, 8.72, z0 + 0.70), [(0.10, 0), (0.098, 0.004), (0.065, 0.16), (0.066, 0.16)], 'curtain', 24)
    K.ball('room_living', (5.60, 8.72, z0 + 0.77), 0.028, 'ceramic', 12, 8)
    # the bathroom behind its frosted pane: tiled, a tub, a basin under its mirror, a shower, a lamp
    n = 'room_bath'
    shell(K, n, 5.90, 6.90, y0, 9.18, z0, zc - 0.25, 'tilew', 'tilefloor', dict(N=[W_BATH]), ceil='ceramic', skirt=None)
    for z in [z0 + 0.11 * i for i in range(1, 15)]:
        for q in ((5.90, 6.90, 9.178, 9.18), (5.90, 5.902, y0, 9.18), (6.898, 6.90, y0, 9.18)):
            K.box(n, *q, z - 0.0015, z + 0.0015, 'acgrey', 0.0004)
    for r in ((5.92, 6.36, 8.47, 8.50), (5.92, 6.36, 9.12, 9.15), (5.92, 5.95, 8.47, 9.15), (6.33, 6.36, 8.47, 9.15), (5.92, 6.36, 8.47, 9.15)):
        K.box(n, *r, z0, z0 + (0.26 if r != (5.92, 6.36, 8.47, 9.15) else 0.06), 'ceramic', 0.010)
    K.box(n, 5.95, 6.33, 8.50, 9.12, z0 + 0.06, z0 + 0.20, 'puddle', 0.001)
    K.lathe(n, (6.70, 9.04, z0 + 0.36), [(0.02, -0.34), (0.03, -0.1), (0.10, 0), (0.12, 0.05), (0.10, 0.05), (0, 0.01)], 'ceramic', 24)
    K.box(n, 6.58, 6.82, 9.165, 9.178, z0 + 0.52, z0 + 0.84, 'steel', 0.004)
    K.tube(n, [(5.93, 8.9, z0 + 0.5), (5.95, 8.9, z0 + 0.95), (6.05, 8.9, z0 + 0.98)], 0.007, 'steel', 8)
    K.sheet(n, lambda u, v: (6.62 + 0.16 * u, 8.45 + 0.01 * math.sin(14 * u), z0 + 0.66 - 0.26 * v), 16, 4, 'cloth_blue', 0.7, thick=0.004)
    K.bar(n, (6.58, 8.45, z0 + 0.665), (6.82, 8.45, z0 + 0.665), 0.005, 'steel', 6)
    pendant(K, n, (6.42, 8.80), zc - 0.25, zc - 0.42, 0.07, 'ceramic', 'ceramic')
    # the back room, over the yard: a kitchen seen through the side window
    n = 'room_back'
    bx0, bx1 = x1 + 0.045, XB - 0.14
    K.box(n, bx0, bx1, y0, y1, z0 - 0.02, z0, 'floor', 0.002)
    K.box(n, bx0, bx1, y0, y1, zc - 0.2, zc - 0.18, 'plaster_in', 0.002)
    skin(Face(K, 'Y-', y1), n, bx0, bx1, z0, zc, [], -0.03, 0, 'plaster_or')
    skin(Face(K, 'Y+', y0), n, bx0, bx1, z0, zc, [W_SIDE], -0.03, 0, 'plaster_or')
    skin(Face(K, 'X-', bx1), n, y0, y1, z0, zc, [(8.62, 9.75, ZL, 5.72), (9.98, 10.30, 5.1, 5.6)], -0.01, 0, 'plaster_or')
    skin(Face(K, 'X+', bx0), n, y0, y1, z0, zc, [], -0.01, 0, 'plaster_or')
    K.box(n, 8.5, 10.0, y1 - 0.26, y1, z0, z0 + 0.36, 'wood', 0.006)
    K.box(n, 8.48, 10.02, y1 - 0.28, y1, z0 + 0.36, z0 + 0.385, 'steel', 0.004)
    for i in range(5):
        K.box(n, 8.52 + i * 0.295, 8.80 + i * 0.295, y1 - 0.272, y1 - 0.26, z0 + 0.03, z0 + 0.34, 'cloth_white', 0.004)
        K.box(n, 8.52 + i * 0.295, 8.80 + i * 0.295, y1 - 0.16, y1, z0 + 0.85, z0 + 1.2, 'wood', 0.005)
    K.lathe(n, (9.1, y1 - 0.14, z0 + 0.385), [(0, 0), (0.05, 0), (0.055, 0.06), (0.05, 0.065), (0, 0.075)], 'steel', 18)
    K.lathe(n, (9.5, y1 - 0.14, z0 + 0.385), [(0, 0), (0.035, 0), (0.05, 0.05), (0, 0.055)], 'cloth_red', 18)
    K.box(n, 10.2, 10.5, y1 - 0.3, y1 - 0.02, z0, z0 + 0.8, 'acwhite', 0.012)
    K.box(n, 9.0, 9.5, 9.1, 9.45, z0 + 0.31, z0 + 0.335, 'wood', 0.006)
    for sx in (9.03, 9.47):
        for sy in (9.13, 9.42):
            K.box(n, sx - 0.01, sx + 0.01, sy - 0.01, sy + 0.01, z0, z0 + 0.31, 'darkwood', 0.002)
    F = Face(K, 'X+', bx0)                          # on its walls: a cupboard of crockery, prints, a clock
    frame_on(F, n, 9.15, 9.45, z0 + 0.75, z0 + 1.15, 'cloth_blue')
    frame_on(F, n, 9.58, 9.80, z0 + 0.80, z0 + 1.08, 'clay')
    G_ = Face(K, 'Y+', y0)
    frame_on(G_, n, 9.0, 9.35, z0 + 0.75, z0 + 1.15, 'cloth_green')
    G_.disc(n, 9.7, 0, z0 + 1.1, [(0.11, 0), (0.11, 0.022), (0.097, 0.026), (0, 0.018)], 'paper', 28)
    G_.tube(n, [(9.7, 0.03, z0 + 1.1), (9.74, 0.03, z0 + 1.17)], 0.004, 'black', 5)
    G_.tube(n, [(9.7, 0.03, z0 + 1.1), (9.64, 0.03, z0 + 1.1)], 0.004, 'black', 5)
    cab(K, n, 8.95, 10.2, y0 + 0.01, y0 + 0.22, z0, z0 + 0.5, 'redwood', 4, 'Y+')
    goods(K, n, 9.0, 10.15, y0 + 0.04, y0 + 0.18, z0 + 0.5, 7)
    plant(K, n, 10.68, 8.58, z0, 0.9)
    for dx in (-0.36, 0.36):
        chair(K, 9.25 + dx, 9.28, z0, 1.5 if dx < 0 else -1.6)
    goods(K, n, 9.05, 9.45, 9.18, 9.38, z0 + 0.335, 3)
    pendant(K, n, (9.25, 9.28), zc - 0.2, z0 + 0.95)
    hang_lamp(K, 'room_living', 7.72, 9.42, zc, 5.72, 0.14)
    plant(K, 'room_living', 8.12, 8.60, z0, 1.2)


def pendant(K, n, at, top, z, r=0.09, shade='orange', bulb='bulb'):
    K.bar(n, (at[0], at[1], z + 0.05), (at[0], at[1], top), 0.004, 'black', 6)
    K.lathe(n, (at[0], at[1], z), [(r, 0), (r * 0.96, 0.012), (r * 0.3, 0.055), (0, 0.062)], shade, 22)
    K.ball(n, (at[0], at[1], z + 0.004), r * 0.4, bulb, 12, 8)


def bookcase(K, n, x0, x1, y0, y1, z0, z1, rows, along='x', items=0.85):
    K.box(n, x0, x1, y1 - 0.01, y1, z0, z1, 'darkwood', 0.002)
    K.box(n, x0, x0 + 0.014, y0, y1, z0, z1, 'wood', 0.003)
    K.box(n, x1 - 0.014, x1, y0, y1, z0, z1, 'wood', 0.003)
    h = (z1 - z0) / rows
    cols = ('cloth_red', 'cloth_blue', 'cloth_green', 'orange', 'paper', 'brown', 'cloth_white', 'darkwood')
    for j in range(rows + 1):
        K.box(n, x0, x1, y0, y1, z0 + j * h - 0.006, z0 + j * h + 0.006, 'wood', 0.002)
        if j == rows:
            break
        x = x0 + 0.02
        while x < x1 - 0.05:
            w = K.rng.uniform(0.010, 0.022)
            if K.rng.random() < items:
                hh = h * K.rng.uniform(0.55, 0.85)
                K.box(n, x, x + w, y0 + K.rng.uniform(0.005, 0.03), y1 - 0.02, z0 + j * h + 0.006, z0 + j * h + 0.006 + hh,
                      K.rng.choice(cols), 0.0015)
            x += w + 0.001


# ---------------------------------------------------------------------------------------------------------------------
# the roof garden
def at_px(gx, gy, d):
    """a point of the garden's x 9 crop (its corner at column 1060, row 36) put at depth d"""
    c, r = 1060 + gx / 9, 36 + gy / 9
    return xcol(c, d), d, hrow(r, d)


def pad(K, c, r, kind, dens=1.0):
    red = kind == 'red'
    K.ball('garden', (c[0], c[1], c[2] + r[2] * 0.02), (r[0] * 0.88, r[1] * 0.88, r[2] * 0.62), 'leaf_core' if red else
           'leaf_corg', 14, 8, noise=0.12)
    mats = [('leaf_red', 0.62), ('leaf_red2', 0.38)] if red else [('leaf_green', 0.62), ('leaf_green2', 0.38)]
    n = int(dens * 5200 * (r[0] * r[1] + r[0] * r[2] + r[1] * r[2]) / 0.042 * 0.12) + 60
    K.leaves('garden_leaves', c, r, min(int(n * 2.4), 1900), 0.0094, mats, 0.45, 0.36, 1.5, 0.75)


def branchy(K, base, tips, r0, mat='bark'):
    """a trunk with bends, a limb to each tip"""
    rng = K.rng
    b = Vector(base)
    top = Vector((sum(t[0] for t in tips) / len(tips), sum(t[1] for t in tips) / len(tips), max(t[2] for t in tips)))
    pts, N = [], 7
    for i in range(N + 1):
        u = i / N
        p = b.lerp(top, u)
        w = 0.035 * math.sin(u * math.pi * 2.3) * (1 - u * 0.4)
        pts.append(p + Vector((w, w * 0.6, 0)))
    K.tube('garden', pts, [r0 * (1 - 0.75 * i / N) for i in range(N + 1)], mat, 8)
    for t in tips:
        t = Vector(t)
        k = min(range(N), key=lambda i: abs(pts[i].z - (t.z - 0.10)))
        a = pts[k]
        m1 = a.lerp(t, 0.4) + Vector((rng.uniform(-0.015, 0.015), rng.uniform(-0.01, 0.01), -0.02))
        m2 = a.lerp(t, 0.75) + Vector((rng.uniform(-0.012, 0.012), 0, 0.012))
        K.tube('garden', [a, m1, m2, t], [r0 * 0.42, r0 * 0.34, r0 * 0.24, r0 * 0.12], mat, 6)


def planter(K, x0, x1, y0, y1, z0, z1, mat='concrete', t=0.022):
    n = 'garden'
    K.box(n, x0, x1, y0, y0 + t, z0, z1, mat, 0.005)
    K.box(n, x0, x1, y1 - t, y1, z0, z1, mat, 0.005)
    K.box(n, x0, x0 + t, y0 + t, y1 - t, z0, z1, mat, 0.005)
    K.box(n, x1 - t, x1, y0 + t, y1 - t, z0, z1, mat, 0.005)
    K.box(n, x0 + t, x1 - t, y0 + t, y1 - t, z0, z1 - 0.018, 'soil', 0.006)
    K.box(n, x0 - 0.004, x1 + 0.004, y0 - 0.004, y0 + t, z1 - 0.012, z1, 'coping', 0.003)
    for i in range(int((x1 - x0) * (y1 - y0) * 700)):
        K.ball(n, (K.rng.uniform(x0 + t, x1 - t), K.rng.uniform(y0 + t, y1 - t), z1 - 0.016), K.rng.uniform(0.005, 0.011),
               'pebble', 6, 4)


def garden(K):
    n = 'garden'
    T = 6.50                                               # the planters' rims (rows 139, 121 and 109 at their fronts)
    planter(K, 4.655, 5.12, 10.27, 10.44, DECK, T)
    planter(K, 4.70, 5.16, 9.886, 10.24, DECK, T)
    planter(K, 4.655, 5.14, 9.66, 9.86, DECK, T)
    # the red tree in cloud-pruned pads
    d = 9.76
    red = [(950, 178, 150, 52, 0.05), (840, 240, 180, 58, 0.02), (1085, 226, 180, 84, 0.04), (960, 292, 235, 98, -0.06),
           (765, 330, 152, 74, 0.0), (1170, 338, 148, 78, 0.05), (1035, 372, 186, 74, -0.07), (850, 408, 200, 68, -0.05),
           (728, 450, 112, 58, 0.04), (965, 452, 98, 40, 0.0), (1185, 402, 95, 72, 0.08), (1122, 462, 80, 58, 0.06)]
    tips = []
    for gx, gy, w, h, off in red:
        c = at_px(gx, gy, d + off)
        k = (d + off) / PX / 9 / 2
        pad(K, c, (w * k, w * k * 0.60, h * k * 1.02), 'red')
        tips.append((c[0], c[1], c[2] - h * k * 0.5))
    base = at_px(985, 610, d)
    branchy(K, (base[0], d, T - 0.02), tips, 0.020)
    # the pine beside it, in flat green pads
    d = 10.06
    pine = [(800, 515, 190, 62, 0.02), (722, 560, 62, 34, 0.0), (842, 590, 70, 40, -0.05), (735, 622, 128, 52, 0.05),
            (838, 652, 105, 42, 0.0), (712, 690, 82, 44, -0.03), (826, 716, 128, 50, 0.04), (890, 712, 112, 68, -0.08)]
    tips = []
    for gx, gy, w, h, off in pine:
        c = at_px(gx, gy, d + off)
        k = (d + off) / PX / 9 / 2
        pad(K, c, (w * k, w * k * 0.55, h * k * 0.92), 'green')
        tips.append((c[0], c[1], c[2] - h * k * 0.4))
    base = at_px(795, 700, d)
    branchy(K, (base[0], d, T - 0.02), tips, 0.017)
    # the clipped shrubs, the azalea with its few pink flowers
    for gx, gy, w, h, dd in ((1055, 562, 132, 72, 9.72), (958, 618, 140, 48, 9.76), (742, 786, 175, 92, 10.35),
                             (820, 790, 100, 70, 10.33), (715, 874, 152, 84, 10.33)):
        c = at_px(gx, gy, dd)
        k = dd / PX / 9 / 2
        pad(K, c, (w * k, min(w * k * 0.8, 0.085), h * k), 'green')
        if gy == 786:
            K.leaves('garden_leaves', c, (w * k * 1.03, 0.09, h * k * 1.05), 60, 0.02, [('pink', 1)], 0.5)
    # the white pot by the coping, its little tree
    x, y, z = at_px(1152, 545, 9.32)
    K.lathe(n, (x, y, z - 0.03), [(0, 0), (0.024, 0), (0.030, 0.05), (0.036, 0.055), (0.036, 0.066), (0.028, 0.066), (0, 0.055)],
            'ceramic', 18)
    K.box(n, x - 0.05, x + 0.05, y - 0.05, y + 0.05, DECK, z - 0.03, 'wood', 0.004)
    pad(K, (x + 0.02, y, z + 0.10), (0.05, 0.05, 0.045), 'red', 1.2)
    K.bar(n, (x, y, z + 0.02), (x + 0.015, y, z + 0.08), 0.005, 'bark', 6)
    # the flowering shrub under the parasol (twigs over the coping, columns 1192..1214)
    planter(K, 4.70, 5.02, 8.98, 9.22, DECK, 6.42, 'concrete_d')
    for i in range(46):
        gx, gy = K.rng.uniform(1200, 1385), K.rng.uniform(185, 300)
        a = at_px(K.rng.uniform(1240, 1340), 420, 9.1)
        a = (max(a[0], 4.74), a[1], a[2])
        b = at_px(gx, gy, 9.1 + K.rng.uniform(-0.07, 0.07))
        m = Vector(a).lerp(Vector(b), 0.55) + Vector((K.rng.uniform(-0.02, 0.02), 0, 0.012))
        K.tube(n, [(a[0], a[1], 6.40), m, b], [0.004, 0.003, 0.0015], 'bark', 5)
        K.leaves('garden_leaves', tuple(Vector(b) - Vector((0, 0, 0.02))), (0.014, 0.014, 0.03), 9, 0.013,
                 [('leaf_green2', 0.45), ('leaf_green', 0.2), ('pink', 0.35)])
    c = at_px(1295, 320, 9.1)
    pad(K, c, (0.10, 0.085, 0.075), 'green', 0.9)
    # the trellis and its climber along the coping, up to the corner (columns 1214..1238)
    planter(K, 4.69, 4.82, 8.46, 8.94, DECK - 0.03, 6.385, 'concrete_d')
    for i in range(7):
        y = 8.44 + i * 0.075
        K.bar(n, (4.70, y, 6.40), (4.70, y, ZR + 0.115 + 0.004 * i), 0.0035, 'darkwood', 5)
    for z in (6.41, 6.445):
        K.bar(n, (4.70, 8.40, z), (4.70, 8.95, z), 0.0035, 'darkwood', 5)
    for i in range(15):
        y = 8.42 + i * 0.037
        K.leaves('garden_leaves', (4.705, y, 6.395 + 0.003 * i + 0.012 * math.sin(i * 1.7)), (0.036, 0.03, 0.04), 80, 0.012,
                 [('leaf_green', 0.62), ('leaf_green2', 0.24), ('pink', 0.14)], 0.3)
    # the parasol: eight cambered panels, ribs, a valance; its lantern on the rim (columns 1176..1225, rows 36..50)
    d = 9.9
    x, _, zt = at_px(1278, 0, d)
    zr = hrow(47.6, d)
    R = 24.6 * d / PX
    m, zt = 8, zr + (zt - zr) * 0.62
    tc, ts = math.cos(math.radians(23)), math.sin(math.radians(23))

    def tilt(p):                                           # (turned back round its hub: seen nearly edge on from the street)
        y, z = p[1] - d, p[2] - zr
        return (p[0], d + y * tc - z * ts, zr + y * ts + z * tc)
    for k in range(m):
        a0, a1 = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m

        def fn(u, v, a0=a0, a1=a1):
            r = 0.012 + (R - 0.012) * v
            p, q = np.array([math.cos(a0), math.sin(a0)]) * r, np.array([math.cos(a1), math.sin(a1)]) * r
            e = p + (q - p) * u
            sag = 0.012 * math.sin(math.pi * u) * v
            return tilt((x + e[0], d + e[1], zt - (zt - zr) * (v ** 0.92) - sag * 0.6))
        K.sheet(n, fn, 6, 8, 'parasol', 0.35 + 0.4 * (k % 2), thick=0.003)

        def val(u, v, a0=a0, a1=a1):
            p, q = np.array([math.cos(a0), math.sin(a0)]) * R, np.array([math.cos(a1), math.sin(a1)]) * R
            e = p + (q - p) * u
            return tilt((x + e[0], d + e[1], zr - 0.0072 * math.sin(math.pi * u) - (0.016 + 0.005 * abs(math.sin(3 * math.pi * u))) * v))
        K.sheet(n, val, 9, 2, 'parasol', 0.3 + 0.3 * (k % 2), thick=0.002)
        K.bar(n, tilt((x, d, zt - 0.012)), tilt((x + R * math.cos(a0), d + R * math.sin(a0), zr - 0.002)), 0.003, 'wood', 5)
        K.bar(n, (x, d, zr - 0.10), tilt((x + 0.5 * R * math.cos(a0), d + 0.5 * R * math.sin(a0), (zt + zr) / 2 - 0.008)), 0.0025,
              'wood', 5)
    K.bar(n, (x, d, DECK), (x, d, zr), 0.0085, 'wood', 10)
    K.bar(n, (x, d, zr), tilt((x, d, zt + 0.022)), 0.0075, 'wood', 10)
    K.ball(n, tilt((x, d, zt + 0.02)), 0.012, 'wood', 10, 6)
    K.lathe(n, (x, d, DECK), [(0, 0), (0.12, 0), (0.125, 0.02), (0.05, 0.035), (0.02, 0.09), (0, 0.09)], 'concrete', 20)
    lx, lz = xcol(1181.2, d), hrow(52.8, d)
    K.bar(n, (lx, d, lz + 0.03), (lx, d, zr - 0.02), 0.0018, 'black', 5)
    K.lathe(n, (lx, d, lz - 0.034), [(0, 0), (0.016, 0), (0.028, 0.012), (0.028, 0.016)], 'black', 12)
    K.lathe(n, (lx, d, lz - 0.018), [(0.024, 0), (0.028, 0.017), (0.024, 0.035)], 'jar', 12)
    K.lathe(n, (lx, d, lz + 0.016), [(0.032, 0), (0.026, 0.008), (0.008, 0.02), (0, 0.021)], 'black', 12)
    # the string of little lamps from the canopy to the trellis and the stair hut
    for p, q, sag, m in (((x + R * 0.98, d - 0.05, zr - 0.02), (5.07, 8.95, DECK + 0.37), 0.04, 7),
                         ((x + R * 0.9, d + 0.1, zr - 0.01), (8.62, 9.4, 7.28), 0.16, 16)):
        P = [Vector(p).lerp(Vector(q), i / 24) - Vector((0, 0, sag * 4 * (i / 24) * (1 - i / 24))) for i in range(25)]
        K.tube(n, P, 0.0022, 'black', 5)
        for i in range(m):
            v = P[int((i + 0.5) * 24 / m)]
            K.lathe(n, (v.x, v.y, v.z - 0.02), [(0, 0), (0.007, 0.004), (0.008, 0.012), (0.004, 0.02)], 'glow_warm' if 615 - PX * (v.z - EYE) / v.y < 20 or v.x > 6.6 else 'ceramic', 8)     # (none shines where the street sees it)
    terrace(K, (x, d))


def chair(K, x, y, z, turn, mat='wood'):
    c, s = math.cos(turn), math.sin(turn)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    at = np.array([x, y, z])

    def b(x0, x1, y0, y1, z0, z1, m=mat):
        K.box('terrace', x + x0, x + x1, y + y0, y + y1, z + z0, z + z1, m, 0.003, R, at)
    for i in range(5):
        b(-0.095, 0.095, -0.09 + i * 0.037, -0.058 + i * 0.037, 0.19, 0.202)
    for sx in (-1, 1):
        b(sx * 0.09 - 0.008, sx * 0.09 + 0.008, -0.09, -0.074, 0, 0.19)
        b(sx * 0.09 - 0.008, sx * 0.09 + 0.008, 0.078, 0.094, 0, 0.42)
        b(sx * 0.09 - 0.006, sx * 0.09 + 0.006, -0.08, 0.085, 0.172, 0.188)
    for i in range(3):
        b(-0.09, 0.09, 0.08, 0.091, 0.25 + i * 0.055, 0.285 + i * 0.055)
    b(-0.085, 0.085, -0.08, 0.075, 0.202, 0.222, 'cloth_green')


def solar(K):
    """a small water heater's panel on its frame, between the hut and the back"""
    n = 'terrace'
    R = np.array(Matrix.Rotation(math.radians(-28), 3, 'Y'))
    at = np.array([9.35, 8.70, ZR + 0.13])
    K.box(n, 9.05, 9.65, 8.52, 8.88, ZR + 0.12, ZR + 0.145, 'glass_solar', 0.004, R, at)
    for i in range(7):
        K.box(n, 9.05 + i * 0.1 - 0.004, 9.05 + i * 0.1 + 0.004, 8.515, 8.885, ZR + 0.143, ZR + 0.149, 'alu', 0.001, R, at)
    for y in (8.515, 8.88):
        K.box(n, 9.04, 9.66, y - 0.006, y + 0.006, ZR + 0.115, ZR + 0.152, 'alu', 0.002, R, at)
        K.bar(n, (9.10, y, ZR), (9.10, y, ZR + 0.02), 0.008, 'steel', 6)
        K.bar(n, (9.60, y, ZR), (9.60, y, ZR + 0.25), 0.008, 'steel', 6)


def terrace(K, pole):
    n = 'terrace'
    # square pavers, a boardwalk to the stair hut, the gravel strip
    K.box(n, XR + 0.14, XB - 0.14, DN + 0.14, DM - 0.01, ZR - 0.01, ZR + 0.004, 'moss', 0.002)
    for i in range(24):
        for j in range(6):
            x, y = 5.2 + i * 0.232, 8.98 + j * 0.236
            if x < XB - 0.4:
                K.box(n, x + 0.002, x + 0.228, y + 0.002, y + 0.232, ZR, DECK - 0.004 * K.rng.random(), K.rng.choice(('concrete', 'concrete', 'concrete', 'pebble', 'rustplate', 'concrete_d')), 0.005)
    for i in range(26):
        K.box(n, 6.0 + i * 0.1, 6.088 + i * 0.1, 9.42 + 0.012 * K.rng.random(), 9.98 - 0.012 * K.rng.random(), DECK, DECK + 0.014, 'soffit', 0.003)
    x, y = pole
    K.lathe(n, (x + 0.12, y - 0.0, DECK + 0.30), [(0.17, 0), (0.175, 0.006), (0.17, 0.014), (0, 0.014)], 'wood', 26)
    for a in (0.6, 2.7, 4.8):
        K.bar(n, (x + 0.12 + 0.12 * math.cos(a), y + 0.12 * math.sin(a), DECK),
              (x + 0.12 + 0.05 * math.cos(a), y + 0.05 * math.sin(a), DECK + 0.3), 0.007, 'darkwood', 7)
    K.lathe(n, (x + 0.18, y - 0.05, DECK + 0.314), [(0, 0), (0.014, 0), (0.018, 0.03), (0, 0.03)], 'ceramic', 12)
    chair(K, x + 0.42, y + 0.06, DECK, -1.45)
    chair(K, x + 0.16, y + 0.36, DECK, 0.15)
    # the guard: set back from the end wall, out of the street's sight; and at the back
    def guard(a, b):
        A, B = Vector(a), Vector(b)
        L = (B - A).length
        m = max(1, round(L / 0.55))
        for z in (0.02, 0.10, 0.17, 0.24, 0.31):
            K.bar(n, A + Vector((0, 0, z)), B + Vector((0, 0, z)), 0.0035, 'rail', 5)
        K.bar(n, A + Vector((0, 0, 0.36)), B + Vector((0, 0, 0.36)), 0.0095, 'rail', 8)
        for i in range(m + 1):
            p = A.lerp(B, i / m)
            K.box(n, p.x - 0.01, p.x + 0.01, p.y - 0.01, p.y + 0.01, p.z, p.z + 0.36, 'rail', 0.003)
            K.box(n, p.x - 0.024, p.x + 0.024, p.y - 0.024, p.y + 0.024, p.z, p.z + 0.006, 'rail', 0.002)
    guard((5.5, 8.95, DECK), (XB - 0.24, 8.95, DECK))
    guard((XB - 0.24, 8.95, DECK), (XB - 0.24, 10.38, DECK))
    guard((5.5, 8.95, DECK), (5.07, 8.95, DECK))
    guard((5.07, 8.95, DECK), (5.07, 9.60, DECK))
    # the flashing and its gutter along the parapet, two drains, felt seams, leaves blown about, a hose, a toolbox
    K.box(n, XR + 0.13, XB - 0.12, DN + 0.125, DN + 0.19, ZR - 0.02, ZR + 0.012, 'roofmetal', 0.004, tint=0.8)
    K.box(n, XR + 0.125, XR + 0.17, DN + 0.13, DM - 0.01, ZR - 0.02, ZR + 0.012, 'roofmetal', 0.004, tint=0.8)
    K.box(n, XB - 0.19, XB - 0.12, DN + 0.13, DM, ZR - 0.02, ZR + 0.012, 'roofmetal', 0.004, tint=0.8)
    for i in range(20):                                    # the strip in cast slabs, each its own tone
        for j in range(2):
            x, y = 4.86 + i * 0.30, DN + 0.192 + j * 0.23
            K.box(n, x + 0.002, min(x + 0.298, XB - 0.2), y + 0.002, y + 0.228, ZR - 0.01, ZR + 0.0065 + 0.002 * K.rng.random(), 'concrete', 0.004)
    for i in range(0):
        x = 5.55 + i * 0.93
        K.box(n, x, x + 0.045, DN + 0.19, 8.93, ZR + 0.002, ZR + 0.008, 'concrete_d', 0.002)
    for x in (6.85, 10.5):
        K.lathe(n, (x, 8.56, ZR + 0.004), [(0.05, 0), (0.05, 0.006), (0.036, 0.012), (0.012, 0.03), (0, 0.032)], 'steel', 16)
    for i in range(190):                                   # fallen leaves: under the tree, in the corners and along the edge
        k = K.rng.random()
        x, y = ((5.05 + abs(K.rng.gauss(0, 0.28)), 9.75 + K.rng.gauss(0, 0.22)) if k < 0.45 else
                (K.rng.uniform(4.9, 10.6), DN + 0.21 + abs(K.rng.gauss(0, 0.035))) if k < 0.8 else (5.0 + abs(K.rng.gauss(0, 0.15)), 8.6 + K.rng.gauss(0, 0.12)))
        z = DECK + 0.006 if x > 5.2 and y > 8.98 else ZR + 0.012
        K.leaves('garden_leaves', (min(x, 10.6), min(max(y, DN + 0.2), 10.2), z), (0.012, 0.012, 0.002), 1, 0.015, [('leaf_red', 0.7), ('leaf_green2', 0.3)], 2.0)
    for j in range(4):
        K.tube(n, [(5.95 + (0.10 - 0.006 * j) * math.cos(a), 8.66 + (0.10 - 0.006 * j) * math.sin(a), ZR + 0.015 + 0.012 * j)
                   for a in [2 * math.pi * i / 24 for i in range(25)]], 0.0062, 'cloth_green', 6, caps=False)
    K.tube(n, [(6.05, 8.66, ZR + 0.012), (6.3, 8.60, ZR + 0.012), (6.55, 8.72, ZR + 0.012), (6.9, 8.68, ZR + 0.012), (7.05, 8.8, ZR + 0.012)],
           0.0062, 'cloth_green', 6)
    K.box(n, 7.5, 7.72, 8.62, 8.74, ZR + 0.004, ZR + 0.09, 'cloth_red', 0.008)
    K.tube(n, [(7.54, 8.68, ZR + 0.09), (7.56, 8.68, ZR + 0.12), (7.66, 8.68, ZR + 0.12), (7.68, 8.68, ZR + 0.09)], 0.005, 'steel', 6)
    for i, h in enumerate((0.10, 0.10, 0.10)):
        K.box(n, 8.25 + 0.02 * i, 8.6 - 0.01 * i, 8.58, 8.8, ZR + 0.004 + i * 0.032, ZR + 0.034 + i * 0.032, 'concrete', 0.005)
    for i in range(620):                                  # gravel along the edge, a wet patch by the drain
        x, y = K.rng.uniform(4.95, 10.75), DN + 0.20 + abs(K.rng.gauss(0, 0.10))
        r = K.rng.uniform(0.006, 0.015)
        K.ball(n, (x, y, ZR + 0.004 + r * 0.4), (r, r * 0.8, r * 0.6), 'pebble', 6, 4)
    for x, y, a, b in ((6.95, 8.66, 0.30, 0.16), (10.2, 8.62, 0.22, 0.14), (8.1, 8.68, 0.16, 0.11)):       # felt repairs, their tarred edge
        K.box(n, x - a, x + a, y - b, y + b, ZR + 0.003, ZR + 0.0085, 'black', 0.003)
        K.box(n, x - a + 0.018, x + a - 0.018, y - b + 0.018, y + b - 0.018, ZR + 0.004, ZR + 0.0105, 'concrete_d', 0.003, tint=0.9)
    for i in range(150):                                   # moss along the planters and the gutter, soil spilt
        k = i % 3
        x, y = ((K.rng.uniform(5.14, 5.24), K.rng.uniform(9.0, 10.4)) if k == 0 else (K.rng.uniform(4.9, 10.6), DN + 0.2 + abs(K.rng.gauss(0, 0.03))) if k == 1
                else (K.rng.uniform(5.7, 7.6), 10.18 - abs(K.rng.gauss(0, 0.03))))
        r = K.rng.uniform(0.008, 0.03)
        K.ball(n, (x, y, (ZR + 0.006) if k == 1 else DECK), (r, r * 0.7, 0.004 + r * 0.1), 'moss' if i % 4 else 'soil', 8, 4, noise=0.15)
    solar(K)
    # beds and pots on the rest of the roof
    for a, b, kind in ((5.75, 6.55, 'green'), (6.75, 7.55, 'red')):
        planter(K, a, b, 10.2, 10.42, DECK, DECK + 0.13, 'wood')
        for i in range(5):
            pad(K, (a + 0.09 + i * 0.155, 10.31 + 0.02 * math.sin(i * 2.1), DECK + 0.18 + 0.03 * ((i * 7) % 3)),
                (0.09, 0.085, 0.07 + 0.012 * (i % 3)), kind if i % 2 else 'green', 0.8)
    for i, (x, y, r) in enumerate(((7.8, 10.3, 0.06), (7.98, 10.34, 0.045), (8.15, 10.31, 0.055), (6.15, 9.1, 0.055),
                                   (6.32, 9.07, 0.04), (7.2, 9.1, 0.05))):
        K.lathe(n, (x, y, DECK), [(0, 0), (r * 0.72, 0), (r, r * 1.35), (r * 1.1, r * 1.38), (r * 1.1, r * 1.62), (r * 0.9, r * 1.62),
                                  (0, r * 1.4)], 'clay' if i % 2 else 'ceramic', 18)
        pad(K, (x, y, DECK + r * 2.6), (r * 1.15, r * 1.15, r * 1.2), 'red' if i in (1, 5) else 'green', 1.1)
    # a bench, a watering can
    for i in range(3):
        K.box(n, 6.75, 7.5, 10.03 + i * 0.045, 10.07 + i * 0.045, DECK + 0.17, DECK + 0.185, 'wood', 0.003)
    for xx in (6.82, 7.41):
        K.box(n, xx, xx + 0.03, 10.04, 10.15, DECK, DECK + 0.17, 'darkwood', 0.003)
    K.lathe(n, (7.62, 9.95, DECK), [(0, 0), (0.035, 0), (0.035, 0.07), (0.026, 0.08), (0.02, 0.08)], 'trim', 14)
    K.tube(n, [(7.65, 9.95, DECK + 0.02), (7.70, 9.95, DECK + 0.07), (7.72, 9.95, DECK + 0.09)], 0.006, 'trim', 6)
    K.tube(n, [(7.585, 9.95, DECK + 0.02), (7.55, 9.95, DECK + 0.06), (7.59, 9.95, DECK + 0.1), (7.63, 9.95, DECK + 0.085)],
           0.004, 'trim', 6)
    # the stair hut: planked, its door ajar with the lit stair behind, its roof with a water tank and an aerial
    x0, x1, y0, y1, zt = 8.62, 10.3, 9.0, 10.42, 7.40
    for F, a, b, holes in ((Face(K, 'X-', x0), y0, y1, [(9.42, 9.86, DECK, 7.24)]), (Face(K, 'X+', x1), y0, y1, []),
                           (Face(K, 'Y-', y0), x0, x1, [(9.3, 9.75, 6.85, 7.15)]), (Face(K, 'Y+', y1), x0, x1, [])):
        clad(F, 'hut', a, b, DECK, zt, holes, 'boards_c', 0.11, back=0.05, proud=0.012)
    F = Face(K, 'X-', x0)
    for r in ((9.42, 9.445, DECK, 7.24), (9.835, 9.86, DECK, 7.24), (9.42, 9.86, 7.215, 7.24)):
        F.box('hut', r[0], r[1], -0.05, 0.022, r[2], r[3], 'trim', 0.003)
    for r in ((9.445, 9.52, DECK + 0.01, 7.215), (9.76, 9.835, DECK + 0.01, 7.215), (9.52, 9.76, DECK + 0.01, 6.86), (9.52, 9.76, 7.13, 7.215)):
        F.box('hut', r[0], r[1], -0.035, -0.015, r[2], r[3], 'doorleaf', 0.001, tint=0.9)
    for r in ((9.505, 9.522, 6.845, 7.145), (9.758, 9.775, 6.845, 7.145), (9.505, 9.775, 6.845, 6.862), (9.505, 9.775, 7.128, 7.145)):
        F.box('hut', r[0], r[1], -0.037, -0.010, r[2], r[3], 'frame', 0.002)
    F.quad('hut', 9.52, 9.76, -0.025, 6.86, 7.13, 'frost')
    F.box('hut', 9.79, 9.80, -0.015, 0.012, 6.78, 6.85, 'steel', 0.002)
    F.box('hut', 9.34, 9.94, 0.0, 0.13, 7.27, 7.285, 'coping', 0.004)
    window(Face(K, 'Y-', y0), 9.3, 9.75, 6.85, 7.15, recess=0.02, frame='alu', glass='glass', wall=0.05, fw=0.016, name='hut',
           sill_ext=0.02)
    lamp_wall(F, 9.32, 7.12, 'hut')
    K.box('hut', x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.03, zt, zt + 0.045, 'coping', 0.008)
    K.box('hut', x0 - 0.02, x1 + 0.02, y0 - 0.02, y1, zt + 0.045, zt + 0.05, 'roofold', 0.002)
    for i in range(9):
        xx = x0 + 0.02 + i * (x1 - x0 - 0.04) / 8
        K.box('hut', xx - 0.006, xx + 0.006, y0 - 0.05, y1 + 0.02, zt + 0.05, zt + 0.066, 'roofold', 0.002, tint=0.8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.box('hut', 9.8 + sx * 0.2 - 0.014, 9.8 + sx * 0.2 + 0.014, 9.72 + sy * 0.2 - 0.014, 9.72 + sy * 0.2 + 0.014, zt + 0.045,
                  zt + 0.2, 'steel', 0.003)
    K.box('hut', 9.56, 10.04, 9.48, 9.96, zt + 0.2, zt + 0.22, 'steel', 0.003)
    K.lathe('hut', (9.8, 9.72, zt + 0.22), [(0, 0), (0.22, 0), (0.22, 0.05), (0.226, 0.06), (0.22, 0.07), (0.22, 0.2), (0.226, 0.21),
                                           (0.22, 0.22), (0.22, 0.36), (0.18, 0.42), (0.06, 0.45), (0.06, 0.47), (0, 0.47)],
            'acwhite', 30)
    K.tube('hut', [(9.99, 9.72, zt + 0.26), (10.1, 9.72, zt + 0.26), (10.1, 9.72, zt + 0.06), (10.38, 9.72, zt + 0.03),
                   (10.38, 9.72, DECK + 0.05)], 0.014, 'pvc', 8)
    ax, ay = 8.85, 10.2
    K.bar('hut', (ax, ay, zt), (ax, ay, zt + 0.72), 0.009, 'steel', 8)
    K.bar('hut', (ax - 0.05, ay - 0.27, zt + 0.66), (ax - 0.05, ay + 0.2, zt + 0.66), 0.005, 'alu', 6)
    for i in range(9):
        w = 0.05 + 0.008 * i
        K.bar('hut', (ax - 0.05 - w, ay - 0.25 + i * 0.052, zt + 0.66), (ax - 0.05 + w, ay - 0.25 + i * 0.052, zt + 0.66), 0.0028,
              'alu', 5)
    F = Face(K, 'Y+', DN)                                  # an outdoor unit in the gravel strip
    ac_unit(Face(K, 'Y+', 8.40), 9.9, ZR + 0.03, w=0.4, h=0.26, d=0.16, n='terrace')


# ---------------------------------------------------------------------------------------------------------------------
# the narrow house
def house(K):
    n = 'house_wall'
    FS, FN, FF, FB = Face(K, 'X-', XR), Face(K, 'Y-', DM), Face(K, 'Y+', DF), Face(K, 'X+', XBC)
    top = lambda u: roofline(u) - 0.05
    clad(FS, n, DM, DF, BAY_Z, roofline(DF) - 0.05, [W_LOW, W_TOP], 'boards_c', 0.146, top=top, gap=0.009, proud=0.02)
    clad(FS, n, 10.70, DF, 3.28, BAY_Z, [W_LOW], 'boards_c', 0.146, gap=0.009, proud=0.02)
    clad(FS, n, 10.70, DF, 2.54, 3.28, [], 'boards_k', 0.146, gap=0.006, proud=0.004)
    clad(FS, n, 12.06, DF, G, 2.54, [], 'boards_c', 0.146, gap=0.009, proud=0.02)
    clad(FN, n, XR, XBC, ZR, roofline(DM) - 0.045, [(6.5, 7.2, 6.62, 7.05)], 'boards', 0.146, gap=0.008, proud=0.0165)
    far = [(5.5, 6.1, 3.95, 4.85), (7.5, 8.3, 4.05, 4.85), (5.5, 6.1, 6.15, 6.85), (7.5, 8.3, 6.15, 6.85),
           (6.4, 6.9, 1.55, 2.05), (8.7, 9.1, 1.7, 2.1)]
    clad(FF, n, XR, XBC, G + 0.3, roofline(DF) - 0.05, far, 'boards_c', 0.146, gap=0.009, joint=2.1)
    back = [(11.55, 12.2, 3.36, 5.0), (10.85, 11.35, 4.1, 4.8), (10.95, 12.0, 5.95, 6.75), (11.3, 12.1, G + 0.06, 2.1)]
    clad(FB, n, DM, DF, G + 0.3, roofline(DF) - 0.05, back, 'boards_c', 0.146, top=top, gap=0.009, joint=2.1)
    for F, a, b in ((FF, XR, XBC), (FB, DM, DF), (FS, 12.06, DF)):
        for i in range(int((b - a) / 0.6) + 1):
            u = a + 0.6 * i
            if u < b - 0.02 and not (F is FB and 11.0 < u < 12.0):
                F.box(n, u + 0.002, min(b, u + 0.6) - 0.002, -0.1, 0.04, G - 0.1, G + 0.3, 'concrete', 0.006)
    # the string courses along the front (their tops at rows 70, 238 and 443 at the near corner), over a dark shadow gap
    for z0, z1, a in ((7.225, CT, DM), (5.43, 5.54, DM), (3.222, 3.337, 10.70)):
        for p, q in ((a, 11.5), (11.5, DF + 0.03)):
            FS.box(n, p + 0.001, q - 0.001, 0.0, 0.052, z0, z1, 'trim', 0.006, tint=0.55)
            FS.box(n, p, q, 0.0, 0.062, z1 - 0.012, z1, 'trim', 0.003, tint=0.85)
            FS.box(n, p, q, 0.0, 0.03, z0 - 0.012, z0, 'black', 0.002)
    for z0, z1 in ((5.43, 5.54), (3.222, 3.337)):
        FF.box(n, XR - 0.05, XBC + 0.05, 0, 0.045, z0, z1, 'trim', 0.006, tint=0.55)
    # corner boards
    for F, a, b, z0, zt in ((FS, DM, DM + 0.045, BAY_Z, 7.22), (FS, DF - 0.045, DF + 0.03, G + 0.3, roofline(DF) - 0.08),
                            (FF, XR - 0.03, XR + 0.045, G + 0.3, roofline(DF) - 0.07),
                            (FF, XBC - 0.045, XBC + 0.03, G + 0.3, roofline(DF) - 0.07),
                            (FB, DF - 0.045, DF + 0.03, G + 0.3, roofline(DF) - 0.08),
                            (FN, XR - 0.032, XR + 0.03, ZR, roofline(DM) - 0.06)):
        F.box(n, a, b, 0.0, 0.034, z0, zt, 'trim', 0.004, tint=0.5)
    # its windows
    window(FS, *W_TOP, recess=0.066, sashes=2, frame='frame', reveal='reveal', glass='glass', lock=False, fw=0.042, wall=0.16, sill_ext=0.07, d=0.050, split=0.69, sd=0.013)
    window(FS, *W_LOW, recess=0.066, sashes=1, frame='frame', reveal='reveal', fw=0.030, wall=0.16, sill_ext=0.07, d=0.055, sd=0.014)
    u = W_LOW[0] - 0.02                                     # the sill's nosing where the light catches it, worn
    while u < W_LOW[1] + 0.02:
        L = K.rng.uniform(0.03, 0.16)
        h = K.rng.uniform(0.003, 0.0075)
        FS.box('windows', u, min(u + L, W_LOW[1] + 0.02), 0.0552, 0.0572, W_LOW[2] - 0.0045 - h, W_LOW[2] - 0.0045, 'sill_lit', 0.001)
        u += L + K.rng.uniform(0.004, 0.03)
    for a, b, f in ((W_LOW[0] - 0.02, W_LOW[0] + 0.12, 5),):                           # its curtains, drawn to the sides
        curtain(K, 'curtains', XR + 0.20, a, b, W_LOW[2] - 0.05, W_LOW[3] + 0.06, 'curtain', 'y', f)
    window(FN, 6.5, 7.2, 6.62, 7.05, recess=0.04, frame='alu', glass='glass', wall=0.12, fw=0.02)
    louvre(FF, *far[5])
    for i, h in enumerate(far[:5]):
        window(FF, *h, recess=0.05, frame='alu', glass='frost' if i > 3 else 'glass', hood=True, fw=0.026,
               bars=5 if i > 3 else 0, sashes=2 if h[1] - h[0] > 0.45 else 1)
        L = h[1] - h[0]
        for a, b, m, zl in (((0, 0.24, 'curtain', h[2]), (0.80, 1, 'curtain', h[2])), ((0.02, 0.98, 'curtain_g', h[2] + 0.48),),
                            ((0, 0.30, 'curtain_r', h[2]), (0.84, 1, 'curtain_r', h[2])), ((0, 0.18, 'curtain_g', h[2]), (0.70, 1, 'curtain_g', h[2])), (), ())[i]:
            curtain(K, 'curtains', DF - 0.17, h[0] + L * a, h[0] + L * b, zl, h[3] + 0.03, m, 'x', max(4, int(12 * (b - a))))
    window(FB, *back[1], recess=0.05, frame='alu', glass='frost', hood=True, bars=6)
    window(FB, *back[2], recess=0.05, frame='alu', hood=True)
    for a, b, f in ((back[2][0] - 0.02, back[2][0] + 0.30, 6), (back[2][1] - 0.22, back[2][1] + 0.02, 5)):
        curtain(K, 'curtains', XBC - 0.17, a, b, back[2][2] - 0.04, back[2][3] + 0.03, 'curtain_r', 'y', f)
    steel_door(FB, *back[0])
    steel_door(FB, *back[3], pane=False)
    lamp_wall(FB, 11.45, 4.85)
    lamp_wall(FB, 11.2, 2.0)
    # the far side's pipes and vents
    pipe(FF, 'pipes', [(7.1, 0.06, 8.3), (7.1, 0.06, G)], 0.034)
    pipe(FF, 'pipes', [(7.1, 0.06, 5.75), (8.9, 0.06, 5.85)], 0.02, clips=False)
    pipe(FF, 'pipes', [(9.6, 0.05, 6.9), (9.6, 0.05, 2.2), (9.45, 0.05, 2.05), (9.45, 0.05, G)], 0.022, 'rust')
    for u, z in ((5.0, 5.2), (6.7, 7.2), (8.9, 7.1), (8.9, 5.1)):
        FF.disc('fittings', u, 0.018, z, [(0.07, 0), (0.07, 0.02), (0.05, 0.05), (0, 0.055)], 'alu', 18)
        FF.box('fittings', u - 0.05, u + 0.05, 0.035, 0.08, z - 0.08, z - 0.05, 'alu', 0.004)
    meters(FF, 5.0, 1.45)
    ac_unit(FF, 9.55, 4.2, bracket=True)
    ac_unit(FF, 6.35, 6.15, bracket=True, w=0.58, h=0.36, body='accream')
    ac_unit(FF, 6.45, 3.50, bracket=True, w=0.50, h=0.50, d=0.20, body='acgrey')
    for h in far[:4]:                                       # shutter boxes beside the windows, small awnings over two
        u0 = h[1] + 0.05
        for k in range(5):
            FF.box('fittings', u0 + k * 0.075, u0 + k * 0.075 + 0.07, 0.02, 0.075, h[2], h[3] + 0.02, 'trim', 0.004)
        FF.box('fittings', u0 - 0.015, u0 + 0.39, 0.015, 0.09, h[3] + 0.02, h[3] + 0.04, 'coping', 0.003)
        FF.box('fittings', u0 - 0.015, u0 + 0.39, 0.015, 0.09, h[2] - 0.02, h[2], 'coping', 0.003)
    FF.tube('pipes', [(4.75, 0.03, 8.2), (4.75, 0.03, 3.4), (4.95, 0.03, 3.1), (4.95, 0.03, 2.1)], 0.009, 'black', 6)
    lamp_wall(FF, 7.35, 2.35)
    FF.K.sheet('fittings', lambda u, v: (5.95 + 1.2 * u, DF + 0.02 + 0.42 * v, 2.42 - 0.16 * v - 0.02 * math.sin(math.pi * v)), 16, 4, 'cloth_green',
               0.6, thick=0.004)
    for u in (5.97, 7.13):
        FF.tube('fittings', [(u, 0.01, 2.1), (u, 0.42, 2.25)], 0.008, 'steel', 6)
    for i in range(3):
        crate(K, 8.3 + 0.46 * i, DF + 0.24, G + 0.0, ('darkwood', 'oldwood', 'rustplate')[i], 0.05 * i)
    crate(K, 8.52, DF + 0.24, G + 0.26, 'cloth_green', -0.1)
    gas(K, 9.9, DF + 0.2)
    # the roof: a slab, a standing seam each 0.21 m, the verge flashings, the gutter at its low edge
    x0, x1, ya, yb = XR - 0.045, XBC + 0.06, DM - 0.028, DF + 0.06
    r = 'roof'
    lo, hi = -0.05, -0.024
    K.prism(r, [(ya, roofline(ya) + lo), (yb, roofline(yb) + lo), (yb, roofline(yb) + hi), (ya, roofline(ya) + hi)], 0, x0, x1,
            'roofmetal', 0.4)
    N = int((x1 - x0) / 0.21)
    for i in range(N + 1):
        x = x0 + 0.012 + (x1 - x0 - 0.024) * i / N
        K.prism(r, [(ya, roofline(ya) + hi), (yb, roofline(yb) + hi), (yb, roofline(yb) - 0.002), (ya, roofline(ya) - 0.002)],
                0, x - 0.006, x + 0.006, 'roofmetal', 0.7)
        if i < N:
            xn = x0 + 0.012 + (x1 - x0 - 0.024) * (i + 1) / N          # each pan its own tone
            cuts = [ya, *sorted(K.rng.uniform(ya + 0.3, yb - 0.3) for _ in range(2)), yb]
            for c0, c1 in zip(cuts, cuts[1:]):
                h0 = K.rng.uniform(0.0005, 0.004)
                K.prism(r, [(c0 + 0.002, roofline(c0) + hi), (c1 - 0.002, roofline(c1) + hi), (c1 - 0.002, roofline(c1) + hi + h0), (c0 + 0.002, roofline(c0) + hi + h0)],
                        0, x + 0.010, xn - 0.010, 'roofmetal' if K.rng.random() < 0.94 else 'roofold')
            for k in range(2):
                y = 10.9 + 0.62 * k + 0.31 * (i % 2)
                z = roofline(y) + hi
                K.box(r, x + 0.012, x + 0.19, y - 0.003, y + 0.003, z - 0.002, z + 0.006, 'roofmetal', 0.001)
    for a, b in ((x0 - 0.008, x0 + 0.012), (x1 - 0.012, x1 + 0.008)):
        K.prism(r, [(ya - 0.01, roofline(ya) - 0.085), (yb, roofline(yb) - 0.085), (yb, roofline(yb) - 0.001),
                    (ya - 0.01, roofline(ya) - 0.001)], 0, a, b, 'coping', 0.6)
    K.box(r, x0, x1, ya - 0.012, ya + 0.008, roofline(ya) - 0.038, roofline(ya) - 0.012, 'coping', 0.004, tint=0.6)
    K.box(r, x0, x1, yb - 0.004, yb + 0.012, roofline(yb) - 0.1, roofline(yb), 'coping', 0.004, tint=0.5)
    # a skylight lying in it
    for xs in (6.9,):
        P = lambda y, h: (y, roofline(y) + h)
        for a, b, e, m, h in ((xs, xs + 0.6, 0, 'coping', 0.012), (xs + 0.03, xs + 0.57, 0.03, 'roofold', 0.030)):
            K.prism(r, [P(11.2 + e, hi), P(11.9 - e, hi), P(11.9 - e, h), P(11.2 + e, h)], 0, a, b, m, 0.4)
        K.box(r, xs + 0.24, xs + 0.36, 11.28, 11.30, roofline(11.29) + 0.03, roofline(11.29) + 0.055, 'steel', 0.003)
    # gutter pipe on the tower's roof side, round the hut
    K.tube('pipes', [(10.25, DM - 0.05, roofline(DM) - 0.06), (10.36, DM - 0.05, 6.9), (10.36, DM - 0.05, DECK)], 0.02, 'pvc', 8)


def meters(F, u, z):
    n = 'fittings'
    F.box(n, u - 0.34, u + 0.42, 0.018, 0.035, z - 0.3, z + 0.32, 'darkwood', 0.006)
    for i in range(2):
        a = u - 0.15 + i * 0.34
        F.box(n, a - 0.09, a + 0.09, 0.035, 0.12, z - 0.12, z + 0.05, 'acwhite', 0.012)
        F.disc(n, a, 0.12, z + 0.1, [(0.09, 0), (0.09, 0.03), (0.08, 0.05), (0, 0.055)], 'acwhite', 24)
        F.disc(n, a, 0.176, z + 0.1, [(0.066, 0), (0.066, 0.004), (0, 0.005)], 'glass_d', 24)
        F.box(n, a - 0.05, a + 0.05, 0.12, 0.124, z - 0.06, z - 0.02, 'paper', 0.001)
        F.tube(n, [(a, 0.07, z - 0.12), (a, 0.07, z - 0.5), (a, 0.05, G)], 0.014, 'steel', 8)
        F.tube(n, [(a, 0.06, z + 0.05), (a, 0.06, z + 0.6)], 0.012, 'black', 8)


def entrance(K):
    """the lit door left of the shop: its recess, frosted panes in dark frames, the dark leaf, the stone step"""
    n = 'entrance'
    xe = 4.76
    F = Face(K, 'X-', xe)
    a, b, zt, zb = 10.73, 12.06, 2.515, 0.27
    dc = lambda c: dcol(c, xe)
    # the step: two stones, worn
    ys = (10.72, 11.08, 11.47, 11.80, 12.12)
    for i in range(4):
        q = K.rng.uniform(-0.006, 0.006)
        K.box(n, 4.372 + q, xe + 0.1, ys[i] + 0.003, ys[i + 1] - 0.003, G - 0.02, zb - 0.004 * (i % 2), 'concrete', 0.020, tint=0.62 + 0.10 * (i % 3))
    for i in range(46):                                    # its chips and grit
        y, x = K.rng.uniform(10.75, 12.1), 4.372 + abs(K.rng.gauss(0, 0.03))
        r = K.rng.uniform(0.003, 0.009)
        K.ball(n, (x - 0.03 * (i % 2), y, (zb if i % 2 == 0 else G) + 0.001), (r, r * 1.3, r * 0.6), 'pebble', 6, 4)
    for i in range(13):
        K.box(n, 4.44 + i * 0.0138, 4.4505 + i * 0.0138, 11.0, 11.62, zb, zb + 0.011 + 0.002 * (i % 2), 'brown' if i in (0, 12) else 'curtain_d', 0.003)
    K.box(n, 4.44, 4.62, 11.0, 11.62, zb, zb + 0.006, 'darkwood', 0.002)                 # the mat
    # the recess's sides, its soffit with a lamp, the pale lintel
    R = Face(K, 'Y-', b)
    R.box(n, XR - 0.02, xe, -0.05, 0.004, zb, zt, 'frame', 0.004)                          # (the far side: a dim narrow pane)
    for z0, z1 in ((0.335, 1.20), (1.264, 2.20), (2.29, zt - 0.03)):
        R.box(n, XR + 0.045, xe - 0.055, 0.002, 0.008, z0, z1, 'jamb', 0.002, tint=0.5)
        for q0, q1 in ((XR + 0.004, XR + 0.045), (xe - 0.055, xe - 0.027)):
            R.box(n, q0, q1, 0.003, 0.012, z0 - 0.006, z1 + 0.006, 'black', 0.002)
    K.box(n, XR - 0.0, xe + 0.04, a - 0.03, a, zb, zt, 'doorleaf', 0.004)
    K.box(n, XR - 0.0, xe + 0.04, a - 0.03, b + 0.05, zt, zt + 0.03, 'black', 0.004)
    K.box(n, XR - 0.03, XR + 0.03, a - 0.03, b + 0.04, zt + 0.004, zt + 0.03, 'alu', 0.004, tint=0.95)
    # frames: posts at columns 1078, 1090 and the jamb, rails over the door and across the side pane
    z_head, z_rail = 2.287, 2.20
    p0, p1, p2 = dc(1077.3), dc(1079.8), dc(1090.0)
    p3 = dc(1092.2)
    f = lambda u0, u1, z0, z1, o=0.03, m='frame': F.box(n, min(u0, u1), max(u0, u1), -0.04, o, z0, z1, m, 0.005, tint=0.6)
    f(b, p1, zb, zt)
    f(p2, p3, zb, z_head)
    f(a, b, z_rail, z_head)
    f(a, b, zt - 0.03, zt)
    f(p1, p2, 1.20, 1.264)
    f(p1, p2, zb, 0.335)
    f(a, a + 0.07, zb, zt)
    # the frosted panes: over the door, beside it (two), each with a bead
    for u0, u1, z0, z1 in ((a + 0.07, p1, z_head, zt - 0.03), (p2, p1, 0.335, 1.20), (p2, p1, 1.264, z_rail)):
        F.quad(n, u0 + 0.004, u1 - 0.004, -0.006, z0 + 0.004, z1 - 0.004, 'frost', 0.95)
        for r in ((u0, u0 + 0.01, z0, z1), (u1 - 0.01, u1, z0, z1), (u0, u1, z0, z0 + 0.01), (u0, u1, z1 - 0.01, z1)):
            F.box(n, *r[:2], -0.006, 0.006, *r[2:], 'black', 0.002)
    # the leaf: steel, a tall narrow pane, a lever, hinges, a letter slot, a kick plate, a closer
    d0, d1 = a + 0.07, p3
    g0, g1 = dc(1107.8), dc(1102.4)
    for r in ((d0 + 0.004, g0, zb + 0.012, z_rail - 0.004), (g1, d1 - 0.004, zb + 0.012, z_rail - 0.004), (g0, g1, zb + 0.012, 1.435), (g0, g1, 2.0, z_rail - 0.004)):
        F.box(n, r[0], r[1], -0.03, 0.012, r[2], r[3], 'doorleaf', 0.0008, tint=0.6)
    for r in ((g0 - 0.018, g0 + 0.002, 1.417, 2.018), (g1 - 0.002, g1 + 0.018, 1.417, 2.018), (g0, g1, 1.417, 1.437), (g0, g1, 1.998, 2.018)):
        F.box(n, r[0], r[1], -0.032, 0.018, r[2], r[3], 'black', 0.003)
    F.quad(n, g0, g1, 0.008, 1.435, 2.0, 'frost', 0.7)
    for z0_, z1_ in ((0.56, 0.98), (1.02, 1.38)):           # two pressed panels, scuffs by the lever and the foot
        for r in ((d0 + 0.07, d1 - 0.10, z0_, z0_ + 0.008), (d0 + 0.07, d1 - 0.10, z1_ - 0.008, z1_), (d0 + 0.07, d0 + 0.078, z0_, z1_),
                  (d1 - 0.108, d1 - 0.10, z0_, z1_)):
            F.box(n, *r[:2], 0.011, 0.0145, *r[2:], 'doorleaf', 0.002, tint=0.75)
    F.quad('stains', d1 - 0.22, d1 - 0.02, 0.0135, 1.32, 0.95, 'stain_f')
    F.quad('stains', d0 + 0.05, d1 - 0.05, 0.0172, 0.50, 0.27, 'stain_f')
    hu = dc(1094.2)
    F.box(n, hu - 0.022, hu + 0.022, 0.012, 0.018, 1.13, 1.30, 'steel', 0.003)
    F.tube(n, [(hu, 0.016, 1.225), (hu, 0.06, 1.225), (hu - 0.11, 0.062, 1.222)], 0.0085, 'steel', 8)
    F.disc(n, hu, 0.018, 1.165, [(0.012, 0), (0.012, 0.005), (0, 0.006)], 'steel', 12)
    for z in (0.5, 1.2, 2.0):
        F.tube(n, [(d0 + 0.003, 0.018, z - 0.045), (d0 + 0.003, 0.018, z + 0.045)], 0.009, 'steel', 8)
    F.box(n, d0 + 0.03, d1 - 0.03, 0.012, 0.016, zb + 0.03, zb + 0.2, 'frame', 0.003, tint=0.95)
    F.box(n, d0 + 0.05, d0 + 0.28, 0.012, 0.055, z_rail - 0.07, z_rail - 0.02, 'frame', 0.006)
    # by the door: the bell, the name, a letter box
    K.box(n, XR - 0.10, XR - 0.02, 12.16, 12.38, 1.02, 1.26, 'steel', 0.008)
    K.box(n, XR - 0.104, XR - 0.098, 12.19, 12.35, 1.18, 1.20, 'black', 0.001)
    FS = Face(K, 'X-', XR)
    FS.box(n, 12.17, 12.23, 0.02, 0.036, 1.35, 1.46, 'alu', 0.004)
    FS.disc(n, 12.2, 0.036, 1.385, [(0.012, 0), (0.012, 0.004), (0, 0.005)], 'black', 12)
    FS.box(n, 12.12, 12.28, 0.02, 0.034, 1.55, 1.63, 'wood', 0.003)
    f0 = os.path.join(bpy.utils.system_resource('DATAFILES'), 'fonts', 'Noto Sans CJK Regular.woff2')
    M = Matrix.Translation((XR - 0.036, 12.2, 1.59)) @ Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_4x4()
    K.text(n, '桜荘', 0.045, 'black', M, 0.001, f0 if os.path.exists(f0) else None)
    # a pot of clipped box at the far post
    K.lathe(n, (4.42, 12.27, G), [(0, 0), (0.08, 0), (0.105, 0.17), (0.115, 0.175), (0.115, 0.205), (0.095, 0.205), (0, 0.18)],
            'clay', 22)
    pad(K, (4.42, 12.27, G + 0.33), (0.125, 0.125, 0.14), 'green', 0.7)


def rooms_house(K):
    x0, xm, x1, y0, y1 = XR + 0.17, 7.26, XBC - 0.13, DM + 0.13, DF - 0.13
    zb0, n = 0.27, 'room_top'
    shell(K, n, x0, xm, y0, y1, 5.48, 7.2, 'plaster_or', 'floor', dict(S=[W_TOP], F=[(5.5, 6.1, 6.15, 6.85)], N=[(6.5, 7.2, 6.62, 7.05)], B=[(10.75, 11.1, 5.48, 6.5)]),
          walls=dict(F='amber'))
    # the top room (its far wall over the sill, columns 1092..1109): a rail, a shelf with small things, the desk's board, the
    # slate bedding under it and a chair's back
    w = y1
    X, Z = (lambda c: xcol(c, w)), (lambda r: hrow(r, w))
    yy_ = w - 0.14
    K.box(n, xcol(1092, yy_), 5.44, yy_, w, hrow(210.0, yy_), hrow(208.2, yy_), 'orange', 0.004)                 # a lit shelf, pale things on it
    for c_, rr, hh, m_ in ((1094.0, 1.2, 3.6, 'paper'), (1096.8, 1.0, 2.6, 'jarglass'), (1102.2, 0.9, 2.4, 'peach'), (1109.6, 1.2, 4.2, 'paper')):
        K.lathe(n, (xcol(c_, yy_ + 0.05), yy_ + 0.05, hrow(208.2, yy_)), [(0, 0), (rr * 0.0125, 0), (rr * 0.0135, hh * 0.006), (rr * 0.009, hh * 0.0125), (0, hh * 0.0128)], m_, 14, 0.7)
    for r, m, o in (((1101.8, 1108.6, 206.2, 197.6), 'frameor', 0.016), ((1102.6, 1107.8, 205.3, 198.5), 'jarglass', 0.019),
                    ((1103.2, 1107.2, 204.9, 202.4), 'clay', 0.021), ((1104.4, 1106.2, 202.4, 200.4), 'jar', 0.021)):
        K.box(n, X(r[0]), X(r[1]), w - o, w, Z(r[2]), Z(r[3]), m, 0.002)
    for c_, r_, rr in ((1093.5, 219, 3.0), (1096.4, 218, 2.6), (1102.4, 215.5, 2.4), (1105.2, 214.5, 2.2), (1107.9, 215, 2.5), (1110.5, 214.5, 2.6)):
        k_ = 11.95 / PX
        K.ball(n, (xcol(c_, 11.95), 11.95, hrow(r_, 11.95)), (rr * k_, 0.05, rr * k_), ('slate', 'brown', 'slate')[int(c_) % 3], 16, 10, noise=0.05)
    cab(K, n, 4.95, 5.62, 11.80, 12.12, 5.48, 6.06, 'darkwood', 3, 'Y-')                                # a chest, the folded bedding on it
    zq = hrow(217, 11.95)
    for j in range(3):
        K.box(n, 4.97 + 0.01 * j, 5.60 - 0.015 * j, 11.82, 12.10, 6.06 + (zq - 6.06) * j / 3, 6.062 + (zq - 6.06) * (j + 1) / 3, ('slate', 'brown', 'slate')[j], 0.035, tint=0.4 + 0.2 * j)
    kx, ky, kz, kr = xcol(1104.6, 11.9), 11.9, hrow(163.0, 11.9), 0.185
    K.ball(n, (kx, ky, kz), (kr, kr, kr * 0.98), 'paperlamp', 40, 26, tint=0.6)
    K.bar(n, (kx, ky, kz + kr * 0.9), (kx, ky, 7.2), 0.004, 'black', 6)
    pendant(K, n, (5.9, 11.0), 7.2, 6.75, 0.13, 'orange')
    K.box(n, 5.55, 6.95, 11.05, 11.60, 5.48, 5.488, 'cloth_green', 0.003)                                  # a rug, a reading lamp by the chest, a chair
    K.box(n, 5.59, 6.91, 11.09, 11.56, 5.488, 5.491, 'canvas', 0.001)
    K.lathe(n, (5.80, 11.92, 5.48), [(0, 0), (0.08, 0), (0.085, 0.014), (0.012, 0.024), (0.009, 0.78), (0, 0.78)], 'black', 18)
    K.lathe(n, (5.80, 11.92, 6.20), [(0.115, 0), (0.113, 0.004), (0.070, 0.15), (0.071, 0.15)], 'curtain', 24)
    K.ball(n, (5.80, 11.92, 6.27), 0.03, 'bulb', 12, 8)
    chair(K, 5.72, 11.35, 5.49, 2.3, 'redwood')
    frame_on(Face(K, 'Y+', y0), n, 5.3, 5.7, 6.35, 6.85, 'cloth_green')
    frame_on(Face(K, 'Y+', y0), n, 5.85, 6.1, 6.45, 6.8, 'clay')
    # the rest of the top room: a low desk, a quilt chest, prints, a fern
    table(K, n, 6.45, 11.85, 0.62, 0.34, 5.48, 0.20)
    goods(K, n, 6.20, 6.70, 11.74, 11.96, 5.68, 5)
    cab(K, n, 6.3, 7.1, y0 + 0.01, y0 + 0.26, 5.48, 6.1, 'wood', 3, 'Y+')
    for j, m in enumerate(('cloth_blue', 'cloth_white', 'cloth_green')):
        K.box(n, 6.4, 6.9 - 0.03 * j, y0 + 0.03, y0 + 0.24, 6.1 + 0.07 * j, 6.17 + 0.07 * j, m, 0.022)
    bookcase(K, n, 6.25, 7.15, y1 - 0.16, y1, 5.48, 6.4, 4)
    frame_on(Face(K, 'X-', xm), n, 11.5, 11.95, 6.3, 6.75, 'cloth_blue')
    plant(K, n, 5.0, 10.75, 5.48, 0.7)
    top_back(K, xm + 0.06, x1, y0, y1)
    mid_front(K, x0, xm, y0, y1)
    mid_back(K, xm + 0.06, x1, y0, y1)
    hall(K, x0, 6.10, 10.72, y1, zb0)                         # (clear of the shop's far wall, at 10.68)
    laundry(K, 6.16, x1, y0, y1, zb0)
    hut_room(K)


def shell(K, n, x0, x1, y0, y1, z0, z1, wall, floor, holes, ceil='plaster_in', skirt='darkwood', walls={}):
    """a room's own four walls with their openings, its floor in boards, its ceiling, its skirting and rail"""
    sides = dict(N=(Face(K, 'Y+', y0), x0, x1), F=(Face(K, 'Y-', y1), x0, x1), S=(Face(K, 'X+', x0), y0, y1), B=(Face(K, 'X-', x1), y0, y1))
    for k, (F, a, b) in sides.items():
        hs = holes.get(k, [])
        skin(F, n, a, b, z0, z1, hs, -0.012, 0, walls.get(k, wall))
        if skirt:
            for p, q in cut(a, b, [(h[0], h[1]) for h in hs if h[2] < z0 + 0.1]):
                F.box(n, p, q, 0, 0.012, z0, z0 + 0.055, skirt, 0.003)
            F.box(n, a, b, 0, 0.012, z1 - 0.03, z1 - 0.008, skirt, 0.003)
    m = max(4, round((y1 - y0) / 0.11))
    for i in range(m):
        w = (y1 - y0) / m
        K.box(n, x0, x1, y0 + i * w + 0.001, y0 + (i + 1) * w - 0.001, z0 - 0.02, z0, floor, 0.002)
    K.box(n, x0 - 0.02, x1 + 0.02, y0 - 0.02, y1 + 0.02, z1, z1 + 0.015, ceil, 0.001)


def cab(K, n, x0, x1, y0, y1, z0, z1, mat, k, face, rows=1):
    """a cupboard: its case, its top, framed doors with knobs on one side"""
    K.box(n, x0, x1, y0, y1, z0 + 0.02, z1 - 0.006, mat, 0.005, tint=0.3)
    K.box(n, x0 - 0.01, x1 + 0.01, y0 - 0.01, y1 + 0.01, z1 - 0.02, z1, mat, 0.005, tint=0.9)
    F = Face(K, face, {'Y-': y0, 'Y+': y1, 'X-': x0, 'X+': x1}[face])
    a, b = (x0, x1) if face[0] == 'Y' else (y0, y1)
    w, h = (b - a) / k, (z1 - z0 - 0.07) / rows
    for i in range(k):
        for j in range(rows):
            p, q, r, t = a + i * w + 0.008, a + (i + 1) * w - 0.008, z0 + 0.04 + j * h, z0 + 0.03 + (j + 1) * h
            F.box(n, p, q, 0, 0.010, r, t, mat, 0.003, tint=0.6)
            e = min(0.035, w * 0.16, h * 0.2)
            for u in ((p, p + e, r, t), (q - e, q, r, t), (p, q, r, r + e), (p, q, t - e, t)):
                F.box(n, u[0], u[1], 0.008, 0.017, u[2], u[3], mat, 0.003, tint=0.8)
            F.disc(n, q - e * 1.6 if i % 2 == 0 else p + e * 1.6, 0.016, (r + t) / 2, [(0.008, 0), (0.012, 0.010), (0, 0.016)], 'steel', 10)


def table(K, n, cx, cy, w, d, z0, h, mat='wood'):
    K.box(n, cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z0 + h - 0.022, z0 + h, mat, 0.006)
    for sx in (-1, 1):
        K.box(n, cx + sx * (w / 2 - 0.03) - 0.006, cx + sx * (w / 2 - 0.03) + 0.006, cy - d / 2 + 0.03, cy + d / 2 - 0.03, z0 + h - 0.06, z0 + h - 0.022, mat, 0.002)
        for sy in (-1, 1):
            K.box(n, cx + sx * (w / 2 - 0.03) - 0.014, cx + sx * (w / 2 - 0.03) + 0.014, cy + sy * (d / 2 - 0.03) - 0.014, cy + sy * (d / 2 - 0.03) + 0.014, z0, z0 + h - 0.022, mat, 0.003)


def goods(K, n, x0, x1, y0, y1, z, count, s=1.0):
    """bottles, tins, bowls and boxes stood on a board"""
    r_, along = K.rng, x1 - x0 > y1 - y0
    for i in range(count):
        t, v = (i + 0.5) / count, r_.uniform(0.3, 0.7)
        x, y = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * v) if along else (x0 + (x1 - x0) * v, y0 + (y1 - y0) * t)
        w = min(0.045 * s, 0.38 * max(x1 - x0, y1 - y0) / count, 0.45 * min(x1 - x0, y1 - y0))
        m = r_.choice(('clay', 'ceramic', 'jar', 'cloth_red', 'cloth_blue', 'leaf_corg', 'chestwood', 'paper', 'steel'))
        k = r_.randrange(4)
        h = r_.uniform(1.6, 3.2) * w
        if k == 0:
            K.lathe(n, (x, y, z), [(0, 0), (w * 0.8, 0), (w * 0.85, h * 0.6), (w * 0.3, h * 0.8), (w * 0.3, h * 1.1), (0, h * 1.1)], m, 14)
        elif k == 1:
            K.lathe(n, (x, y, z), [(0, 0), (w * 0.9, 0), (w * 0.9, h * 0.7), (w * 0.95, h * 0.72), (w * 0.95, h * 0.82), (0, h * 0.84)], m, 16)
        elif k == 2:
            K.box(n, x - w, x + w, y - w * 0.7, y + w * 0.7, z, z + h * 0.8, m, 0.004)
            K.box(n, x - w * 0.6, x + w * 0.6, y - w * 0.72, y - w * 0.69, z + h * 0.2, z + h * 0.55, 'paper', 0.001)
        else:
            K.lathe(n, (x, y, z), [(w * 0.4, 0), (w * 0.5, 0.006), (w, h * 0.35), (w * 0.94, h * 0.35), (0, h * 0.1)], m, 18)


def rack(K, n, x0, x1, y0, y1, z0, z1, rows, mat='wood', count=5, s=1.0):
    """open shelves with their things"""
    for x in (x0, x1 - 0.02):
        for y in (y0, y1 - 0.02):
            K.box(n, x, x + 0.02, y, y + 0.02, z0, z1, mat, 0.003)
    for j in range(rows):
        z = z0 + 0.06 + (z1 - z0 - 0.08) * j / max(1, rows - 1)
        K.box(n, x0, x1, y0, y1, z - 0.014, z, mat, 0.003)
        if j < rows - 1 or z < z0 + 1.9:
            goods(K, n, x0 + 0.03, x1 - 0.03, y0 + 0.02, y1 - 0.02, z, count, s)


def frame_on(F, n, u0, u1, z0, z1, mat):
    """a framed print on a wall, each its own: waves, a jar, a mountain, leaves, a striped kite, a fish"""
    F.box(n, u0, u1, 0, 0.018, z0, z1, ('darkwood', 'wood', 'black')[int(u0 * 31) % 3], 0.004)
    F.box(n, u0 + 0.016, u1 - 0.016, 0.017, 0.0195, z0 + 0.016, z1 - 0.016, 'paper', 0.001)
    w, h, um = u1 - u0, z1 - z0, (u0 + u1) / 2
    k = F.K.prints = getattr(F.K, 'prints', -1) + 1
    a, b, c, d = u0 + 0.035, u1 - 0.035, z0 + 0.035, z1 - 0.035
    tri = lambda P, o, m: F.K.add(n, [F.p(u, o, z) for u, z in P], [list(range(len(P))), list(range(len(P)))[::-1]], [tuple(np.subtract(F.p(0, 1, 0), F.p(0, 0, 0)))] * len(P),
                                  [(u, z) for u, z in P], m, 0.5)
    if k % 6 == 0:                                        # rows of waves
        for i in range(4):
            z = c + (d - c) * (0.12 + 0.2 * i)
            F.tube(n, [(a + (b - a) * t / 14, 0.021, z + 0.035 * h * math.sin(t * 1.35 + i)) for t in range(15)], 0.018 * h, mat if i % 2 else 'cloth_blue', 6)
    elif k % 6 == 1:                                      # a jar
        F.disc(n, um, 0.0195, c + 0.30 * h, [(0.20 * min(w, h), 0), (0.19 * min(w, h), 0.003), (0, 0.004)], mat, 24)
        F.box(n, um - 0.07 * w, um + 0.07 * w, 0.019, 0.0225, c + 0.30 * h, c + 0.62 * h, mat, 0.001)
        F.box(n, a, b, 0.019, 0.0205, c, c + 0.10 * h, 'chestwood', 0.001)
    elif k % 6 == 2:                                      # a mountain
        tri([(a, c), (b, c), (um + 0.05 * w, c + 0.62 * h)], 0.0205, mat)
        tri([(um - 0.065 * w, c + 0.44 * h), (um + 0.145 * w, c + 0.44 * h), (um + 0.05 * w, c + 0.62 * h)], 0.0212, 'cloth_white')
    elif k % 6 == 3:                                      # a stem and its leaves
        F.tube(n, [(um, 0.0205, c), (um + 0.03 * w, 0.0205, d)], 0.008 * h, 'leaf_corg', 6)
        for i in range(6):
            z, sg = c + h * (0.14 + 0.11 * i), 1 if i % 2 else -1
            tri([(um, z), (um + sg * 0.16 * w, z + 0.02 * h), (um + sg * 0.27 * w, z + 0.14 * h), (um + sg * 0.09 * w, z + 0.11 * h)][::sg], 0.0208, mat)
    elif k % 6 == 4:                                      # a kite, striped
        for i in range(4):
            F.box(n, a + 0.1 * w, b - 0.1 * w, 0.019, 0.0208, c + (d - c) * (0.15 + 0.18 * i), c + (d - c) * (0.26 + 0.18 * i), ('cloth_red', 'canvas', mat, 'jar')[i], 0.001)
        F.tube(n, [(um, 0.0205, c + 0.13 * h), (um + 0.1 * w, 0.0205, c)], 0.004, 'black', 5)
    else:                                                 # a fish
        m_ = 0.24 * min(w, h)
        tri([(um + 1.45 * m_ * math.cos(t * math.pi / 8), (z0 + z1) / 2 + 0.62 * m_ * math.sin(t * math.pi / 8)) for t in range(16)], 0.0205, mat)
        tri([(um - 1.25 * m_, (z0 + z1) / 2), (um - 1.9 * m_, (z0 + z1) / 2 + 0.55 * m_), (um - 1.9 * m_, (z0 + z1) / 2 - 0.55 * m_)], 0.0207, mat)
        F.disc(n, um + 0.9 * m_, 0.0205, (z0 + z1) / 2 + 0.12 * m_, [(0.09 * m_, 0), (0, 0.001)], 'paper', 10)


def hanging(K, n, x, y, top, z, s=1.0):
    """a fern in a basket hung from the ceiling"""
    K.lathe(n, (x, y, z), [(0, 0), (0.05 * s, 0.01), (0.09 * s, 0.07 * s), (0.085 * s, 0.075 * s), (0, 0.06 * s)], 'chestwood', 20)
    for a in (0.3, 2.4, 4.5):
        K.tube(n, [(x + 0.085 * s * math.cos(a), y + 0.085 * s * math.sin(a), z + 0.07 * s), (x, y, min(top, z + 0.4 * s)), (x, y, top)], 0.0025, 'brown', 5)
    bush(K, x, y, z + 0.07 * s, s, stems=16, kind='hang')


def leaf(K, p, az, el, L, w, mat, droop=0.9, tint=None):
    """one leaf: a blade folded along its rib, tapered at both ends, bending down by its weight"""
    m, V, N, UV, F = 6, [], [], [], []
    q, e = np.array(p, float), el
    side = np.array([-math.sin(az), math.cos(az), 0.0])
    for i in range(m + 1):
        t = i / m
        d = np.array([math.cos(az) * math.cos(e), math.sin(az) * math.cos(e), math.sin(e)])
        up = np.cross(d, side) * (1 if np.cross(d, side)[2] >= 0 else -1)
        h = w * 0.5 * math.sin(math.pi * min(1, 0.06 + 0.94 * t ** 0.75)) ** 0.8
        for k in (-1, 0, 1):
            V.append(q + side * h * k + up * abs(k) * h * 0.32)
            nn = up - side * k * 0.3
            N.append(nn / np.linalg.norm(nn))
            UV.append((t, 0.5 + 0.5 * k))
        if i < m:
            j = 3 * i
            F += [[j, j + 1, j + 4, j + 3], [j + 1, j + 2, j + 5, j + 4]]
        q = q + d * L / m
        e -= droop / m
    if np.dot(np.cross(V[1] - V[0], V[4] - V[0]), N[1]) < 0:
        F = [f[::-1] for f in F]
    K.add('garden_leaves', V, F, N, UV, mat, tint if tint is not None else K.rng.uniform(0.25, 0.95))


def bush(K, x, y, z, s, mats=('leaf_green', 'leaf_green2', 'leaf_green2'), stems=13, kind='pothos', spread=1.0):
    """stems arching out of a pot, each with its leaves"""
    r = K.rng
    for i in range(stems):
        az = 2.4 * i + r.uniform(-0.3, 0.3)
        H, O = s * r.uniform(0.22, 0.52) * (1.15 - 0.5 * i / stems), s * spread * r.uniform(0.08, 0.26)
        if kind == 'hang':
            H, O = -s * r.uniform(0.05, 0.42), s * r.uniform(0.10, 0.17)
        pts = []
        for j in range(8):
            t = j / 7
            lift = (H * math.sin(0.5 * math.pi * t) if kind != 'hang' else 0.07 * s * math.sin(math.pi * min(1, t * 2)) + H * t ** 1.6)
            pts.append((x + math.cos(az) * O * (t ** 1.3 if kind != 'hang' else min(1, t * 2.2)), y + math.sin(az) * O * (t ** 1.3 if kind != 'hang' else min(1, t * 2.2)), z + lift))
        K.tube('garden_leaves', pts, [0.0035 * s + 0.001] * 8, 'leaf_green', 5, tint=0.3)
        for j in range(2, 8):
            for sg in ((-1, 1) if j < 7 else (0,)):
                leaf(K, pts[j], az + sg * r.uniform(0.7, 1.4), r.uniform(0.0, 0.7) if kind != 'hang' else r.uniform(-0.6, 0.3), s * r.uniform(0.075, 0.115), s * r.uniform(0.038, 0.056), r.choice(mats),
                     r.uniform(0.6, 1.3))


def blooms(K, x, y, z, s, mat='pink'):
    """a bunch of flowers in a vase: stems, leaves, five-petalled heads"""
    r = K.rng
    for i in range(15):
        az, O, H = 2.4 * i, s * 0.17 * math.sqrt((i + 0.5) / 15), s * (0.34 - 0.16 * (i / 15) ** 2)
        q = (x + O * math.cos(az), y + O * math.sin(az), z + H)
        K.tube('garden_leaves', [(x, y, z - 0.05 * s), (x + 0.4 * O * math.cos(az), y + 0.4 * O * math.sin(az), z + 0.55 * H), q], 0.0028, 'leaf_green', 5, tint=0.5)
        if i % 2 == 0:
            leaf(K, (x + 0.5 * O * math.cos(az), y + 0.5 * O * math.sin(az), z + 0.6 * H), az, 0.6, 0.11 * s, 0.035 * s, 'leaf_green2')
        for ring, (L, el) in enumerate(((0.050, 0.35), (0.036, 0.95))):
            for p in range(6):
                leaf(K, q, 2 * math.pi * p / 6 + 0.5 * ring + i, el + 0.25 * math.cos(2 * math.pi * p / 6 - az) * (i / 15), L * s, 0.036 * s, mat, 0.5, r.uniform(0.35, 0.9))
        K.ball('garden_leaves', (q[0], q[1], q[2] + 0.008), 0.008 * s, 'jar', 8, 6)


def plant(K, n, x, y, z, s=1.0):
    K.lathe(n, (x, y, z), [(0, 0), (0.07 * s, 0), (0.095 * s, 0.15 * s), (0.10 * s, 0.155 * s), (0.10 * s, 0.18 * s), (0.08 * s, 0.18 * s), (0, 0.16 * s)], 'clay', 20)
    bush(K, x, y, z + 0.17 * s, s, stems=15)


def futon(K, n, x0, x1, y0, y1, z, cover):
    """a made bed on the floor: the mattress, a quilt thrown over it with its folds, its turned sheet, a dented pillow"""
    K.box(n, x0, x1, y0, y1, z, z + 0.055, 'cloth_white', 0.022)
    a, W, D, ph = x0 + 0.27 * (x1 - x0), x1 - x0, y1 - y0, K.rng.random() * 6

    def quilt(u, v, lo=a, hi=x1 + 0.03, up=0.0):
        x, t = lo + (hi - lo) * u, 2 * v - 1
        e = max(0.0, abs(t) - 0.86) / 0.14                # (its sides hang down to the floor)
        y = (y0 + y1) / 2 + (D / 2 + 0.02) * max(-1, min(1, t * 1.06))
        puff = 0.016 * abs(math.sin(4 * math.pi * u)) ** 0.5 * abs(math.sin(3 * math.pi * v)) ** 0.5
        wr = 0.008 * math.sin(17 * x + 9 * y + ph) * math.sin(13 * y - 5 * x) + 0.005 * math.sin(31 * y + 3 * x + ph)
        return (x + 0.012 * math.sin(7 * v + ph), y, z + up + (0.088 + puff + wr) * (1 - e ** 1.5) + 0.012)
    K.sheet(n, quilt, 44, 34, cover, 0.6, thick=0.006)
    K.sheet(n, lambda u, v: quilt(u, v, a - 0.02, a + 0.10 * W, 0.009), 8, 34, 'cloth_white', 0.7, thick=0.004)
    px, py = x0 + 0.13 * W, (y0 + y1) / 2

    def pillow(u, v):
        s_, t = 2 * u - 1, 2 * v - 1
        k = (max(0, 1 - abs(s_) ** 3.5) * max(0, 1 - abs(t) ** 3.5)) ** 0.45
        return (px + 0.085 * W * s_ * (1 - 0.06 * t * t), py + 0.34 * D * t * (1 - 0.05 * s_ * s_), z + 0.055 + 0.055 * k - 0.022 * math.exp(-(s_ * s_ * 3 + t * t * 5)) + 0.003 * math.sin(14 * t + ph))
    K.sheet(n, pillow, 22, 26, 'cloth_white', 0.85, thick=0.004)


def top_back(K, x0, x1, y0, y1):
    """the bedroom over the yard"""
    n, z0, z1 = 'room_bed', 5.48, 7.2
    shell(K, n, x0, x1, y0, y1, z0, z1, 'plaster_sg', 'floor', dict(F=[(7.5, 8.3, 6.15, 6.85)], B=[(10.95, 12.0, 5.95, 6.75)], S=[(10.75, 11.1, z0, 6.5)]))
    K.box(n, 8.1, 9.95, 10.9, 12.1, z0, z0 + 0.012, 'tatami', 0.004)
    futon(K, n, 8.45, 9.8, 11.55, 12.2, z0 + 0.012, 'cloth_blue')
    cab(K, n, 7.5, 8.6, y0 + 0.01, y0 + 0.33, z0, 6.30, 'chestwood', 3, 'Y+', 2)
    goods(K, n, 7.55, 8.55, y0 + 0.06, y0 + 0.28, 6.30, 6, 1.3)
    K.box(n, x0 + 0.01, x0 + 0.03, 11.30, 11.95, z0, 6.95, 'wood', 0.004)                              # a tall case of books and boxes by the window
    for zz in (5.50, 5.84, 6.18, 6.52, 6.92):
        K.box(n, x0 + 0.01, x0 + 0.25, 11.30, 11.95, zz, zz + 0.016, 'wood', 0.003)
    for yy in (11.29, 11.94):
        K.box(n, x0 + 0.01, x0 + 0.25, yy, yy + 0.016, z0, 6.95, 'wood', 0.003)
    for q, zz in enumerate((5.516, 5.856, 6.196, 6.536)):
        yy = 11.32
        while yy < 11.72:
            t = K.rng.uniform(0.018, 0.036)
            K.box(n, x0 + 0.06, x0 + 0.22, yy, yy + t, zz, zz + K.rng.uniform(0.19, 0.28), K.rng.choice(('cloth_red', 'cloth_blue', 'orange', 'paper', 'cloth_green', 'brown')), 0.002)
            yy += t + 0.002
        goods(K, n, x0 + 0.06, x0 + 0.22, 11.74, 11.92, zz, 1, 1.5)
    hanging(K, n, 10.02, 12.15, z1, 6.50, 0.85)
    K.bar(n, (8.95, y1 - 0.10, 6.72), (9.55, y1 - 0.10, 6.72), 0.008, 'steel', 8)                         # a rail, its clothes
    for q, m_ in enumerate(('cloth_blue', 'cloth_white', 'mauve')):
        coat_on(Face(K, 'Y-', y1 - 0.06), n, 9.07 + 0.17 * q, 6.69, m_, 0.46, 0.15)
    table(K, n, 9.2, 11.1, 0.5, 0.36, z0, 0.19)
    goods(K, n, 9.0, 9.4, 11.0, 11.2, z0 + 0.19, 3)
    for x, y in ((8.85, 11.1), (9.56, 11.1)):
        K.box(n, x - 0.1, x + 0.1, y - 0.1, y + 0.1, z0 + 0.012, z0 + 0.05, 'orange', 0.016)
    bookcase(K, n, 9.3, 10.1, y0, y0 + 0.17, z0, z0 + 0.9, 4)
    frame_on(Face(K, 'Y+', y0), n, 9.45, 9.9, 6.5, 6.9, 'cloth_green')
    plant(K, n, 10.05, 12.15, z0, 0.75)
    pendant(K, n, (8.95, 11.3), z1, 6.78, 0.13, 'paper')


def mid_front(K, x0, x1, y0, y1):
    """the study behind the lower window on the street"""
    n, z0, z1 = 'room_mid', 3.28, 5.37
    shell(K, n, x0, x1, y0, y1, z0, z1, 'plaster_pk', 'floor', dict(S=[W_LOW], F=[(5.5, 6.1, 3.95, 4.85)], B=[(10.7, 11.1, z0, 4.55)]))
    F = Face(K, 'Y-', y1)
    frame_on(F, n, 5.27, 5.45, 4.36, 4.62, 'sofa')                                            # what the street sees over the sill
    F.box(n, 5.10, 5.46, 0, 0.13, 4.00, 4.02, 'wood', 0.004)
    goods(K, n, 5.12, 5.44, y1 - 0.11, y1 - 0.02, 4.02, 4, 1.2)
    table(K, n, 5.85, y1 - 0.24, 0.95, 0.40, z0, 0.36)
    K.box(n, 5.62, 5.98, y1 - 0.16, y1 - 0.13, z0 + 0.42, z0 + 0.64, 'black', 0.006)
    F.quad(n, 5.635, 5.965, 0.162, z0 + 0.435, z0 + 0.625, 'screen')
    K.box(n, 5.76, 5.84, y1 - 0.18, y1 - 0.10, z0 + 0.36, z0 + 0.42, 'black', 0.004)
    K.box(n, 5.62, 5.95, y1 - 0.36, y1 - 0.26, z0 + 0.36, z0 + 0.372, 'acgrey', 0.003)
    goods(K, n, 6.05, 6.30, y1 - 0.34, y1 - 0.12, z0 + 0.36, 2)
    chair(K, 5.82, y1 - 0.62, z0, 3.1)
    bookcase(K, n, 6.45, 7.15, y1 - 0.20, y1, z0, z0 + 1.35, 5)
    bookcase(K, n, 5.05, 5.95, y0, y0 + 0.17, z0, z0 + 1.1, 4)
    goods(K, n, 5.1, 5.9, y0 + 0.02, y0 + 0.15, z0 + 1.105, 5)
    futon(K, n, 6.1, 7.15, y0 + 0.08, y0 + 0.62, z0 + 0.10, 'cloth_green')
    K.box(n, 6.08, 7.2, y0 + 0.06, y0 + 0.64, z0 + 0.02, z0 + 0.10, 'wood', 0.008)
    K.box(n, 5.3, 6.5, 11.25, 11.8, z0, z0 + 0.008, 'cloth_red', 0.003)
    K.box(n, 5.33, 6.47, 11.28, 11.77, z0 + 0.008, z0 + 0.010, 'cloth_white', 0.001, tint=0.3)
    plant(K, n, 5.06, 12.02, z0, 1.2)
    pendant(K, n, (5.42, 11.25), z1, 4.98, 0.15, 'paper')
    hanging(K, n, 5.02, 10.78, z1, 4.62, 0.9)


def mid_back(K, x0, x1, y0, y1):
    """the little kitchen behind the landing's door"""
    n, z0, z1 = 'room_kitchen', 3.28, 5.37
    shell(K, n, x0, x1, y0, y1, z0, z1, 'plaster_bl', 'tatami', dict(F=[(7.5, 8.3, 4.05, 4.85)], B=[(11.55, 12.2, 3.36, 5.0), (10.85, 11.35, 4.1, 4.8)],
                                                                    S=[(10.7, 11.1, z0, 4.55)]), walls=dict(F='tilew'))
    cab(K, n, 7.45, 9.1, y1 - 0.34, y1 - 0.01, z0, z0 + 0.46, 'cloth_green', 5, 'Y-')
    K.box(n, 7.43, 9.12, y1 - 0.36, y1, z0 + 0.46, z0 + 0.48, 'acgrey', 0.004)
    K.box(n, 7.7, 8.05, y1 - 0.29, y1 - 0.08, z0 + 0.478, z0 + 0.484, 'black', 0.003)
    K.tube(n, [(7.87, y1 - 0.06, z0 + 0.48), (7.87, y1 - 0.06, z0 + 0.64), (7.87, y1 - 0.16, z0 + 0.65), (7.87, y1 - 0.17, z0 + 0.60)], 0.008, 'steel', 8)
    K.box(n, 8.35, 8.72, y1 - 0.30, y1 - 0.06, z0 + 0.48, z0 + 0.52, 'black', 0.006)
    for x in (8.45, 8.62):
        K.lathe(n, (x, y1 - 0.18, z0 + 0.52), [(0.06, 0), (0.06, 0.008), (0.045, 0.008), (0.045, 0)], 'steel', 16)
    K.lathe(n, (8.45, y1 - 0.18, z0 + 0.53), [(0, 0), (0.06, 0), (0.075, 0.03), (0.07, 0.09), (0.03, 0.11), (0, 0.13)], 'cloth_red', 20)
    K.tube(n, [(8.39, y1 - 0.18, z0 + 0.62), (8.39, y1 - 0.18, z0 + 0.71), (8.51, y1 - 0.18, z0 + 0.71), (8.51, y1 - 0.18, z0 + 0.62)], 0.006, 'black', 7)
    cab(K, n, 8.5, 9.9, y1 - 0.2, y1 - 0.01, z0 + 1.15, z0 + 1.62, 'cloth_green', 4, 'Y-')
    for i in range(5):                                        # ladles on their rail
        K.bar(n, (8.5 + 0.1 * i, y1 - 0.03, z0 + 1.0), (8.5 + 0.1 * i, y1 - 0.03, z0 + 0.80 + 0.03 * (i % 2)), 0.005, 'steel', 6)
        K.ball(n, (8.5 + 0.1 * i, y1 - 0.035, z0 + 0.79 + 0.03 * (i % 2)), (0.022, 0.008, 0.026), ('steel', 'wood')[i % 2], 10, 6)
    K.bar(n, (8.42, y1 - 0.025, z0 + 1.0), (8.98, y1 - 0.025, z0 + 1.0), 0.005, 'steel', 6)
    K.box(n, 9.4, 9.78, y1 - 0.36, y1 - 0.02, z0, z0 + 0.98, 'ceramic', 0.018)                # the refrigerator
    K.box(n, 9.4, 9.78, y1 - 0.366, y1 - 0.357, z0 + 0.62, z0 + 0.628, 'black', 0.001)
    K.box(n, 9.43, 9.45, y1 - 0.385, y1 - 0.36, z0 + 0.66, z0 + 0.86, 'steel', 0.004)
    table(K, n, 8.75, 11.15, 0.62, 0.50, z0, 0.36)
    goods(K, n, 8.5, 9.0, 11.0, 11.3, z0 + 0.36, 4, 1.1)
    chair(K, 8.25, 11.15, z0, 1.5)
    chair(K, 9.28, 11.15, z0, -1.6)
    rack(K, n, 7.45, 8.3, y0 + 0.01, y0 + 0.24, z0, z0 + 1.35, 4, 'wood', 6)
    cab(K, n, 8.7, 9.6, y0 + 0.01, y0 + 0.28, z0, z0 + 0.8, 'redwood', 3, 'Y+', 2)
    goods(K, n, 8.75, 9.55, y0 + 0.05, y0 + 0.22, z0 + 0.8, 6)
    F = Face(K, 'Y+', y0)
    F.disc(n, 9.15, 0, z0 + 1.35, [(0.13, 0), (0.13, 0.024), (0.115, 0.028), (0, 0.022)], 'paper', 30)
    F.tube(n, [(9.15, 0.03, z0 + 1.35), (9.19, 0.03, z0 + 1.43)], 0.005, 'black', 5)
    F.tube(n, [(9.15, 0.03, z0 + 1.35), (9.06, 0.03, z0 + 1.37)], 0.005, 'black', 5)
    cab(K, n, x0 + 0.01, x0 + 0.27, 11.22, 11.85, z0, z0 + 0.66, 'redwood', 2, 'X+')                    # the dresser by the window: plates on its racks
    K.box(n, x0 + 0.01, x0 + 0.03, 11.22, 11.85, z0 + 0.66, z0 + 1.55, 'redwood', 0.004)
    for zz in (0.92, 1.18, 1.44):
        K.box(n, x0 + 0.01, x0 + 0.19, 11.22, 11.85, z0 + zz, z0 + zz + 0.016, 'redwood', 0.004, tint=0.9)
    for q in range(10):
        F = Face(K, 'X+', x0 + 0.05)
        F.disc(n, 11.30 + 0.118 * (q % 5), 0.0, z0 + (1.012, 1.272)[q // 5], [(0.050, 0), (0.046, 0.012), (0.026, 0.006), (0, 0.006)], ('ceramic', 'cloth_blue', 'jar', 'ceramic', 'clay')[(q + q // 5) % 5], 20)
    goods(K, n, x0 + 0.05, x0 + 0.2, 11.26, 11.82, z0 + 0.66, 4, 1.3)
    hanging(K, n, 8.05, 11.95, z1, 4.72, 0.8)
    pendant(K, n, (8.75, 11.15), z1, 4.72, 0.15, 'orange')


def hang_lamp(K, n, x, y, top, z, r, mat='paperlamp'):
    """a small round paper lamp on its cord"""
    K.ball(n, (x, y, z), (r, r, r * 1.05), mat, 28, 18, tint=0.6)
    K.bar(n, (x, y, z + r * 0.9), (x, y, top), 0.0035, 'black', 6)
    K.lathe(n, (x, y, z - r * 1.06), [(r * 0.25, 0), (r * 0.25, 0.012)], 'darkwood', 14)


def coat_on(F, n, u, z, mat, h=0.62, w=0.36):
    """a coat on its hook"""
    def fn(p, q):
        f = 0.018 * math.sin(5.2 * math.pi * p) * (0.3 + q)
        half = w * (0.32 + 0.68 * min(1, (q * 5) ** 0.7)) * (1 + 0.12 * q)
        return F.p(u + half * (p - 0.5), 0.05 + 0.04 * math.sin(math.pi * p) ** 0.6 + f, z - h * q)
    F.K.sheet(n, fn, 28, 12, mat, 0.6, thick=0.005)
    for s_ in (-1, 1):                                    # its sleeves, its collar
        F.tube(n, [(u + s_ * w * 0.36, 0.07, z - h * 0.13), (u + s_ * w * 0.50, 0.09, z - h * 0.34), (u + s_ * w * 0.52, 0.08, z - h * 0.66)],
               [w * 0.10, w * 0.115, w * 0.09], mat, 10, tint=0.45)
        F.tube(n, [(u, 0.06, z), (u + s_ * w * 0.10, 0.10, z - h * 0.07), (u + s_ * w * 0.03, 0.115, z - h * 0.24)], [w * 0.03, w * 0.05, w * 0.015], mat, 8, tint=0.9)
    F.tube(n, [(u, 0.0, z + 0.02), (u, 0.05, z + 0.0), (u, 0.055, z + 0.03)], 0.007, 'steel', 7)


def hall(K, x0, x1, y0, y1, z0):
    """the entrance hall behind the frosted panes: its tiled floor, a step, shoes, umbrellas, coats; an open way to the back"""
    n, z1 = 'room_hall', 3.1
    shell(K, n, x0, x1, y0, y1, z0, z1, 'plaster_hl', 'tilefloor', dict(S=[(10.73, 12.06, z0, 2.515)], B=[(11.30, 12.05, z0, 2.25)]), ceil='plaster_hl')
    for p, q in ((10.73, 10.80), (11.98, 12.06)):
        K.box(n, 4.72, x0 + 0.0, p, q, z0, 2.515, 'frame', 0.003)
    for i in range(7):
        K.box(n, 5.42, x1 + 0.07, y0 + i * (y1 - y0) / 7 + 0.001, y0 + (i + 1) * (y1 - y0) / 7 - 0.001, z0, z0 + 0.12, 'floor', 0.004)
    K.box(n, 5.40, 5.43, y0, y1, z0, z0 + 0.13, 'wood', 0.005)
    for r in ((11.24, 11.30, z0, 2.31), (12.05, 12.11, z0, 2.31), (11.24, 12.11, 2.25, 2.31)):       # the way's frame, its short curtain
        K.box(n, x1 - 0.02, x1 + 0.08, r[0], r[1], r[2], r[3], 'darkwood', 0.006)
    K.bar(n, (x1 - 0.04, 11.26, 2.2), (x1 - 0.04, 12.09, 2.2), 0.012, 'wood', 8)
    for k in range(3):
        K.sheet(n, lambda u, v, k=k: (x1 - 0.04 + 0.012 * math.sin(9 * u + k) * (0.3 + v), 11.31 + 0.25 * k + 0.235 * u, 2.2 - 0.46 * v), 16, 5, 'cloth_blue', 0.6, thick=0.004)
    cab(K, n, 4.98, 6.05, y0 + 0.01, y0 + 0.36, z0 + 0.0, 1.22, 'chestwood', 3, 'Y+', 2)                 # the shoe cupboard, a vase, a bowl for keys
    K.lathe(n, (5.25, y0 + 0.18, 1.22), [(0, 0), (0.05, 0), (0.085, 0.10), (0.04, 0.2), (0.05, 0.24), (0, 0.22)], 'cloth_blue', 24)
    blooms(K, 5.25, y0 + 0.18, 1.44, 1.0)
    goods(K, n, 5.5, 6.0, y0 + 0.08, y0 + 0.28, 1.22, 3, 1.4)
    Face(K, 'Y+', y0).box(n, 5.40, 5.92, 0, 0.025, 1.62, 2.32, 'wood', 0.008)
    Face(K, 'Y+', y0).box(n, 5.44, 5.88, 0.022, 0.028, 1.66, 2.28, 'steel', 0.002, tint=1.0)
    F = Face(K, 'Y-', y1)
    F.box(n, 4.98, 6.06, 0, 0.022, 1.92, 2.02, 'wood', 0.006)
    for u, m, h in ((5.18, 'canvas', 0.9), (5.55, 'cloth_green', 0.95), (5.88, 'cloth_blue', 0.7)):
        coat_on(F, n, u, 1.94, m, h, 0.34)
    K.box(n, 5.46, 6.06, y1 - 0.36, y1 - 0.02, z0 + 0.50, z0 + 0.55, 'wood', 0.008)                   # a bench, slippers, shoes
    for x in (5.50, 5.98):
        K.box(n, x, x + 0.04, y1 - 0.34, y1 - 0.04, z0 + 0.12, z0 + 0.50, 'wood', 0.004)
    for i in range(3):
        for k in range(2):
            K.ball(n, (5.06 + 0.0 * i, 11.0 + 0.24 * i + 0.09 * k, z0 + 0.035), (0.11, 0.038, 0.035), ('brown', 'black', 'cloth_red')[i], 12, 8)
            K.ball(n, (5.56 + 0.19 * i, y1 - 0.16 - 0.10 * k, z0 + 0.58), (0.036, 0.09, 0.03), ('orange', 'cloth_green', 'mauve')[i], 12, 8)
    K.lathe(n, (4.98, 12.2, z0), [(0, 0), (0.11, 0), (0.12, 0.42), (0.11, 0.42), (0.10, 0.02), (0, 0.02)], 'cloth_blue', 22)
    for i, m in enumerate(('cloth_red', 'leaf_corg', 'jar')):
        K.tube(n, [(4.96 + 0.03 * i, 12.2, z0 + 0.03), (4.98 + 0.05 * i, 12.18, z0 + 0.3), (5.0 + 0.06 * i, 12.16, z0 + 0.82)], [0.012, 0.035, 0.014], m, 10)
        K.tube(n, [(5.0 + 0.06 * i, 12.16, z0 + 0.82), (5.0 + 0.06 * i, 12.16, z0 + 0.93), (5.04 + 0.06 * i, 12.14, z0 + 0.93), (5.04 + 0.06 * i, 12.14, z0 + 0.89)], 0.009, 'wood', 7)
    frame_on(Face(K, 'X-', x1), n, 10.72, 11.10, 1.5, 2.0, 'cloth_green')
    hang_lamp(K, n, 5.16, 11.84, z1, 2.43, 0.085, 'lamp_soft')                                              # a small paper lamp, seen through the pane over the door
    K.lathe(n, (5.35, 11.05, 2.96), [(0, 0), (0.10, 0.01), (0.17, 0.05), (0.19, 0.10)], 'shade', 30)
    K.lathe(n, (5.35, 11.05, 3.05), [(0.19, 0), (0.205, 0), (0.205, 0.045), (0.19, 0.05)], 'darkwood', 30)


def laundry(K, x0, x1, y0, y1, z0):
    """the ground floor behind the hall: the stair going up, the washing machine, a workbench"""
    n, z1 = 'room_laundry', 3.1
    shell(K, n, x0, x1, y0, y1, z0, z1, 'plaster_in', 'floor', dict(S=[(11.30, 12.05, z0, 2.25)], F=[(6.4, 6.9, 1.55, 2.05)]))
    for i in range(12):
        xa = 6.7 + i * 0.20
        K.box(n, xa - 0.02, xa + 0.22, y0 + 0.03, y0 + 0.74, z0 + (i + 1) * 0.225 - 0.035, z0 + (i + 1) * 0.225, 'wood', 0.006)
        K.box(n, xa, xa + 0.018, y0 + 0.03, y0 + 0.74, z0 + i * 0.225, z0 + (i + 1) * 0.225 - 0.03, 'chestwood', 0.002)
        if i % 2 == 0:
            K.box(n, xa + 0.08, xa + 0.11, y0 + 0.72, y0 + 0.75, z0 + (i + 1) * 0.225, min(z1, z0 + (i + 1) * 0.225 + 0.8), 'darkwood', 0.004)
    for y in (y0 + 0.01, y0 + 0.74):
        K.prism(n, [(6.66, z0), (6.9, z0), (9.1, z0 + 2.48), (9.1, z0 + 2.74), (6.66, z0 + 0.18)], 1, y, y + 0.025, 'wood', 0.5)
    K.bar(n, (6.78, y0 + 0.735, z0 + 1.02), (8.3, y0 + 0.735, min(z1, z0 + 2.78)), 0.02, 'darkwood', 8)
    K.box(n, 7.2, 7.8, y1 - 0.62, y1 - 0.03, z0, z0 + 0.88, 'ceramic', 0.02)                            # the machine
    F = Face(K, 'Y-', y1 - 0.62)
    F.disc(n, 7.5, 0.0, z0 + 0.42, [(0.21, 0), (0.21, 0.02), (0.17, 0.035), (0.165, 0.015), (0, 0.015)], 'steel', 32)
    F.disc(n, 7.5, 0.016, z0 + 0.42, [(0.16, 0), (0.10, 0.012), (0, 0.016)], 'glass_solar', 28)
    F.box(n, 7.24, 7.5, 0, 0.008, z0 + 0.74, z0 + 0.83, 'acgrey', 0.003)
    F.disc(n, 7.66, 0, z0 + 0.785, [(0.035, 0), (0.03, 0.025), (0, 0.025)], 'acgrey', 20)
    K.box(n, 7.25, 7.72, y1 - 0.5, y1 - 0.12, z0 + 0.88, z0 + 1.08, 'wood', 0.02)
    for j, m in enumerate(('cloth_white', 'cloth_red', 'cloth_blue')):
        K.ball(n, (7.35 + 0.13 * j, y1 - 0.3, z0 + 1.1), (0.11, 0.14, 0.07), m, 14, 8, noise=0.10)
    table(K, n, 8.9, y1 - 0.32, 1.3, 0.52, z0, 0.85)                                                 # the bench, its vice, its tools on a board
    goods(K, n, 8.3, 9.5, y1 - 0.42, y1 - 0.14, z0 + 0.85, 6, 1.7)
    F = Face(K, 'Y-', y1)
    F.box(n, 9.25, 10.1, 0, 0.02, 1.45, 2.15, 'chestwood', 0.004)
    for i in range(5):
        F.box(n, 9.34 + 0.16 * i, 9.37 + 0.16 * i, 0.02, 0.045, 1.60, 1.84, 'wood', 0.005)
        F.box(n, 9.31 + 0.16 * i, 9.40 + 0.16 * i, 0.02, 0.05, 1.84, 1.90 + 0.05 * (i % 2), 'steel', 0.005)
    rack(K, n, 9.25, 10.2, y0 + 0.02, y0 + 0.38, z0, 2.1, 4, 'oldwood', 5, 2.0)
    K.bar(n, (7.2, 11.9, 2.35), (8.6, 11.9, 2.35), 0.01, 'steel', 7)
    for i, m in enumerate(('cloth_white', 'orange', 'cloth_green')):
        K.sheet(n, lambda u, v, i=i: (7.3 + 0.42 * i + 0.34 * u, 11.9 + 0.02 * math.sin(8 * u + i) * (0.3 + v), 2.35 - 0.42 * v), 18, 5, m, 0.6, thick=0.004)
    pendant(K, n, (8.9, 11.5), z1, 2.45, 0.17, 'cloth_green')


def hut_room(K):
    """the roof's hut: the garden's tools on their shelves, pots, a workbench under the window"""
    n, x0, x1, y0, y1, z0, z1 = 'room_hut', 8.685, 10.235, 9.065, 10.355, DECK, 7.36
    shell(K, n, x0, x1, y0, y1, z0, z1, 'chestwood', 'oldwood', dict(S=[(9.42, 9.86, z0, 7.24)], N=[(9.3, 9.75, 6.85, 7.15)]), ceil='wood')
    table(K, n, 9.5, y0 + 0.15, 1.1, 0.26, z0, 0.36)
    for i in range(5):
        K.lathe(n, (9.05 + 0.21 * i, y0 + 0.14, z0 + 0.36), [(0, 0), (0.035, 0), (0.05, 0.07), (0.055, 0.07), (0.055, 0.09), (0, 0.08)], 'clay', 16)
        if i % 2 == 0:
            bush(K, 9.05 + 0.21 * i, y0 + 0.14, z0 + 0.44, 0.34, stems=8)
    rack(K, n, 8.95, 10.1, y1 - 0.24, y1 - 0.01, z0, 7.2, 4, 'wood', 7, 1.1)
    for i in range(3):
        K.bar(n, (10.2, 9.3 + 0.13 * i, z0 + 0.02), (10.215, 9.3 + 0.13 * i, z0 + 0.72), 0.008, 'wood', 7)
        K.box(n, 10.185, 10.215, 9.26 + 0.13 * i, 9.34 + 0.13 * i, z0 + 0.66, z0 + 0.76, 'steel', 0.004)
    K.lathe(n, (9.9, 9.75, z0), [(0, 0), (0.07, 0), (0.07, 0.14), (0.05, 0.16), (0, 0.16)], 'cloth_green', 18)
    K.tube(n, [(9.83, 9.75, z0 + 0.04), (9.74, 9.75, z0 + 0.12), (9.70, 9.75, z0 + 0.18)], 0.010, 'cloth_green', 7)
    K.tube(n, [(9.96, 9.75, z0 + 0.02), (10.02, 9.75, z0 + 0.10), (9.94, 9.75, z0 + 0.17)], 0.007, 'cloth_green', 7)
    K.ball(n, (9.3, 9.8, z0 + 0.10), (0.15, 0.12, 0.10), 'canvas', 16, 9, noise=0.05)
    K.box(n, 8.95, 9.35, 9.85, 9.875, z0, z0 + 0.02, 'darkwood', 0.003)                             # the trapdoor of the stair, its ring and handrail
    K.box(n, 8.95, 9.35, 9.45, 9.85, z0, z0 + 0.018, 'chestwood', 0.005)
    for x in (9.02, 9.15, 9.28):
        K.box(n, x - 0.02, x + 0.02, 9.46, 9.84, z0 + 0.016, z0 + 0.026, 'darkwood', 0.003)
    K.tube(n, [(9.12 + 0.03 * math.cos(a), 9.50 + 0.03 * math.sin(a), z0 + 0.030) for a in [i * math.pi / 6 for i in range(13)]], 0.004, 'steel', 6)
    K.tube(n, [(8.92, 9.45, z0), (8.92, 9.45, z0 + 0.42), (8.92, 9.85, z0 + 0.42), (8.92, 9.85, z0)], 0.009, 'steel', 8)
    pendant(K, n, (9.35, 9.62), z1, 7.16, 0.08, 'black')


def yard(K):
    """the back: a folded steel stair to the narrow house's first floor, the tower's balcony with its washing, meters,
    pipes, bottles, a bicycle rack's worth of small things"""
    n = 'stair'
    FB, FC = Face(K, 'X+', XB), Face(K, 'X+', XBC)
    la, lb = (11.60, 12.12), (11.06, 11.58)              # the two lanes
    y_hi, y_lo, run = 11.4, 9.2, 2.2

    def flight(lane, ys, ye, z0, z1, m=9):
        s = 1 if ye > ys else -1
        dz, dy = (z1 - z0) / m, abs(ye - ys) / m
        for i in range(m):
            a = ys + s * i * dy
            z = z0 + (i + 1) * dz
            K.box(n, lane[0] + 0.03, lane[1] - 0.03, a, a + s * (dy + 0.02), z - 0.022, z, 'steel', 0.004)
            for k in range(3):
                K.box(n, lane[0] + 0.05, lane[1] - 0.05, a + s * (0.04 + k * 0.07), a + s * (0.05 + k * 0.07), z, z + 0.003, 'rust',
                      0.001)
        for x in lane:
            sx = 0.012
            K.prism(n, [(ys, z0 - 0.02), (ye, z1 - 0.10), (ye, z1 + 0.06), (ys, z0 + 0.14)], 0, x - sx, x + sx, 'trim', 0.5)
        for x in lane:
            P = [(x, ys, z0 + 0.95), (x, ye, z1 + 0.9)]
            K.tube(n, P, 0.017, 'rail_b', 8)
            K.tube(n, [(x, ys, z0 + 0.52), (x, ye, z1 + 0.48)], 0.009, 'rail_b', 6)
            for i in range(0, m + 1, 2):
                u = i / m
                y = ys + (ye - ys) * u
                z = z0 + (z1 - z0) * u
                K.bar(n, (x, y, z), (x, y, z + 0.92), 0.011, 'rail_b', 7)

    def landing(x0, x1, y0, y1, z, sides):
        K.box(n, x0, x1, y0, y1, z - 0.03, z, 'steel', 0.005)
        for x in (x0 + 0.01, x1 - 0.01):
            K.box(n, x - 0.012, x + 0.012, y0, y1, z - 0.13, z - 0.03, 'trim', 0.004)
        for y in (y0 + 0.01, y1 - 0.01):
            K.box(n, x0, x1, y - 0.012, y + 0.012, z - 0.13, z - 0.03, 'trim', 0.004)
        for (xa, ya, xb, yb) in sides:
            A, B = Vector((xa, ya, z)), Vector((xb, yb, z))
            K.bar(n, A + Vector((0, 0, 0.95)), B + Vector((0, 0, 0.95)), 0.017, 'rail_b', 8)
            K.bar(n, A + Vector((0, 0, 0.12)), B + Vector((0, 0, 0.12)), 0.009, 'rail_b', 6)
            m = max(2, int((B - A).length / 0.13))
            for i in range(m + 1):
                p = A.lerp(B, i / m)
                K.bar(n, p, p + Vector((0, 0, 0.95)), 0.011 if i % m == 0 else 0.006, 'rail_b', 6)
    zm, zt = 1.725, 3.30
    flight(la, y_hi, y_lo, G, zm)
    landing(lb[0], la[1], 8.5, y_lo, zm, [(lb[0], 8.5, la[1], 8.5), (la[1], 8.5, la[1], y_lo), (lb[0], 8.5, lb[0], y_lo)])
    flight(lb, y_lo, y_hi, zm, zt)
    landing(XBC + 0.04, la[1], y_hi, 12.42, zt, [(XBC + 0.04, 12.42, la[1], 12.42), (la[1], y_hi, la[1], 12.42),
                                                 (la[0], y_hi, la[1], y_hi), (XBC + 0.06, y_hi, lb[0], y_hi)])
    for x, y, z in ((la[1], 8.5, zm), (lb[0], 8.5, zm), (la[1], 12.42, zt), (lb[0] - 0.02, 12.42, zt), (la[1], y_hi, zt)):
        K.box(n, x - 0.035, x + 0.035, y - 0.035, y + 0.035, G, z - 0.1, 'trim', 0.006)
        K.box(n, x - 0.08, x + 0.08, y - 0.08, y + 0.08, G, G + 0.015, 'steel', 0.004)
    for a, b in (((la[1], 8.5, 0.3), (lb[0], 8.5, zm - 0.15)), ((lb[0], 8.5, 0.3), (la[1], 8.5, zm - 0.15)),
                 ((la[1], 12.42, 0.4), (lb[0] - 0.02, 12.42, 2.9)), ((lb[0] - 0.02, 12.42, 0.4), (la[1], 12.42, 2.9)),
                 ((la[1], y_hi, 1.9), (la[1], 12.42, 3.15)), ((la[1], 12.42, 1.9), (la[1], y_hi, 3.15))):
        K.bar(n, a, b, 0.010, 'steel', 6)
    for (x, y_, z) in ((la[1], 8.5, zm), (lb[0], 8.5, zm), (la[1], y_lo, zm), (lb[0], y_lo, zm), (la[1], 12.42, zt), (la[1], y_hi, zt), (la[0], y_hi, zt), (XBC + 0.05, 12.42, zt)):
        for h_ in (0.0, 0.12, 0.95):                          # rusted collars where the rails meet the posts
            K.lathe(n, (x, y_, z + h_ - 0.02), [(0.014, 0), (0.021, 0.004), (0.021, 0.034), (0.014, 0.04)], 'rust', 10)
    # the tower's back: the glazed door, its balcony, the washing
    b0, b1, bz0, bz1 = 8.62, 9.75, ZL + 0.02, 5.72
    window(FB, b0, b1, bz0, bz1, recess=0.05, frame='alu', sill=False, fw=0.03)
    curtain(K, 'curtains', XB - 0.18, b0, b0 + 0.4, bz0, bz1, 'curtain', 'y', 7)
    curtain(K, 'curtains', XB - 0.18, b1 - 0.22, b1, bz0, bz1, 'curtain', 'y', 5)
    window(FB, 9.98, 10.30, 5.1, 5.6, recess=0.05, sashes=1, frame='alu', glass='frost', hood=True)
    louvre(FB, 8.5, 9.0, 2.35, 2.85)
    x1 = XB + 0.5
    n = 'balcony_back'
    K.box(n, XB, x1, 8.38, 9.95, ZS, ZL, 'concrete_d', 0.01)
    K.box(n, XB, x1 + 0.012, 8.368, 9.962, ZL - 0.02, ZL + 0.004, 'trim', 0.004)
    zr = ZL + 0.5
    for p, q in (((XB + 0.02, 8.40), (x1 - 0.02, 8.40)), ((x1 - 0.02, 8.40), (x1 - 0.02, 9.93)), ((x1 - 0.02, 9.93), (XB + 0.02, 9.93))):
        A, B = Vector((*p, ZL)), Vector((*q, ZL))
        for z, r in ((0.5, 0.013), (0.44, 0.006), (0.05, 0.006)):
            K.bar(n, A + Vector((0, 0, z)), B + Vector((0, 0, z)), r, 'rail_b', 8)
        m = max(2, round((B - A).length / 0.075))
        for i in range(m + 1):
            v = A.lerp(B, i / m)
            K.box(n, v.x - 0.006, v.x + 0.006, v.y - 0.006, v.y + 0.006, ZL, zr, 'rail_b', 0.002)
    for y in (8.46, 9.86):
        K.tube(n, [(XB + 0.02, y, ZL + 1.06), (XB + 0.40, y, ZL + 1.06), (XB + 0.42, y, ZL + 1.10)], 0.009, 'steel', 6)
    for x in (XB + 0.22, XB + 0.38):
        K.bar(n, (x, 8.44, ZL + 1.075), (x, 9.88, ZL + 1.075), 0.008, 'alu', 8)
    y = 8.52
    for i, (w, h, m) in enumerate(((0.26, 0.42, 'cloth_white'), (0.2, 0.34, 'cloth_blue'), (0.3, 0.5, 'orange'), (0.18, 0.3, 'cloth_white'),
                                   (0.22, 0.4, 'cloth_red'))):
        x = XB + (0.38 if i % 2 else 0.22)

        def cloth(u, v, y=y, w=w, h=h, x=x, i=i):
            return (x + (0.020 * math.sin(9 * u + i) + 0.010 * math.sin(21 * u + 2 * i)) * (0.25 + 0.75 * v) + 0.006 * math.sin(4 * v + i), y + w * u, ZL + 1.083 - h * v
                    - 0.022 * math.sin(math.pi * u) * (0.3 + v) - 0.008 * math.sin(7 * u + i) * v)
        K.sheet(n, cloth, 34, 10, m, 0.6, thick=0.004)
        for u in (0.12, 0.88):
            K.box(n, x - 0.008, x + 0.008, y + w * u - 0.005, y + w * u + 0.005, ZL + 1.06, ZL + 1.10, 'pink', 0.002)
        y += w + 0.03
    ac_unit(FB, 9.45, ZL + 0.03, w=0.4, h=0.28, d=0.17, n='ac')
    # pipes, meters and bottles under the stair
    pipe(FB, 'pipes', [(10.38, 0.06, ZR - 0.1), (10.38, 0.06, G)], 0.034)
    pipe(FB, 'pipes', [(8.4, 0.05, 6.0), (8.4, 0.05, G)], 0.022, 'rust')
    pipe(FB, 'pipes', [(10.14, 0.05, 5.05), (10.14, 0.05, 4.0), (10.38, 0.05, 3.85)], 0.016)
    meters(FB, 9.75, 1.5)
    gas(K, XB + 0.2, 8.62)
    gas(K, XB + 0.2, 8.92)
    FB.box('fittings', 10.05, 10.25, 0.018, 0.1, 2.3, 2.62, 'acwhite', 0.01)
    FB.tube('pipes', [(10.15, 0.05, 2.62), (10.15, 0.05, 4.0)], 0.01, 'black', 6)
    pipe(FC, 'pipes', [(10.62, 0.06, 7.2), (10.62, 0.06, G)], 0.03)
    crate(K, 11.3, 12.2, G, 'oldwood', 0.2)
    crate(K, 11.3, 12.2, G + 0.26, 'darkwood', 0.1)
    lamp_wall(FB, 9.25, 1.7)
    for y_ in (9.2,):                                        # a lamp under the balcony's slab
        K.lathe('fittings', (XB + 0.3, y_, ZS - 0.075), [(0, 0), (0.05, 0.006), (0.062, 0.03), (0.062, 0.05)], 'bulb', 18)
        K.lathe('fittings', (XB + 0.3, y_, ZS - 0.028), [(0.07, 0), (0.07, 0.03)], 'black', 18)
    # an old broom, buckets
    K.lathe('yard', (10.75, 11.05, G), [(0, 0), (0.1, 0), (0.13, 0.24), (0.137, 0.24), (0.137, 0.255), (0.12, 0.255), (0.09, 0.02),
                                        (0, 0.02)], 'cloth_blue', 20)
    K.bar('yard', (10.62, 10.9, G + 0.02), (10.45, 10.86, G + 1.3), 0.011, 'wood', 7)




def lamps(coll):
    """the rooms' light (not in the glb: it carries the lit panes and lamps as emission)"""
    def pt(name, at, power, col, r=0.06):
        l = bpy.data.lights.new('tower_' + name, 'POINT')
        l.energy, l.color, l.shadow_soft_size = power, col, r
        o = bpy.data.objects.new('tower_' + name, l)
        o.location = at
        o.visible_glossy = name != 'l_door'
        o.visible_transmission = o.visible_camera = False     # (one sees the lamps, not the points that stand for them)
        coll.objects.link(o)
    warm = (1.0, 0.70, 0.40)
    pt('l_living', (5.45, 9.60, ROOM_Z - 0.42), 14.5, (1.0, 0.82, 0.52), 0.1)
    pt('l_living2', (6.9, 9.4, ROOM_Z - 0.3), 14, warm, 0.1)
    pt('l_wall', (5.45, 8.85, 5.75), 0.6, (1.0, 0.78, 0.48), 0.08)
    pt('l_back', (9.25, 9.28, ZL + 0.86), 26, (1.0, 0.82, 0.60))
    pt('l_top', (5.42, 12.0, 6.72), 4.2, (1.0, 0.76, 0.42))
    l = bpy.data.lights.new('tower_l_cove', 'AREA')        # the loggia's cove: a thin strip lighting the ceiling by the glass
    l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', 0.02, 1.3, 0.8, (1.0, 0.72, 0.26)
    o = bpy.data.objects.new('tower_l_cove', l)
    o.location, o.rotation_euler = (GX - 0.035, 9.13, ZC - 0.045), (math.pi, 0, 0)
    o.visible_camera = o.visible_glossy = False
    coll.objects.link(o)
    pt('l_top3', (5.80, 11.92, 6.16), 8.0, (1.0, 0.74, 0.44), 0.06)
    pt('l_top4', (5.20, 11.95, 7.02), 2.6, (1.0, 0.72, 0.34), 0.08)
    pt('l_top5', (4.96, 11.45, 6.42), 1.3, (1.0, 0.74, 0.46), 0.08)
    pt('l_top2', (5.10, 11.45, 6.45), 2.6, (1.0, 0.72, 0.42), 0.08)
    pt('l_low', (5.45, 9.15, 5.0), 3.2, (1.0, 0.74, 0.48), 0.10)
    a = bpy.data.lights.new('tower_l_step', 'AREA')        # what the door's panes throw on the step and the pavement
    a.shape, a.size, a.size_y, a.energy, a.color = 'RECTANGLE', 0.10, 1.1, 24.0, (1.0, 0.84, 0.66)
    a.spread = math.radians(55)
    ob = bpy.data.objects.new('tower_l_step', a)
    ob.location = (XR - 0.16, 11.42, 2.05)
    ob.rotation_euler = Vector((-0.12, -0.05, -1.0)).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = ob.visible_glossy = False
    coll.objects.link(ob)
    pt('l_bay', (XB + 0.55, 9.2, 4.15), 9, (1.0, 0.76, 0.5), 0.06)
    pt('l_hall', (5.35, 11.05, 2.86), 125, (1.0, 0.80, 0.53), 0.10)
    pt('l_laundry', (8.9, 11.5, 2.3), 45, (1.0, 0.82, 0.62), 0.10)
    pt('l_mid', (5.42, 11.25, 4.86), 15, (1.0, 0.82, 0.58), 0.10)
    pt('l_mid2', (4.98, 11.30, 4.05), 2.2, (1.0, 0.62, 0.40), 0.08)
    pt('l_midback', (8.75, 11.15, 4.60), 13, (1.0, 0.84, 0.64), 0.10)
    pt('l_bed', (8.95, 11.3, 6.66), 26, (1.0, 0.80, 0.56), 0.10)
    pt('l_living3', (5.60, 8.72, 5.28), 0.0, (1.0, 0.72, 0.42), 0.05)
    pt('l_bath', (6.42, 8.80, 5.72), 0.0, (1.0, 0.9, 0.78), 0.06)
    pt('l_shed', (9.35, 9.62, 7.08), 15, (1.0, 0.82, 0.58), 0.05)
    pt('l_hut', (8.45, 9.32, 7.0), 7.0, warm, 0.04)
    pt('l_stair', (XBC + 0.2, 11.45, 4.65), 11, warm, 0.05)
    pt('l_sign', (8.25, DN - 0.30, 3.52), 12, warm, 0.04)
    pt('l_far', (7.35, DF + 0.16, 2.18), 9, warm, 0.05)
    for k, (x, y, z, e) in enumerate(((5.8, DF + 0.20, 6.15, 2.6), (7.9, DF + 0.20, 6.15, 0.4), (5.8, DF + 0.20, 4.0, 3.0), (7.98, DN - 0.22, 4.95, 4.0),
                                      (XB + 0.25, 9.2, 4.62, 4.0), (XBC + 0.22, 11.5, 5.95, 3.0), (8.35, 9.5, 6.9, 1.2))):
        if e > 1:
            pt('l_win%d' % k, (x, y, z), e, (1.0, 0.68, 0.38), 0.12)      # the lit panes' warmth on the boards round them
    pt('l_under', (XB + 0.18, 9.25, 1.55), 9, warm, 0.05)
    pt('l_yard', (XBC + 0.25, 11.2, 1.8), 12, warm, 0.05)
    pt('l_side', (D_YARD[0] - 0.22, DN - 0.2, 1.85), 13, warm, 0.05)
    for k, (x, y, z) in enumerate(((5.9, 9.85, 7.0), (6.9, 9.7, 6.95), (7.9, 9.5, 7.05), (5.75, 9.60, 6.80))):
        pt('l_string%d' % k, (x, y, z), 5.0 if k < 3 else 2.4, (1.0, 0.66, 0.34), 0.05)
    pt('l_parasol', (xcol(1181.2, 9.85), 9.8, hrow(56, 9.8)), 0.0, warm, 0.03)


def build(collection):
    K = Mesher(collection)
    tower_shell(K)
    end_wall_things(K)
    loggia(K)
    rooms_tower(K)
    garden(K)
    house(K)
    entrance(K)
    rooms_house(K)
    yard(K)
    obs = K.flush()
    lamps(collection)
    return obs


# =====================================================================================================================
# the glb: plain materials a web page can show: each vertex its colour (its board's tone, the streaks, the dirt), a small
# tiling grain made here for each kind of surface
def _tile(kind):
    im = bpy.data.images.get('tower_grain_' + kind)
    if im:
        return im
    n = 128
    rng = np.random.default_rng(5)
    f = np.fft.fftfreq(n) * n
    fx, fy = np.meshgrid(f, f)
    a, b = {'wood': (3.0, 22.0), 'metal': (4.0, 16.0), 'fabric': (30.0, 30.0)}.get(kind, (14.0, 14.0))
    amp = np.exp(-((fx / a) ** 2 + (fy / b) ** 2) / 2) * (np.hypot(fx, fy) > 0.5)
    t = np.real(np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * amp))
    t = np.clip(0.86 + t / t.std() * {'wood': 0.09, 'metal': 0.035, 'fabric': 0.08}.get(kind, 0.07), 0, 1)
    im = bpy.data.images.new('tower_grain_' + kind, n, n)
    im.pixels.foreach_set(np.dstack([t, t, t, np.ones_like(t)]).astype(np.float32).ravel())
    im.pack()
    return im


def _plain(key):
    name = 'tower_x_' + key
    m = bpy.data.materials.get(name)
    if m:
        return m
    col, rough, metal, kind, o = MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value, bs.inputs['Metallic'].default_value = rough, metal
    if kind == 'glass':
        bs.inputs['Base Color'].default_value = (*hexc(col), 1)
        bs.inputs['Alpha'].default_value = 0.65 if o.get('dark') else 0.12
        return m
    if kind == 'frosted':
        bs.inputs['Base Color'].default_value = (*hexc(col), 1)
        bs.inputs['Alpha'].default_value = 0.55
        return m
    va = _node(nt, 'ShaderNodeVertexColor', layer_name='Color').outputs['Color']
    if kind in ('lit', 'cloth_lit'):
        bs.inputs['Base Color'].default_value = (*hexc(col), 1)
        bs.inputs['Emission Color'].default_value = (*hexc(o.get('emit', 'eaa874')), 1)
        bs.inputs['Emission Strength'].default_value = o['power']
        return m
    if kind in ('wood', 'metal', 'fabric', 'plaster'):
        uv = _node(nt, 'ShaderNodeUVMap', uv_map='UVMap')
        mp = _node(nt, 'ShaderNodeMapping')
        k = {'wood': (1.2, 5.0, 1), 'metal': (1.5, 5.0, 1), 'fabric': (9.0, 9.0, 1)}.get(kind, (2.5, 2.5, 1))
        mp.inputs['Scale'].default_value = k
        tx = _node(nt, 'ShaderNodeTexImage', image=_tile(kind))
        nt.links.new(uv.outputs[0], mp.inputs[0])
        nt.links.new(mp.outputs[0], tx.inputs[0])
        va = _mix(nt, 1.0, va, tx.outputs[0], 'MULTIPLY')
    nt.links.new(va, bs.inputs['Base Color'])
    return m


def export(coll, path):
    tmp = bpy.data.collections.new('tower_export')
    bpy.context.scene.collection.children.link(tmp)
    for ob in [o for o in coll.objects if o.type == 'MESH' and 'stains' not in o.name]:
        me = ob.data.copy()
        nv = len(me.vertices)
        co = np.zeros(nv * 3)
        me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        t = np.zeros(nv)
        me.attributes['tint'].data.foreach_get('value', t)
        keys = [m.name[len('tower_'):] for m in me.materials]
        mi = np.zeros(len(me.polygons), int)
        me.polygons.foreach_get('material_index', mi)
        vm = np.zeros(nv, int)
        for p in me.polygons:
            vm[list(p.vertices)] = mi[p.index]
        base = np.array([hexc(MATS[k][0]) for k in keys])[vm]
        leaf = np.array([MATS[k][3] == 'leaf' for k in keys])[vm]
        gain = np.where(leaf, 0.40 + 1.2 * t, 0.72 + 0.62 * t)
        gain *= 1 + 0.10 * np.sin(co[:, 0] * 7.1 + co[:, 1] * 5.3) * np.sin(co[:, 2] * 1.9 + co[:, 1] * 3.7)
        c = np.clip(base * gain[:, None], 0, 1)
        at = me.color_attributes.new('Color', 'BYTE_COLOR', 'POINT')
        at.data.foreach_set('color', np.hstack([c, np.ones((nv, 1))]).astype(np.float32).ravel())
        me.color_attributes.active_color = at
        for a in ('tint', 'wear'):
            me.attributes.remove(me.attributes[a])
        for i, k in enumerate(keys):
            me.materials[i] = _plain(k)
        o = bpy.data.objects.new(ob.name.replace('tower_', 'tower_right_', 1), me)
        tmp.objects.link(o)
    rooms = ('l_living', 'l_back', 'l_top', 'l_low', 'l_wall', 'l_hall', 'l_laundry', 'l_mid', 'l_bed', 'l_bath', 'l_shed')
    for ob in [o for o in coll.objects if o.type == 'LIGHT' and o.data.type == 'POINT' and o.name.startswith(tuple('tower_' + r for r in rooms))]:
        o = bpy.data.objects.new(ob.name.replace('tower_', 'tower_right_', 1), ob.data)
        o.location = ob.location
        tmp.objects.link(o)
    bpy.context.view_layer.update()
    have = {o.name for o in tmp.objects}
    for o in list(bpy.context.scene.objects):
        if o.name in bpy.context.view_layer.objects:
            o.select_set(o.name in have)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_yup=True, export_apply=False,
                              export_lights=True, export_vertex_color='MATERIAL', export_image_format='AUTO')
    for o in list(tmp.objects):
        bpy.data.objects.remove(o)
    bpy.data.collections.remove(tmp)
    print('glb', os.path.getsize(path))


# =====================================================================================================================
# the proofs
def _neighbours(where):
    """the real shops, built by their own scripts (where: a folder holding their branches' files, r/ and a/)"""
    import importlib.util as iu

    def load(n, p):
        sp = iu.spec_from_file_location(n, p)
        m = iu.module_from_spec(sp)
        ours, here = sys.modules.pop('kit'), os.path.dirname(p)       # (each with the kit it was written for)
        sys.path.insert(0, here)
        try:
            sp.loader.exec_module(m)
        finally:
            sys.path.remove(here)
            sys.modules['kit'] = ours
        return m
    c = bpy.data.collections.new('arcade')
    bpy.context.scene.collection.children.link(c)
    load('nb_arcade', os.path.join(where, 'a/tools/world/arcade.py')).build(c)
    load('nb_ichiraku', os.path.join(where, 'r/tools/world/ichiraku.py')).build(c)
    for o in bpy.data.objects:                            # (what each shop shows only when it stands alone, or hangs in our hall)
        if '_solo_' in o.name or o.name.startswith('ichiraku_service') or \
                o.name in ('arc_farend', 'arc_win4', 'arc_win5'):
            o.hide_render = True
        if o.name.startswith('tower_ground_'):
            o.hide_render = True


def _context(sc, coll, shop, arcade=False, real=None):
    """what stands round it in the street, for the pictures only: the ground, the pole, the neighbour's shop"""
    K = Mesher(coll, 'context_')
    K.box('ground', 2.8, 30, -4, 40, -0.2, G - 0.012, 'concrete_d', 0.01)
    for i in range(38):                                  # slabs and a kerb along the street
        y = 3.0 + i * 0.4
        K.box('ground', 2.8, 2.98, y + 0.003, y + 0.397, -0.05, G + 0.004, 'concrete', 0.012)
        for j in range(4):
            K.box('ground', 2.985 + j * 0.4, 3.38 + j * 0.4, y + 0.2 * (j % 2) + 0.003, y + 0.2 * (j % 2) + 0.397, 0, G, 'concrete_d', 0.006)
    K.box('ground', -30, 2.8, -4, 40, -0.25, 0.0, 'panel', 0.01)
    if arcade:
        K.lathe('pole', (3.28, 8.89, G), [(0.115, 0), (0.108, 6.3), (0.121, 6.31), (0.121, 6.44), (0.09, 6.49), (0, 6.5)], 'concrete_d', 24)
    if real:
        K.flush()
        return _neighbours(real)
    if shop and os.path.exists(shop):
        have = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=shop)
        for o in set(bpy.data.objects) - have:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
        paint = dict(plank='shopwood', wall='shopwood', frame='darkwood', door_panel='redwood', step='concrete', noren='cloth_red',
                     lattice='darkwood', sign_box='black', lantern='black', counter='wood', stool='cloth_red', door_rail='darkwood',
                     door_stile='darkwood', bay='darkwood', room='plaster_or')
        keep = ('glow', 'neon', 'logo', 'bell', 'glass', 'ink', 'noren_i', 'noren_r')
        for o in coll.objects:
            if o.type == 'MESH' and o.name.startswith('ichiraku_') and not any(w in o.name for w in keep):
                m = next((v for w, v in paint.items() if w in o.name), None)
                if m:
                    o.data.materials.clear()
                    o.data.materials.append(material(m))
    else:
        clad(Face(K, 'X-', XR), 'shop', 7.83, 10.68, G, BAY_Z, [(8.29, 9.79, G, 3.02)], 'soffit', 0.12)
    clad(Face(K, 'Y-', 7.86), 'shop', XR + 0.02, 4.98, G, 3.7, [], 'shopwood', 0.12)
    clad(Face(K, 'X+', 4.97), 'shop', 7.86, DN, G, 3.7, [], 'shopwood', 0.14)
    if arcade:                                           # the game room's roof, in front of the end wall's foot
        K.prism('arcade', [(4.05, 2.98), (5.75, 4.02), (9.5, 4.02), (9.5, 3.8), (5.8, 3.8), (4.62, 3.1), (4.3, 2.95)], 1, 2.0, 7.27, 'roofmetal')
        for i in range(24):
            y = 7.27 - 0.2 * i
            K.prism('arcade', [(4.05, 2.98), (5.75, 4.02), (5.75, 4.05), (4.05, 3.02)], 1, y - 0.03, y, 'roofmetal', 0.8)
        K.bar('arcade', (4.02, 2.0, 2.99), (4.02, 7.28, 2.99), 0.06, 'trim', 12)
        clad(Face(K, 'X-', XR), 'arcade', 2.0, 7.83, G, 3.2, [], 'boards', 0.3)
    K.flush()


VIEWS = {'close': ((2.0, 6.5, 5.15), (5.05, 9.35, 5.62), 36, 1600, 1200), 'wide': ((0.2, 4.6, 3.4), (5.3, 9.4, 4.0), 32, 1500, 1300), 'back': ((17.2, 5.0, 6.2), (9.6, 10.7, 3.7), 34, 1500, 1200),
         'end': ((5.5, 0.4, 7.2), (7.4, 9.6, 4.4), 34, 1400, 1000), 'roof': ((3.4, 5.8, 9.3), (6.3, 9.9, 6.5), 34, 1500, 1000),
         'far': ((1.0, 20.5, 6.0), (6.6, 11.6, 4.0), 34, 1300, 1100), 'street': ((-1.6, 3.6, 1.55), (5.0, 9.7, 3.9), 27, 1400, 1500),
         'room': ((3.9, 8.35, 5.15), (6.2, 10.2, 5.2), 26, 1300, 900), 'door': ((2.4, 9.6, 1.6), (4.8, 11.5, 1.45), 34, 900, 1200)}


def _angles():
    """(eye, target, lens) for each opening: 45 degrees aslant through the glass; then from inside each room"""
    def look(kind, at, u, z, d, side=1, dz=0.0):
        sg = 1 if kind[1] == '+' else -1
        q = lambda t: (at + sg * t, u + side * t, z + dz * t / d) if kind[0] == 'X' else (u + side * t, at + sg * t, z + dz * t / d)
        return q(d), q(-d)
    a = [(*look('X-', GX, 9.20, 5.10, 1.5, -1), 24), (*look('X-', XR, 11.25, 6.38, 1.0, -1), 30), (*look('X-', XR, 11.25, 4.42, 1.1, -1), 32), (*look('X-', 4.76, 11.55, 1.45, 1.5, 1, 0.1), 30),
         (*look('Y-', DN, 7.98, 5.33, 0.85, -1), 30), (*look('Y-', DN, 5.42, 5.45, 0.75, -1), 30), (*look('X+', XB, 9.2, 5.05, 1.05, 1), 28), (*look('Y+', DF, 5.8, 4.40, 0.75, 1), 30),
         (*look('Y+', DF, 7.9, 4.55, 0.8, 1, 0.1), 30), (*look('Y+', DF, 7.9, 6.50, 0.85, 1), 30), (*look('X+', XBC, 11.47, 6.35, 1.0, -1), 30), (*look('Y-', 9.0, 9.52, 7.0, 0.6, -1), 30)]
    b = [((7.35, 9.50, 5.55), (5.2, 9.72, 5.05), 17), ((6.9, 10.75, 6.7), (5.0, 11.9, 6.2), 19), ((7.1, 10.75, 4.7), (5.0, 12.0, 4.0), 18), ((6.0, 11.1, 1.9), (4.8, 11.75, 1.3), 15),
         ((9.9, 11.2, 2.3), (7.2, 11.8, 1.1), 18), ((10.1, 10.75, 4.9), (8.0, 12.0, 3.9), 18), ((10.1, 10.8, 6.9), (8.3, 11.9, 5.8), 18),
         ((10.5, 10.0, 5.5), (8.6, 8.7, 4.9), 17)]
    return a, b


def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    sc = kit.new_scene()
    coll = bpy.data.collections.new('tower_right')
    sc.collection.children.link(coll)
    build(coll)
    print('triangles', sum(len(p.vertices) - 2 for o in coll.objects if o.type == 'MESH' for p in o.data.polygons))
    if '--no-glb' not in a:
        export(coll, os.path.join(ROOT, 'assets', 'world_parts', 'tower_right.glb'))
    out = opt('--render')
    if not out:
        return
    os.makedirs(out, exist_ok=True)
    only = opt('--only', 'front,close,back').split(',')
    ctx = bpy.data.collections.new('context')
    sc.collection.children.link(ctx)
    _context(sc, ctx, opt('--shop'), 'front' in only, opt('--neighbours'))
    k, n = float(opt('--scale', 1.0)), int(opt('--samples', 32))
    r = sc.render
    if 'views' in only:                                     # eight angles on one sheet, one of them from above
        only.remove('views')
        kit.evening_light(strength=float(opt('--light', 2.4)))
        t = []
        for a_, z, q in ((200, 3.0, 1), (225, 6.5, 1), (262, 5.0, 1), (300, 6.0, 1), (0, 6.0, 1), (45, 5.5, 1), (100, 5.0, 1), (215, 15.0, 0.75)):
            c = Vector((7.5, 10.3, 3.9))
            e = c + Vector((math.cos(math.radians(a_)) * 11.5 * q, math.sin(math.radians(a_)) * 11.5 * q, 0))
            e.z = z
            f = os.path.join(out, '_v.png')
            kit.shot(f, kit.view_camera(e, c, 36), (960, 800), 0.5 * k / 0.6, max(8, n - 4), True)
            t.append(kit.read_png(f))
        os.remove(f)
        kit.write_png(os.path.join(out, 'views.png'), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))
    for v, cams in zip(('window_angle', 'room'), _angles()):
        if v in only:
            only.remove(v)
            kit.evening_light(strength=float(opt('--light', 2.7)), bloom=0.1)
            t = []
            for e, g, lens in cams:
                f = os.path.join(out, '_v.png')
                kit.shot(f, kit.view_camera(e, g, lens), (1000, 800), 0.5 * k / 0.6, n, True)
                t.append(kit.read_png(f))
            os.remove(f)
            kit.write_png(os.path.join(out, v + '.png'), np.concatenate([np.concatenate(t[i:i + 4], 1) for i in range(0, len(t), 4)], 0))
    for v in only:
        kit.evening_light(strength=float(opt('--light', 1.0 if v == 'front' else 1.5 if v == 'street' else 2.7)), bloom=0.15)
        if v == 'front':
            cam = kit.painting_camera()
            x0, y0, x1, y1 = (int(t) for t in opt('--crop', '1040,0,1345,780').split(','))
            r.use_border = r.use_crop_to_border = True
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0 / 1456, x1 / 1456, 1 - y1 / 816, 1 - y0 / 816
            kit.shot(os.path.join(out, 'front.png'), cam, scale=3 * k, samples=n, preview=True)
            r.use_border = False
        else:
            loc, tgt, lens, w, h = VIEWS[v]
            kit.shot(os.path.join(out, v + '.png'), kit.view_camera(loc, tgt, lens), (w, h), k, n, True)


if __name__ == '__main__':
    main()
