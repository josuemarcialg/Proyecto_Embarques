import pandas as pd
import pdfplumber
import re #esta libreria sirve para poder buscar y extraer cosas especificas regex (regular expressions)
import os

os.system("cls" if os.name == "nt" else "clear")
def extraer_datos_pdf(ruta_pdf, contador_ot):
    """
    Extrae Vendor y OT SIEMPRE del nombre del archivo para garantizar estandarización.
    Extrae Facturas (3 formatos), Colli y Weight del interior del PDF.
    """
    lista_datos = []
    facturas_encontradas = set() #este set () no me permitira generar duplicados 
    colli = ""
    weight = ""
    
# ========================================================
    # 1. VENDOR Y OT (Lógica Inteligente)
    # ========================================================
    nombre_archivo = os.path.basename(ruta_pdf)  #de la ruta d:/doc/proyecto/stugartt 12345.pdf...etc quitara la ruta y se queda solo con el nombre
    #filtramos y estandarizamos los archivos a buscar
    # Quitamos la extensión .pdf y el .title() para normalizar
    temp_nombre = nombre_archivo.lower().replace(".pdf", "").strip() #lower convierte a minusculas, reemplazamos .pdf,  LoP1 2532672 pasa a lop1 2532672
    #strip  es para quitar los espacios al inicio y al final,, y lo guardamos en una varibale temporal: temp_nombre
    
    # BUSCAMOS LA OT: Secuencia de 5 o más números
    #match_ot sera una variable que guardara mi condicion de buscar los numeros del 0-9 , minimo 5 digitos y lo almaceno 
    match_ot = re.search(r"(\d{5,})", temp_nombre) #  /d: para buscar cualquier numero del 0-9    {5,} al menos 5 digitos seguidos, todo lo que esta en "()" lo agrupa  
    #aqui match_ot toma el valor de  2532672
    #Condicion 1
    if match_ot: #SÍ en la variable match_ot cumple 
        ot_numero = match_ot.group(1) #con esta instruccion va a extraer el grupo de numeros encontrados 2532672 y si la factura aparece como LoP1 2532672 quita el numero 2532672 y se queda solo con LoP1
        # EL TRUCO: Reemplazamos SOLO el número de la OT por nada
        # Así, si queda un "1" o "2" en el nombre, no se borra.
        vendor = temp_nombre.replace(ot_numero, "").strip() #aqui  temp_nombre (lop1 2532672) con el .replace hara que ot_numero (2532672) se vaya a nada es decir ""
        # y al final quedara lop1 y se almacena en vendor.
    else:
        ot_numero = "Sin_OT" 
        # Si no hay OT, borramos números solo por si acaso para el Vendor, es decri si solo viniera LoP1 
        vendor = re.sub(r'\d{2,}', '', temp_nombre).strip() #.sub es para sustituir texto re.sub(x,y) x= /d{2,} elimina numeros de 2 o mas digitos y Y es reemplazalo por temp_nombre 

    # Formateamos el Vendor para que se vea bien (Ej: lop1 ---> Lop1)
    vendor = vendor.title() #aqui convierte el texto a fomato titulo, la primera en Mayuscula y lo demas en minuscula
    if not vendor: #aqui la condicion si no se cumple ya sea porque el nombre del pdf eran puros numeros o porque todo se eliminio con el replace o el re.sub
        vendor = "Proveedor_Desconocido"

#el bloque a continuacion es el que abre el PDF y junta todo su texto en una sola variable
    try: #vamos a intentar 
        with pdfplumber.open(ruta_pdf) as pdf: #aqui se abre el pdf, con el with se va a cerrar al terminar 
            texto_completo = "" #aqui se acomula todo el texto
            for pagina in pdf.pages: #Para la variable pagina que se crea aqui in pdf.pages va a analizar 1x1
                texto_extraido = pagina.extract_text() #sacara el texto legible de cada pagina y si es una copia escaneada devolvera None
                if texto_extraido: #si lo hizo 
                    texto_completo += texto_extraido + "\n" #concatena (une) todo en una sola variable y con el /n agregara salto de pagina entre paginas

        # ========================================================
        # 2. BÚSQUEDA DE FACTURAS (3 Formatos Soportados)
        # ========================================================
        
        # --- Sección A: List of invoices ---
        if "List of invoices" in texto_completo:# si encuentra la seccion especifica de "list---" variable concatenada de texto_completo generada en el bloque anterior etonces
            #como mis facturas se encuentran entre "List of invoices" y Number of invoices
            bloque_a = texto_completo.split("List of invoices")[1] #split corta lo que viene despues de "List of invoices" es por eso ese ([1]), osea todo lo que vienes dspues de "list of invoices"
            #bloque_a = texto_completo.split("x")[1]: [1] significa que va a buscar todo lo que viene adelante de variable X           
            bloque_a = bloque_a.split("Number of invoices")[0] if "Number of invoices" in bloque_a else bloque_a #corta todo antes de "Number of invoices": este  ([0]) queire decir todo lo anterior a 
            #bloque_a = texto_completo.split("x")[0]: [0] significa que va a buscar todo lo que viene antes de variable X 
            for f in re.findall(r"\b\d{8,10}\b", bloque_a): #como va a hacer una busqueda de varias facturas las almacenara con una varible f de factura y el formato a buscar sera 
                #re.findall(r"X", bloque_a), re=regex, findall=encuentra todas, la sintaxis de re= re.findall(patron que quieres buscar, texto donde quieres)
                #X=\b\d{8,10}\b es decir min 8 digitos, max 10, \bxxxxxx\b limitara entre estos \b a que sean numeros completos y no letras 
                facturas_encontradas.add(int(f)) #aqui todas las facturas que se encuentra las va a agregar .add en la linea 13 de mi codigo facturas_encontradas = set() como entero 

        # --- Sección B: Versandvermerk ---
        if "Versandvermerk" in texto_completo:
            bloque_b = texto_completo.split("Versandvermerk")[1]
            bloque_b = bloque_b.split("Sendungsumfang")[0] if "Sendungsumfang" in bloque_b else bloque_b
            for f in re.findall(r"(\d{10})/", bloque_b):
                facturas_encontradas.add(int(f))

        # --- Sección C: Doc. no./date (Global Múltiples Hojas) ---
        for f in re.findall(r"Doc\. no\./date:\s*(\d{8,10})", texto_completo): #texto completo de la linea 50 (bloque donde empieza try) donde almacenamos todo en una variable
            #en mi factura vamos a buscar "Doc\. no\./date:" 
            #s* significa cero o mas espacios esto para que si despues de mi Doc\. no\./date:   12345 hay espacios y luego 12345, ignora los espacios y extrae los numeros
            #o si es Doc\. no\./date:12345 igual los extrae
            #\d → números....{8,10} → entre 8 y 10 dígitos .... () → captura el valor
            facturas_encontradas.add(int(f))

        # ========================================================
        # 3. EXTRAER COLLI Y WEIGHT (Multilingüe y Multiformato)
        # ========================================================
        lineas = texto_completo.split('\n')
        
        # PATRÓN MEJORADO: 
        # (Numero) + (Opcional: espacios y palabras como Colli/packages) + (Numero) + (Opcional: kg)
        patron_valores = r"\b(\d+)\s*(?:colli|packages|bultos|pkg)?\s+([\d.,]+)\s*(?:kg|kilos|g)?\b" #Intenta extraer dos valores juntos (cantidad + peso)

        for idx, linea in enumerate(lineas):
            linea_l = linea.lower()
            
            # Condición ampliada con "gesamt"
            if ("colli" in linea_l or "package" in linea_l) and \
               ("gewich" in linea_l or "weight" in linea_l or "gesamt" in linea_l):
                
                # INTENTO 1: Buscar los números en la MISMA LÍNEA (Para el formato 'Gesamt')
                m_misma_linea = re.search(patron_valores, linea, re.IGNORECASE)
                if m_misma_linea:
                    colli, weight = m_misma_linea.group(1), m_misma_linea.group(2)
                    break # Salimos porque ya los encontramos
                
                # INTENTO 2: Buscar en las 3 líneas de ABAJO (Para el formato original)
                for j in range(1, 4):
                    if idx + j < len(lineas):
                        m_abajo = re.search(patron_valores, lineas[idx+j], re.IGNORECASE)
                        if m_abajo:
                            colli, weight = m_abajo.group(1), m_abajo.group(2)
                            break
                            
                # Si encontramos colli en Intento 1 o 2, rompemos el ciclo principal
                if colli: 
                    break
                # ========================================================
        # 3.5 CONVERTIR PESO (Dividir entre 1000)
        # ========================================================
        if weight:
            # 1. Quitamos los puntos de miles y cambiamos la coma por punto decimal
            # Ejemplo: "2.033,600" se convierte en "2033.600"
            peso_limpio = weight.replace(".", "").replace(",", ".")
            
            try:
                # 2. Convertimos el texto a decimal (float) y dividimos entre 1000
                peso_calculado = float(peso_limpio) / 1000
            except ValueError:
                # Si por alguna razón el texto traía letras raras, lo dejamos como estaba
                pass
        # ========================================================
        # 4. CONSTRUIR LAS FILAS PARA EL EXCEL
        # ========================================================
        for i, fac in enumerate(sorted(facturas_encontradas), 1):
            lista_datos.append({
                "FACTURAS": fac,
                "No.": contador_ot,
                "VENDOR": vendor,    # <-- Llenado desde el nombre del archivo
                "OT": ot_numero,     # <-- Llenado desde el nombre del archivo
                "COLLI": colli,
                "WEIGHT":peso_calculado,
                "Numeracion": i,
                "INFO": ""
            })
                
    except Exception as e:
        print(f"Error procesando el PDF {nombre_archivo}: {e}")
        
    return lista_datos
# ==========================================
# FLUJO PRINCIPAL
# ==========================================
if __name__ == "__main__":
    print("Iniciando escaneo de carpeta de Embarques...\n")
    
    ruta_excel_base = "D:/Documentos/Proyecto_Embarques/WK_SAP_Automatizado.xlsx"
    proyecto_embarques = "D:/Documentos/Proyecto_Embarques/WK_SAP_Automatizado_Facturas.xlsx"
    carpeta_pdfs = "D:/Documentos/Proyecto_Embarques/Facturas WK 16 (1)"
    
    datos_totales = []
    contador_ot_global = 1
    
    if not os.path.exists(carpeta_pdfs):
        print(f"Error: La carpeta no existe: {carpeta_pdfs}")
    else:
        for nombre_archivo in os.listdir(carpeta_pdfs):
            if nombre_archivo.lower().endswith(".pdf"):
                ruta_pdf = os.path.join(carpeta_pdfs, nombre_archivo)
                print(f"Procesando: {nombre_archivo}...")
                
                datos_pdf = extraer_datos_pdf(ruta_pdf, contador_ot_global)
                
                if datos_pdf:
                    datos_totales.extend(datos_pdf)
                    contador_ot_global += 1
                    print(f"   -> OK: {len(datos_pdf)} facturas encontradas.")
                else:
                    print("   -> Saltado: No se detectó el formato esperado.")

        # Guardar en Excel
        if datos_totales:
            df_facturas = pd.DataFrame(datos_totales)
            try:
                df_sap = pd.read_excel(ruta_excel_base, sheet_name=0)
                
                with pd.ExcelWriter(proyecto_embarques, engine='xlsxwriter') as writer:
                    df_sap.to_excel(writer, index=False, sheet_name="Datos_Reporte_SAP")
                    df_facturas.to_excel(writer, index=False, sheet_name="FACTURAS")
                    
                    # Formato estético
                    workbook = writer.book 
                    ws = writer.sheets["FACTURAS"]
                    fmt = workbook.add_format({"bg_color": "#D9EAD3", "bold": True, "border": 1, "align": "center"})
                    
                    for i, col in enumerate(df_facturas.columns):
                        ws.write(0, i, col, fmt)
                        ws.set_column(i, i, 18)
                    
                    ws.autofilter(0, 0, len(df_facturas), len(df_facturas.columns) - 1)
                
                print(f"\n¡ÉXITO! Archivo generado: {proyecto_embarques}")
            except Exception as e:
                print(f"Error al guardar el Excel: {e}")
