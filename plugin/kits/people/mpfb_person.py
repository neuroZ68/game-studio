"""A dressed, rigged person from MPFB (the MakeHuman generator for Blender; its pictures and shapes are CC0). Needs the add-on "mpfb" and at least the pack
"makehuman_system_assets" (packs: files.makehumancommunity.org/asset_packs; put them in with  install_packs(folder)).
blender -b --python mpfb_person.py -- person.json out.glb        (no --factory-startup: the add-on must be on)
person.json: {"macro":{"gender":1,"age":0.8,"muscle":0.4,"weight":0.45,"height":0.5,"proportions":0.5,"race":{"caucasian":1,"african":0,"asian":0}},
 "targets":{"nose/nose-hump-incr":0.5,"head/head-age-incr":0.6},      (names: folders below data/targets; l- and r- halves separately)
 "skin":"old_caucasian_male.mhmat","wear":{"eyes":["low-poly"],"eyebrows":["eyebrow003"],"eyelashes":["eyelashes01"],"teeth":["teeth_base"],"tongue":["tongue01"],"hair":["short04"],"clothes":["male_worksuit01","shoes02"]},
 "faces":true}      gender 0 woman, 1 man; age 0 baby, 0.19 child, 0.5 about 25, 1 about 90
Skeleton "game_engine": bones named as in Unreal (hand_r, index_01_r ...), so the hand movements of Handcraft fit without a list. It has no bones for eyes and jaw."""
import bpy, bmesh, sys, json, os, importlib, glob, numpy as np
from mathutils import kdtree
def svc(m, k):
    for n in list(sys.modules):
        if n.endswith('mpfb.' + m): return getattr(importlib.import_module(n), k)
    raise SystemExit('MPFB is not switched on in this Blender')
H = svc('services.humanservice', 'HumanService'); T = svc('services.targetservice', 'TargetService'); A = svc('services.assetservice', 'AssetService'); L = svc('services.locationservice', 'LocationService')
KIND = dict(eyes='Eyes', eyebrows='Eyebrows', eyelashes='Eyelashes', teeth='Teeth', tongue='Tongue', hair='Hair', clothes='Clothes')
def install_packs(folder):
    for z in sorted(glob.glob(folder + '/*.zip')): print(os.path.basename(z), A.install_asset_pack_zip(z, L.get_user_data(), 'BLOCK')[:2])
def person(p, skin_type='MAKESKIN'):
    d = T.get_default_macro_info_dict(); d.update(p.get('macro', {})); b = H.create_human(macro_detail_dict=d); root = L.get_mpfb_data('targets')
    for n, w in p.get('targets', {}).items():
        f = os.path.join(root, n + '.target.gz')
        if os.path.exists(f): T.load_target(b, f, weight=w)
        else: print('NO TARGET', n)
    q = A.find_asset_absolute_path(p['skin'], asset_subdir='skins'); print('skin', q and os.path.basename(q)); H.set_character_skin(q, b, skin_type=skin_type)
    rig = H.add_builtin_rig(b, 'game_engine')
    for sub, names in p.get('wear', {}).items():
        for n in names:
            q = A.find_asset_absolute_path(n + '.mhclo', asset_subdir=sub)
            if q: H.add_mhclo_asset(q, b, asset_type=KIND[sub], subdiv_levels=0, material_type='MAKESKIN')
            else: print('NOT THERE', sub, n)
    return b, rig
def coords(v):
    x = np.empty(len(v) * 3, np.float32); v.foreach_get('co', x); return x.reshape(-1, 3)
def settle(b):
    """The chosen shape becomes the plain mesh (all the little body targets go)."""
    if b.data.shape_keys:
        b.shape_key_add(name='all', from_mix=True); k = coords(b.data.shape_keys.key_blocks['all'].data); b.shape_key_clear(); b.data.vertices.foreach_set('co', k.ravel()); b.data.update()
def face_shapes(b, rig, race='caucasian'):
    """34 face movements (eye-left-closure, mouth-open, mouth-corner-puller ...) as shape keys on the body, and the same on lashes, brows, teeth, tongue, beard."""
    for f in sorted(glob.glob(os.path.join(L.get_mpfb_data('targets'), 'expression/units', race, '*.target.gz'))): T.load_target(b, f, weight=0.0, name=os.path.basename(f)[:-10])
    base = coords(b.data.vertices); keys = [(k.name, coords(k.data) - base) for k in b.data.shape_keys.key_blocks[1:]]; tree = kdtree.KDTree(len(base)); [tree.insert(v, i) for i, v in enumerate(base)]; tree.balance()
    grp = lambda n: np.array([v.index for v in b.data.vertices if n in b.vertex_groups and any(g.group == b.vertex_groups[n].index for g in v.groups)], int)
    low, high = grp('helper-lower-teeth'), grp('helper-upper-teeth')
    for o in bpy.data.objects:
        if o.type != 'MESH' or o == b or not any(w in o.name.lower() for w in ('brow', 'lash', 'teeth', 'tongue', 'beard', 'moustache')): continue
        c = coords(o.data.vertices); o.shape_key_add(name='Basis'); bone = 'teeth' in o.name.lower() or 'tongue' in o.name.lower()
        if bone and len(low) and len(high):      # teeth are bone: the upper row stands still, the lower row and the tongue turn with the jaw as one piece
            near = lambda q: np.min(((c[:, None] - base[q][None]) ** 2).sum(-1), axis=1); w = np.ones(len(c)) if 'tongue' in o.name.lower() else (near(low) < near(high)).astype(float)
            for n, d in keys:
                a0 = base[low]; b0 = a0 + d[low]; ca, cb = a0.mean(0), b0.mean(0); U, _, Vt = np.linalg.svd((a0 - ca).T @ (b0 - cb)); Q = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
                o.shape_key_add(name=n).data.foreach_set('co', (c + (((c - ca) @ Q.T + cb) - c) * w[:, None]).astype(np.float32).ravel())
            continue
        near = [tree.find_n(v, 4) for v in c]; ix = np.array([[n[1] for n in q] for q in near]); w = 1 / (np.array([[n[2] for n in q] for q in near]) + 1e-4); w /= w.sum(1, keepdims=True)
        for n, d in keys: o.shape_key_add(name=n).data.foreach_set('co', (c + (d[ix] * w[:, :, None]).sum(1)).astype(np.float32).ravel())
def cut_hidden(b):
    """Takes the helper surfaces away and the skin that clothes cover (MPFB hides both with mask modifiers, which a game file does not know)."""
    gone = set(); G = b.vertex_groups
    for m in [m for m in b.modifiers if m.type == 'MASK']:
        g = G.get(m.vertex_group)
        if g:
            for v in b.data.vertices:
                if any(e.group == g.index and e.weight > m.threshold for e in v.groups) == m.invert_vertex_group: gone.add(v.index)
        b.modifiers.remove(m)
    bm = bmesh.new(); bm.from_mesh(b.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.verts[i] for i in gone], context='VERTS'); bm.to_mesh(b.data); bm.free(); print('removed', len(gone), 'hidden points')
if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]; p = json.load(open(a[0], encoding='utf8'))
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    b, rig = person(p); settle(b)
    if p.get('faces'): face_shapes(b, rig, max(p['macro'].get('race', {'caucasian': 1}).items(), key=lambda x: x[1])[0])
    cut_hidden(b)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]).replace('.glb', '.blend'))
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(a[1]), export_format='GLB', export_yup=True)
    print('bones', len(rig.data.bones), 'keys', len(b.data.shape_keys.key_blocks) if b.data.shape_keys else 0, 'MB', round(os.path.getsize(a[1]) / 1e6, 1))
