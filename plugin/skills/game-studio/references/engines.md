# Engines: which one, how to run it unseen, what it already has

State of 23 December 2026. Newest versions that day: Unreal 5.9 (10 Dec 2026), Unity 6.7 LTS (9 Dec 2026), Godot 4.8 (10 Dec 2026), three.js r188 (21 Dec 2026). Look versions up again; half of this changes in a year, and what an agent can do inside an editor changes faster: where a line says that something does not work from outside, try it once.

How each thing is known: **[T]** tried on this computer (Windows 10). **[D]** read in the documentation, not tried. **[K]** general knowledge, neither tried nor looked up. **No mark means [K]**: check it before you build on it.

## Which one

Use the engine the user has and knows. Without a preference: opens in a browser at once, three.js or plain canvas; a complete game with scenes, menus, saves, on one person's computer, Godot; phones, consoles, a team that knows C#, Unity; big realistic 3D, shooters with many players, Unreal. Tools and tests here ran in Godot and the browser because those were installed: that says nothing against the others, only that you will be the first to try the lines marked [D]. Your own engine only for the reasons in its section.

| | Unreal 5.9 | Unity 6.7 | Godot 4.8 | three.js r188 | your own |
|---|---|---|---|---|---|
| Fits which game | realistic 3D, shooters, large worlds | nearly all, phones above all | 2D, small and middle 3D | small 3D in a browser | one special idea, 2D |
| Fits which user | has a strong PC and 100 GB, wants its look | knows C# or wants consoles | wants one small free program | wants a link to send | likes building tools |
| Price [D] | 5 % after the first 1 million USD per product | Personal up to 200 000 USD a year, else per seat | free, MIT | free, MIT | your time |
| Light | Lumen, MegaLights, very complete | URP good, HDRP very good | good, in one list (Environment) | what you add | what you write |
| Particles | Niagara | Particle System, VFX Graph | GPUParticles3D | write it, or compute in TSL | write it |
| Physics | Chaos: vehicles, cloth, destruction | PhysX, Box2D; vehicles, cloth | Jolt or own; vehicles, soft bodies | none: Rapier, Jolt, cannon-es | take a library |
| Animation | the most complete | complete | complete, IK since 4.6 | clips and mixing | write it |
| Navigation | yes | yes (package) | yes | no | write A* |
| Network | server-led, movement predicted | two packages, one predicts | copies state, predicts nothing | no | write it |
| Text files for an agent | C++, ini, csv, Python. Maps, Blueprints, materials, Niagara are binary | C#, scenes and prefabs are YAML with ids: make them by C# | nearly all is text, also scenes | all | all |
| Run unseen | `UnrealEditor-Cmd`, `-RenderOffscreen` [D] | `-batchmode`, test build on a hidden desktop [half tried] | `engine.py play` [T] | `web_play.mjs` [T] | your test door |
| Was awkward for an agent (December 2026) | Blueprint graphs; long builds | work that needs clicks in the editor; signing in and licences stay with the user | clicks in the editor | a file that is not served | nobody has asked your question before |

First three traps of each:
- **Unreal**: (1) binary assets cannot be merged or read as text: rules in C++, numbers in data tables, Blueprints as thin children; if you work well inside the editor (test in [dated.md](dated.md)), use Blueprints wherever they are the shorter way. (2) `-nullrhi` draws nothing, so no pictures; use `-RenderOffscreen` [D]. (3) The exit code of a test run is not reliable by reports of users: read the JSON report [D].
- **Unity**: (1) no active licence: the import still runs, then exit code 198 [T]; ask the user before the first day of work. Always give `-logFile`, or you see nothing. (2) The old class `Input` takes no input from code. (3) The render pipeline is chosen once; the Built-in one is deprecated and supported only through 6.7 [D], so begin with URP.
- **Godot**: (1) input by code needs `Input.parse_input_event`, not `Input.action_press`, if the interface must react. (2) `--headless` draws nothing. (3) New files do not exist for the engine before an import: `engine.py import`.
- **three.js**: (1) modules do not load from `file://` [T]. (2) Many copied examples are for older versions, and names change every month. (3) Addons may fetch from the internet at play time (`RapierPhysics.js` does [D]).
- **Your own**: (1) no fixed step, so everything depends on the computer. (2) An engine and no game. (3) No test door, so nobody can check it.

**Ask the engine itself what it has.** That is quicker and safer than memory. Godot: `ClassDB.class_exists("Trail3D")` and `ClassDB.class_get_property_list("Environment", true)` in a script run with `--headless -s` told us what 4.8 has [T]. Unity: the sources of URP, HDRP and VFX Graph lie under `Editor/Data/Resources/PackageManager/BuiltInPackages` [T]. three.js: list `examples/jsm`. Unreal: the folder `Engine/Plugins`.

## The name of each feature

Godot column: asked from the installed 4.8 [T]; that a thing exists, not how good it is. Unity: comparison page of 6.7 for light and effects [D], else [K]. three.js: file list of r188 [D]. Unreal: [K] unless marked. "None" means build it or take a library.

| | Unreal | Unity (URP / HDRP) | Godot 4.8 | three.js (WebGPU / WebGL) |
|---|---|---|---|---|
| bloom | Post Process Volume: Bloom | Volume: Bloom / same | `Environment.glow_enabled` | `BloomNode` / `UnrealBloomPass` |
| ambient occlusion | in Lumen; SSAO, GTAO | GTAO, SSAO / GTAO, ray-traced | `ssao_enabled`; light too: `ssil_enabled` | `GTAONode`, `SSAONode` / passes removed in r188 |
| soft shadows | Virtual Shadow Maps, source radius | PCF, no PCSS / PCSS | `light_size`, `light_angular_distance`, `shadow_blur` | `PCFShadowMap` (soft since r186), `VSMShadowMap` |
| cascades | in Virtual Shadow Maps, or CSM | 1 to 4 / 1 to 4, blended | `directional_shadow_mode` (up to 4) | `CSMShadowNode` / `CSM` |
| contact shadows | light: Contact Shadow Length | none / yes | project setting `rendering/lights_and_shadows/contact_shadow/enabled`, off at first | `SSSNode` (means screen-space shadows) / none |
| global illumination | Lumen; Lightmass (baked) | Surface Cache GI (new in 6.7), lightmaps, probe volumes / screen-space, ray-traced | `sdfgi_enabled`, `VoxelGI`, `LightmapGI` | `SSGINode` / light map made elsewhere |
| reflection probes | Reflection Capture | Reflection Probe / same | `ReflectionProbe` | `CubeCamera`, `PMREMGenerator` |
| screen-space reflections | Lumen, SSR | yes in 6.7 / yes | `ssr_enabled` | `SSRNode` / removed in r188 |
| planar reflections | Planar Reflection actor | none / Planar Reflection Probe | none: second camera in a `SubViewport` | `reflector()` / `Reflector` |
| volumetric fog | Exponential Height Fog: Volumetric Fog | none / Fog, Local Volumetric Fog | `volumetric_fog_enabled`, `FogVolume` | `GodraysNode`; fog: write it |
| decals | Decal Actor | Decal Renderer Feature / Decal Projector | `Decal` | `DecalGeometry` |
| subsurface | Subsurface Profile, Substrate | none / Diffusion Profile | `subsurf_scatter_enabled` | `MeshSSSNodeMaterial` / write it |
| tone mapping | filmic (ACES-like) | Neutral, ACES, AgX / Neutral, ACES, custom, LUT | `tonemap_mode`: Reinhard, Filmic, ACES, AgX | `renderer.toneMapping` |
| colour grading | Post Process: Color Grading, LUT | Color Adjustments, Curves, Lift Gamma Gain | `adjustment_enabled`, `adjustment_color_correction` | `Lut3DNode` / `LUTPass` |
| GPU particles | Niagara, GPU sim | VFX Graph (the Particle System is on the CPU) | `GPUParticles3D`, collision by box, sphere, SDF, height field | compute in TSL / `GPUComputationRenderer` |
| trails | Niagara Ribbon | Trail Renderer | `Trail3D` (new in 4.8), `trail_enabled` in particles | none: a strip of your own |
| destruction | Chaos: Geometry Collection | none: cut pieces beforehand | none: cut pieces beforehand | `ConvexObjectBreaker` |
| ragdoll | Physics Asset | Ragdoll Wizard, Character Joint | `PhysicalBoneSimulator3D` | none: bodies and joints by hand |
| cloth | Chaos Cloth | Cloth | `SoftBody3D` | Jolt soft bodies |
| vehicles | Chaos Vehicles | Wheel Collider | `VehicleBody3D` | vehicle controllers of Rapier, Jolt, cannon-es |
| navigation | Nav Mesh Bounds Volume, State Tree | AI Navigation: `NavMeshSurface`, `NavMeshAgent` | `NavigationRegion3D`, `NavigationAgent3D` | none: library or A* |
| animation blending | Animation Blueprint, Blend Space, Motion Matching | Animator, Blend Tree | `AnimationTree`, state machine, blend space | `AnimationMixer`, `crossFadeTo` |
| IK | Control Rig, IK Rig | Animation Rigging package | `TwoBoneIK3D`, `FABRIK3D`, `CCDIK3D`, `LookAtModifier3D` | `CCDIKSolver` |
| spatial sound | Sound Attenuation, HRTF plugin | Audio Source: Spatial Blend | `AudioStreamPlayer3D` | `PositionalAudio` |
| adaptive music | MetaSounds, Quartz | none ready: mixer snapshots, `PlayScheduled` | `AudioStreamInteractive`, `AudioStreamSynchronized` | none: time it with WebAudio |
| replication | replicated properties, RPCs, Iris | Netcode for GameObjects | `MultiplayerSynchronizer`, `MultiplayerSpawner` | none |
| prediction | in Character Movement; Mover plugin | Unity Netcode (once "for Entities"); GhostObjects bring it to GameObjects, 6.7 [D] | none: write it, or an addon | none |

A push outwards for an explosion exists (`Rigidbody.AddExplosionForce` in Unity, `RadialForceComponent` in Unreal). Penetration, ricochet, fragments and cover from a blast exist in none of them: that is your own code on top of ray casts, the same rules in every engine. They lie ready in GDScript, C#, C++ and JavaScript in `kits/sim/` ([effects-and-physics.md](effects-and-physics.md)).

## Unity

**Half tried, 23 December 2026, Unity 6000.2.8f1.** Worked, unseen, through the queue [T]: a new project by `-createProject`, import, compilation of `UnityHarness.cs`, of a small game and of a test assembly, and a scene made by a C# method (93 s, no download seen in the log). Then the next start ended with **exit code 198**:

> No valid Unity Editor license found. Please activate your license.

So **playing, input, pictures, frame times, tests and the Windows build were not run**; the harness also compiles for development, release and old-input projects, and `unity_run.py` was tried for those steps with a stand-in for the editor only. Unity checks the licence late, after the import: that the first step works proves nothing. Activating it is for the user (Unity Hub, sign in). Afterwards expect small repairs. An almost empty project took about 1.4 GB with all its helpers at the last look; a real one takes much more.

Files in `kits/engines/`: `UnityHarness.cs` (copy to `Assets/`; compiled only in the editor and in development builds, never in a release) and `unity_run.py` (finds the editor of the project's version, waits in the queue of `engine.py` and for free memory, shows only the lines that matter).
```
U="C:/Program Files/Unity/Hub/Editor/6000.2.8f1/Editor/Unity.exe";  P=C:/Game
"$U" -batchmode -quit -createProject $P -logFile log.txt                                      # a new empty project [T, through unity_run.py]
python unity_run.py check --project $P                                                        # import, compile; lists "file.cs(12,8): error CS...", missing scripts, broken shaders
python unity_run.py test EditMode --project $P                                                # -runTests -testPlatform EditMode -testResults x.xml
python unity_run.py play --project $P --scene Assets/Main.unity --do "1 shot start; 1 press W; 2 release W; 2 eval Player.position.z; 2 click 640 300; 3 shot end"
python unity_run.py play --player --project $P --do "..." --size 1280x720                     # the same in a development build on the hidden desktop
python unity_run.py build $P/Build/Game.exe --project $P
```
- **Steps** are those of the other harnesses: `shot`, `strip`, `press`, `release`, `key`, `click`, `drag`, `look`, `stick`, `eval`, `until`, `call`, `fps`; the head of the file explains them. Exit codes: 0 good, 1 errors were logged or a step failed, 2 could not start, 3 time limit. `-harnessStep 60` lets game time run by 1/60 s per picture, so that a slow computer gives the same result.
- **Input** goes in through the package Input System (`com.unity.inputsystem`; part of the engine since 6.7 [D]) by `InputSystem.QueueStateEvent` on a keyboard, mouse and pad of its own, while the person's devices are switched off. An unfocused window gets input only if `backgroundBehavior = IgnoreFocus` and, in the editor, `editorInputBehaviorInPlayMode = AllDeviceInputAlwaysGoesToGameView` are both set; this is in the source of version 1.14.2 [read here]. A game on the old `Input.GetKey` cannot be played like this: set Active Input Handling to Both and move it over.
- **Pictures in batch mode**: `WaitForEndOfFrame` never returns there [D, Unity's issue tracker], and tests that wait for it hang. The harness therefore renders the cameras into a texture; `OnGUI` and UI Toolkit are missing in those pictures. For what a player sees, use `--player`.
- **Never** `-quit` together with play or tests: the editor leaves before they begin [D]. `-nographics` for checks only. One project, one editor. Use `-logFile`, always.
- **Scenes and prefabs** are text, but full of ids: write a static method that builds them (`EditorSceneManager.NewScene`, `PrefabUtility.SaveAsPrefabAsset`) and call it with `-executeMethod`, so that they can be made again. Never delete or invent a `.meta` file.
- **Saves**: `Application.persistentDataPath` and `PlayerPrefs` (registry) follow company and product name, not `APPDATA`. So `--own-saves` of `engine.py` does not protect them; the harness gives its development build another product name.
- **Frame time** only from the development build: `fps 5` gives the middle and worst picture time, draw calls, triangles, garbage. The editor is much slower.
- **Unity's own way since November 2026** [D]: Unity CLI 1.0 (`unity build`, `unity test`, `unity run`, `unity command screenshot`, `unity command eval --code "..."`, exit code 8 = tests failed) with the package `com.unity.pipeline` in the project (editors from 6.0), an MCP server (`unity mcp`) and a plugin for Claude Code (`unity setup`). It needs an installation and the user's own sign-in. If the user has it, use it first; it drives an editor that is open, so think of the window.
- **Licence**: a Personal licence is made by signing in to the Hub, by the user. Lines about `com.unity.editor.headless` "was not found" stood in the log of both runs; the line that decides is the one above. Unity writes that its paid Build Server licence now covers agents and automation; whether Personal may be used unattended is not clear from the pages read [D].
- **Administrator rights**: Unity warns that it "is running with Administrator privileges, which is not supported" when the agent's shell has them [T].
- **Exit codes of a test run**: 0 good, 2 tests failed, 3 the run broke, 4 unknown platform [read in the source of Test Framework 1.6.0]. **A second editor** on the same project ends with "It looks like another Unity instance is running with this project open."
- **The version of the project decides what exists.** The newest installed here, 6000.2.8f1, has no screen-space reflections, no GTAO and no Surface Cache GI in URP [read in its package folder]; the table above is 6.7.
- **Without internet**: packages come from Unity's server, but the editor folder has copies in `Editor/Data/Resources/PackageManager/Editor/*.tgz`; `"com.unity.inputsystem": "file:C:/.../com.unity.inputsystem-1.14.2.tgz"` in `Packages/manifest.json` takes that copy.

Pages: docs.unity.com/en-us/engine/6000.7/manual: whats-new/unity67, unity-editor/command-line-arguments/editor, render-pipelines/choose-a-render-pipeline/feature-comparison, test-framework reference-command-line; docs.unity.com/en-us/unity-cli/reference.

## Unreal

All of it from documentation (pages of 5.9) or general knowledge, **nothing tried**. Costs before the start: Visual Studio with C++, about 100 GB, the first shader compilation [K]. Installing it is the user's decision.

```
UE="C:/Program Files/Epic Games/UE_5.9/Engine";  P=C:/Game/MyGame.uproject
"$UE/Build/BatchFiles/Build.bat" MyGameEditor Win64 Development -Project=$P -WaitMutex                          # compile the C++ [K]
"$UE/Binaries/Win64/UnrealEditor-Cmd.exe" $P -run=pythonscript -script="C:/Game/Tools/make_assets.py"          # editor work by Python, fast, no level loaded [D1]
"$UE/Binaries/Win64/UnrealEditor-Cmd.exe" $P -ExecCmds="Automation RunTest MyGame;Quit" -unattended -nullrhi -nosplash -nosound -stdout -ReportExportPath=C:/Game/report   # [D2]
"$UE/Build/BatchFiles/RunUAT.bat" RunUnreal -test=UE.EditorAutomation -runtest=MyGame -project=$P -build=editor # the same through Gauntlet [D3]
"$UE/Binaries/Win64/UnrealEditor.exe" $P /Game/Maps/Arena -game -RenderOffscreen -ResX=1280 -ResY=720 -unattended -stdout -HarnessDo="1 shot start; 2 press W; 4 shot moved"
"$UE/Build/BatchFiles/RunUAT.bat" BuildCookRun -project=$P -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory=C:/Game/out   # [D4], archive by users' reports
"$UE/Binaries/Win64/UnrealInsights.exe" -OpenTraceFile=run.utrace -AutoQuit -NoUI -ExecOnAnalysisCompleteCmd="TimingInsights.ExportThreads C:/Game/threads.csv"      # [D5]
```
- **Pictures**: console `HighResShot 1920x1080 filename=...`, `Shot`; they land in `Saved/Screenshots` [D6]. **Frame time**: `-csvCaptureFrames=600`, or `csvprofile start` and `stop`; the table lands in `Saved/Profiling/CSV` [D, page of 4.27]. **Errors**: read the log yourself; no exit code for failed tests is documented.
- **Timed input**: `kits/engines/UnrealHarness.cpp` is the idea of the other two harnesses in C++, never compiled. Inside, `InjectInputForAction` of Enhanced Input "runs modifiers and triggers" as real keys would [D7]. For tests in code there is CQTest with `FInputTestActions` [D8]. The Automation Driver clicks in the interface; it knows no controller, and Epic does not develop it further for things in the scene [D9].
- **What is text**: C++, `.ini`, `.uproject`, data tables from CSV or JSON, Python. **What is binary**: maps, Blueprints, materials, Niagara, animation. Work in the editor directly if you do it well ([dated.md](dated.md)). Ways round: all rules in C++; make levels, materials and data by Python in the editor, so that a script can make them again (Python does not run in the game [D1]); one parent material by hand or by `MaterialEditingLibrary`, with your shader in a `.ush` file that a Custom node includes; Niagara: take a system of the engine and set its user parameters from C++.
- **New in 5.8 and 5.9: Unreal MCP**, made by Epic, marked experimental: a server inside the editor on `http://127.0.0.1:8000/mcp`, with tools for actors, Blueprints, materials, Niagara, screenshots; from the command line `-ModelContextProtocolStartServer`; it has no password, so only on the own computer [D10]. If the user has 5.9, try this before writing tools for Blueprints.
- **Browser**: export by WebAssembly and WebGPU is experimental in 5.9 [D]. Do not promise it.

Pages, all under dev.epicgames.com/documentation/unreal-engine/: D1 scripting-the-unreal-editor-using-python, D2 run-automation-tests-in-unreal-engine, D3 running-gauntlet-tests-in-unreal-engine, D4 remote-windows-deployment-in-unreal-engine, D6 taking-screenshots-in-unreal-engine, D7 API: IEnhancedInputSubsystemInterface/InjectInputForAction, D8 cqtest-test-framework-for-unreal-engine, D9 automation-driver-in-unreal-engine, D10 unreal-mcp-in-unreal-editor. D5: forums.unrealengine.com/t/1882278. The page with all command-line switches could not be read by a program (empty without a browser): `-unattended`, `-nullrhi`, `-RenderOffscreen`, `-stdout` are confirmed only by users' reports.

## Godot 4

Complete in `engine.py`: `import`, `check`, `test`, `play`, `export` [T]. Scenes, resources and shaders are text, so an agent can write everything. `AreaLight3D` came in 4.7, `Trail3D` and texture streaming in 4.8 [D]; contact shadows are there too [T]. Older tutorials, and an agent's memory, say that they do not exist. C# projects need the .NET 10 SDK since 4.8 [D].

## three.js

**Vendor it.** A game must not need the internet. Downloading needs the user's yes; name the file, the source (npm package `three`, or `build/` in the GitHub repository at the tag r188) and the size. MIT licence: keep the notice. Since the build was split it is no longer one file [D]:

- WebGL: `three.module.js` (675 KB) and `three.core.js` (1.5 MB) side by side. WebGPU: `three.webgpu.js` (1.4 MB), `three.core.js`, `three.nodes.js` (1.1 MB), `three.tsl.js` (10 KB). r188 has no minified files; packing them into one file is a job for a bundler such as esbuild. From `examples/jsm` copy only the addons you use, and the files they import. For WebGPU let `three` itself point to `three.webgpu.js` in the import map, or the addons load a second copy of the library.

```html
<script type="importmap">{"imports": {"three": "./lib/three.module.js", "three/addons/": "./lib/jsm/"}}</script>
<script type="module">import * as THREE from "three"; ... globalThis.game = { scene, player, state };   // the test door: web_play can read and set it</script>
```
```
python -m http.server 8931 --bind 127.0.0.1        # modules do not load from file:// ("blocked by CORS policy") [T]
node web_play.mjs open http://localhost:8931/index.html
node web_play.mjs do "until globalThis.game; shot start; hold w 800; shot moved; eval game.player.position.x; errors; fps 2000"
```
To hand over a page that opens by a double click, bundle everything into one classic script inside the HTML file: `npx esbuild main.js --bundle --format=iife --minify --outfile=game.js` [K] (a download, so ask first), then paste `game.js` between script tags. Without any download: plain canvas or `kits/light`, which are pasted as they are.

- **Renderer**: the manual calls `WebGPURenderer` still experimental, and `WebGLRenderer` maintained but without large new features [D]. Small game, or shaders written in GLSL: WebGL. Computed particles, `SSGINode`, new effects: WebGPU, which falls back to WebGL 2 by itself; `forceWebGL: true` tests that path. In WebGPU `ShaderMaterial`, `onBeforeCompile` and `EffectComposer` do not work; one writes TSL [D]. `web_play.mjs` gets a real WebGPU device from Chrome without any flag, and its pictures show it (RTX 3070 Ti) [T]. Test with `--flags "--disable-gpu"` too: many players have less.
- **The jerk when something appears for the first time** [T]: switching a light on with `visible = true` rebuilds every material in the scene. Keep spare lights in the scene at `intensity = 0` and raise that instead. New things: add them while loading, draw one frame, take them out again. Measured with r184 on a strong card, 24 materials, shader cache bypassed, middle of five runs: light shown 1,254 ms, light raised 1.7 ms; six new materials cold 294 ms, after `renderer.compile` 6 ms, after one drawn frame 1.6 ms. A spare light at zero is still calculated in every frame: keep a few, not dozens.
- **A model too heavy for a browser** [T]: first throw out the movements the game does not use, then [glTF-Transform](https://gltf-transform.dev) (MIT, a download of about 53 MB, ask first): `npx @gltf-transform/cli optimize in.glb out.glb --compress meshopt --texture-compress webp --texture-size 2048 --simplify false`; the loader needs `setMeshoptDecoder`. A figure of 24.8 MB with 168 movements became 11.2 MB and looked the same, no bone more than 2.2 mm off. With ten movements, 1024 pictures and `--simplify true --simplify-ratio 0.25 --simplify-error 0.01` it was 2.1 MB and was read in 39 ms instead of 297: the same from four metres, a creased face at 80 cm. So thin out only what stays far away. Tried in three.js only.
- **After-effects**: WebGPU: `const pipe = new THREE.RenderPipeline(renderer), c = pass(scene, camera).getTextureNode(); pipe.outputNode = c.add(bloom(c));` and `pipe.render()` in the loop (called `PostProcessing` before r183; `bloom` from `three/addons/tsl/display/BloomNode.js`). WebGL: `EffectComposer`, `RenderPass`, `UnrealBloomPass`, and `OutputPass` at the end, else the colours are wrong.
- **Physics** (sizes are whole packages with all variants): Rapier `@dimforge/rapier3d-compat` 0.21.0, Apache-2.0, 15 MB, the usual choice; Jolt `jolt-physics` 1.1.2, MIT, 47 MB, soft bodies and vehicles; cannon-es 0.20.0, MIT, 0.8 MB, plain JavaScript, last release 0.20.0 in August 2022 [K], enough for crates. The addon `RapierPhysics.js` loads Rapier from a CDN: change its path to your copy.
- **Solved problems** you need not write (licences read in December 2026, none of these was tried here; each is one more thing to load, learn and keep):

| Need | Library | Licence | Write it yourself when |
|---|---|---|---|
| terrain, clouds, caves from noise | FastNoiseLite (one file, nearly every language) | MIT | twenty lines of value noise are enough |
| trees | EZ-Tree | MIT | the style is your own |
| particles with an editor | three.quarks | MIT | `kits/fx` or a handful of effects will do |
| ways round obstacles for walkers | Recast Navigation (also behind the big engines) | Zlib | the map is a grid: A* or a flow field |
| states, senses, steering of enemies | Yuka | MIT | mostly: enemies need three states and good tells |
| figures from VRM files | three-vrm | MIT | |
| walk and run for an imported figure | Mesh2Motion | MIT, its movements CC0 | a simple one: `kits/model/parts.py`, `loop()` |
| 2D game with scenes, tiles, input | Phaser | MIT | one screen on a canvas |
| music that follows the game | Tone.js | MIT | `kits/sound` has a bed with a tension |
| music from a text, on your own card | ACE-Step 1.5 (from about 12 GB of graphics memory for the large model) | MIT | |
| several players: rooms, common state | Colyseus (needs a server that somebody pays) | MIT | two on one computer |
| levels, pixel art | Tiled, Pixelorama (programs) | see page, MIT | |
| desktop or phone app from a web game | Tauri, Capacitor | Apache-2.0, MIT | a zip is enough |
| uploading to itch.io | butler | MIT | only after the user's yes: it publishes |

- **Usual mistakes**: colour textures without `colorSpace = SRGBColorSpace`; speed per picture instead of per second (screens have 60 to 240); a new geometry or material in each frame, never `dispose()`d; hundreds of meshes instead of `InstancedMesh`; `setPixelRatio(devicePixelRatio)` without a limit of 2; near plane 0.001 and flickering surfaces; sound before the first click.

Sources: threejs.org/manual (WebGPURenderer, Post-Processing), github.com/mrdoob/three.js/wiki/Migration-Guide, registry.npmjs.org.

## A self-made engine

Worth it when the game is 2D or simple 3D and small; when its one idea does not fit a ready engine (every grain simulated, thousands of units in lockstep, a strange projection, 13 KB); when it must start in a second in a web page; or when the user wants to learn exactly this. "Less overhead" alone is no reason. For realistic 3D, count what a ready engine gives for nothing against what you can build in the time you have, on one proven piece and not from a feeling. Say honestly what will be missing: an editor, exports, consoles, importers, other people's answers.

The smallest honest set, in this order. Each is playable before the next begins:
1. **Fixed step.** Add the real time to an account, at most 0.25 s of it; while there is 1/60 s in it, call `step()`; draw with the rest as blend between the last two states (gafferongames.com, "Fix Your Timestep").
2. **State apart from pictures.** `step(state, input)` knows no screen and takes its chance from a seeded generator in the state. Then a match runs without drawing in seconds, saving is writing the state, and a replay is the list of inputs.
3. **Test door.** Start in any level, take timed input into the same queue as real input, save a picture, print values, quit with an exit code. Before the first level, not after.
4. **Input** as named actions, with key, mouse, pad and touch behind them. 5. **Draw**: sprites or meshes in batches, one camera, text. 6. **Frame timer**: middle and worst of the last 200 pictures, for step and draw apart, on a key.
7. **Assets**: load all at the start, by name, with one clear error for a missing file. 8. **Sound**: few voices, volume groups, never two equal sounds in one picture. 9. **Saves** with a version number.
Then make the game; more engine when the game asks for it. Editor: use a ready one (Tiled, LDtk, Blender) and read its files.

Take instead of write: window, input and pad (SDL3, or the browser), physics (Rapier, Jolt, Box2D), fonts, image and sound formats, tuning windows (Dear ImGui). What people regret by their own account: features nobody needed before there was a game; physically based light before the simple one was quick; conversion of assets as a separate tool that artists could not use; no scene system from the beginning (frodoalaska.github.io/why-i-abandoned-my-3d-game-engine). What people praise: small tools that fit one game, and control over old projects (noelberry.ca/posts/making_games_in_2025).
