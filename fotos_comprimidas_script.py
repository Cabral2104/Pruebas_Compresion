import os
import logging
from PIL import Image, UnidentifiedImageError
import piexif
import win32_setctime

# 1. Configuración de la bitácora (Modo Silencioso)
# Cambiamos a nivel WARNING: solo registrará advertencias y errores.
logging.basicConfig(
    filename='reporte_compresion.log',
    level=logging.WARNING, 
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

def optimizar_imagen(ruta_archivo, peso_minimo_kb=300, calidad=70):
    try:
        peso_actual_kb = os.path.getsize(ruta_archivo) / 1024
        if peso_actual_kb < peso_minimo_kb:
            return 

        tiempos_originales = (os.path.getatime(ruta_archivo), os.path.getmtime(ruta_archivo))
        tiempo_creacion = os.path.getctime(ruta_archivo)

        with Image.open(ruta_archivo) as img:
            exif_bytes = b""
            if "exif" in img.info:
                try:
                    exif_dict = piexif.load(img.info["exif"])
                    exif_bytes = piexif.dump(exif_dict)
                except Exception as e_exif:
                    # Esto sí se registrará porque es un WARNING
                    logging.warning(f"EXIF corrupto ignorado en {ruta_archivo}: {e_exif}")
            
            img.save(ruta_archivo, format="JPEG", quality=calidad, exif=exif_bytes)

        os.utime(ruta_archivo, tiempos_originales)
        win32_setctime.setctime(ruta_archivo, tiempo_creacion)
        
        peso_nuevo_kb = os.path.getsize(ruta_archivo) / 1024
        
        # Esta línea se queda en el código, pero el sistema la ignorará 
        # gracias a que configuramos el log en nivel WARNING
        logging.info(f"Éxito: {ruta_archivo} (Reducido de {peso_actual_kb:.2f} KB a {peso_nuevo_kb:.2f} KB)")

    except PermissionError:
        logging.error(f"Archivo bloqueado o en uso: {ruta_archivo}")
    except UnidentifiedImageError:
        logging.error(f"Archivo corrupto o no es imagen: {ruta_archivo}")
    except OSError as e_os:
        logging.error(f"Error de sistema (posible ruta larga): {ruta_archivo} - {e_os}")
    except Exception as e:
        logging.error(f"Falla crítica en {ruta_archivo}: {e}")

def procesar_directorio_masivo(ruta_raiz):
    print(f"Iniciando escaneo en: {ruta_raiz}")
    # Estos prints se verán en consola si lo corres manual, pero no saturarán el .txt
    
    contador = 0
    for carpeta_actual, _, archivos in os.walk(ruta_raiz):
        for archivo in archivos:
            if archivo.lower().endswith(('.jpg', '.jpeg')):
                ruta_completa = os.path.join(carpeta_actual, archivo)
                optimizar_imagen(ruta_completa)
                
                contador += 1
                if contador % 1000 == 0:
                    print(f"{contador} archivos analizados...")
                    
    print("Proceso finalizado.")

if __name__ == "__main__":
    carpeta_prueba = r"C:\Entorno_Pruebas_Calidad\178112 TKE" 
    procesar_directorio_masivo(carpeta_prueba)