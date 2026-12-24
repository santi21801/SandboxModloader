# ==============================================================================
#  DATOS DE TU MOD  (Cambia esto con los datos de tu mod)
# ==============================================================================
NOMBRE = "Mi Mod"
AUTOR = "Tu Nombre"
VERSION = "1.0"
DESCRIPCION = "Descripcion corta de tu mod"

# ==============================================================================
#  TU CODIGO AQUI  (Solo edita esta seccion)
# ==============================================================================
def mi_mod():
    pass

    # --- EJEMPLOS RAPIDOS (quita el '#' para usarlos) ---
    #
    # 1. Crear una ventana y abrirla desde el menu principal:
    # crear_pestana("principal", "Menu de Mi Mod", 440)
    # texto("principal", "Bienvenido a mi mod en SFS 1.7!")
    # boton("principal", "Mostrar aviso", lambda: mensaje("Hola mundo!"))
    # boton("principal", "Cerrar", lambda: cerrar_pestana("principal"))
    # boton_inicio("Mi Mod", lambda: abrir_pestana("principal"))
    #
    # 2. Ejecutar algo al pulsar una tecla (ej. tecla G):
    # al_pulsar("G", lambda: mensaje("Pulsaste la tecla G!"))
    #
    # 3. Mover partes seleccionadas en el editor:
    # al_pulsar("Up", lambda: mover_partes(0, 0.5))

# ==============================================================================
#  NO TOCAR DE AQUI HACIA ABAJO
#  Motor de funciones simples para SandboxMods V2
# ==============================================================================
import clr, System
from System import AppDomain

for _asm in AppDomain.CurrentDomain.GetAssemblies():
    if _asm.GetName().Name.startswith("UnityEngine.") or _asm.GetName().Name == "Assembly-CSharp":
        try: clr.AddReference(_asm)
        except Exception: pass

from UnityEngine import Input, KeyCode, Vector2, Object, Component

_ventanas = {}
_teclas = []
_bucle = []
_estado = {"tecla_cerrar": KeyCode.F9}

# --- Ventanas y botones ---
def crear_pestana(id_p, titulo, ancho=420):
    """Crea una ventana nativa de SFS."""
    _ventanas[id_p] = {"titulo": titulo, "ancho": ancho, "items": [], "obj": None}

def texto(id_p, contenido):
    """Agrega una linea de texto a una pestana."""
    if id_p in _ventanas:
        _ventanas[id_p]["items"].append(("texto", contenido, None))

def boton(id_p, texto_btn, funcion):
    """Agrega un boton clicable a una pestana."""
    if id_p in _ventanas:
        _ventanas[id_p]["items"].append(("boton", texto_btn, funcion))

def abrir_pestana(id_p):
    """Abre una pestana por su ID."""
    if id_p not in _ventanas: return
    v = _ventanas[id_p]
    if v["obj"] is None:
        alto = 95 + sum(44 if t == "texto" else 54 for t, _, _ in v["items"])
        win = api.create_window(NOMBRE + "_" + id_p, v["titulo"], v["ancho"], alto)
        for tipo, cont, fn in v["items"]:
            if tipo == "texto":
                api.add_label(win, cont, v["ancho"] - 40, 36)
            elif tipo == "boton":
                api.add_button(win, cont, fn, v["ancho"] - 40, 44)
        v["obj"] = win
    else:
        api.create_window(NOMBRE + "_" + id_p, v["titulo"], v["ancho"], 300)

def cerrar_pestana(id_p):
    """Cierra una pestana por su ID."""
    if id_p in _ventanas:
        api.close_window(NOMBRE + "_" + id_p)

def cerrar_todas():
    """Cierra todas las pestanas abiertas."""
    api.close_all_windows()

def boton_inicio(texto_btn, funcion):
    """Agrega un boton nativo al menu principal."""
    api.add_home_button(texto_btn, funcion)

# --- Avisos y controles ---
def mensaje(aviso):
    """Muestra un aviso en pantalla."""
    api.message(str(aviso))

def log(texto_log):
    """Escribe un mensaje en Player.log."""
    api.log(str(texto_log))

def al_pulsar(tecla, funcion):
    """Ejecuta una funcion al pulsar una tecla."""
    kc = getattr(KeyCode, str(tecla), None) or getattr(KeyCode, str(tecla).upper(), None)
    if kc is not None:
        _teclas.append((kc, funcion))

def tecla_cerrar(tecla):
    """Cambia la tecla que cierra las ventanas (F9 por defecto)."""
    kc = getattr(KeyCode, str(tecla), None) or getattr(KeyCode, str(tecla).upper(), None)
    if kc is not None:
        _estado["tecla_cerrar"] = kc

def cada_frame(funcion):
    """Ejecuta una funcion en cada fotograma."""
    _bucle.append(funcion)

def escena():
    """Devuelve el nombre de la escena actual."""
    return api.scene()

def recargar():
    """Recarga todos los mods .py (igual que pulsar Z)."""
    api.reload()

# --- Utilidades del editor de cohetes ---
def partes_seleccionadas():
    """Devuelve la lista de partes seleccionadas al construir."""
    try:
        for comp in Object.FindObjectsOfType(Component):
            if comp.GetType().FullName == "SFS.Builds.PartGrid":
                sel = getattr(comp, "selectedParts", None)
                if sel is not None:
                    return list(sel)
    except Exception:
        pass
    return []

def cuantas_partes():
    """Cantidad de partes seleccionadas."""
    return len(partes_seleccionadas())

def mover_partes(x, y):
    """Mueve las partes seleccionadas en X e Y."""
    partes = partes_seleccionadas()
    if len(partes) == 0:
        mensaje("Selecciona una parte primero")
        return
    for p in partes:
        try:
            pos = p.Position
            p.Position = Vector2(pos.x + x, pos.y + y)
        except Exception:
            pass

# --- Ejecucion inmediata al cargar ---
mi_mod()

def update():
    if Input.GetKeyDown(_estado["tecla_cerrar"]):
        cerrar_todas()
    for kc, fn in _teclas:
        if Input.GetKeyDown(kc):
            try: fn()
            except Exception as e: log("Error en tecla: " + str(e))
    for fn in _bucle:
        try: fn()
        except Exception as e: log("Error en bucle: " + str(e))
