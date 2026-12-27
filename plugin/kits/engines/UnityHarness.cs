// NOT RUN YET (23 December 2026): it compiles in Unity 6000.2.8f1, but playing, pictures and builds were never tried, because no valid Unity licence was active.
// One file to drop into a Unity project (Assets/UnityHarness.cs). Plays the game with timed input, saves pictures, prints values, quits with an exit code.
// It is compiled only in the editor and in development builds, so a release never ships it. Without its switches on the command line it does nothing.
//
//   Editor (batch mode, no -quit):  Unity -batchmode -projectPath P -logFile - -executeMethod UnityHarness.Play  -harnessDo "STEPS" [-harnessScene Assets/x.unity]
//   Development build:              Game.exe -logFile - -screen-fullscreen 0 -screen-width 1280 -screen-height 720 -harnessDo "STEPS"
//   Make a build:                   Unity -batchmode -projectPath P -logFile - -executeMethod UnityHarness.Build -harnessBuild OUT/Game.exe [-harnessDev]
//   Only compile and import:        Unity -batchmode -projectPath P -logFile - -executeMethod UnityHarness.Check
//
// More switches: -harnessOut DIR (pictures; default harness_shots) | -harnessStep 60 (game time goes on by 1/60 s per picture, however slow the computer is)
//                -harnessLimit 300 (seconds of real time, then exit code 3) | -harnessDo @FILE (steps from a file)
// Exit codes: 0 good, 1 errors or exceptions were logged or a step failed, 2 could not start, 3 time limit.
//
// STEPS: "seconds command; seconds command; ...". X Y are window pixels from the top left. Times count from the first frame of the scene.
//   shot NAME | strip NAME COUNT GAP | press KEY | release KEY | key KEY (names of the enum Key: W, Space, LeftShift, UpArrow, Digit1, Escape ...)
//   move X Y | click X Y [right] | down X Y [right] | up X Y [right] | drag X Y X2 Y2 SECONDS | look DX DY SECONDS | wheel DY | stick LX LY RX RY | pad BUTTON (South, Start ...)
//   eval PATH | until PATH [== != < > <= >= VALUE] (60 s) | call PATH ARGS... | fps SECONDS (real frame times, draw calls, memory)
//   PATH: Object.member.member | Object/Component.member | Type.member (static, or of the first such component in the scene). Example: Player.position.y, Game.score, Time.timeScale
//
// Input goes in through the package com.unity.inputsystem (Player Settings, Active Input Handling: "Input System Package" or "Both").
// The old class UnityEngine.Input takes no input from code: a game that reads Input.GetKey cannot be played by this file.
#if UNITY_EDITOR || DEVELOPMENT_BUILD
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEngine;
using UnityEngine.SceneManagement;
using Unity.Profiling;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
#endif
#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.SceneManagement;
#endif

public class UnityHarness : MonoBehaviour
{
    static string Arg(string name, string otherwise = null)
    {
        var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, name);
        return i >= 0 && i + 1 < a.Length ? a[i + 1] : otherwise;
    }
    static bool Has(string name) => Environment.GetCommandLineArgs().Contains(name);
    static void Say(string s) => Debug.LogFormat(LogType.Log, LogOption.NoStacktrace, null, "{0}", "HARNESS " + s);
    static float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);

    // ------------------------------------------------------------------ playing
    int bad; float clock, step; string dir; double began; float limit; bool ended;
    readonly List<(float at, string cmd, string[] a)> steps = new();

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Begin()
    {
        if (Arg("-harnessDo") == null) return;
        var g = new GameObject("UnityHarness") { hideFlags = HideFlags.HideInHierarchy }; DontDestroyOnLoad(g); g.AddComponent<UnityHarness>();
    }

    void Awake()
    {
        var text = Arg("-harnessDo"); if (text.StartsWith("@")) text = File.ReadAllText(text.Substring(1));
        foreach (var s in text.Split(';', '\n').Select(x => x.Trim()).Where(x => x != ""))
        {
            var p = s.Split((char[])null, StringSplitOptions.RemoveEmptyEntries);
            if (p.Length < 2 || !float.TryParse(p[0], NumberStyles.Float, CultureInfo.InvariantCulture, out var at)) { Say("BAD STEP (needs a time first): " + s); Quit(2); return; }
            steps.Add((at, p[1], p.Skip(2).ToArray()));
        }
        dir = Path.GetFullPath(Arg("-harnessOut", "harness_shots")); Directory.CreateDirectory(dir);
        limit = F(Arg("-harnessLimit", "300")); step = F(Arg("-harnessStep", "0")); if (step > 0) { step = 1 / step; Time.captureDeltaTime = step; }
        Application.runInBackground = true; began = Time.realtimeSinceStartupAsDouble;
        Application.logMessageReceived += Heard; OpenDevices();
        Say($"start: {Application.unityVersion}, {SystemInfo.graphicsDeviceType}, {SystemInfo.graphicsDeviceName}, {Screen.width}x{Screen.height}, batch {Application.isBatchMode}, scene {SceneManager.GetActiveScene().name}");
        StartCoroutine(Run());
    }

    void Heard(string text, string stack, LogType t)
    {
        if (t == LogType.Log || t == LogType.Warning) return;
        bad++; if (bad <= 20) Say($"SEEN {t}: {text.Split('\n')[0]} {stack.Split('\n').FirstOrDefault(l => l.Contains(".cs:"))}");
    }

    void Update()
    {
        clock += step > 0 ? step : Time.unscaledDeltaTime;                    // a paused game (timeScale 0) must not stop the script
        if (Time.realtimeSinceStartupAsDouble - began > limit && !ended) { Say($"TIME LIMIT of {limit} s, {steps.Count} steps left"); Quit(3); }
    }

    IEnumerator Run()
    {
        yield return null; clock = 0;
        foreach (var s in steps.OrderBy(x => x.at))
        {
            while (clock < s.at) yield return null;
            float t0 = clock; string wrong = null; var todo = new Stack<IEnumerator>(); todo.Push(Do(s.cmd, s.a));
            while (todo.Count > 0)                                            // stepped by hand: an exception inside a coroutine would end the run without a word
            {
                bool more = false; try { more = todo.Peek().MoveNext(); } catch (Exception x) { wrong = (x.InnerException ?? x).Message; break; }
                if (!more) todo.Pop(); else if (todo.Peek().Current is IEnumerator inner) todo.Push(inner); else yield return todo.Peek().Current;
            }
            if (wrong != null) { bad++; Say($"FAILED {s.at} {s.cmd} {string.Join(" ", s.a)}: {wrong}"); }
            if (s.cmd is "strip" or "until" or "fps" or "drag" or "look") clock = t0;     // later steps move back by as much as these took
        }
        yield return null; Quit(bad > 0 ? 1 : 0);
    }

    void Quit(int code)
    {
        if (ended) return; ended = true; CloseDevices(); Say($"end: exit code {code}, {bad} errors");
#if UNITY_EDITOR
        EditorApplication.Exit(code);
#else
        Application.Quit(code);
#endif
    }

    IEnumerator Do(string cmd, string[] a)
    {
        switch (cmd)
        {
            case "shot": { Texture2D t = null; yield return Picture(x => t = x); Save(t, a.Length > 0 ? a[0] : "shot"); break; }
            case "strip":
                {
                    int n = a.Length > 1 ? int.Parse(a[1]) : 6, cols = Mathf.Min(n, 4); float gap = a.Length > 2 ? F(a[2]) : 0.1f; Texture2D sheet = null; int w = 0, h = 0, rows = (n + cols - 1) / cols;
                    for (int i = 0; i < n; i++)
                    {
                        float next = clock + gap; Texture2D t = null; yield return Picture(x => t = x);
                        if (sheet == null) { w = t.width / 2; h = t.height / 2; sheet = new Texture2D(w * cols, h * rows, TextureFormat.RGB24, false); }
                        var small = new Color[w * h]; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) small[y * w + x] = t.GetPixelBilinear((x + .5f) / w, (y + .5f) / h);
                        sheet.SetPixels(i % cols * w, (rows - 1 - i / cols) * h, w, h, small); Destroy(t);
                        while (clock < next) yield return null;
                    }
                    Save(sheet, a[0]); break;
                }
            case "eval": Say($"eval {a[0]} = {Text(Value(a[0]))}"); break;
            case "until":
                {
                    double end = Time.realtimeSinceStartupAsDouble + 60; string what = string.Join(" ", a);
                    while (!True(a)) { if (Time.realtimeSinceStartupAsDouble > end) throw new Exception("did not happen in 60 s"); yield return null; }
                    Say($"until {what}: yes, after {clock:0.00} s"); break;
                }
            case "call": Say($"call {a[0]} = {Text(Call(a[0], a.Skip(1).ToArray()))}"); break;
            case "fps":
                {
                    var ms = new List<float>(); float want = a.Length > 0 ? F(a[0]) : 2;
                    using var draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count"); using var tris = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
                    using var gc = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Allocated In Frame"); using var mem = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Total Used Memory");
                    using var main = ProfilerRecorder.StartNew(ProfilerCategory.Internal, "Main Thread", 1000);
                    double t0 = Time.realtimeSinceStartupAsDouble, last = t0;
                    while (last - t0 < want) { yield return null; double now = Time.realtimeSinceStartupAsDouble; ms.Add((float)(now - last) * 1000); last = now; }
                    ms.Sort(); float cpu = 0; for (int i = 0; i < main.Count; i++) cpu += main.GetSample(i).Value * 1e-6f / main.Count;
                    Say($"fps {ms.Count / (last - t0):0.0} | ms middle {ms[ms.Count / 2]:0.00}, 99 of 100 below {ms[(int)(ms.Count * .99f)]:0.00}, worst {ms[^1]:0.00} | main thread {cpu:0.00} ms | draw calls {draws.LastValue}, triangles {tris.LastValue}, garbage per frame {gc.LastValue} B, memory {mem.LastValue / 1048576} MB | vsync {QualitySettings.vSyncCount}");
                    break;
                }
            default: yield return Hands(cmd, a); break;
        }
    }

    // ------------------------------------------------------------------ pictures
    IEnumerator Picture(Action<Texture2D> done)
    {
        if (!Application.isBatchMode) { yield return new WaitForEndOfFrame(); done(ScreenCapture.CaptureScreenshotAsTexture()); yield break; }
        // Batch mode has no window and never reaches WaitForEndOfFrame: draw every camera into a texture. Overlay canvases are lent to the last camera.
        // IMGUI (OnGUI) and UI Toolkit panels are NOT in such a picture; use a development build to see those. The size is the editor's own idea of the screen, so that
        // a pixel of the picture is a pixel for a click.
        if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) throw new Exception("no pictures with -nographics");
        int w = Screen.width, h = Screen.height; var rt = new RenderTexture(w, h, 24);
        var cams = Camera.allCameras.Where(c => c.targetTexture == null).OrderBy(c => c.depth).ToArray(); if (cams.Length == 0) throw new Exception("no camera in the scene");
        foreach (var c in cams) c.targetTexture = rt;
        var lent = FindObjectsByType<Canvas>(FindObjectsSortMode.None).Where(c => c.isRootCanvas && c.renderMode == RenderMode.ScreenSpaceOverlay).ToArray();
        foreach (var c in lent) { c.renderMode = RenderMode.ScreenSpaceCamera; c.worldCamera = cams[^1]; c.planeDistance = cams[^1].nearClipPlane * 1.5f; }
        if (lent.Length > 0) Canvas.ForceUpdateCanvases();
        foreach (var c in cams) c.Render();
        var was = RenderTexture.active; RenderTexture.active = rt; var t = new Texture2D(w, h, TextureFormat.RGB24, false); t.ReadPixels(new Rect(0, 0, w, h), 0, 0); t.Apply(); RenderTexture.active = was;
        foreach (var c in lent) { c.renderMode = RenderMode.ScreenSpaceOverlay; c.worldCamera = null; }
        foreach (var c in cams) c.targetTexture = null;
        rt.Release(); Destroy(rt); done(t); yield return null;
    }

    void Save(Texture2D t, string name)
    {
        var f = Path.Combine(dir, name + ".png"); File.WriteAllBytes(f, t.EncodeToPNG());
        var p = t.GetPixels32(); int first = p[0].r << 16 | p[0].g << 8 | p[0].b; bool one = p.All(c => (c.r << 16 | c.g << 8 | c.b) == first);
        Say($"SHOT {f} {t.width}x{t.height} at {clock:0.00} s{(one ? "  WARNING: every pixel has the same colour" : "")}"); if (one) bad++; Destroy(t);
    }

    // ------------------------------------------------------------------ values
    const BindingFlags ALL = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;

    static object Get(object o, Type t, string name)
    {
        for (var b = t; b != null; b = b.BaseType)
        {
            if (b.GetField(name, ALL) is { } f && (f.IsStatic || o != null)) return f.GetValue(o);
            if (b.GetProperty(name, ALL) is { } p && p.GetIndexParameters().Length == 0 && (p.GetMethod?.IsStatic == true || o != null)) return p.GetValue(o);
        }
        throw new MissingMemberException($"{t.Name} has no '{name}'");
    }

    // The thing in front of the first dot: an object of the scene (with /Component), else a type.
    static (object o, Type t, string[] rest) Root(string path)
    {
        var p = path.Split('.'); var who = p[0].Split('/'); var g = GameObject.Find(who[0]);
        if (g != null && who.Length > 1) { var c = g.GetComponent(who[1]) ?? throw new Exception($"{who[0]} has no component {who[1]}"); return (c, c.GetType(), p.Skip(1).ToArray()); }
        if (g != null)
        {
            if (p.Length == 1) return (g, typeof(GameObject), new string[0]);
            foreach (object c in g.GetComponents<MonoBehaviour>().Cast<object>().Concat(g.GetComponents<Component>()).Append(g))
                if (c != null) try { Get(c, c.GetType(), p[1]); return (c, c.GetType(), p.Skip(1).ToArray()); } catch (MissingMemberException) { }
            throw new Exception($"nothing on '{who[0]}' has '{p[1]}'");
        }
        var t = AppDomain.CurrentDomain.GetAssemblies().OrderBy(a => a.GetName().Name.StartsWith("Assembly-CSharp") ? 0 : a.GetName().Name.StartsWith("UnityEngine") ? 1 : 2)
            .SelectMany(a => { try { return a.GetTypes(); } catch (ReflectionTypeLoadException) { return Type.EmptyTypes; } }).FirstOrDefault(x => x.Name == who[0]) ?? throw new Exception($"no object and no type called '{who[0]}'");
        return (typeof(Component).IsAssignableFrom(t) ? FindFirstObjectByType(t) : null, t, p.Skip(1).ToArray());
    }

    static object Value(string path) { var (o, t, rest) = Root(path); foreach (var m in rest) { o = Get(o, t, m); if (o == null) return null; t = o.GetType(); } return o; }

    static object Call(string path, string[] a)
    {
        var (o, t, rest) = Root(path); for (int i = 0; i < rest.Length - 1; i++) { o = Get(o, t, rest[i]); t = o.GetType(); }
        var m = t.GetMethods(ALL).FirstOrDefault(x => x.Name == rest[^1] && x.GetParameters().Length == a.Length) ?? throw new Exception($"no method {rest[^1]} with {a.Length} arguments");
        return m.Invoke(o, m.GetParameters().Select((q, i) => Convert.ChangeType(a[i], q.ParameterType, CultureInfo.InvariantCulture)).ToArray());
    }

    static string Text(object o) => o switch { null => "null", Vector3 v => v.ToString("0.###"), Vector2 v => v.ToString("0.###"), string s => s, ICollection c => $"{c.Count} items", IFormattable f => f.ToString(null, CultureInfo.InvariantCulture), _ => o.ToString() };

    static bool True(string[] a)
    {
        object v = null; try { v = Value(a[0]); } catch (Exception) { if (a.Length < 3) return false; }        // it may not exist yet
        if (a.Length < 3) return v switch { null => false, bool b => b, UnityEngine.Object u => u != null, _ => Convert.ToDouble(v) != 0 };
        bool num = double.TryParse(a[2], NumberStyles.Float, CultureInfo.InvariantCulture, out var y) && v is IConvertible && v is not string; double x = num ? Convert.ToDouble(v) : 0;
        return a[1] switch { "==" => num ? x == y : Text(v) == a[2], "!=" => num ? x != y : Text(v) != a[2], ">" => num && x > y, "<" => num && x < y, ">=" => num && x >= y, "<=" => num && x <= y, _ => throw new Exception("unknown comparison " + a[1]) };
    }

    // ------------------------------------------------------------------ input
#if ENABLE_INPUT_SYSTEM
    Keyboard keyboard; Mouse mouse; Gamepad pad; readonly HashSet<Key> held = new(); MouseState hand; readonly List<InputDevice> silenced = new(); InputSettings.BackgroundBehavior before;

    void OpenDevices()
    {
        before = InputSystem.settings.backgroundBehavior; InputSystem.settings.backgroundBehavior = InputSettings.BackgroundBehavior.IgnoreFocus;     // the hidden window never has the focus
#if UNITY_EDITOR
        InputSystem.settings.editorInputBehaviorInPlayMode = InputSettings.EditorInputBehaviorInPlayMode.AllDeviceInputAlwaysGoesToGameView;
#endif
        foreach (var d in InputSystem.devices.ToArray()) if (d.enabled) { InputSystem.DisableDevice(d); silenced.Add(d); }                            // the person's own mouse must not play along
        keyboard = InputSystem.AddDevice<Keyboard>("HarnessKeyboard"); mouse = InputSystem.AddDevice<Mouse>("HarnessMouse"); keyboard.MakeCurrent(); mouse.MakeCurrent();
    }

    void CloseDevices()
    {
        if (keyboard == null) return; InputSystem.settings.backgroundBehavior = before; foreach (var d in silenced) if (d.added) InputSystem.EnableDevice(d);
        InputSystem.RemoveDevice(keyboard); InputSystem.RemoveDevice(mouse); if (pad != null) InputSystem.RemoveDevice(pad);
    }

    static Key Name(string s)
    {
        if (s.Length == 1 && char.IsDigit(s[0])) s = "Digit" + s;
        return Enum.TryParse<Key>(s, true, out var k) ? k : throw new Exception($"no key called '{s}' (use the names of UnityEngine.InputSystem.Key)");
    }

    void Keys() => InputSystem.QueueStateEvent(keyboard, new KeyboardState(held.ToArray()));
    void Point(float x, float y, Vector2 delta) { hand.position = new Vector2(x, Height - y); hand.delta = delta; hand.scroll = default; InputSystem.QueueStateEvent(mouse, hand); }
    static float Height => Screen.height;
    void Finger(string[] a, bool down) { hand = hand.WithButton(a.Contains("right") ? MouseButton.Right : a.Contains("middle") ? MouseButton.Middle : MouseButton.Left, down); Point(F(a[0]), F(a[1]), default); }

    IEnumerator Hands(string cmd, string[] a)
    {
        switch (cmd)
        {
            case "press": held.Add(Name(a[0])); Keys(); break;
            case "release": held.Remove(Name(a[0])); Keys(); break;
            case "key": held.Add(Name(a[0])); Keys(); yield return Rest(0.06f); held.Remove(Name(a[0])); Keys(); break;
            case "move": Point(F(a[0]), F(a[1]), default); break;
            case "down": Point(F(a[0]), F(a[1]), default); yield return null; Finger(a, true); break;
            case "up": Finger(a, false); break;
            case "click": Point(F(a[0]), F(a[1]), default); yield return null; yield return null; Finger(a, true); yield return Rest(0.05f); Finger(a, false); break;
            case "wheel": hand.delta = default; hand.scroll = new Vector2(0, F(a[0])); InputSystem.QueueStateEvent(mouse, hand); hand.scroll = default; break;
            case "drag":
                {
                    float t0 = clock, s = a.Length > 4 ? Mathf.Max(F(a[4]), .02f) : .3f; Vector2 p = new(F(a[0]), F(a[1])), q = new(F(a[2]), F(a[3])), last = p;
                    Point(p.x, p.y, default); yield return null; Finger(new[] { a[0], a[1] }, true); yield return null;
                    while (clock - t0 < s) { var m = Vector2.Lerp(p, q, (clock - t0) / s); Point(m.x, m.y, new Vector2(m.x - last.x, last.y - m.y)); last = m; yield return null; }
                    Point(q.x, q.y, new Vector2(q.x - last.x, last.y - q.y)); yield return null; Finger(new[] { a[2], a[3] }, false); break;
                }
            case "look":                                                      // mouse movement for games that capture the mouse; positive DY looks down, as a hand would
                {
                    float t0 = clock, s = a.Length > 2 ? Mathf.Max(F(a[2]), .02f) : .2f, was = 0; float x = hand.position.x, y = Height - hand.position.y;
                    while (was < 1) { float k = Mathf.Clamp01((clock - t0 + Mathf.Max(Time.unscaledDeltaTime, step)) / s); Point(x, y, new Vector2(F(a[0]), -F(a[1])) * (k - was)); was = k; yield return null; }
                    break;
                }
            case "stick": Pad(); InputSystem.QueueStateEvent(pad, new GamepadState { leftStick = new(F(a[0]), F(a[1])), rightStick = a.Length > 3 ? new(F(a[2]), F(a[3])) : default }); break;
            case "pad": Pad(); InputSystem.QueueStateEvent(pad, new GamepadState((GamepadButton)Enum.Parse(typeof(GamepadButton), a[0], true))); yield return Rest(0.06f); InputSystem.QueueStateEvent(pad, new GamepadState()); break;
            default: throw new Exception("unknown command");
        }
        yield return null;
    }
    void Pad() { pad ??= InputSystem.AddDevice<Gamepad>("HarnessPad"); pad.MakeCurrent(); }
    IEnumerator Rest(float s) { float t = clock + s; do yield return null; while (clock < t); }
#else
    void OpenDevices() { }
    void CloseDevices() { }
    IEnumerator Hands(string cmd, string[] a) => throw new Exception("no input possible: this project uses the old Input Manager only. Add com.unity.inputsystem and set Active Input Handling to Both, or give the game its own door (call)");
#endif

    // ------------------------------------------------------------------ the editor's part
#if UNITY_EDITOR
    public static void Check()
    {
        int gone = 0; foreach (var s in EditorBuildSettings.scenes) if (!File.Exists(s.path)) { gone++; Say("MISSING SCENE " + s.path); }
        foreach (var p in AssetDatabase.FindAssets("t:Prefab", new[] { "Assets" }).Select(AssetDatabase.GUIDToAssetPath))
            if (AssetDatabase.LoadAssetAtPath<GameObject>(p) is { } g) { int n = g.GetComponentsInChildren<Transform>(true).Sum(t => GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject)); if (n > 0) { gone += n; Say($"MISSING SCRIPT on prefab {p}: {n}"); } }
        foreach (var p in AssetDatabase.FindAssets("t:Shader", new[] { "Assets" }).Select(AssetDatabase.GUIDToAssetPath))
            if (ShaderUtil.ShaderHasError(AssetDatabase.LoadAssetAtPath<Shader>(p))) { gone++; foreach (var m in ShaderUtil.GetShaderMessages(AssetDatabase.LoadAssetAtPath<Shader>(p))) Say($"SHADER {p}({m.line}): {m.message}"); }
        Say($"check: scripts compile, {gone} other problems"); EditorApplication.Exit(gone > 0 ? 1 : 0);
    }

    static string FirstScene() => Arg("-harnessScene") ?? EditorBuildSettings.scenes.FirstOrDefault(s => s.enabled)?.path;

    public static void Play()
    {
        var s = FirstScene(); if (s == null || !File.Exists(s)) { Say("no scene: give -harnessScene Assets/x.unity or put one in the build settings"); EditorApplication.Exit(2); return; }
        EditorSceneManager.OpenScene(s); EditorApplication.EnterPlaymode();             // Begin() takes over when play mode has started
    }

    public static void Build()
    {
        bool dev = Has("-harnessDev"); int code = 1;
        var host = Application.platform switch { RuntimePlatform.OSXEditor => BuildTarget.StandaloneOSX, RuntimePlatform.LinuxEditor => BuildTarget.StandaloneLinux64, _ => BuildTarget.StandaloneWindows64 };
        var o = new BuildPlayerOptions
        {
            locationPathName = Path.GetFullPath(Arg("-harnessBuild", "Build/Game.exe")), target = dev ? host : EditorUserBuildSettings.activeBuildTarget,     // a build to test on must run here, also for a phone game
            scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(), options = dev ? BuildOptions.Development : BuildOptions.None
        };
        o.targetGroup = BuildPipeline.GetBuildTargetGroup(o.target); if (Arg("-harnessScene") != null) o.scenes = o.scenes.Where(x => x != FirstScene()).Prepend(FirstScene()).ToArray();
        if (o.scenes.Length == 0) { Say("no scene in the build settings: give -harnessScene Assets/x.unity"); EditorApplication.Exit(2); return; }
        string name = PlayerSettings.productName;
        if (dev) PlayerSettings.productName = name + " harness";                         // its own saves and PlayerPrefs: both follow the product name
        try
        {
            var r = BuildPipeline.BuildPlayer(o).summary; code = r.result == UnityEditor.Build.Reporting.BuildResult.Succeeded ? 0 : 1;
            Say($"build {r.result}: {r.outputPath}, {r.totalSize / 1048576f:0.0} MB, {r.totalTime.TotalSeconds:0} s, {r.totalErrors} errors, {r.totalWarnings} warnings");
        }
        finally { PlayerSettings.productName = name; AssetDatabase.SaveAssets(); }       // put back before Exit, which would end the process first and leave the test name in the project
        EditorApplication.Exit(code);
    }
#endif
}
#endif
