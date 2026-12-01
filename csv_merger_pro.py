import customtkinter as ctk
from tkinter import filedialog
import pandas as pd
import os
import threading

# Configuración de diseño moderno
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class DataFusionApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Data Fusion Pro - Inteligencia de Archivos")
        self.geometry("650x550") # Ventana más grande para la consola
        self.resizable(False, False)
        
        self.file1_path = None
        self.file2_path = None

        # Título
        self.lbl_title = ctk.CTkLabel(self, text="Unificador Pro de Bases de Datos", font=ctk.CTkFont(size=22, weight="bold"))
        self.lbl_title.pack(pady=(15, 15))

        # Sección Archivo 1
        self.btn_file1 = ctk.CTkButton(self, text="Seleccionar Archivo 1", command=self.load_file1, width=220)
        self.btn_file1.pack(pady=5)
        self.lbl_file1 = ctk.CTkLabel(self, text="Ningún archivo seleccionado", text_color="gray")
        self.lbl_file1.pack(pady=(0, 10))

        # Sección Archivo 2
        self.btn_file2 = ctk.CTkButton(self, text="Seleccionar Archivo 2", command=self.load_file2, width=220)
        self.btn_file2.pack(pady=5)
        self.lbl_file2 = ctk.CTkLabel(self, text="Ningún archivo seleccionado", text_color="gray")
        self.lbl_file2.pack(pady=(0, 15))

        # Botón de Fusión
        self.btn_merge = ctk.CTkButton(self, text="Unir y Guardar CSV Final", command=self.start_merge, 
                                       fg_color="#28a745", hover_color="#218838", width=250, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_merge.pack(pady=5)

        # Consola de Logs
        self.lbl_log_title = ctk.CTkLabel(self, text="Registro de proceso (Logs):", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_log_title.pack(anchor="w", padx=30, pady=(15, 0))
        
        self.log_box = ctk.CTkTextbox(self, width=590, height=130, state="disabled", fg_color="#1e1e1e", text_color="#00ff00")
        self.log_box.pack(pady=5)

    def write_log(self, text):
        """Escribe mensajes en la consola de la interfaz de manera segura con los hilos"""
        def append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", text + "\n")
            self.log_box.see("end") # Auto-scroll hacia abajo
            self.log_box.configure(state="disabled")
        self.after(0, append)

    def load_file1(self):
        path = filedialog.askopenfilename(filetypes=[("Datos", "*.csv *.xlsx *.xls")])
        if path:
            self.file1_path = path
            self.lbl_file1.configure(text=os.path.basename(path), text_color="white")

    def load_file2(self):
        path = filedialog.askopenfilename(filetypes=[("Datos", "*.csv *.xlsx *.xls")])
        if path:
            self.file2_path = path
            self.lbl_file2.configure(text=os.path.basename(path), text_color="white")

    def auto_read_file(self, path, file_num):
        ext = os.path.splitext(path)[1].lower()
        filename = os.path.basename(path)
        
        if ext == '.csv':
            self.write_log(f"[{file_num}] Analizando estructura de: {filename}...")
            
            # Intentar lectura robusta forzando TODO a texto (dtype=str) para evitar los ".0"
            try:
                # Intento 1: Separador punto y coma
                df = pd.read_csv(path, sep=';', encoding='utf-8-sig', low_memory=False, on_bad_lines='skip', dtype=str)
                if len(df.columns) == 1:
                    raise ValueError("Parece que no es punto y coma")
            except:
                try:
                    # Intento 2: Separador coma tradicional
                    df = pd.read_csv(path, sep=',', encoding='utf-8-sig', low_memory=False, on_bad_lines='skip', dtype=str)
                except:
                    # Intento 3: Auto-detección forzada con otra codificación por si hay tildes o eñes raras
                    df = pd.read_csv(path, sep=None, engine='python', encoding='latin-1', on_bad_lines='skip', dtype=str)
            
            self.write_log(f"✓ [{file_num}] Cargado: {len(df):,} filas detectadas.")
            return df
            
        elif ext in ['.xlsx', '.xls']:
            self.write_log(f"[{file_num}] Leyendo Excel: {filename}... esto puede tardar un poco.")
            # Forzar también a texto al leer Excel
            df = pd.read_excel(path, dtype=str)
            self.write_log(f"✓ [{file_num}] Cargado: {len(df):,} filas detectadas.")
            return df
        else:
            raise ValueError(f"Formato no soportado: {ext}")

    def start_merge(self):
        if not self.file1_path or not self.file2_path:
            self.write_log("⚠️ ERROR: Por favor, selecciona ambos archivos.")
            return
        
        self.btn_merge.configure(state="disabled")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end") # Limpiar logs anteriores
        self.log_box.configure(state="disabled")
        
        self.write_log("▶ Iniciando proceso de fusión. Por favor, no cierres la ventana...")
        threading.Thread(target=self.process_data, daemon=True).start()

    def process_data(self):
        try:
            # 1. Lectura robusta
            df1 = self.auto_read_file(self.file1_path, "Archivo 1")
            df2 = self.auto_read_file(self.file2_path, "Archivo 2")
            
            # 2. Unir archivos
            self.write_log("▶ Fusionando ambas bases de datos en memoria...")
            df_final = pd.concat([df1, df2], ignore_index=True)
            
            # Reemplazar los valores nulos (NaN) por texto vacío para que el CSV no diga "nan"
            df_final = df_final.fillna("")
            
            total_filas = len(df_final)
            self.write_log(f"▶ Fusión exitosa. Total en memoria: {total_filas:,} filas.")
            
            # 3. Guardar archivo
            save_path = filedialog.asksaveasfilename(
                defaultextension=".csv", 
                filetypes=[("CSV Separado por punto y coma", "*.csv")], 
                title="Guardar Base de Datos Final"
            )
            
            if save_path:
                self.write_log(f"▶ Escribiendo {len(df_final):,} filas en tu disco duro. Espera...")
                
                # FORZANDO EL PUNTO Y COMA AQUI (sep=';')
                df_final.to_csv(save_path, index=False, sep=';', encoding='utf-8-sig')
                
                self.write_log("✅ ¡PROCESO COMPLETADO CON ÉXITO!")
                self.write_log(f"📂 Archivo final guardado listo para abrir directamente en Excel.")
            else:
                self.write_log("❌ Guardado cancelado por el usuario.")
                
        except Exception as e:
            self.write_log(f"❌ ERROR CRÍTICO: {str(e)}")
        finally:
            self.btn_merge.configure(state="normal")

if __name__ == "__main__":
    app = DataFusionApp()
    app.mainloop()