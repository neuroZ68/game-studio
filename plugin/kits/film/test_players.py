"""Do both players and plan.py give the same picture?   python test_players.py [more.json ...] [--godot PATH] [--only web|godot] [--keep FOLDER]
Asks the real cameras (Godot's Camera3D without a window, three.js in an unseen browser) five times in every shot of example.json and example_hard.json, and in a plan below that puts everything the format has into a few shots
(also half a second before and after each shot). Hand off for plan.py; with the hand on the two players are compared with each other. Prints the largest differences; exit code 1 if one is over its limit.
Needs numpy, Godot 4.3 or newer, node 22 and a Chromium browser with network (three.js comes from a CDN); a missing one is said and left out. Copies nothing into your project."""
import json,math,os,subprocess,sys,tempfile,shutil
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); TOOLS=os.path.join(HERE,'..','..','tools'); sys.path[:0]=[HERE,TOOLS,os.path.join(HERE,'web')]
import plan,animatic
MAX=dict(mm=1.,degrees=.05,lens=.01,focus_mm=1.)
HARD={"title":"Everything","size":[1920,804],"cast":{"a":{"height":1.7,"keys":[{"t":0,"at":[0,0,0],"turn":10,"do":"idle","look":"b.eyes"},{"t":3,"at":[1.5,.2,.4],"turn":120,"look":None},{"t":4,"at":[1.6,.1,0],"turn":80,"look":[1,1,0]},{"t":5,"at":[-1,0,.5],"turn":30,"cut":True,"look":"cup"},{"t":7,"at":[2,0,-1],"turn":-60}]},"b":{"height":1.6,"sits":.42,"keys":[{"t":1,"at":[3,0,1],"turn":-90,"look":[0,1,0]}]}},
 "things":{"cup":[[.9,.7,.1],[1,.8,0]],"door":{"box":[[2,0,-1],[2.1,2,0]],"keys":[{"t":1,"at":[0,0,0]},{"t":5,"at":[0,.5,1],"turn":80}]}},"ground":None,"shots":[
 {"id":"zoom","seconds":3,"ease":"settle","hand":"held","focus":[{"t":.5,"on":"cup"},{"t":2,"on":"a.eyes"}],"fstop":2,"camera":[{"t":0,"at":[-2,1.5,3],"look":"a","lens":24},{"t":1.2,"at":[-1,1.7,3.4],"look":"b.eyes","lens":50,"roll":6},{"t":3,"at":[.5,1.2,3],"look":"cup","lens":90,"roll":-3}]},
 {"id":"along","seconds":3.3,"ease":"both","lens":40,"hand":"mount","see":["b"],"camera":[{"t":0,"on":"a","at":[1,1.6,2],"look":"a.eyes"},{"t":2,"on":"a","at":[.2,1.9,2.2],"look":"b"},{"t":3.3,"on":"b","at":[0,1.6,2],"look":"a"}]},
 {"id":"back","seconds":2,"from":1,"speed":.25,"lens":30,"focus":"door","transition":{"kind":"dissolve","seconds":1},"hand":"held","camera":[{"t":0,"on":"door","at":[1,1,3],"look":"door"},{"t":2,"on":"door","at":[0,1.4,2.5],"look":"a.eyes"}]},
 {"id":"down","seconds":2,"lens":28,"hand":"held","camera":[{"at":[1,8,0],"look":[1,0,0],"roll":20}],"focus":"a"},{"id":"up","seconds":1,"speed":0,"camera":[{"at":[1,.2,0],"look":[1,9,0]}]},{"id":"one","seconds":2,"camera":[{"at":[4,3,4],"look":"a.eyes","roll":12}],"focus":[1,1,1]},{"id":"short","seconds":1.5,"lens":65,"hand":"tripod","camera":[{"t":.4,"at":[4,1,4],"look":"b"},{"t":1,"at":[4,1.4,3],"look":"b.eyes"}]}]}
def asks(P,extra): return [(x['id'],float(t)) for x in P['shots'] for t in list(np.linspace(0,x['seconds'],5))+([-.5,x['seconds']+.5] if extra else [])]
GD='''extends Node
func _ready() -> void:
	var out := {looks = []}; var P: Array = JSON.parse_string(FileAccess.get_file_as_string("res://asks.json"))
	for hand in [0., 1.]:
		var all := []
		for p in P:
			var c: Node = load("res://cutscene.gd").new(); add_child(c); c.clock = false; c.hand = hand; if not c.play(p.plan): get_tree().quit(1); return
			if hand == 0.: out.looks.append(p.plan["cast"].keys().map(func(n): return c._looks(n).map(func(l): return [l[0], l[3]])))
			var got := []; var r := get_viewport().get_visible_rect().size; var k: float = minf(r.x / r.y, c._plan_aspect())
			for a in p.asks: c.seek(a[1], a[0]); var T: Transform3D = c.cam.global_transform; var f := -T.basis.z; var u := T.basis.y; got.append([T.origin.x, T.origin.y, T.origin.z, f.x, f.y, f.z, u.x, u.y, u.z, 18. / (tan(deg_to_rad(c.cam.fov) / 2.) * k), c.focus_distance])
			all.append(got); c.queue_free()
		out[str(int(hand))] = all          # looks: who looks elsewhere when, and how far the turn is
	FileAccess.open("res://got.json", FileAccess.WRITE).store_string(JSON.stringify(out, "", true, true)); get_tree().quit()
'''
def godot(Q,W,exe):
    os.makedirs(W,exist_ok=True); shutil.copy(HERE+'/godot/cutscene.gd',W); w=lambda n,t:open(os.path.join(W,n),'w',encoding='utf8').write(t); w('asks.json',json.dumps(Q)); w('main.gd',GD); w('main.tscn','[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://main.gd" id="1"]\n[node name="m" type="Node"]\nscript = ExtResource("1")\n'); w('project.godot','config_version=5\n[application]\nconfig/name="test_players"\nrun/main_scene="res://main.tscn"\n')
    r=subprocess.run([sys.executable,TOOLS+'/engine.py','run','--timeout','50','--',exe,'--headless','--path',W],capture_output=True,text=True,timeout=900); f=os.path.join(W,'got.json')
    if not os.path.exists(f): sys.exit('Godot gave nothing:\n'+(r.stdout+r.stderr)[-3000:])
    bad=[l for l in (r.stdout+r.stderr).splitlines() if 'ERROR' in l]; bad and sys.exit('Godot reports faults:\n'+'\n'.join(bad[:5])); return json.load(open(f))
def web(Q,W):
    os.makedirs(W,exist_ok=True); page=os.path.join(W,'page.html'); open(page,'w',encoding='utf8').write(animatic.page(Q[0]['plan'])); js=os.path.join(W,'ask.js'); env=dict(os.environ,WEB_PLAY_DIR=W); tool=[shutil.which('node') or 'node',TOOLS+'/web_play.mjs']; run=lambda *a:subprocess.run([*tool,*a,'--name','players'],capture_output=True,text=True,encoding='utf8',env=env,timeout=55,cwd=W)
    open(js,'w').write('(() => { const Q = %s, c = cut, out = { looks: [] }; for (const hand of [0, 1]) out[hand] = Q.map(q => { c.stop(); c.hand = hand; c.play(q.plan, {}, camera); c.clock = false; if (!hand) out.looks.push(Object.keys(q.plan.cast).map(n => c._looks(n).map(l => [l[0], l[3]]))); return q.asks.map(a => { c.seek(a[1], a[0]); const e = camera.matrixWorld.elements, k = Math.min(camera.aspect, c.plan.aspect); return [e[12], e[13], e[14], -e[8], -e[9], -e[10], e[4], e[5], e[6], 18 * camera.projectionMatrix.elements[5] / k, c.focus.distance]; }); }); return JSON.stringify(out); })()'%json.dumps(Q))
    r=run('open',page)
    if 'open:' not in r.stdout: print('no browser:',(r.stdout+r.stderr)[-300:]); return None
    try: r=run('do','until globalThis.cut?.playing; errors; run '+js,'--patience','25')
    finally: run('close')
    l=[l for l in r.stdout.splitlines() if l.startswith('"{')]
    if not l: print('three.js gave nothing (no network?):',(r.stdout+r.stderr)[-500:]); return None
    return json.loads(json.loads(l[0]))
def want(Q):
    out=[]
    for q in Q:
        S=plan.Scene(json.loads(json.dumps(q['plan']))); X={x['id']:x for x in S.shots}; L=[]
        for n,t in q['asks']:
            c=S.camera(X[n],t); f=X[n].get('focus'); f=f[0] if isinstance(f,list) and isinstance(f[0],dict) else None; p=S.focus(X[n],max(t,f['t'])) if f else S.focus(X[n],t)          # before the first focus key plan.py runs on past it; the players hold it
            L.append([*c.at,*c.f,*c.u,c.lens,c.see(p)[2] if p is not None else c.dist])
        out.append(L)
    return out
def differ(A,B,Q,name):
    worst={}; ang=lambda a,b:math.degrees(2*math.asin(min(1,np.linalg.norm(a/np.linalg.norm(a)-b/np.linalg.norm(b))/2)))          # acos would drown such small angles in rounding
    for q,x,y in zip(Q,A,B):
        for (shot,t),a,b in zip(q['asks'],np.array(x,float),np.array(y,float)):
            for k,v in dict(mm=np.linalg.norm(a[:3]-b[:3])*1000,degrees=max(ang(a[3:6],b[3:6]),ang(a[6:9],b[6:9])),lens=abs(a[9]-b[9]),focus_mm=abs(a[10]-b[10])*1000).items():
                if v>=worst.get(k,(-1,))[0]: worst[k]=(float(v),f'{q["plan"]["title"]} {shot} {t:.2f} s')
    ok=all(worst[k][0]<=MAX[k] for k in MAX); print(f'{"ok  " if ok else "OVER"} {name}: '+', '.join(f'{k} {v[0]:.6f}'+('' if v[0]<=MAX[k] else f' ({v[1]})') for k,v in worst.items())); return ok
if __name__=='__main__':
    a=sys.argv[1:]; opt=lambda n,d=None:a[a.index(n)+1] if n in a else d; ex=json.load(open(HERE+'/example.json',encoding='utf8')); W=opt('--keep') or tempfile.mkdtemp(prefix='players_'); W=os.path.abspath(W); only=opt('--only')
    Q=[dict(plan=ex,asks=asks(ex,False)),dict(plan=HARD,asks=asks(HARD,True))]+[dict(plan=P,asks=asks(P,False)) for f in [HERE+'/example_hard.json',HERE+'/example_free.json']+a if f.endswith('.json') and os.path.exists(f) for P in [json.load(open(f,encoding='utf8'))]]; ref=want(Q); ok=True; got={}
    if animatic.page(ex)!=animatic.read(HERE+'/web/animatic.html'): print('OLD  animatic.html carries an older cutscene.js or example: run  python web/animatic.py'); ok=False
    if only!='web':
        import engine; exe=opt('--godot') or os.environ.get('GODOT') or engine.find_godot(None)
        if exe: got['Godot']=godot(Q,W+'/godot',str(exe))
        else: print('Godot not found: left out')
    if only!='godot': r=web(Q,W+'/web'); got.update({'three.js':r} if r else {})
    for n,g in got.items():
        for i,q in enumerate(Q): ok&=differ([ref[i]],[g['0'][i]],[q],f'plan.py and {n}, {q["plan"]["title"]}, {len(q["asks"])} pictures')
    if len(got)==2:
        A,B=(got[n]['looks'] for n in ('Godot','three.js')); flat=lambda L:[x for p in L for n in p for l in n for x in l]; a_,b_=flat(A),flat(B); far=max((abs(x-y) for x,y in zip(a_,b_)),default=0); good=len(a_)==len(b_) and far<.05 and [len(n) for p in A for n in p]==[len(n) for p in B for n in p]; ok&=good; print(f'{"ok  " if good else "OVER"} who looks where: {len(a_)//2} looks, largest difference {far:.5f} (degrees or seconds)')
    if len(got)==2: ok&=differ(got['Godot']['1'],got['three.js']['1'],Q,'Godot and three.js with the hand on')
    if '--keep' not in a: shutil.rmtree(W,ignore_errors=True)
    sys.exit(0 if ok and got else 1)
