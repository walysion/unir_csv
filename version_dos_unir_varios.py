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
        self.geometry("650x620") 
        self.resizable(False, False)
        
        # Ahora guardamos una LISTA de rutas en lugar de file1 y file2
        self.file_paths = []

        # Título
        self.lbl_title = ctk.CTkLabel(self, text="Unificador Pro de Bases de Datos", font=ctk.CTkFont(size=22, weight="bold"))
        self.lbl_title.pack(pady=(15, 10))

        # Frame para botones de selección y limpieza
        self.btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.btn_frame.pack(pady=5)

        self.btn_add_files = ctk.CTkButton(self.btn_frame, text="Seleccionar Archivos (2 o más)", command=self.load_files, width=230)
        self.btn_add_files.pack(side="left", padx=5)

        self.btn_clear = ctk.CTkButton(self.btn_frame, text="Limpiar Lista", command=self.clear_files, 
                                       fg_color="#dc3545", hover_color="#c82333", width=110)
        self.btn_clear.pack(side="left", padx=5)

        # Contador y lista visual de archivos seleccionados
        self.lbl_count = ctk.CTkLabel(self, text="0 archivos seleccionados", text_color="gray", font=ctk.CTkFont(weight="bold"))
        self.lbl_count.pack(pady=(5, 2))

        self.files_box = ctk.CTkTextbox(self, width=590, height=110, state="disabled", fg_color="#2b2b2b", text_color="#e0e0e0")
        self.files_box.pack(pady=(0, 15))

        # Botón de Fusión
        self.btn_merge = ctk.CTkButton(self, text="Unir y Guardar CSV Final", command=self.start_merge, 
                                       fg_color="#28a745", hover_color="#218838", width=250, height=40, font=ctk.CTkFont(size=14, weight="bold"))
        self.btn_merge.pack(pady=5)

        # Consola de Logs
        self.lbl_log_title = ctk.CTkLabel(self, text="Registro de proceso (Logs):", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_log_title.pack(anchor="w", padx=30, pady=(15, 0))
        
        self.log_box = ctk.CTkTextbox(self, width=590, height=160, state="disabled", fg_color="#1e1e1e", text_color="#00ff00")
        self.log_box.pack(pady=5)

    def write_log(self, text):
        """Escribe mensajes en la consola de la interfaz de manera segura con los hilos"""
        def append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", text + "\n")
            self.log_box.see("end")
            self.log_box.configure(state="disabled")
        self.after(0, append)

    def update_files_display(self):
        """Actualiza la caja visual con los nombres de los archivos cargados"""
        self.files_box.configure(state="normal")
        self.files_box.delete("1.0", "end")
        
        if not self.file_paths:
            self.lbl_count.configure(text="0 archivos seleccionados", text_color="gray")
        else:
            self.lbl_count.configure(text=f"{len(self.file_paths)} archivos listos para unir", text_color="#4da6ff")
            for i, path in enumerate(self.file_paths, start=1):
                self.files_box.insert("end", f"{i}. {os.path.basename(path)}\n")
                
        self.files_box.configure(state="disabled")

    def load_files(self):
        # askopenfilenames (en plural) permite seleccionar varios archivos con Ctrl o Shift
        paths = filedialog.askopenfilenames(
            title="Selecciona los archivos a unir",
            filetypes=[("Datos", "*.csv *.xlsx *.xls")]
        )
        if paths:
            # Agregamos los nuevos archivos evitando duplicados exactos
            for p in paths:
                if p not in self.file_paths:
                    self.file_paths.append(p)
            self.update_files_display()

    def clear_files(self):
        self.file_paths = []
        self.update_files_display()

    def auto_read_file(self, path, file_label):
        ext = os.path.splitext(path)[1].lower()
        filename = os.path.basename(path)
        
        if ext == '.csv':
            self.write_log(f"[{file_label}] Analizando estructura de: {filename}...")
            try:
                df = pd.read_csv(path, sep=';', encoding='utf-8-sig', low_memory=False, on_bad_lines='skip', dtype=str)
                if len(df.columns) == 1:
                    raise ValueError("Parece que no es punto y coma")
            except:
                try:
                    df = pd.read_csv(path, sep=',', encoding='utf-8-sig', low_memory=False, on_bad_lines='skip', dtype=str)
                except:
                    df = pd.read_csv(path, sep=None, engine='python', encoding='latin-1', on_bad_lines='skip', dtype=str)
            
            self.write_log(f"✓ [{file_label}] Cargado: {len(df):,} filas detectadas.")
            return df
            
        elif ext in ['.xlsx', '.xls']:
            self.write_log(f"[{file_label}] Leyendo Excel: {filename}... esto puede tardar un poco.")
            df = pd.read_excel(path, dtype=str)
            self.write_log(f"✓ [{file_label}] Cargado: {len(df):,} filas detectadas.")
            return df
        else:
            raise ValueError(f"Formato no soportado: {ext}")

    def start_merge(self):
        # Validamos que haya al menos 2 archivos en la lista
        if len(self.file_paths) < 2:
            self.write_log("⚠️ ERROR: Selecciona al menos 2 archivos para poder unirlos.")
            return
        
        self.btn_merge.configure(state="disabled")
        self.btn_add_files.configure(state="disabled")
        self.btn_clear.configure(state="disabled")
        
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        
        self.write_log(f"▶ Iniciando fusión de {len(self.file_paths)} archivos. Por favor, no cierres la ventana...")
        threading.Thread(target=self.process_data, daemon=True).start()

    def process_data(self):
        try:
            dataframes = []
            total_archivos = len(self.file_paths)
            
            # 1. Recorremos dinámicamente todos los archivos seleccionados
            for idx, path in enumerate(self.file_paths, start=1):
                df = self.auto_read_file(path, f"Archivo {idx}/{total_archivos}")
                dataframes.append(df)
            
            # 2. Unir toda la lista de DataFrames de una sola vez
            self.write_log(f"▶ Fusionando las {total_archivos} bases de datos en memoria...")
            df_final = pd.concat(dataframes, ignore_index=True)
            
            # Reemplazar los valores nulos (NaN) por texto vacío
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
                df_final.to_csv(save_path, index=False, sep=';', encoding='utf-8-sig')
                
                self.write_log("✅ ¡PROCESO COMPLETADO CON ÉXITO!")
                self.write_log("📂 Archivo final guardado listo para abrir directamente en Excel.")
            else:
                self.write_log("❌ Guardado cancelado por el usuario.")
                
        except Exception as e:
            self.write_log(f"❌ ERROR CRÍTICO: {str(e)}")
        finally:
            self.btn_merge.configure(state="normal")
            self.btn_add_files.configure(state="normal")
            self.btn_clear.configure(state="normal")

if __name__ == "__main__":
    app = DataFusionApp()
    app.mainloop()