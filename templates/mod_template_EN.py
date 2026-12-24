# ==============================================================================
#  YOUR MOD INFO  (Edit this section)
# ==============================================================================
NOMBRE = "My Mod"
AUTOR = "Your Name"
VERSION = "1.0"
DESCRIPCION = "Short description of your mod"

# ==============================================================================
#  WRITE YOUR CODE HERE  (Only edit this section)
# ==============================================================================
def my_mod():
    pass

    # --- QUICK EXAMPLES (remove '#' to test them) ---
    #
    # 1. Create a native SFS window and open it from the main menu:
    # create_tab("main", "My Mod Menu", 440)
    # text("main", "Welcome to my mod in SFS 1.7!")
    # button("main", "Show Notice", lambda: message("Hello world!"))
    # button("main", "Close", lambda: close_tab("main"))
    # home_button("My Mod", lambda: open_tab("main"))
    #
    # 2. Run code when pressing a key (e.g. G key):
    # on_key("G", lambda: message("You pressed G!"))
    #
    # 3. Move selected parts in the rocket builder:
    # on_key("Up", lambda: move_parts(0, 0.5))

# ==============================================================================
#  DO NOT EDIT BELOW THIS LINE
#  Easy Modding Engine for SandboxMods V2
# ==============================================================================
import clr, System
from System import AppDomain

for _asm in AppDomain.CurrentDomain.GetAssemblies():
    if _asm.GetName().Name.startswith("UnityEngine.") or _asm.GetName().Name == "Assembly-CSharp":
        try: clr.AddReference(_asm)
        except Exception: pass

from UnityEngine import Input, KeyCode, Vector2, Object, Component

_tabs = {}
_keys = []
_loop = []
_state = {"close_key": KeyCode.F9}

# --- Windows & Buttons ---
def create_tab(tab_id, title, width=420):
    """Creates a native SFS window."""
    _tabs[tab_id] = {"title": title, "width": width, "items": [], "obj": None}

def text(tab_id, content):
    """Adds a line of text inside a tab."""
    if tab_id in _tabs:
        _tabs[tab_id]["items"].append(("text", content, None))

def button(tab_id, btn_text, func):
    """Adds a clickable button inside a tab."""
    if tab_id in _tabs:
        _tabs[tab_id]["items"].append(("button", btn_text, func))

def open_tab(tab_id):
    """Opens a tab by its ID."""
    if tab_id not in _tabs: return
    v = _tabs[tab_id]
    if v["obj"] is None:
        height = 95 + sum(44 if t == "text" else 54 for t, _, _ in v["items"])
        win = api.create_window(NOMBRE + "_" + tab_id, v["title"], v["width"], height)
        for kind, content, fn in v["items"]:
            if kind == "text":
                api.add_label(win, content, v["width"] - 40, 36)
            elif kind == "button":
                api.add_button(win, content, fn, v["width"] - 40, 44)
        v["obj"] = win
    else:
        api.create_window(NOMBRE + "_" + tab_id, v["title"], v["width"], 300)

def close_tab(tab_id):
    """Closes a tab by its ID."""
    if tab_id in _tabs:
        api.close_window(NOMBRE + "_" + tab_id)

def close_all():
    """Closes all open mod tabs."""
    api.close_all_windows()

def home_button(btn_text, func):
    """Adds a native button to the main menu."""
    api.add_home_button(btn_text, func)

# --- Notices & Controls ---
def message(notice):
    """Shows an on-screen message banner."""
    api.message(str(notice))

def log(log_text):
    """Writes a message to Player.log."""
    api.log(str(log_text))

def on_key(key_name, func):
    """Runs a function when a key is pressed."""
    kc = getattr(KeyCode, str(key_name), None) or getattr(KeyCode, str(key_name).upper(), None)
    if kc is not None:
        _keys.append((kc, func))

def close_key(key_name):
    """Changes the key used to close all windows (F9 by default)."""
    kc = getattr(KeyCode, str(key_name), None) or getattr(KeyCode, str(key_name).upper(), None)
    if kc is not None:
        _state["close_key"] = kc

def every_frame(func):
    """Runs a function continuously on every frame."""
    _loop.append(func)

def scene():
    """Returns the current scene name."""
    return api.scene()

def reload():
    """Reloads all .py mods (same as pressing Z)."""
    api.reload()

# --- Rocket Builder Utilities ---
def selected_parts():
    """Returns a list of selected parts in the rocket builder."""
    try:
        for comp in Object.FindObjectsOfType(Component):
            if comp.GetType().FullName == "SFS.Builds.PartGrid":
                sel = getattr(comp, "selectedParts", None)
                if sel is not None:
                    return list(sel)
    except Exception:
        pass
    return []

def count_parts():
    """Returns the number of currently selected parts."""
    return len(selected_parts())

def move_parts(x, y):
    """Moves all selected parts by X and Y."""
    parts = selected_parts()
    if len(parts) == 0:
        message("Select a part first")
        return
    for p in parts:
        try:
            pos = p.Position
            p.Position = Vector2(pos.x + x, pos.y + y)
        except Exception:
            pass

# --- Immediate execution on load ---
my_mod()

def update():
    if Input.GetKeyDown(_state["close_key"]):
        close_all()
    for kc, fn in _keys:
        if Input.GetKeyDown(kc):
            try: fn()
            except Exception as e: log("Key error: " + str(e))
    for fn in _loop:
        try: fn()
        except Exception as e: log("Loop error: " + str(e))
