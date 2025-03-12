import asyncio
import base64
import networkx as nx
import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from matplotlib import font_manager
from io import BytesIO


class TournamentGraph:
    def __init__(self, matches):
        self.matches = matches
        self.graph = None

    def get_playoff_levels(self):
        node_map = {match.match_id: {**match.__dict__, "children": []} for match in self.matches}
        root_nodes = [match.match_id for match in self.matches if match.next_match_id is None]

        for match in self.matches:
            if match.next_match_id:
                node_map[match.next_match_id]["children"].append(match.match_id)

        levels = []

        def traverse(node_id, level):
            if len(levels) <= level:
                levels.append([])
            levels[level].append(node_map[node_id])
            for child_id in node_map[node_id]["children"]:
                traverse(child_id, level + 1)

        for root_id in root_nodes:
            traverse(root_id, 0)

        return levels

    def get_tree_data(self, leveled_matches):
        nodes = []
        edges = []
        coeff_y = 150
        coeff_x = 350
        levels = len(leveled_matches)
        max_nodes = max(len(level) for level in leveled_matches)
        start_x = (levels - 1) * coeff_x
        start_y = coeff_y if levels <= 2 else (max_nodes - 1.5) * coeff_y

        overall_index = 0
        for level_index, level in enumerate(leveled_matches):
            delta_y = coeff_y / (1 + level_index * 0.2)
            for index, match in enumerate(level):
                team1 = match["team1"].name if match["team1"] else " "
                team2 = match["team2"].name if match["team2"] else " "
                nodes.append({
                    "id": str(match["match_id"]),
                    "data": {
                        "id": match["match_id"],
                        "team1": team1,
                        "team2": team2
                    },
                    "position": {
                        "x": start_x - level_index * coeff_x,
                        "y": start_y - index * delta_y
                    }
                })
                for child_id in match["children"]:
                    edges.append({
                        "source": str(match["match_id"]),
                        "target": str(child_id),
                    })
                overall_index += 1

        return nodes, edges

    async def create_tournament_graph(self):
        self.graph = await asyncio.to_thread(self._build_graph)

    def _build_graph(self):
        leveled_matches = self.get_playoff_levels()
        nodes, edges = self.get_tree_data(leveled_matches)
        G = nx.DiGraph()

        for node in nodes:
            label = f"{node['data']['team1']}\n{node['data']['team2']}"
            G.add_node(node["id"], pos=(node["position"]["x"], node["position"]["y"]), label=label)

        for edge in edges:
            G.add_edge(edge["source"], edge["target"])

        return G

    async def draw_graph(self):
        if self.graph is None:
            await self.create_tournament_graph()

        img_stream = await asyncio.to_thread(self._render_graph)
        return img_stream

    def _render_graph(self):
        G = self.graph
        pos = nx.get_node_attributes(G, "pos")
        labels = nx.get_node_attributes(G, "label")

        font = font_manager.FontProperties(size=10)

        max_label_width = 0
        for label in labels.values():
            width, _ = plt.text(0, 0, label, fontproperties=font).get_window_extent().bounds[2:4]
            max_label_width = max(max_label_width, width)

        padding = 20
        node_width = max_label_width + padding
        node_height = padding + 40

        plt.figure(figsize=(20, 20))

        nx.draw(G, pos, with_labels=True, labels=labels,
                node_size=[node_width * node_height * 2 for _ in G.nodes], node_color="white",
                font_size=12, font_weight="bold", arrows=False, node_shape="s", edgecolors='black', linewidths=2)

        plt.title("Tournament Bracket")

        img_stream = BytesIO()
        plt.savefig(img_stream, format='png')

        img_stream.seek(0)
        plt.close()

        return img_stream

    async def get_graph_base64(self):
        img_stream = await self.draw_graph()
        return await asyncio.to_thread(lambda: base64.b64encode(img_stream.read()).decode('utf-8'))
