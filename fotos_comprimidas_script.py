import os
import time
from PIL import Image
import piexif
from win32_setctime import setctime # Nueva librería para Windows

# Ruta de tu carpeta de pruebas
carpeta_pruebas = r"C:\Entorno_Pruebas_Calidad\178098"

# Archivo donde se guardará el registro (log)
archivo_log = r"C:\Entorno_Pruebas_Calidad\registro_optimizacion.txt"

def registrar_log(mensaje):
    """Guarda los mensajes en un archivo de texto con la fecha y hora."""
    fecha_hora = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(archivo_log, "a", encoding="utf-8") as f:
        f.write(f"[{fecha_hora}] {mensaje}\n")
    print(mensaje)

def optimizar_imagenes_in_place(directorio, calidad=60, peso_minimo_kb=300):
    archivos_procesados = 0
    archivos_ignorados = 0
    peso_liberado_kb = 0

    registrar_log("--- Iniciando proceso de optimización in-place ---")

    for raiz, directorios, archivos in os.walk(directorio):
        for archivo in archivos:
            if archivo.lower().endswith(('.jpg', '.jpeg')):
                ruta_completa = os.path.join(raiz, archivo)

                try:
                    # 1. Obtener peso original y LAS 3 FECHAS DE WINDOWS
                    peso_original = os.path.getsize(ruta_completa) / 1024
                    fecha_acceso = os.path.getatime(ruta_completa)
                    fecha_modificacion = os.path.getmtime(ruta_completa)
                    fecha_creacion = os.path.getctime(ruta_completa) # Captura la fecha de "Creado"

                    # 2. Ignorar si ya pesa menos del mínimo
                    if peso_original < peso_minimo_kb:
                        archivos_ignorados += 1
                        continue

                    # 3. Abrir la imagen y extraer EXIF interno
                    img = Image.open(ruta_completa)
                    exif_bytes = b""
                    if "exif" in img.info:
                        try:
                            exif_dict = piexif.load(img.info["exif"])
                            exif_bytes = piexif.dump(exif_dict)
                        except Exception:
                            pass

                    # 4. Guardar temporal y cerrar original
                    ruta_temp = ruta_completa + ".tmp"
                    img.save(ruta_temp, "JPEG", optimize=True, quality=calidad, exif=exif_bytes)
                    img.close() 

                    # 5. Reemplazar el archivo
                    os.replace(ruta_temp, ruta_completa)
                    
                    # 6. RESTAURAR LAS 3 FECHAS EN LA PESTAÑA GENERAL
                    # Restaura "Modificado" y "Último acceso"
                    os.utime(ruta_completa, (fecha_acceso, fecha_modificacion))
                    # Restaura "Creado"
                    setctime(ruta_completa, fecha_creacion)
                    
                    # 7. Calcular métricas
                    peso_nuevo = os.path.getsize(ruta_completa) / 1024
                    peso_liberado_kb += (peso_original - peso_nuevo)
                    archivos_procesados += 1

                except Exception as e:
                    registrar_log(f"Error procesando {archivo}: {e}")
                    if os.path.exists(ruta_completa + ".tmp"):
                        os.remove(ruta_completa + ".tmp")

    espacio_mb = peso_liberado_kb / 1024
    registrar_log(f"Imágenes procesadas y sobrescritas: {archivos_procesados}")
    registrar_log(f"Imágenes ignoradas (ya optimizadas): {archivos_ignorados}")
    registrar_log(f"Espacio total liberado: {espacio_mb:.2f} MB")
    registrar_log("--- Proceso finalizado ---\n")

# Ejecutar la función
optimizar_imagenes_in_place(carpeta_pruebas)