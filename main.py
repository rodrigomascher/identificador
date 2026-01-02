import os
import logging
import csv
import json
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk, ImageOps, ImageDraw

# Configuração de Logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [%(levelname)s] - %(message)s')
logger = logging.getLogger(__name__)

class GaleriaCuradoriaFiltroHifen:
    def __init__(self, root):
        self.root = rootgit
        self.root.title("Curadoria São Silvestre - Match com Hífen")
        self.root.configure(bg="#121212")
        self.root.geometry("1350x850")

        self.mapa_identificacao = {} 
        self.caminhos_filtrados = [] 
        self.arquivos_permitidos_json = set() 
        self.pasta_atual = ""
        
        self.indice_foco = 0
        self.cache_thumbs = {} 
        self.img_original_foco = None 
        self.contador_desde_ultimo_save = 0

        # Configurações de Zoom e Lupa
        self.zoom_factor = 1.5
        self.lupa_raio = 130
        self.lupa_ativa = False
        self.mouse_x = 0
        self.mouse_y = 0

        self.setup_ui()
        self.bind_events()

    def setup_ui(self):
        self.frame_topo = tk.Frame(self.root, bg="#121212", pady=10)
        self.frame_topo.pack(fill="x")

        tk.Button(self.frame_topo, text="📂 FILTRAR", command=self.carregar_filtro_json, bg="#444", fg="#ff7e00", font=("Arial", 9, "bold")).pack(side="left", padx=(20, 5))
        tk.Button(self.frame_topo, text="📂 ABRIR PASTA", command=self.iniciar_fluxo, bg="#333", fg="white", font=("Arial", 9, "bold")).pack(side="left", padx=5)
        tk.Button(self.frame_topo, text="📂 CARREGAR CSV", command=self.importar_csv, bg="#333", fg="#ff7e00", font=("Arial", 9, "bold")).pack(side="left", padx=5)
        
        self.btn_csv = tk.Button(self.frame_topo, text="📊 EXPORTAR", command=self.exportar_csv, bg="#28a745", fg="white", state="disabled", font=("Arial", 9, "bold"))
        self.btn_csv.pack(side="left", padx=5)
        
        self.lbl_zoom = tk.Label(self.frame_topo, text=f"🔍 ZOOM: {self.zoom_factor:.1f}x", bg="#121212", fg="#ff7e00", font=("Arial", 11, "bold"))
        self.lbl_zoom.pack(side="left", padx=25)

        self.lbl_status_save = tk.Label(self.frame_topo, text="", bg="#121212", fg="#ff7e00", font=("Arial", 9, "italic"))
        self.lbl_status_save.pack(side="left")

        self.lbl_concluidos = tk.Label(self.frame_topo, text="CONCLUÍDOS: 0", bg="#121212", fg="#ff7e00", font=("Arial", 11, "bold"))
        self.lbl_concluidos.pack(side="right", padx=20)

        self.lbl_progresso = tk.Label(self.frame_topo, text="", bg="#121212", fg="#ff7e00", font=("Arial", 11, "bold"))
        self.lbl_progresso.pack(side="right", padx=10)

        self.canvas = tk.Canvas(self.root, bg="#121212", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=5)

        self.frame_input_container = tk.Frame(self.root, bg="#1c1c1c", pady=15)
        self.frame_input_container.pack(fill="x")
        
        self.var_identificacao = tk.StringVar()
        self.entry_id = tk.Entry(self.frame_input_container, textvariable=self.var_identificacao, width=50, font=("Courier", 26, "bold"), bg="#252525", fg="#ff7e00", insertbackground="white", justify="center")
        self.entry_id.pack(padx=20, pady=5)
        self.var_identificacao.trace_add("write", self.ao_digitar)

    def bind_events(self):
        # Navegação
        self.root.bind("<Left>", lambda e: self.navegar(-1))
        self.root.bind("<Right>", lambda e: self.navegar(1))
        self.root.bind("<Return>", lambda e: self.navegar(1))
        
        # Zoom com suporte genérico a modificadores para evitar erros no macOS
        self.root.bind("<Mod1-Up>", lambda e: self.ajustar_zoom(0.2))
        self.root.bind("<Mod1-Down>", lambda e: self.ajustar_zoom(-0.2))
        self.root.bind("<Control-Up>", lambda e: self.ajustar_zoom(0.2))
        self.root.bind("<Control-Down>", lambda e: self.ajustar_zoom(-0.2))
        
        self.canvas.bind("<Configure>", lambda e: self.renderizar_carrossel())
        self.canvas.bind("<Double-Button-1>", self.toggle_lupa)
        self.canvas.bind("<Motion>", self.registrar_mouse_e_lupa)
        self.canvas.bind("<Leave>", self.desativar_lupa_exit)

    def normalizar(self, texto):
        if not texto: return ""
        # Converte para string, minúsculo, remove espaços nas bordas e troca espaços internos por -
        return str(texto).lower().strip().replace(" ", "-")

    def carregar_filtro_json(self):
        caminho = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not caminho: return
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                dados = json.load(f)
                self.arquivos_permitidos_json = set()
                
                for item in dados:
                    nome_orig = item['nome_arq'] if isinstance(item, dict) else item
                    nome_norm = self.normalizar(nome_orig)
                    self.arquivos_permitidos_json.add(nome_norm)
                    
                    if isinstance(item, dict) and item.get('identificacao'):
                        self.mapa_identificacao[nome_norm] = item['identificacao']
                        
            messagebox.showinfo("Filtro", f"Filtro JSON: {len(self.arquivos_permitidos_json)} itens carregados.")
        except Exception as e:
            logger.error(f"Erro ao ler JSON: {e}")
            messagebox.showerror("Erro", f"Erro ao ler JSON: {e}")

    def importar_csv(self):
        caminho = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
        if not caminho: return
        try:
            with open(caminho, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f, delimiter=';')
                for linha in reader:
                    if len(linha) >= 2:
                        self.mapa_identificacao[self.normalizar(linha[0])] = linha[1]
            self.atualizar_contador_concluidos()
            if self.caminhos_filtrados: self.renderizar_carrossel()
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao ler CSV: {e}")

    def iniciar_fluxo(self):
        pasta = filedialog.askdirectory(title="Selecionar Pasta de Fotos")
        if not pasta: return
        self.pasta_atual = pasta
        
        arquivos_disco = [f for f in os.listdir(pasta) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        self.caminhos_filtrados = []
        
        for f in arquivos_disco:
            nome_norm_disco = self.normalizar(f)
            
            # Match normalizado
            if self.arquivos_permitidos_json:
                if nome_norm_disco in self.arquivos_permitidos_json:
                    self.caminhos_filtrados.append((os.path.join(pasta, f), nome_norm_disco))
            else:
                self.caminhos_filtrados.append((os.path.join(pasta, f), nome_norm_disco))
            
            if nome_norm_disco not in self.mapa_identificacao:
                self.mapa_identificacao[nome_norm_disco] = ""

        self.caminhos_filtrados.sort(key=lambda x: x[1])

        if self.caminhos_filtrados:
            self.btn_csv.config(state="normal")
            self.indice_foco = 0
            self.carregar_foto_atual()
            self.renderizar_carrossel()
            self.atualizar_contador_concluidos()
        else:
            messagebox.showwarning("Aviso", "Nenhum arquivo encontrado que coincida com o filtro.")

    def carregar_foto_atual(self):
        self.lupa_ativa = False
        if not self.caminhos_filtrados: return
        caminho_completo, nome_ref = self.caminhos_filtrados[self.indice_foco]
        try:
            img = Image.open(caminho_completo)
            self.img_original_foco = ImageOps.exif_transpose(img).convert("RGBA")
            self.var_identificacao.set(self.mapa_identificacao.get(nome_ref, ""))
            self.lbl_progresso.config(text=f"FOTO: {self.indice_foco + 1}/{len(self.caminhos_filtrados)}")
            self.entry_id.focus_set()
        except Exception as e:
            logger.error(f"Erro ao carregar imagem: {e}")

    def navegar(self, direcao):
        if not self.caminhos_filtrados: return
        novo = self.indice_foco + direcao
        if 0 <= novo < len(self.caminhos_filtrados):
            self.indice_foco = novo
            self.carregar_foto_atual()
            self.renderizar_carrossel()

    def acrescentar_no_input(self, texto):
        if texto != "PENDENTE":
            valor_atual = self.var_identificacao.get().strip()
            novo_valor = f"{valor_atual} {texto}" if valor_atual else texto
            self.var_identificacao.set(novo_valor)
            self.entry_id.focus_set()
            self.entry_id.icursor(tk.END)

    def renderizar_carrossel(self):
        self.canvas.delete("all")
        if not self.caminhos_filtrados: return
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        posicoes = [-1, 0, 1]
        for offset in posicoes:
            idx = self.indice_foco + offset
            if 0 <= idx < len(self.caminhos_filtrados):
                is_foco = (offset == 0)
                escala = 0.82 if is_foco else 0.50
                tam_max = int(h * escala)
                cam, nome_ref = self.caminhos_filtrados[idx]
                key = (cam, tam_max)
                if key not in self.cache_thumbs:
                    try:
                        img = ImageOps.exif_transpose(Image.open(cam))
                        img.thumbnail((tam_max, tam_max), Image.LANCZOS)
                        self.cache_thumbs[key] = ImageTk.PhotoImage(img)
                    except: continue
                
                foto = self.cache_thumbs[key]
                x_centro = (w / 2) + (offset * (w * 0.33))
                img_id = self.canvas.create_image(x_centro, h/2, image=foto, tags="img_foco" if is_foco else "img_item")
                
                id_texto = self.mapa_identificacao.get(nome_ref, "").strip()
                cor, txt = ("#ff7e00", id_texto) if id_texto else ("#ff7e00", "PENDENTE")
                bbox = self.canvas.bbox(img_id)
                y_label = bbox[1] - 25
                if y_label > 0:
                    tag_label = f"lbl_{idx}"
                    tid = self.canvas.create_text(x_centro, y_label, text=txt, fill=cor, font=("Arial", 12, "bold"), tags=tag_label)
                    t_bbox = self.canvas.bbox(tid)
                    bg = self.canvas.create_rectangle(t_bbox[0]-8, t_bbox[1]-2, t_bbox[2]+8, t_bbox[3]+2, fill="#000", outline=cor, tags=tag_label)
                    self.canvas.tag_lower(bg, tid)
                    self.canvas.tag_bind(tag_label, "<Button-1>", lambda e, t=txt: self.acrescentar_no_input(t))

    def ao_digitar(self, *args):
        if not self.caminhos_filtrados: return
        _, nome_ref = self.caminhos_filtrados[self.indice_foco]
        novo_valor = self.var_identificacao.get()
        if self.mapa_identificacao.get(nome_ref) != novo_valor:
            self.mapa_identificacao[nome_ref] = novo_valor
            self.contador_desde_ultimo_save += 1
            if self.contador_desde_ultimo_save >= 5:
                self.auto_save()
        self.atualizar_contador_concluidos()

    def auto_save(self):
        if not self.pasta_atual: return
        try:
            caminho_backup = os.path.join(self.pasta_atual, "backup_curadoria.csv")
            with open(caminho_backup, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                for _, n_ref in self.caminhos_filtrados:
                    val = self.mapa_identificacao.get(n_ref, "").strip()
                    if val: writer.writerow([n_ref, val])
            self.contador_desde_ultimo_save = 0
            self.lbl_status_save.config(text="✔ Backup Automático")
            self.root.after(2000, lambda: self.lbl_status_save.config(text=""))
        except: pass

    def atualizar_contador_concluidos(self):
        concluidos = sum(1 for v in self.mapa_identificacao.values() if v.strip())
        self.lbl_concluidos.config(text=f"CONCLUÍDOS: {concluidos}")

    def ajustar_zoom(self, delta):
        self.zoom_factor = max(1.1, min(5.0, self.zoom_factor + delta))
        self.lbl_zoom.config(text=f"🔍 ZOOM: {self.zoom_factor:.1f}x")
        if self.lupa_ativa: self.gerenciar_lupa_coords(self.mouse_x, self.mouse_y)
        return "break"

    def registrar_mouse_e_lupa(self, event):
        self.mouse_x, self.mouse_y = event.x, event.y
        if self.lupa_ativa: self.gerenciar_lupa_coords(event.x, event.y)

    def toggle_lupa(self, event):
        self.lupa_ativa = not self.lupa_ativa
        if not self.lupa_ativa: self.canvas.delete("tag_lupa")
        else: self.gerenciar_lupa_coords(event.x, event.y)

    def desativar_lupa_exit(self, event):
        self.lupa_ativa = False
        self.canvas.delete("tag_lupa")

    def gerenciar_lupa_coords(self, ex, ey):
        if not self.img_original_foco or not self.lupa_ativa: return
        self.canvas.delete("tag_lupa")
        item = self.canvas.find_withtag("img_foco")
        if not item: return
        x1, y1, x2, y2 = self.canvas.bbox(item[0])
        if x1 <= ex <= x2 and y1 <= ey <= y2:
            rel_x, rel_y = (ex - x1) / (x2 - x1), (ey - y1) / (y2 - y1)
            ow, oh = self.img_original_foco.size
            cx, cy = rel_x * ow, rel_y * oh
            raio_c = self.lupa_raio / self.zoom_factor
            try:
                crop = self.img_original_foco.crop((cx-raio_c, cy-raio_c, cx+raio_c, cy+raio_c)).resize((self.lupa_raio*2, self.lupa_raio*2), Image.LANCZOS)
                mask = Image.new('L', (self.lupa_raio*2, self.lupa_raio*2), 0)
                ImageDraw.Draw(mask).ellipse((0, 0, self.lupa_raio*2, self.lupa_raio*2), fill=255)
                lente = Image.new('RGBA', (self.lupa_raio*2, self.lupa_raio*2), (0,0,0,0))
                lente.paste(crop, (0,0), mask=mask)
                self.lupa_tk = ImageTk.PhotoImage(lente)
                self.canvas.create_image(ex, ey, image=self.lupa_tk, tags="tag_lupa")
                self.canvas.create_oval(ex-self.lupa_raio, ey-self.lupa_raio, ex+self.lupa_raio, ey+self.lupa_raio, outline="#ff7e00", width=2, tags="tag_lupa")
            except: pass

    def exportar_csv(self):
        caminho = filedialog.asksaveasfilename(defaultextension=".csv", title="Exportar CSV Final")
        if not caminho: return
        with open(caminho, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f, delimiter=';')
            for _, n_ref in self.caminhos_filtrados:
                val = self.mapa_identificacao.get(n_ref, "").strip()
                if val: writer.writerow([n_ref, val])
        messagebox.showinfo("Sucesso", "Exportado!")

if __name__ == "__main__":
    root = tk.Tk()
    app = GaleriaCuradoriaFiltroHifen(root)
    root.mainloop()