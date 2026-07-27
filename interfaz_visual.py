import os
import json
import tkinter as tk
from tkinter import messagebox, ttk
from fotos_comprimidas_script import procesar_directorio_masivo

# Configuración
RUTA_BASE = r"Z:\Ruta\Hacia\Fotos_Calidad" 
HISTORIAL_FILE = "historial_optimizacion.json"

def cargar_historial():
    if os.path.exists(HISTORIAL_FILE):
        with open(HISTORIAL_FILE, "r") as f:
            return json.load(f)
    return []

def guardar_historial(nuevas_rutas):
    historial = cargar_historial()
    historial.extend(nuevas_rutas)
    with open(HISTORIAL_FILE, "w") as f:
        json.dump(historial, f, indent=4)

def esta_procesada(ruta):
    """Verifica si la ruta o alguna de sus carpetas padre ya fue procesada."""
    if ruta in historial_actual or os.path.basename(ruta) in historial_actual:
        return True
        
    directorio_actual = os.path.dirname(ruta)
    while directorio_actual and directorio_actual != ruta:
        if directorio_actual in historial_actual:
            return True
        ruta_previa = directorio_actual
        directorio_actual = os.path.dirname(directorio_actual)
        if ruta_previa == directorio_actual: 
            break
            
    return False

def ejecutar_optimizacion():
    seleccionadas = []
    
    def buscar_seleccionados(item):
        texto = tree.item(item, 'text')
        if texto.startswith('☑ '):
            seleccionadas.append(tree.item(item, 'values')[0])
        for child in tree.get_children(item):
            buscar_seleccionados(child)

    for item in tree.get_children(''):
        buscar_seleccionados(item)
    
    if not seleccionadas:
        messagebox.showwarning("Aviso", "No has seleccionado ninguna carpeta para procesar.")
        return

    btn_ejecutar.config(state="disabled", text="Procesando...")
    root.update()

    try:
        for ruta in seleccionadas:
            procesar_directorio_masivo(ruta)
        
        guardar_historial(seleccionadas)
        messagebox.showinfo("Éxito", f"Optimización finalizada en {len(seleccionadas)} carpeta(s).\nRevisa reporte_compresion.log para detalles.")
        
        root.destroy()
        iniciar_interfaz()
        
    except Exception as e:
        messagebox.showerror("Error", f"Ocurrió un error inesperado:\n{e}")
        btn_ejecutar.config(state="normal", text="Ejecutar Optimización")

def toggle_check(event):
    elemento = tree.identify_element(event.x, event.y)
    if elemento == "indicator":
        return
        
    item = tree.identify_row(event.y)
    if not item: 
        return
        
    tags = tree.item(item, 'tags')
    if 'disabled' in tags: 
        return

    texto = tree.item(item, 'text')
    if texto.startswith('☐ '):
        tree.item(item, text=texto.replace('☐ ', '☑ ', 1))
    elif texto.startswith('☑ '):
        tree.item(item, text=texto.replace('☑ ', '☐ ', 1))

def cargar_subcarpetas(event):
    item = tree.focus()
    if not item: 
        return
        
    children = tree.get_children(item)
    # Si detecta el elemento falso, lo borra y lee el directorio
    if len(children) == 1 and tree.item(children[0], 'text') == 'Cargando...':
        ruta_padre = tree.item(item, 'values')[0]
        tree.delete(children[0]) 
        
        try:
            # os.scandir es inmensamente más rápido en unidades de red
            with os.scandir(ruta_padre) as entradas:
                carpetas = [entrada.name for entrada in entradas if entrada.is_dir()]
            
            carpetas.sort() # Ordenar alfabéticamente para navegación más limpia
            
            for carpeta in carpetas:
                ruta_completa = os.path.join(ruta_padre, carpeta)
                
                fue_procesada = esta_procesada(ruta_completa)
                estado = 'disabled' if fue_procesada else 'normal'
                
                prefijo = '[-] ' if estado == 'disabled' else '☐ '
                color = 'gray' if estado == 'disabled' else 'black'
                
                oid = tree.insert(item, 'end', text=f"{prefijo}{carpeta}", values=[ruta_completa], tags=(estado,))
                tree.tag_configure(estado, foreground=color)
                
                # Se asume que tiene subcarpetas para evitar congelamientos en red
                if estado == 'normal':
                    tree.insert(oid, 'end', text='Cargando...')
        except PermissionError:
            pass

def iniciar_interfaz():
    global root, tree, btn_ejecutar, historial_actual
    
    historial_actual = cargar_historial()
    
    root = tk.Tk()
    root.title("Optimizador de Fotografías - Calidad")
    root.geometry("600x650")
    
    tk.Label(root, text=f"Directorio Raíz: {RUTA_BASE}", font=("Arial", 10, "bold"), pady=10).pack()
    tk.Label(root, text="▸ Clic en la flecha para ver subcarpetas.\n▸ Clic en el nombre para marcar/desmarcar (☐ / ☑).", pady=5).pack()

    frame_tree = tk.Frame(root)
    frame_tree.pack(fill="both", expand=True, padx=20, pady=5)
    
    scrollbar = ttk.Scrollbar(frame_tree)
    scrollbar.pack(side="right", fill="y")
    
    tree = ttk.Treeview(frame_tree, yscrollcommand=scrollbar.set, selectmode="none")
    tree.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=tree.yview)
    
    tree.heading('#0', text='Explorador de Carpetas', anchor='w')
    
    tree.bind('<Button-1>', toggle_check)
    tree.bind('<<TreeviewOpen>>', cargar_subcarpetas)
    
    if os.path.exists(RUTA_BASE):
        try:
            with os.scandir(RUTA_BASE) as entradas:
                carpetas = [entrada.name for entrada in entradas if entrada.is_dir()]
            
            carpetas.sort()
            
            for carpeta in carpetas:
                ruta_completa = os.path.join(RUTA_BASE, carpeta)
                
                fue_procesada = esta_procesada(ruta_completa)
                estado = 'disabled' if fue_procesada else 'normal'
                
                prefijo = '[-] ' if estado == 'disabled' else '☐ '
                color = 'gray' if estado == 'disabled' else 'black'
                
                oid = tree.insert('', 'end', text=f"{prefijo}{carpeta}", values=[ruta_completa], tags=(estado,))
                tree.tag_configure(estado, foreground=color)
                
                if estado == 'normal':
                    tree.insert(oid, 'end', text='Cargando...')
        except PermissionError:
            pass
    else:
        tree.insert('', 'end', text="Ruta base no encontrada. Verifica RUTA_BASE.")

    btn_ejecutar = tk.Button(root, text="Ejecutar Optimización", command=ejecutar_optimizacion, bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), pady=10)
    btn_ejecutar.pack(pady=15)

    root.mainloop()

if __name__ == "__main__":
    iniciar_interfaz()