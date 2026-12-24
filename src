using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using SFS.UI;
using SFS.UI.ModGUI;
using TMPro;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using Type = SFS.UI.ModGUI.Type;

namespace Doorstop
{
    public static class Entrypoint
    {
        public static void Start()
        {
            SandboxMods.Entrypoint.Doorstop();
        }
    }
}

namespace SandboxMods
{
    public static class Entrypoint
    {
        private static bool _hooked;
        private static bool _started;

        public static void Doorstop()
        {
            if (_hooked) return;
            _hooked = true;
            SceneManager.sceneLoaded += OnFirstScene;
        }

        private static void OnFirstScene(Scene scene, LoadSceneMode mode)
        {
            if (_started) return;
            _started = true;
            SceneManager.sceneLoaded -= OnFirstScene;

            GameObject host = new GameObject("SandboxModsHost");
            UnityEngine.Object.DontDestroyOnLoad(host);
            host.AddComponent<SandboxHost>();
        }
    }

    public class ModEntry
    {
        public string Name;
        public string Author;
        public string Version;
        public string Description;
        public string FilePath;
        public bool IsPython;
        public bool Enabled;
        public string Error;
        public Texture2D Icon;
    }

    public class SandboxHost : MonoBehaviour
    {
        public static SandboxHost Instance { get; private set; }

        public string ModsFolder { get; private set; }
        public string PythonFolder { get; private set; }
        public string ScriptsFolder { get; private set; }
        private string _configFile;

        public readonly List<ModEntry> Entries = new List<ModEntry>();
        private readonly HashSet<string> _disabledSet = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        private readonly List<Tuple<string, Action>> _customHomeButtons = new List<Tuple<string, Action>>();
        private readonly List<GameObject> _spawnedHomeButtons = new List<GameObject>();
        private bool _homeInjected;

        private GameObject _uiHolder;
        private readonly Dictionary<string, Window> _windows = new Dictionary<string, Window>();
        private Window _managerWindow;

        private object _pyEngine;
        private object _pyOps;
        private MethodInfo _pyInvoke0;
        private string _pyInitError = "";
        private readonly List<object> _pyScopes = new List<object>();
        private PythonApi _pyApi;

        private void Awake()
        {
            if (Instance != null)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;

            string root = Directory.GetParent(Application.dataPath).FullName;
            ModsFolder = Path.Combine(root, "SandboxMods");
            PythonFolder = Path.Combine(ModsFolder, "PythonMods");
            ScriptsFolder = Path.Combine(PythonFolder, "scripts");
            _configFile = Path.Combine(ModsFolder, "desactivados.txt");

            Directory.CreateDirectory(ModsFolder);
            Directory.CreateDirectory(PythonFolder);
            Directory.CreateDirectory(ScriptsFolder);

            AppDomain.CurrentDomain.AssemblyResolve += ResolveDependency;
            SceneManager.sceneLoaded += OnSceneLoaded;

            LoadConfig();
            ScanAll();
        }

        private bool IsMenuScene()
        {
            string s = SceneManager.GetActiveScene().name;
            return s.StartsWith("Home", StringComparison.OrdinalIgnoreCase) || s.StartsWith("Base", StringComparison.OrdinalIgnoreCase);
        }

        private Assembly ResolveDependency(object sender, ResolveEventArgs args)
        {
            string shortName = new AssemblyName(args.Name).Name + ".dll";
            string[] searchPaths = new string[] { ModsFolder, PythonFolder };
            foreach (string dir in searchPaths)
            {
                string candidate = Path.Combine(dir, shortName);
                if (File.Exists(candidate))
                    return Assembly.LoadFrom(candidate);
            }
            return null;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            _homeInjected = false;
            _spawnedHomeButtons.Clear();
            _windows.Clear();
            _managerWindow = null;
            _uiHolder = null;
        }

        private void Update()
        {
            if (IsMenuScene() && !_homeInjected)
            {
                if (InjectHomeButtons())
                    _homeInjected = true;
            }

            if (Input.GetKeyDown(KeyCode.Z) || Input.GetKeyDown(KeyCode.F10))
            {
                ReloadPython();
            }

            if (_pyInvoke0 != null && _pyScopes.Count > 0)
            {
                InvokePythonHook("update");
            }
        }

        private void OnGUI()
        {
            if (_pyInvoke0 != null && _pyScopes.Count > 0)
            {
                InvokePythonHook("draw");
            }
        }

        private static string CleanStr(string s)
        {
            if (s == null) return "";
            int start = 0;
            int end = s.Length - 1;
            while (start <= end && char.IsWhiteSpace(s[start])) start++;
            while (end >= start && char.IsWhiteSpace(s[end])) end--;
            if (start > end) return "";
            return s.Substring(start, end - start + 1);
        }

        private static string StripQuotes(string s)
        {
            s = CleanStr(s);
            if (s.Length >= 2)
            {
                char first = s[0];
                char last = s[s.Length - 1];
                if ((first == '"' && last == '"') || (first == '\'' && last == '\''))
                {
                    return s.Substring(1, s.Length - 2);
                }
            }
            return s;
        }

        private static byte[] ReadBytesCompat(string path)
        {
            using (FileStream fs = new FileStream(path, FileMode.Open, FileAccess.Read))
            {
                byte[] buffer = new byte[fs.Length];
                int total = 0;
                while (total < buffer.Length)
                {
                    int read = fs.Read(buffer, total, buffer.Length - total);
                    if (read <= 0) break;
                    total += read;
                }
                return buffer;
            }
        }

        private static void AppendLogCompat(string path, string content)
        {
            using (FileStream fs = new FileStream(path, FileMode.Append, FileAccess.Write))
            using (StreamWriter sw = new StreamWriter(fs))
            {
                sw.Write(content);
            }
        }

        private void CallPyObject(object fn)
        {
            if (fn == null || _pyOps == null || _pyInvoke0 == null) return;
            if (_pyInvoke0.GetParameters().Length == 1)
                _pyInvoke0.Invoke(_pyOps, new object[] { fn });
            else
                _pyInvoke0.Invoke(_pyOps, new object[] { fn, new object[0] });
        }

        public Action WrapCallable(object callable)
        {
            if (callable == null) return null;
            Action act = callable as Action;
            if (act != null) return act;

            return delegate
            {
                try
                {
                    Delegate del = callable as Delegate;
                    if (del != null)
                    {
                        del.DynamicInvoke();
                        return;
                    }
                    CallPyObject(callable);
                }
                catch (Exception ex)
                {
                    Debug.Log("[SandboxMods] Error al ejecutar callback: " + ex.ToString());
                }
            };
        }

        public void AddHomeButton(string text, Action onClick)
        {
            for (int i = _customHomeButtons.Count - 1; i >= 0; i--)
            {
                if (_customHomeButtons[i].Item1 == text)
                    _customHomeButtons.RemoveAt(i);
            }
            _customHomeButtons.Add(Tuple.Create(text, onClick));
            if (IsMenuScene())
            {
                RebuildHomeButtons();
            }
        }

        public Window GetOrCreateWindow(string id, string title, int width, int height)
        {
            Window existing;
            if (_windows.TryGetValue(id, out existing) && existing != null)
            {
                existing.gameObject.SetActive(true);
                return existing;
            }

            EnsureHolder();
            int winId = 20000 + Math.Abs(id.GetHashCode()) % 100000;
            Window win = Builder.CreateWindow(_uiHolder.transform, winId, width, height, 0, 0, true, true, 1f, title);
            win.gameObject.name = "SandboxWin_" + id;
            win.CreateLayoutGroup(Type.Vertical, TextAnchor.UpperCenter, 12f, new RectOffset(15, 15, 15, 15));
            _windows[id] = win;
            return win;
        }

        public void CloseWindow(string id)
        {
            Window win;
            if (_windows.TryGetValue(id, out win) && win != null)
            {
                win.gameObject.SetActive(false);
            }
        }

        public void CloseAllWindows()
        {
            foreach (KeyValuePair<string, Window> kv in _windows)
            {
                if (kv.Value != null) kv.Value.gameObject.SetActive(false);
            }
        }

        private void EnsureHolder()
        {
            if (_uiHolder == null)
            {
                _uiHolder = Builder.CreateHolder(Builder.SceneToAttach.CurrentScene, "SandboxModsHolder");
            }
        }

        private void RebuildHomeButtons()
        {
            foreach (GameObject go in _spawnedHomeButtons)
            {
                if (go != null) DestroyImmediate(go);
            }
            _spawnedHomeButtons.Clear();

            SFS.UI.Button templateBtn = FindHomeTemplateButton();
            if (templateBtn != null)
            {
                Transform parent = templateBtn.transform.parent;
                for (int i = parent.childCount - 1; i >= 0; i--)
                {
                    Transform child = parent.GetChild(i);
                    if (child.name.StartsWith("SandboxBtn_"))
                    {
                        DestroyImmediate(child.gameObject);
                    }
                }
            }

            _homeInjected = InjectHomeButtons();
        }

        private bool InjectHomeButtons()
        {
            SFS.UI.Button templateBtn = FindHomeTemplateButton();
            if (templateBtn == null) return false;

            Transform parent = templateBtn.transform.parent;
            RectTransform templateRt = templateBtn.GetComponent<RectTransform>();

            for (int i = parent.childCount - 1; i >= 0; i--)
            {
                Transform child = parent.GetChild(i);
                if (child.name.StartsWith("SandboxBtn_"))
                {
                    DestroyImmediate(child.gameObject);
                }
            }
            _spawnedHomeButtons.Clear();

            RectMask2D rectMask = parent.GetComponent<RectMask2D>();
            if (rectMask != null) rectMask.enabled = false;
            Mask uiMask = parent.GetComponent<Mask>();
            if (uiMask != null) uiMask.enabled = false;

            List<Tuple<string, Action>> allButtons = new List<Tuple<string, Action>>();
            allButtons.Add(Tuple.Create("SandboxMods", (Action)ToggleManagerWindow));
            allButtons.AddRange(_customHomeButtons);

            List<RectTransform> existingRts = new List<RectTransform>();
            for (int i = 0; i < parent.childCount; i++)
            {
                Transform child = parent.GetChild(i);
                if (!child.gameObject.activeSelf || child.name.StartsWith("SandboxBtn_")) continue;
                RectTransform rt = child.GetComponent<RectTransform>();
                if (rt != null) existingRts.Add(rt);
            }

            existingRts.Sort(delegate(RectTransform a, RectTransform b)
            {
                return b.anchoredPosition.y.CompareTo(a.anchoredPosition.y);
            });

            float stepY = existingRts.Count >= 2
                ? Mathf.Abs(existingRts[0].anchoredPosition.y - existingRts[1].anchoredPosition.y)
                : (templateRt != null ? templateRt.rect.height + 12f : 65f);

            if (stepY < 45f) stepY = 65f;

            float startY = existingRts.Count > 0 ? existingRts[existingRts.Count - 1].anchoredPosition.y : 0f;
            float baseX = existingRts.Count > 0 ? existingRts[existingRts.Count - 1].anchoredPosition.x : 0f;

            bool hasLayoutGroup = parent.GetComponent<UnityEngine.UI.LayoutGroup>() != null;

            for (int i = 0; i < allButtons.Count; i++)
            {
                string label = allButtons[i].Item1;
                Action callback = allButtons[i].Item2;

                GameObject clone = Instantiate(templateBtn.gameObject, parent);
                clone.name = "SandboxBtn_" + label;
                clone.transform.SetAsLastSibling();

                foreach (Component comp in clone.GetComponentsInChildren<Component>(true))
                {
                    if (comp != null && comp.GetType().Name.Contains("Translat"))
                        DestroyImmediate(comp);
                }

                CleanOldEvents(clone);
                SFS.UI.Button sfsBtn = clone.GetComponentInChildren<SFS.UI.Button>(true);
                if (sfsBtn != null)
                {
                    sfsBtn.onClick += callback;
                }

                SetButtonText(clone, label);

                RectTransform cloneRt = clone.GetComponent<RectTransform>();
                if (cloneRt != null && templateRt != null)
                {
                    cloneRt.sizeDelta = templateRt.sizeDelta;
                    cloneRt.localScale = templateRt.localScale;
                    if (!hasLayoutGroup)
                    {
                        cloneRt.anchoredPosition = new Vector2(baseX, startY - stepY * (i + 1));
                    }
                }

                _spawnedHomeButtons.Add(clone);
            }

            if (hasLayoutGroup)
            {
                RectTransform parentRt = parent.GetComponent<RectTransform>();
                if (parentRt != null)
                {
                    LayoutRebuilder.ForceRebuildLayoutImmediate(parentRt);
                }
            }

            return true;
        }

        private SFS.UI.Button FindHomeTemplateButton()
        {
            foreach (SFS.UI.Button btn in FindObjectsByType<SFS.UI.Button>(FindObjectsSortMode.None))
            {
                if (!btn.gameObject.activeInHierarchy || btn.gameObject.name.StartsWith("SandboxBtn_"))
                    continue;

                string txt = "";
                TextAdapter adapter = btn.GetComponentInChildren<TextAdapter>(true);
                if (adapter != null) txt = adapter.Text;
                else
                {
                    TMP_Text tmp = btn.GetComponentInChildren<TMP_Text>(true);
                    if (tmp != null) txt = tmp.text;
                    else
                    {
                        Text uiText = btn.GetComponentInChildren<Text>(true);
                        if (uiText != null) txt = uiText.text;
                    }
                }

                txt = CleanStr(txt).ToLowerInvariant();
                if (txt == "settings" || txt == "ajustes" || txt == "credits" || txt == "creditos" || txt == "créditos" || txt == "play" || txt == "jugar")
                    return btn;
            }
            return null;
        }

        private void CleanOldEvents(GameObject go)
        {
            BindingFlags flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            foreach (Component comp in go.GetComponentsInChildren<Component>(true))
            {
                System.Type t = comp.GetType();
                while (t != null)
                {
                    foreach (FieldInfo f in t.GetFields(flags))
                    {
                        object val = f.GetValue(comp);
                        UnityEventBase uev = val as UnityEventBase;
                        if (uev != null)
                        {
                            uev.RemoveAllListeners();
                            for (int i = 0; i < uev.GetPersistentEventCount(); i++)
                                uev.SetPersistentListenerState(i, UnityEventCallState.Off);
                        }
                        else if (f.Name.Equals("onClick", StringComparison.OrdinalIgnoreCase) && val != null)
                        {
                            MethodInfo clear = val.GetType().GetMethod("Clear");
                            if (clear != null) clear.Invoke(val, null);
                            else if (val is Delegate) f.SetValue(comp, null);
                        }
                    }
                    t = t.BaseType;
                }
            }
        }

        private void SetButtonText(GameObject go, string text)
        {
            TextAdapter adapter = go.GetComponentInChildren<TextAdapter>(true);
            if (adapter != null)
            {
                adapter.Text = text;
                return;
            }
            TMP_Text tmp = go.GetComponentInChildren<TMP_Text>(true);
            if (tmp != null)
            {
                tmp.text = text;
                return;
            }
            Text uiText = go.GetComponentInChildren<Text>(true);
            if (uiText != null) uiText.text = text;
        }

        private List<string> ReadLinesCompat(string path, int maxLines)
        {
            List<string> result = new List<string>();
            using (FileStream fs = new FileStream(path, FileMode.Open, FileAccess.Read))
            using (StreamReader sr = new StreamReader(fs))
            {
                string line;
                while ((line = sr.ReadLine()) != null)
                {
                    result.Add(line);
                    if (maxLines > 0 && result.Count >= maxLines) break;
                }
            }
            return result;
        }

        private void LoadConfig()
        {
            _disabledSet.Clear();
            if (!File.Exists(_configFile)) return;
            foreach (string line in ReadLinesCompat(_configFile, 0))
            {
                string trimmed = CleanStr(line);
                if (!string.IsNullOrEmpty(trimmed)) _disabledSet.Add(trimmed);
            }
        }

        private void SaveConfig()
        {
            using (FileStream fs = new FileStream(_configFile, FileMode.Create, FileAccess.Write))
            using (StreamWriter sw = new StreamWriter(fs))
            {
                foreach (string item in _disabledSet)
                {
                    sw.WriteLine(item);
                }
            }
        }

        public void ScanAll()
        {
            Entries.Clear();
            ScanDllMods();
            InitPythonEngine();
            ScanPythonScripts();
        }

        private void ScanDllMods()
        {
            foreach (string dllPath in Directory.GetFiles(ModsFolder, "*.dll", SearchOption.AllDirectories))
            {
                if (dllPath.StartsWith(PythonFolder, StringComparison.OrdinalIgnoreCase)) continue;
                string fileName = Path.GetFileName(dllPath);
                if (fileName.Equals("SandboxMods.dll", StringComparison.OrdinalIgnoreCase)) continue;

                ModEntry entry = new ModEntry();
                entry.Name = Path.GetFileNameWithoutExtension(dllPath);
                entry.Author = "Desconocido";
                entry.Version = "1.0";
                entry.Description = "Code Mod (.dll)";
                entry.FilePath = dllPath;
                entry.IsPython = false;
                entry.Enabled = !_disabledSet.Contains(fileName);

                string iconPath = Path.Combine(Path.GetDirectoryName(dllPath), "icon.png");
                if (File.Exists(iconPath))
                {
                    Texture2D tex = new Texture2D(2, 2);
                    if (tex.LoadImage(ReadBytesCompat(iconPath))) entry.Icon = tex;
                }

                if (entry.Enabled)
                {
                    try
                    {
                        Assembly asm = Assembly.LoadFrom(dllPath);
                        bool loadedAny = false;

                        foreach (System.Type t in asm.GetTypes())
                        {
                            if (t.IsAbstract) continue;

                            MethodInfo staticLoad = t.GetMethod("Load", BindingFlags.Public | BindingFlags.Static, null, System.Type.EmptyTypes, null);
                            if (staticLoad != null)
                            {
                                staticLoad.Invoke(null, null);
                                loadedAny = true;
                                break;
                            }

                            MethodInfo instLoad = t.GetMethod("Load", BindingFlags.Public | BindingFlags.Instance, null, System.Type.EmptyTypes, null);
                            if (instLoad != null && t.GetConstructor(System.Type.EmptyTypes) != null)
                            {
                                object modObj = Activator.CreateInstance(t);
                                PropertyInfo dn = t.GetProperty("DisplayName");
                                if (dn != null) { object v = dn.GetValue(modObj, null); if (v != null) entry.Name = v.ToString(); }
                                PropertyInfo au = t.GetProperty("Author");
                                if (au != null) { object v = au.GetValue(modObj, null); if (v != null) entry.Author = v.ToString(); }
                                PropertyInfo mv = t.GetProperty("ModVersion");
                                if (mv != null) { object v = mv.GetValue(modObj, null); if (v != null) entry.Version = v.ToString(); }
                                PropertyInfo ds = t.GetProperty("Description");
                                if (ds != null) { object v = ds.GetValue(modObj, null); if (v != null) entry.Description = v.ToString(); }

                                PropertyInfo mf = t.GetProperty("ModFolder", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                                if (mf != null && mf.CanWrite) mf.SetValue(modObj, Path.GetDirectoryName(dllPath), null);

                                instLoad.Invoke(modObj, null);
                                loadedAny = true;
                                break;
                            }
                        }

                        if (!loadedAny)
                            entry.Error = "No tiene metodo publico Load()";
                    }
                    catch (Exception ex)
                    {
                        entry.Error = ex.InnerException != null ? ex.InnerException.Message : ex.Message;
                    }
                }

                Entries.Add(entry);
            }
        }

        private void InitPythonEngine()
        {
            _pyScopes.Clear();
            _pyApi = new PythonApi(this);
            _pyEngine = null;
            _pyOps = null;
            _pyInvoke0 = null;
            _pyInitError = "";

            try
            {
                string[] reqDlls = new string[] { "Microsoft.Scripting.dll", "Microsoft.Dynamic.dll", "IronPython.dll", "IronPython.Modules.dll" };
                foreach (string d in reqDlls)
                {
                    string p = Path.Combine(PythonFolder, d);
                    if (!File.Exists(p))
                    {
                        _pyInitError = "Falta: " + d;
                        return;
                    }
                    Assembly.LoadFrom(p);
                }

                Assembly ipyAsm = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(delegate(Assembly a)
                {
                    return a.GetName().Name == "IronPython";
                });
                System.Type pyHostType = ipyAsm != null ? ipyAsm.GetType("IronPython.Hosting.Python") : null;
                if (pyHostType == null)
                {
                    _pyInitError = "No se hallo IronPython.Hosting.Python";
                    return;
                }

                _pyEngine = pyHostType.GetMethod("CreateEngine", System.Type.EmptyTypes).Invoke(null, null);
                object runtime = _pyEngine.GetType().GetProperty("Runtime").GetValue(_pyEngine, null);
                MethodInfo loadAsm = runtime.GetType().GetMethod("LoadAssembly");

                foreach (Assembly asm in AppDomain.CurrentDomain.GetAssemblies())
                {
                    string n = asm.GetName().Name;
                    if (n == "Assembly-CSharp" || n.StartsWith("UnityEngine"))
                    {
                        try { loadAsm.Invoke(runtime, new object[] { asm }); } catch { }
                    }
                }

                _pyOps = _pyEngine.GetType().GetProperty("Operations").GetValue(_pyEngine, null);

                foreach (MethodInfo m in _pyOps.GetType().GetMethods())
                {
                    if (m.Name == "Invoke" && !m.IsGenericMethod)
                    {
                        ParameterInfo[] ps = m.GetParameters();
                        if (ps.Length == 1 && ps[0].ParameterType == typeof(object))
                        {
                            _pyInvoke0 = m;
                            break;
                        }
                    }
                }

                if (_pyInvoke0 == null)
                {
                    foreach (MethodInfo m in _pyOps.GetType().GetMethods())
                    {
                        if (m.Name == "Invoke" && !m.IsGenericMethod)
                        {
                            ParameterInfo[] ps = m.GetParameters();
                            if (ps.Length == 2 && ps[0].ParameterType == typeof(object) && ps[1].ParameterType.IsArray)
                            {
                                _pyInvoke0 = m;
                                break;
                            }
                        }
                    }
                }

                if (_pyInvoke0 == null)
                {
                    _pyInitError = "No se encontro ObjectOperations.Invoke";
                }
            }
            catch (Exception ex)
            {
                _pyInitError = ex.InnerException != null ? ex.InnerException.Message : ex.Message;
            }
        }

        private void ScanPythonScripts()
        {
            foreach (string pyPath in Directory.GetFiles(ScriptsFolder, "*.py"))
            {
                string fileName = Path.GetFileName(pyPath);
                ModEntry entry = new ModEntry();
                entry.Name = Path.GetFileNameWithoutExtension(pyPath);
                entry.Author = "Desconocido";
                entry.Version = "1.0";
                entry.Description = "Python Script (.py)";
                entry.FilePath = pyPath;
                entry.IsPython = true;
                entry.Enabled = !_disabledSet.Contains(fileName);

                ReadPythonMetadata(pyPath, entry);

                if (entry.Enabled)
                {
                    if (_pyEngine == null || _pyInvoke0 == null)
                    {
                        entry.Error = string.IsNullOrEmpty(_pyInitError) ? "Motor Python no iniciado" : _pyInitError;
                    }
                    else
                    {
                        try
                        {
                            object scope = _pyEngine.GetType().GetMethod("CreateScope", System.Type.EmptyTypes).Invoke(_pyEngine, null);
                            MethodInfo setVar = scope.GetType().GetMethod("SetVariable", new System.Type[] { typeof(string), typeof(object) });
                            setVar.Invoke(scope, new object[] { "api", _pyApi });

                            MethodInfo execFile = _pyEngine.GetType().GetMethod("ExecuteFile", new System.Type[] { typeof(string), scope.GetType() });
                            execFile.Invoke(_pyEngine, new object[] { pyPath, scope });

                            _pyScopes.Add(scope);
                            InvokeSingleScope(scope, "start");
                        }
                        catch (Exception ex)
                        {
                            entry.Error = ex.InnerException != null ? ex.InnerException.Message : ex.Message;
                            AppendLogCompat(Path.Combine(PythonFolder, "errores.txt"), fileName + "\n" + ex.ToString() + "\n\n");
                        }
                    }
                }

                Entries.Add(entry);
            }
        }

        private void ReadPythonMetadata(string path, ModEntry entry)
        {
            foreach (string rawLine in ReadLinesCompat(path, 25))
            {
                string t = CleanStr(rawLine);
                if (t.StartsWith("NOMBRE")) entry.Name = ExtractQuoted(t, entry.Name);
                else if (t.StartsWith("AUTOR")) entry.Author = ExtractQuoted(t, entry.Author);
                else if (t.StartsWith("VERSION")) entry.Version = ExtractQuoted(t, entry.Version);
                else if (t.StartsWith("DESCRIPCION")) entry.Description = ExtractQuoted(t, entry.Description);
            }
        }

        private string ExtractQuoted(string line, string fallback)
        {
            int idx = line.IndexOf('=');
            if (idx < 0) return fallback;
            string val = StripQuotes(line.Substring(idx + 1));
            return string.IsNullOrEmpty(val) ? fallback : val;
        }

        public void ReloadPython()
        {
            _customHomeButtons.Clear();
            foreach (KeyValuePair<string, Window> kv in _windows)
            {
                if (kv.Value != null) DestroyImmediate(kv.Value.gameObject);
            }
            _windows.Clear();

            Entries.RemoveAll(delegate(ModEntry e) { return e.IsPython; });
            InitPythonEngine();
            ScanPythonScripts();

            if (IsMenuScene())
            {
                RebuildHomeButtons();
            }

            if (MsgDrawer.main != null)
                MsgDrawer.main.Log("Python recargado: " + _pyScopes.Count + " script(s)");
        }

        private void InvokePythonHook(string funcName)
        {
            foreach (object scope in _pyScopes)
            {
                InvokeSingleScope(scope, funcName);
            }
        }

        private void InvokeSingleScope(object scope, string funcName)
        {
            try
            {
                if (_pyInvoke0 == null) return;
                MethodInfo contains = scope.GetType().GetMethod("ContainsVariable", new System.Type[] { typeof(string) });
                if (!(bool)contains.Invoke(scope, new object[] { funcName })) return;

                MethodInfo getVar = scope.GetType().GetMethod("GetVariable", new System.Type[] { typeof(string) });
                object fn = getVar.Invoke(scope, new object[] { funcName });
                CallPyObject(fn);
            }
            catch (Exception ex)
            {
                if (funcName == "start")
                    Debug.Log("[SandboxMods] Error en start(): " + ex.ToString());
            }
        }

        public void ToggleManagerWindow()
        {
            if (_managerWindow != null)
            {
                bool nextState = !_managerWindow.gameObject.activeSelf;
                _managerWindow.gameObject.SetActive(nextState);
                if (nextState)
                {
                    DestroyImmediate(_managerWindow.gameObject);
                    _managerWindow = null;
                }
                else
                {
                    return;
                }
            }

            EnsureHolder();

            int winWidth = 960;
            int winHeight = 680;
            _managerWindow = Builder.CreateWindow(_uiHolder.transform, 19999, winWidth, winHeight, 0, 0, false, false, 1f, "SandboxMods");
            _managerWindow.CreateLayoutGroup(Type.Vertical, TextAnchor.UpperCenter, 14f, new RectOffset(25, 25, 20, 20));

            Window scrollArea = Builder.CreateWindow(_managerWindow, 19998, winWidth - 50, winHeight - 155, 0, 0, false, false, 1f, "");
            scrollArea.CreateLayoutGroup(Type.Vertical, TextAnchor.UpperCenter, 10f, new RectOffset(12, 12, 12, 12));
            scrollArea.EnableScrolling(Type.Vertical);

            if (Entries.Count == 0)
            {
                Label emptyLbl = Builder.CreateLabel(scrollArea, winWidth - 90, 50, 0, 0, "No se encontraron mods en SandboxMods/");
                emptyLbl.TextAlignment = TextAlignmentOptions.Center;
            }
            else
            {
                foreach (ModEntry mod in Entries)
                {
                    BuildModCard(scrollArea, mod, winWidth - 85);
                }
            }

            Container bottomBar = Builder.CreateContainer(_managerWindow);
            bottomBar.CreateLayoutGroup(Type.Horizontal, TextAnchor.MiddleCenter, 18f);

            Builder.CreateButton(bottomBar, 270, 52, 0, 0, delegate
            {
                Application.OpenURL(new Uri(ModsFolder).AbsoluteUri);
            }, "Abrir Carpeta");

            Builder.CreateButton(bottomBar, 270, 52, 0, 0, delegate
            {
                ReloadPython();
                if (_managerWindow != null)
                {
                    DestroyImmediate(_managerWindow.gameObject);
                    _managerWindow = null;
                    ToggleManagerWindow();
                }
            }, "Recargar (Z)");

            Builder.CreateButton(bottomBar, 270, 52, 0, 0, delegate
            {
                _managerWindow.gameObject.SetActive(false);
            }, "Cerrar");
        }

        private void BuildModCard(Transform parent, ModEntry mod, int cardWidth)
        {
            Box card = Builder.CreateBox(parent, cardWidth, 118);
            card.CreateLayoutGroup(Type.Horizontal, TextAnchor.MiddleLeft, 14f, new RectOffset(14, 14, 10, 10));

            Box iconFrame = Builder.CreateBox(card, 92, 92);
            if (mod.Icon != null)
            {
                RawImage img = iconFrame.gameObject.AddComponent<RawImage>();
                img.texture = mod.Icon;
                img.raycastTarget = false;
            }
            else
            {
                Label badge = Builder.CreateLabel(iconFrame, 84, 84, 0, 0, mod.IsPython ? "PY" : "DLL");
                badge.TextAlignment = TextAlignmentOptions.Center;
            }

            int infoWidth = cardWidth - 260;
            Container infoCol = Builder.CreateContainer(card);
            infoCol.CreateLayoutGroup(Type.Vertical, TextAnchor.UpperLeft, 4f);

            Label titleLbl = Builder.CreateLabel(infoCol, infoWidth, 30, 0, 0, mod.Name + "  v" + mod.Version);
            titleLbl.TextAlignment = TextAlignmentOptions.MidlineLeft;

            string subText = "Autor: " + mod.Author + "  |  " + (mod.IsPython ? "Script Python" : "Code Mod");
            Label authorLbl = Builder.CreateLabel(infoCol, infoWidth, 24, 0, 0, subText);
            authorLbl.TextAlignment = TextAlignmentOptions.MidlineLeft;

            string descText = string.IsNullOrEmpty(mod.Error) ? mod.Description : ("Error: " + mod.Error);
            Label descLbl = Builder.CreateLabel(infoCol, infoWidth, 32, 0, 0, descText);
            descLbl.TextAlignment = TextAlignmentOptions.TopLeft;

            string fileName = Path.GetFileName(mod.FilePath);
            bool isPy = mod.IsPython;

            Builder.CreateToggleWithLabel(card, 115, 42, delegate
            {
                return !_disabledSet.Contains(fileName);
            }, delegate
            {
                if (_disabledSet.Contains(fileName)) _disabledSet.Remove(fileName);
                else _disabledSet.Add(fileName);
                SaveConfig();
                if (MsgDrawer.main != null)
                    MsgDrawer.main.Log(isPy ? "Pulsa Z para aplicar cambios" : "Reinicia el juego para aplicar");
            }, 0, 0, "");
        }
    }

    public class PythonApi
    {
        private readonly SandboxHost _host;
        public PythonApi(SandboxHost host) { _host = host; }

        public void message(string text)
        {
            if (MsgDrawer.main != null) MsgDrawer.main.Log(text);
        }

        public void log(string text)
        {
            Debug.Log("[PythonMod] " + text);
        }

        public string scene()
        {
            return SceneManager.GetActiveScene().name;
        }

        public void add_home_button(string text, object callback)
        {
            _host.AddHomeButton(text, _host.WrapCallable(callback));
        }

        public Window create_window(string id, string title, int width = 420, int height = 300)
        {
            return _host.GetOrCreateWindow(id, title, width, height);
        }

        public void close_window(string id)
        {
            _host.CloseWindow(id);
        }

        public void close_all_windows()
        {
            _host.CloseAllWindows();
        }

        public void add_label(Window win, string text, int width = 380, int height = 36)
        {
            if (win == null) return;
            Label lbl = Builder.CreateLabel(win, width, height, 0, 0, text);
            lbl.TextAlignment = TextAlignmentOptions.MidlineLeft;
        }

        public void add_button(Window win, string text, object callback, int width = 380, int height = 44)
        {
            if (win == null) return;
            Builder.CreateButton(win, width, height, 0, 0, _host.WrapCallable(callback), text);
        }

        public void reload()
        {
            _host.ReloadPython();
        }
    }
}
