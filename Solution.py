
from email.headerregistry import UniqueSingleAddressHeader
from ssl import ALERT_DESCRIPTION_BAD_CERTIFICATE_HASH_VALUE
from Traversals import bfs_path
import heapq
from collections import deque, defaultdict
from Simulator import Simulator
import sys
class Solution:
    def __init__(self, problem, isp, graph, info):
        self.problem = problem
        self.isp = isp
        self.graph = graph
        self.info = info

    def runSim(self, clients, bandwidth, priorities, paths):
        sim = Simulator()
        Simulator.run(sim, self.graph, self.isp, clients, paths, bandwidth, priorities, 0)
        return Simulator.get_delays(sim, clients)

    def dijkstras(self, client, edge_usage, bandwidths):
        heap = [(0, self.isp, [self.isp])]
        visited = set()

        while heap:
            cost, node, path = heapq.heappop(heap)
            if node == client:
                return path
            if node in visited:
                continue
            visited.add(node)

            for neighbor in self.graph.get(node, []):
                if neighbor in visited:
                    continue
                new_path = path + [neighbor]
                delay = len(new_path) - 1

                edge_penalty = 0
                for i in range(len(new_path) - 1):
                    u, v = new_path[i], new_path[i+1]
                    edge_penalty += edge_usage.get((u, v), 0) / bandwidths.get(u, 1)

                total_cost = delay + edge_penalty
                heapq.heappush(heap, (total_cost, neighbor, new_path))
        return []

    def output_paths(self):
        alpha = self.info["alphas"]
        clients = self.info["list_clients"]
        payments = self.info["payments"]
        original_bandwidths = self.info["bandwidths"]
        bandwidths = original_bandwidths.copy()
        priorities = {}
        isp = self.isp
        paths = bfs_path(self.graph, isp, clients)

        # Ensure all clients meet the delay requirement
        while True:
            edge_usage = defaultdict(int)
            for path in paths.values():
                for i in range(len(path) - 1):
                    u, v = path[i], path[i+1]
                    edge_usage[(u, v)] += 1

            delays = self.runSim(clients, bandwidths, {}, paths)

            all_satisfied = True
            for client in clients:
                max_delay = alpha[client] * len(paths[client])
                if delays[client] > max_delay:
                    all_satisfied = False
                    new_path = self.dijkstras(client, edge_usage, bandwidths)
                    if new_path:
                        paths[client] = new_path
                    else:
                        worst_u = None
                        max_usage = -1
                        for i in range(len(paths[client]) - 1):
                            u = paths[client][i]
                            usage = edge_usage[(paths[client][i], paths[client][i+1])]
                            if usage > max_usage and u != isp:
                                worst_u = u
                                max_usage = usage
                        if worst_u:
                            bandwidths[worst_u] += 1
            if all_satisfied:
                break

        final_delays = self.runSim(clients, bandwidths, {}, paths)
        for client in clients:
            max_allow = alpha[client] * len(paths[client])
            if final_delays[client] <= 0.55 * max_allow:
                priorities[client] = 1
            elif final_delays[client] <= max_allow:
                priorities[client] = 2
            else:
                priorities[client] = 3

        # Calculate revenue
        X = 0
        for u in bandwidths:
            if u != isp:
                X += max(0, bandwidths[u] - original_bandwidths[u])
        Z = self.info["Z"]

        for client in clients:
            if final_delays[client] > alpha[client] * len(paths[client]):
                revenue = -X * Z
                return paths, bandwidths, priorities, revenue

        revenue = sum(payments[c] for c in clients) - X * Z
        return paths, bandwidths, priorities, revenue