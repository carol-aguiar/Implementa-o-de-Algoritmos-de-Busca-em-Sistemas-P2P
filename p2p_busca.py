import tkinter as tk
from tkinter import filedialog, messagebox
import math
import random
import json
from collections import deque

class Node:
    def __init__(self, node_id):
        self.id = node_id
        self.neighbors = set()
        self.resources = set()
        self.cache = {}

class P2PNetwork:
    def __init__(self):
        self.nodes = {}
        self.min_neighbors = 0
        self.max_neighbors = 0

    @classmethod
    def from_config(cls, text):
        text_stripped = text.strip()
        cfg = None
        try:
            cfg = json.loads(text_stripped)
        except Exception:
            cfg = None
        if isinstance(cfg, dict) and "num_nodes" in cfg and "resources" in cfg and "edges" in cfg:
            return cls._from_json_config(cfg)
        return cls._from_legacy_text_config(text)

    @classmethod
    def _from_json_config(cls, cfg):
        instance = cls()
        num_nodes = int(cfg["num_nodes"])
        instance.min_neighbors = int(cfg.get("min_neighbors", 0))
        instance.max_neighbors = int(cfg.get("max_neighbors", 0))
        resources_dict = cfg.get("resources", {})
        for node_id, res_list in resources_dict.items():
            if node_id not in instance.nodes:
                instance.nodes[node_id] = Node(node_id)
            for r in res_list:
                instance.nodes[node_id].resources.add(str(r))
        edges = cfg.get("edges", [])
        for edge in edges:
            if not isinstance(edge, (list, tuple)) or len(edge) != 2:
                continue
            a, b = edge
            a = str(a).strip()
            b = str(b).strip()
            if not a or not b:
                continue
            if a == b:
                raise ValueError(f"Aresta inválida de {a} para ele mesmo.")
            for nid in (a, b):
                if nid not in instance.nodes:
                    instance.nodes[nid] = Node(nid)
            instance.nodes[a].neighbors.add(b)
            instance.nodes[b].neighbors.add(a)
        if len(instance.nodes) != num_nodes:
            raise ValueError(f"num_nodes={num_nodes}, mas o arquivo descreve {len(instance.nodes)} nós.")
        instance.validate()
        return instance

    @classmethod
    def _from_legacy_text_config(cls, text):
        instance = cls()
        lines = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]
        resources_section = False
        edges_section = False
        num_nodes = None
        for line in lines:
            if line.startswith("num_nodes"):
                num_nodes = int(line.split(":", 1)[1])
            elif line.startswith("min_neighbors"):
                instance.min_neighbors = int(line.split(":", 1)[1])
            elif line.startswith("max_neighbors"):
                instance.max_neighbors = int(line.split(":", 1)[1])
            elif line.lower().startswith("resources"):
                resources_section = True
                edges_section = False
            elif line.lower().startswith("edges"):
                edges_section = True
                resources_section = False
            else:
                if resources_section:
                    if ":" not in line:
                        continue
                    node_part, res_part = line.split(":", 1)
                    node_id = node_part.strip()
                    if node_id not in instance.nodes:
                        instance.nodes[node_id] = Node(node_id)
                    resources = [r.strip() for r in res_part.split(",") if r.strip()]
                    instance.nodes[node_id].resources.update(resources)
                elif edges_section:
                    parts = [p.strip() for p in line.split(",") if p.strip()]
                    if len(parts) != 2:
                        continue
                    a, b = parts
                    if a == b:
                        raise ValueError(f"Aresta inválida de {a} para ele mesmo.")
                    for nid in (a, b):
                        if nid not in instance.nodes:
                            instance.nodes[nid] = Node(nid)
                    instance.nodes[a].neighbors.add(b)
                    instance.nodes[b].neighbors.add(a)
        if num_nodes is None:
            raise ValueError("Parâmetro num_nodes não especificado.")
        if len(instance.nodes) != num_nodes:
            raise ValueError(f"num_nodes={num_nodes}, mas o arquivo descreve {len(instance.nodes)} nós.")
        instance.validate()
        return instance

    def validate(self):
        if not self.nodes:
            raise ValueError("Nenhum nó definido.")
        start = next(iter(self.nodes))
        visited = set()
        q = deque([start])
        while q:
            n = q.popleft()
            if n in visited:
                continue
            visited.add(n)
            for nb in self.nodes[n].neighbors:
                if nb not in visited:
                    q.append(nb)
        if len(visited) != len(self.nodes):
            raise ValueError("A rede está particionada; nem todos os nós são alcançáveis.")
        for node in self.nodes.values():
            deg = len(node.neighbors)
            if self.min_neighbors and deg < self.min_neighbors:
                raise ValueError(f"Nó {node.id} possui {deg} vizinhos, abaixo do mínimo {self.min_neighbors}.")
            if self.max_neighbors and deg > self.max_neighbors:
                raise ValueError(f"Nó {node.id} possui {deg} vizinhos, acima do máximo {self.max_neighbors}.")
            if not node.resources:
                raise ValueError(f"Nó {node.id} não possui recursos.")
        for node in self.nodes.values():
            if node.id in node.neighbors:
                raise ValueError(f"Nó {node.id} possui aresta para ele mesmo.")

    def reset_caches(self):
        for node in self.nodes.values():
            node.cache = {}

    def run_search(self, start_id, resource_id, ttl, algo):
        if start_id not in self.nodes:
            raise ValueError("Nó inicial inexistente.")
        if ttl < 0:
            raise ValueError("TTL deve ser não negativo.")
        algo = algo.lower()
        if algo == "flooding":
            return self._search_flooding(start_id, resource_id, ttl, informed=False)
        if algo == "informed_flooding":
            return self._search_flooding(start_id, resource_id, ttl, informed=True)
        if algo == "random_walk":
            return self._search_random_walk(start_id, resource_id, ttl, informed=False)
        if algo == "informed_random_walk":
            return self._search_random_walk(start_id, resource_id, ttl, informed=True)
        raise ValueError("Algoritmo desconhecido.")

    def _search_flooding(self, start_id, resource_id, ttl, informed):
        steps = []
        messages = 0
        parents = {}
        q = deque()
        q.append((start_id, ttl, None))
        found = False
        found_at = None
        involved_nodes = set()
        last_node_id = None
        while q:
            node_id, ttl_left, came_from = q.popleft()
            last_node_id = node_id
            node = self.nodes[node_id]
            if node_id not in involved_nodes:
                involved_nodes.add(node_id)
                steps.append(("visit", node_id))
            has_resource = resource_id in node.resources
            cached_location = node.cache.get(resource_id) if informed else None
            if has_resource:
                steps.append(("found", node_id))
                found = True
                found_at = node_id
                break
            if informed and cached_location is not None:
                steps.append(("found_via_cache", node_id, cached_location))
                found = True
                found_at = cached_location
                break
            if ttl_left == 0:
                continue
            for nb in node.neighbors:
                if nb == came_from:
                    continue
                messages += 1
                steps.append(("send", node_id, nb))
                if nb not in parents:
                    parents[nb] = node_id
                q.append((nb, ttl_left - 1, node_id))
        if not found:
            steps.append(("not_found",))
        if informed and found:
            path_nodes = []
            current = last_node_id
            while current is not None:
                path_nodes.append(current)
                current = parents.get(current)
            for nid in path_nodes:
                self.nodes[nid].cache[resource_id] = found_at
        return {
            "found": found,
            "found_at": found_at,
            "messages": messages,
            "nodes_involved": len(involved_nodes),
            "steps": steps,
        }

    def _search_random_walk(self, start_id, resource_id, ttl, informed):
        steps = []
        messages = 0
        involved_nodes = set()
        parents = {}
        current = start_id
        prev = None
        found = False
        found_at = None
        while True:
            node = self.nodes[current]
            if current not in involved_nodes:
                involved_nodes.add(current)
                steps.append(("visit", current))
            has_resource = resource_id in node.resources
            cached_location = node.cache.get(resource_id) if informed else None
            if has_resource:
                steps.append(("found", current))
                found = True
                found_at = current
                break
            if informed and cached_location is not None:
                steps.append(("found_via_cache", current, cached_location))
                found = True
                found_at = cached_location
                break
            if ttl == 0:
                break
            neighbors = list(node.neighbors)
            if not neighbors:
                break
            if prev is not None and len(neighbors) > 1 and prev in neighbors:
                neighbors = [n for n in neighbors if n != prev]
            nxt = random.choice(neighbors)
            messages += 1
            steps.append(("send", current, nxt))
            if nxt not in parents:
                parents[nxt] = current
            prev = current
            current = nxt
            ttl -= 1
        if not found:
            steps.append(("not_found",))
        if informed and found:
            path_nodes = []
            cur = current
            while cur is not None:
                path_nodes.append(cur)
                cur = parents.get(cur)
            for nid in set(path_nodes):
                self.nodes[nid].cache[resource_id] = found_at
        return {
            "found": found,
            "found_at": found_at,
            "messages": messages,
            "nodes_involved": len(involved_nodes),
            "steps": steps,
        }

class P2PSearchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Busca em Sistemas P2P")
        self.network = None
        self.node_positions = {}
        self.node_items = {}
        self.animation_after_id = None
        self.current_steps = []
        self.current_step_index = 0
        self._build_ui()

    def _build_ui(self):
        top_frame = tk.Frame(self.root)
        top_frame.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)
        load_btn = tk.Button(top_frame, text="Carregar configuração", command=self.load_config)
        load_btn.pack(side=tk.LEFT)
        tk.Label(top_frame, text="Nó inicial:").pack(side=tk.LEFT, padx=5)
        self.entry_start = tk.Entry(top_frame, width=5)
        self.entry_start.pack(side=tk.LEFT)
        tk.Label(top_frame, text="Recurso:").pack(side=tk.LEFT, padx=5)
        self.entry_resource = tk.Entry(top_frame, width=8)
        self.entry_resource.pack(side=tk.LEFT)
        tk.Label(top_frame, text="TTL:").pack(side=tk.LEFT, padx=5)
        self.entry_ttl = tk.Entry(top_frame, width=5)
        self.entry_ttl.pack(side=tk.LEFT)
        tk.Label(top_frame, text="Algoritmo:").pack(side=tk.LEFT, padx=5)
        self.algo_var = tk.StringVar(value="flooding")
        algo_menu = tk.OptionMenu(top_frame, self.algo_var, "flooding", "informed_flooding", "random_walk", "informed_random_walk")
        algo_menu.pack(side=tk.LEFT)
        run_btn = tk.Button(top_frame, text="Executar busca", command=self.run_search)
        run_btn.pack(side=tk.LEFT, padx=5)
        compare_btn = tk.Button(top_frame, text="Comparar algoritmos", command=self.run_comparison)
        compare_btn.pack(side=tk.LEFT, padx=5)
        reset_cache_btn = tk.Button(top_frame, text="Limpar caches", command=self.reset_caches)
        reset_cache_btn.pack(side=tk.LEFT, padx=5)
        self.canvas = tk.Canvas(self.root, width=800, height=500, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)
        self.status_var = tk.StringVar()
        self.status_label = tk.Label(bottom_frame, textvariable=self.status_var, anchor="w")
        self.status_label.pack(side=tk.LEFT)
        self.log_text = tk.Text(self.root, height=10)
        self.log_text.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=5)

    def load_config(self):
        path = filedialog.askopenfilename(
            title="Selecionar arquivo de configuração",
            filetypes=[
                ("Text files", "*.txt *.cfg *.conf *.json *.yaml *.yml"),
                ("All files", "*.*"),
            ],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            self.network = P2PNetwork.from_config(text)
            self.status_var.set(f"Configuração carregada com {len(self.network.nodes)} nós.")
            self.draw_graph()
            self.log_text.delete("1.0", tk.END)
            self.log_text.insert(tk.END, "Configuração carregada com sucesso.\n")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def draw_graph(self):
        self.canvas.delete("all")
        self.node_positions = {}
        self.node_items = {}
        if not self.network:
            return
        n = len(self.network.nodes)
        cx, cy = 400, 250
        radius = min(cx, cy) - 60
        nodes_sorted = sorted(self.network.nodes.keys())
        for i, node_id in enumerate(nodes_sorted):
            angle = 2 * math.pi * i / n
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            self.node_positions[node_id] = (x, y)
        for node_id, node in self.network.nodes.items():
            x1, y1 = self.node_positions[node_id]
            for nb in node.neighbors:
                if nb not in self.node_positions:
                    continue
                x2, y2 = self.node_positions[nb]
                self.canvas.create_line(x1, y1, x2, y2, fill="#cccccc")
        node_radius = 18
        for node_id in nodes_sorted:
            x, y = self.node_positions[node_id]
            item = self.canvas.create_oval(
                x - node_radius,
                y - node_radius,
                x + node_radius,
                y + node_radius,
                fill="#ffffff",
                outline="#000000",
                width=2,
            )
            self.canvas.create_text(x, y, text=node_id)
            self.node_items[node_id] = item

    def reset_visual_state(self):
        for node_id, item in self.node_items.items():
            self.canvas.itemconfig(item, fill="#ffffff", outline="#000000", width=2)
        if self.animation_after_id is not None:
            self.root.after_cancel(self.animation_after_id)
            self.animation_after_id = None

    def reset_caches(self):
        if self.network:
            self.network.reset_caches()
            self.log_text.insert(tk.END, "Caches limpos.\n")

    def run_search(self):
        if not self.network:
            messagebox.showwarning("Aviso", "Carregue uma configuração primeiro.")
            return
        start_id = self.entry_start.get().strip()
        resource_id = self.entry_resource.get().strip()
        ttl_text = self.entry_ttl.get().strip()
        if not start_id or not resource_id or not ttl_text:
            messagebox.showwarning("Aviso", "Informe nó inicial, recurso e TTL.")
            return
        try:
            ttl = int(ttl_text)
        except ValueError:
            messagebox.showerror("Erro", "TTL deve ser um inteiro.")
            return
        algo = self.algo_var.get()
        try:
            result = self.network.run_search(start_id, resource_id, ttl, algo)
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            return
        self.current_steps = result["steps"]
        self.current_step_index = 0
        self.reset_visual_state()
        self.log_text.insert(
            tk.END,
            f"\nBusca: algo={algo}, start={start_id}, recurso={resource_id}, ttl={ttl}\n",
        )
        self.log_text.insert(
            tk.END,
            f"Mensagens: {result['messages']}, Nós envolvidos: {result['nodes_involved']}\n",
        )
        if result["found"]:
            self.log_text.insert(tk.END, f"Recurso encontrado em {result['found_at']}\n")
        else:
            self.log_text.insert(tk.END, "Recurso não encontrado.\n")
        self.animate_step()

    def run_comparison(self):
        if not self.network:
            messagebox.showwarning("Aviso", "Carregue uma configuração primeiro.")
            return
        start_id = self.entry_start.get().strip()
        resource_id = self.entry_resource.get().strip()
        ttl_text = self.entry_ttl.get().strip()
        if not start_id or not resource_id or not ttl_text:
            messagebox.showwarning("Aviso", "Informe nó inicial, recurso e TTL.")
            return
        try:
            ttl = int(ttl_text)
        except ValueError:
            messagebox.showerror("Erro", "TTL deve ser um inteiro.")
            return
        algorithms = [
            ("flooding", 3),
            ("informed_flooding", 3),
            ("random_walk", 10),
            ("informed_random_walk", 10),
        ]
        self.log_text.insert(tk.END, "\n=== COMPARAÇÃO ENTRE ALGORITMOS ===\n")
        self.log_text.insert(
            tk.END,
            f"Nó inicial: {start_id}, recurso: {resource_id}, TTL: {ttl}\n",
        )
        header = "{:<20} {:>5} {:>15} {:>18} {:>14}\n".format(
            "Algoritmo", "Runs", "Msg médias", "Nós médios", "% encontrado"
        )
        self.log_text.insert(tk.END, header)
        self.log_text.insert(tk.END, "-" * len(header) + "\n")
        for algo, runs in algorithms:
            self.network.reset_caches()
            msgs_total = 0
            nodes_total = 0
            found_count = 0
            for _ in range(runs):
                try:
                    result = self.network.run_search(start_id, resource_id, ttl, algo)
                except Exception as e:
                    messagebox.showerror("Erro", str(e))
                    return
                msgs_total += result["messages"]
                nodes_total += result["nodes_involved"]
                if result["found"]:
                    found_count += 1
            avg_msgs = msgs_total / runs
            avg_nodes = nodes_total / runs
            found_pct = 100.0 * found_count / runs
            line = "{:<20} {:>5} {:>15.2f} {:>18.2f} {:>13.1f}%\n".format(
                algo, runs, avg_msgs, avg_nodes, found_pct
            )
            self.log_text.insert(tk.END, line)
        self.status_var.set("Comparação de algoritmos concluída.")

    def animate_step(self):
        if self.current_step_index >= len(self.current_steps):
            return
        step = self.current_steps[self.current_step_index]
        self.current_step_index += 1
        stype = step[0]
        if stype == "visit":
            node_id = step[1]
            item = self.node_items.get(node_id)
            if item:
                self.canvas.itemconfig(item, fill="#ffeb99")
        elif stype == "send":
            a, b = step[1], step[2]
            if a in self.node_positions and b in self.node_positions:
                x1, y1 = self.node_positions[a]
                x2, y2 = self.node_positions[b]
                line = self.canvas.create_line(x1, y1, x2, y2, width=3)
                self.canvas.after(200, lambda: self.canvas.delete(line))
        elif stype == "found":
            node_id = step[1]
            item = self.node_items.get(node_id)
            if item:
                self.canvas.itemconfig(item, fill="#99ff99", outline="#008800", width=3)
        elif stype == "found_via_cache":
            node_id, dest = step[1], step[2]
            item = self.node_items.get(node_id)
            if item:
                self.canvas.itemconfig(item, fill="#99ccff", outline="#004488", width=3)
        elif stype == "not_found":
            pass
        self.animation_after_id = self.root.after(400, self.animate_step)

def main():
    root = tk.Tk()
    app = P2PSearchApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
