import random
import time
import sys
import csv
from datetime import datetime

import pygame
import networkx as nx

SCREEN_WIDTH = 1600
SCREEN_HEIGHT = 900
MAP_MARGIN_X = 40
MAP_MARGIN_Y = 120
MAP_WIDTH = 880
MAP_HEIGHT = 720

COLOR_BG = (18, 22, 35)
COLOR_PANEL = (28, 34, 55)
COLOR_TEXT = (235, 235, 235)
COLOR_LINE = (200, 200, 210)
COLOR_BAD = (255, 140, 0)
COLOR_ROUTE = (220, 60, 60)
COLOR_NODE = (100, 180, 255)
COLOR_NODE_HIGHLIGHT = (255, 220, 80)
COLOR_BUTTON = (45, 80, 160)
COLOR_BUTTON_HOVER = (70, 110, 200)

class Vehiculo:
    def __init__(self, velocidad_kmh=60, combustible_inicial=100, consumo_km_l=10):
        self.velocidad_kmh = velocidad_kmh
        self.combustible = combustible_inicial
        self.combustible_inicial = combustible_inicial
        self.consumo_km_l = consumo_km_l

    def calcular_tiempo(self, distancia_km):
        return distancia_km / self.velocidad_kmh

    def calcular_consumo(self, distancia_km, factor=1.0):
        return distancia_km / self.consumo_km_l * factor

    def calcular_coste(self, distancia_km, precio_litro=1.5, factor=1.0):
        consumo = self.calcular_consumo(distancia_km, factor)
        return consumo * precio_litro


class Reparto:
    def __init__(self, num_nodos=7, vehiculo=None, seed=None):
        self.grafo = nx.Graph()
        self.num_nodos = num_nodos
        self.vehiculo = vehiculo if vehiculo else Vehiculo()
        self.seed = seed
        self.random = random.Random(seed)
        self.positions = None
        self.criterio = 'distancia'
        self.bad_edge = None
        self.crear_grafo()

    def crear_grafo(self):
        self.grafo.clear()
        for i in range(self.num_nodos):
            self.grafo.add_node(i)

        for i in range(self.num_nodos):
            for j in range(i + 1, self.num_nodos):
                distancia = self.random.randint(5, 50)
                self.grafo.add_edge(i, j, distancia=distancia, mal_estado=False, consumo_factor=1.0)

        self.bad_edge = self.random.choice(list(self.grafo.edges))
        u, v = self.bad_edge
        factor = round(self.random.uniform(1.4, 1.9), 2)
        self.grafo[u][v]['mal_estado'] = True
        self.grafo[u][v]['consumo_factor'] = factor

        self.positions = nx.spring_layout(self.grafo, seed=self.seed or 42)

    def _obtener_etiqueta_arista(self, u, v):
        data = self.grafo[u][v]
        etiqueta = f"{data['distancia']} km"
        if data['mal_estado']:
            etiqueta += " ⛔"
        return etiqueta

    def _calcular_coste_ruta(self, nodo_a, nodo_b, criterio):
        data = self.grafo[nodo_a][nodo_b]
        distancia = data['distancia']
        factor = data['consumo_factor']

        if criterio == 'distancia':
            coste = distancia
        elif criterio == 'tiempo':
            coste = self.vehiculo.calcular_tiempo(distancia)
        elif criterio == 'combustible':
            coste = self.vehiculo.calcular_consumo(distancia, factor)
        else:
            coste = distancia

        return coste

    def nearest_neighbor(self, inicio, criterio='distancia'):
        visitados = [inicio]
        actual = inicio
        while len(visitados) < self.num_nodos:
            vecinos = [
                (vecino, self._calcular_coste_ruta(actual, vecino, criterio))
                for vecino in self.grafo.neighbors(actual)
                if vecino not in visitados
            ]
            if not vecinos:
                break
            siguiente = min(vecinos, key=lambda x: x[1])[0]
            visitados.append(siguiente)
            actual = siguiente
        return visitados

    def backtracking(self, inicio, criterio='distancia'):
        mejor_ruta = None
        mejor_coste = float('inf')

        def backtrack(ruta_actual, coste_actual):
            nonlocal mejor_ruta, mejor_coste
            if len(ruta_actual) == self.num_nodos:
                if coste_actual < mejor_coste:
                    mejor_ruta = ruta_actual[:]
                    mejor_coste = coste_actual
                return

            for vecino in self.grafo.neighbors(ruta_actual[-1]):
                if vecino not in ruta_actual:
                    nuevo_coste = coste_actual + self._calcular_coste_ruta(ruta_actual[-1], vecino, criterio)
                    if nuevo_coste >= mejor_coste:
                        continue
                    ruta_actual.append(vecino)
                    backtrack(ruta_actual, nuevo_coste)
                    ruta_actual.pop()

        backtrack([inicio], 0)
        return mejor_ruta

    def _calcular_distancia_total_ruta(self, ruta):
        return sum(self.grafo[ruta[i]][ruta[i + 1]]['distancia'] for i in range(len(ruta) - 1))

    def _calcular_coste_total_ruta(self, ruta, criterio):
        return sum(self._calcular_coste_ruta(ruta[i], ruta[i + 1], criterio) for i in range(len(ruta) - 1))

    def _calcular_duracion_segmento(self, distancia):
        return min(12, max(4, round(distancia * 0.3, 1)))

    def mostrar_segmentos(self, ruta):
        retornos = []
        for i in range(len(ruta) - 1):
            data = self.grafo[ruta[i]][ruta[i + 1]]
            duracion = self._calcular_duracion_segmento(data['distancia'])
            estado = "MAL ESTADO" if data['mal_estado'] else "Bueno"
            retornos.append(f"{ruta[i]} -> {ruta[i + 1]}: {data['distancia']} km, {estado}, duración minijuego {duracion}s")
        return retornos

    def obtener_ruta_final(self, criterio):
        # Medir tiempo de Nearest Neighbor
        tiempo_inicio_nn = time.time()
        ruta_nn = self.nearest_neighbor(0, criterio=criterio)
        tiempo_ejecucion_nn = time.time() - tiempo_inicio_nn

        # Medir tiempo de Backtracking
        tiempo_inicio_bt = time.time()
        ruta_bt = self.backtracking(0, criterio=criterio)
        tiempo_ejecucion_bt = time.time() - tiempo_inicio_bt

        coste_nn = self._calcular_coste_total_ruta(ruta_nn, criterio)
        coste_bt = self._calcular_coste_total_ruta(ruta_bt, criterio)
        ruta_final = ruta_bt if coste_bt <= coste_nn else ruta_nn

        return {
            'nn': ruta_nn,
            'bt': ruta_bt,
            'final': ruta_final,
            'coste_nn': coste_nn,
            'coste_bt': coste_bt,
            'distancia_nn': self._calcular_distancia_total_ruta(ruta_nn),
            'distancia_bt': self._calcular_distancia_total_ruta(ruta_bt),
            'combustible_nn': self._calcular_coste_total_ruta(ruta_nn, 'combustible'),
            'combustible_bt': self._calcular_coste_total_ruta(ruta_bt, 'combustible'),
            'tiempo_nn': self.vehiculo.calcular_tiempo(self._calcular_distancia_total_ruta(ruta_nn)),
            'tiempo_bt': self.vehiculo.calcular_tiempo(self._calcular_distancia_total_ruta(ruta_bt)),
            'tiempo_ejecucion_nn': tiempo_ejecucion_nn,
            'tiempo_ejecucion_bt': tiempo_ejecucion_bt,
        }


class JuegoPygame:
    SCREEN_WIDTH = 720
    SCREEN_HEIGHT = 520
    CAR_WIDTH = 40
    CAR_HEIGHT = 60
    OBSTACLE_WIDTH = 40
    OBSTACLE_HEIGHT = 60
    BASE_SPEED = 7

    @staticmethod
    def jugar_segmento(duracion_segundos, numero_segmento, total_segmentos):
        pantalla_temp = pygame.display.set_mode((JuegoPygame.SCREEN_WIDTH, JuegoPygame.SCREEN_HEIGHT))
        pygame.display.set_caption(f"Minijuego Reparto: Segmento {numero_segmento}/{total_segmentos}")
        reloj = pygame.time.Clock()
        fuente = pygame.font.SysFont(None, 28)

        coche = pygame.Rect((JuegoPygame.SCREEN_WIDTH - JuegoPygame.CAR_WIDTH) // 2,
                           JuegoPygame.SCREEN_HEIGHT - JuegoPygame.CAR_HEIGHT - 20,
                           JuegoPygame.CAR_WIDTH, JuegoPygame.CAR_HEIGHT)
        obstaculos = []
        tiempo_inicio = pygame.time.get_ticks()
        tiempo_limite = duracion_segundos * 1000
        ultima_aparicion = 0
        intervalo_aparicion = max(450, 1000 - int(duracion_segundos * 40))
        obstaculo_velocidad = JuegoPygame.BASE_SPEED + int(duracion_segundos / 2)

        while True:
            tiempo_actual = pygame.time.get_ticks()
            tiempo_transcurrido = tiempo_actual - tiempo_inicio
            tiempo_restante = max(0, tiempo_limite - tiempo_transcurrido)

            if tiempo_transcurrido >= tiempo_limite:
                break

            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

            teclas = pygame.key.get_pressed()
            if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
                coche.x -= JuegoPygame.BASE_SPEED
            if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
                coche.x += JuegoPygame.BASE_SPEED

            coche.x = max(0, min(JuegoPygame.SCREEN_WIDTH - JuegoPygame.CAR_WIDTH, coche.x))

            if tiempo_actual - ultima_aparicion > intervalo_aparicion:
                ultima_aparicion = tiempo_actual
                x = random.randint(0, JuegoPygame.SCREEN_WIDTH - JuegoPygame.OBSTACLE_WIDTH)
                obstaculos.append({
                    'rect': pygame.Rect(x, -JuegoPygame.OBSTACLE_HEIGHT, JuegoPygame.OBSTACLE_WIDTH, JuegoPygame.OBSTACLE_HEIGHT),
                    'dx': random.choice([-2, 2]),
                    'vel': obstaculo_velocidad + random.randint(0, 3)
                })

            pantalla_temp.fill((30, 30, 30))
            texto = fuente.render(f"Segmento {numero_segmento}/{total_segmentos} - Tiempo restante: {tiempo_restante // 1000}s", True, (255, 255, 255))
            pantalla_temp.blit(texto, (20, 20))
            pygame.draw.rect(pantalla_temp, (0, 180, 255), coche)

            for obstaculo in obstaculos[:]:
                obstaculo['rect'].y += obstaculo['vel']
                if random.random() < 0.04:
                    obstaculo['rect'].x += obstaculo['dx']
                obstaculo['rect'].x = max(0, min(JuegoPygame.SCREEN_WIDTH - JuegoPygame.OBSTACLE_WIDTH, obstaculo['rect'].x))
                pygame.draw.rect(pantalla_temp, (255, 60, 60), obstaculo['rect'])
                if obstaculo['rect'].colliderect(coche):
                    texto_fin = fuente.render("¡Choque! Fin del segmento.", True, (255, 255, 255))
                    pantalla_temp.blit(texto_fin, (20, 60))
                    pygame.display.flip()
                    pygame.time.delay(800)
                    return False
                if obstaculo['rect'].y > JuegoPygame.SCREEN_HEIGHT:
                    obstaculos.remove(obstaculo)

            pygame.display.flip()
            reloj.tick(60)

        return True


class PygameRepartoApp:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Reparto TSP")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.SysFont(None, 44)
        self.font_medium = pygame.font.SysFont(None, 28)
        self.font_small = pygame.font.SysFont(None, 22)
        self.running = True
        self.state = 'MENU'
        self.criterio = 'distancia'
        self.reparto = Reparto(seed=int(time.time()))
        self.route_data = None
        self.app_message = ''
        self.game_stats = None

    def run(self):
        while self.running:
            self.handle_events()
            self.render()
            pygame.display.flip()
            self.clock.tick(60)
        pygame.quit()

    def handle_events(self):
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.running = False
            elif evento.type == pygame.KEYDOWN:
                if self.state == 'MENU':
                    self.handle_menu_keys(evento.key)
                elif self.state == 'MAP':
                    self.handle_map_keys(evento.key)
                elif self.state == 'RESULTS':
                    self.handle_results_keys(evento.key)

    def handle_menu_keys(self, key):
        if key == pygame.K_q:
            self.running = False
        elif key == pygame.K_1:
            self.criterio = 'distancia'
        elif key == pygame.K_2:
            self.criterio = 'tiempo'
        elif key == pygame.K_3:
            self.criterio = 'combustible'
        elif key == pygame.K_g:
            self.generar_mapa()
            self.state = 'MAP'

    def handle_map_keys(self, key):
        if key == pygame.K_q:
            self.running = False
        elif key == pygame.K_r:
            self.generar_mapa()
        elif key == pygame.K_m:
            self.state = 'MENU'
        elif key == pygame.K_SPACE:
            if self.route_data:
                self.correr_minijuego()

    def handle_results_keys(self, key):
        if key == pygame.K_q:
            self.running = False
        elif key == pygame.K_m:
            self.state = 'MENU'

    def generar_mapa(self):
        self.reparto.criterio = self.criterio
        self.reparto.crear_grafo()
        self.route_data = self.reparto.obtener_ruta_final(self.criterio)
        if self.route_data['final']:
            self.app_message = f"Mapa generado con criterio {self.criterio}. Presiona SPACE para jugar." 
        else:
            self.app_message = "No se pudo generar la ruta." 

    def correr_minijuego(self):
        ruta = self.route_data['final']
        success = True
        segmentos = self.reparto.mostrar_segmentos(ruta)
        for index, segmento in enumerate(segmentos, start=1):
            distancia = self.reparto.grafo[ruta[index - 1]][ruta[index]]['distancia']
            duracion = self.reparto._calcular_duracion_segmento(distancia)
            result = JuegoPygame.jugar_segmento(duracion, index, len(segmentos))
            if not result:
                success = False
                break
        
        # Restaurar la pantalla principal después del minijuego
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Reparto TSP - Pygame")
        
        # Guardar datos en ambos casos (éxito o fallo)
        self.game_stats = self.route_data.copy()
        self.game_stats['success'] = success
        self.game_stats['timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.guardar_estadisticas_csv()
        
        if success:
            self.app_message = 'Minijuego completado. Regresa al menú con M.'
        else:
            self.app_message = 'Minijuego fallido. Regenera el mapa con R.'
        self.state = 'RESULTS'

    def guardar_estadisticas_csv(self):
        if not self.game_stats:
            return
        filename = r'resultados_repartos.csv'
        try:
            with open(filename, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                if f.tell() == 0:
                    writer.writerow(['Ruta Nearest Neighbor', 'Ruta Backtracking', 'Ruta Elegida', 
                                   'Carretera Mala', 'Distancia (km)', 'Tiempo (h)', 'Consumo (L)',
                                   'Tipo de Optimizacion'])
                
                # Determinar qué ruta fue elegida
                ruta_elegida_nombre = 'Nearest Neighbor' if self.game_stats['final'] == self.game_stats['nn'] else 'Backtracking'
                
                # Obtener valores de la ruta elegida
                if ruta_elegida_nombre == 'Nearest Neighbor':
                    distancia_final = self.game_stats.get('distancia_nn', 0)
                    tiempo_final = self.game_stats.get('tiempo_nn', 0)
                    consumo_final = self.game_stats.get('combustible_nn', 0)
                else:
                    distancia_final = self.game_stats.get('distancia_bt', 0)
                    tiempo_final = self.game_stats.get('tiempo_bt', 0)
                    consumo_final = self.game_stats.get('combustible_bt', 0)
                
                writer.writerow([
                    str(self.game_stats.get('nn', '')),
                    str(self.game_stats.get('bt', '')),
                    ruta_elegida_nombre,
                    f"{self.reparto.bad_edge[0]}-{self.reparto.bad_edge[1]}",
                    f"{distancia_final:.1f}",
                    f"{tiempo_final:.2f}",
                    f"{consumo_final:.2f}",
                    self.criterio
                ])
        except Exception as e:
            print(f"Error al guardar CSV: {e}")

    def render(self):
        self.screen.fill(COLOR_BG)
        if self.state == 'MENU':
            self.render_menu()
        elif self.state in ('MAP', 'RESULTS'):
            self.render_map()
        self.render_footer()

    def render_menu(self):
        title_surface = self.font_large.render('Reparto TSP en Pygame', True, COLOR_TEXT)
        self.screen.blit(title_surface, (MAP_MARGIN_X, 30))

        opciones = [
            '1) Criterio: distancia',
            '2) Criterio: tiempo',
            '3) Criterio: combustible',
            'G) Generar mapa y calcular rutas',
            'Q) Salir'
        ]

        for i, linea in enumerate(opciones):
            surface = self.font_medium.render(linea, True, COLOR_TEXT)
            self.screen.blit(surface, (MAP_MARGIN_X, 120 + i * 45))

        text = 'Presiona 1-3 para cambiar el criterio, G para generar.'
        self.screen.blit(self.font_small.render(text, True, COLOR_TEXT), (MAP_MARGIN_X, 360))

    def render_map(self):
        pygame.draw.rect(self.screen, COLOR_PANEL, (MAP_MARGIN_X, MAP_MARGIN_Y, MAP_WIDTH, MAP_HEIGHT), border_radius=10)
        if self.route_data:
            self.draw_graph(self.route_data['final'])
            self.draw_route_info()
        else:
            self.screen.blit(self.font_medium.render('Genera el mapa primero con G.', True, COLOR_TEXT), (MAP_MARGIN_X + 20, MAP_MARGIN_Y + 20))

        if self.state == 'MAP':
            text_lines = [
                'R) Regenerar mapa',
                'M) Volver al menú',
                'SPACE) Jugar minijuego',
                'Q) Salir'
            ]
        else:
            text_lines = [
                'M) Volver al menú',
                'Q) Salir'
            ]
        for i, linea in enumerate(text_lines):
            surface = self.font_medium.render(linea, True, COLOR_TEXT)
            self.screen.blit(surface, (MAP_MARGIN_X + MAP_WIDTH + 20, MAP_MARGIN_Y + 20 + i * 40))
        else:
            self.screen.blit(self.font_medium.render(self.app_message, True, COLOR_TEXT), (MAP_MARGIN_X + MAP_WIDTH + 20, MAP_MARGIN_Y + 240))

    def draw_graph(self, ruta_final):
        positions = self.get_scaled_positions()
        for u, v in self.reparto.grafo.edges():
            start = positions[u]
            end = positions[v]
            data = self.reparto.grafo[u][v]
            color = COLOR_BAD if data['mal_estado'] else COLOR_LINE
            width = 4 if data['mal_estado'] else 2
            pygame.draw.line(self.screen, color, start, end, width)

        if ruta_final and len(ruta_final) > 1:
            for i in range(len(ruta_final) - 1):
                a = ruta_final[i]
                b = ruta_final[i + 1]
                pygame.draw.line(self.screen, COLOR_ROUTE, positions[a], positions[b], 6)

        for nodo, pos in positions.items():
            radio = 18
            color = COLOR_NODE
            pygame.draw.circle(self.screen, color, pos, radio)
            pygame.draw.circle(self.screen, COLOR_BG, pos, radio - 8)
            texto = self.font_small.render(str(nodo), True, COLOR_TEXT)
            self.screen.blit(texto, (pos[0] - texto.get_width() // 2, pos[1] - texto.get_height() // 2))

        if self.reparto.bad_edge:
            u, v = self.reparto.bad_edge
            start = positions[u]
            end = positions[v]
            mid = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
            self.screen.blit(self.font_small.render('MAL ESTADO', True, COLOR_BAD), (mid[0] - 40, mid[1] - 20))

    def draw_route_info(self):
        if not self.route_data:
            return

        if self.state == 'RESULTS' and self.game_stats:
            lines = [
                '=== RESULTADO DEL MINIJUEGO ===',
                f'Estado: {"✓ COMPLETADO" if self.game_stats.get("success") else "✗ FALLIDO"}',
                f'Timestamp: {self.game_stats.get("timestamp", "")}',
                '',
                f'CRITERIO: {self.criterio.upper()}',
                f'Ruta final: {self.game_stats["final"]}',
                '',
                'OPTIMIZACIÓN:',
                f'Distancia NN: {self.game_stats["distancia_nn"]:.1f} km',
                f'Distancia BT: {self.game_stats["distancia_bt"]:.1f} km',
                f'Tiempo NN: {self.game_stats["tiempo_nn"]:.2f} h',
                f'Tiempo BT: {self.game_stats["tiempo_bt"]:.2f} h',
                f'Consumo NN: {self.game_stats["combustible_nn"]:.2f} L',
                f'Consumo BT: {self.game_stats["combustible_bt"]:.2f} L',
                '',
                f'Mejora: {self._calcular_mejora_texto()}',
                '',
                f'Carretera mala: {self.reparto.bad_edge[0]} - {self.reparto.bad_edge[1]}',
                '',
                'Datos guardados en resultados_repartos.csv',
                'Presiona M para volver al menú.'
            ]
        else:
            lines = [
                f'CRITERIO: {self.criterio.upper()}',
                f'Ruta recomendada: {self.route_data["final"]}',
                f'Distancia NN: {self.route_data["distancia_nn"]:.1f} km',
                f'Distancia BT: {self.route_data["distancia_bt"]:.1f} km',
                f'Tiempo NN: {self.route_data["tiempo_nn"]:.2f} h',
                f'Tiempo BT: {self.route_data["tiempo_bt"]:.2f} h',
                f'Consumo NN: {self.route_data["combustible_nn"]:.2f} L',
                f'Consumo BT: {self.route_data["combustible_bt"]:.2f} L',
                f'Carretera en mal estado: {self.reparto.bad_edge[0]} - {self.reparto.bad_edge[1]}',
                'Presiona SPACE para iniciar el minijuego en la ruta final.'
            ]

        x = MAP_MARGIN_X + MAP_WIDTH + 20
        y = MAP_MARGIN_Y + 180
        for line in lines:
            self.screen.blit(self.font_small.render(line, True, COLOR_TEXT), (x, y))
            y += 24

    def _calcular_mejora_texto(self):
        if not self.game_stats:
            return '0.0%'

        criterio = self.criterio
        if criterio == 'distancia':
            mejor = self.game_stats['distancia_bt'] if self.game_stats['final'] == self.game_stats['bt'] else self.game_stats['distancia_nn']
            peor = self.game_stats['distancia_nn'] if self.game_stats['final'] == self.game_stats['bt'] else self.game_stats['distancia_bt']
        elif criterio == 'tiempo':
            mejor = self.game_stats['tiempo_bt'] if self.game_stats['final'] == self.game_stats['bt'] else self.game_stats['tiempo_nn']
            peor = self.game_stats['tiempo_nn'] if self.game_stats['final'] == self.game_stats['bt'] else self.game_stats['tiempo_bt']
        else:
            mejor = self.game_stats['combustible_bt'] if self.game_stats['final'] == self.game_stats['bt'] else self.game_stats['combustible_nn']
            peor = self.game_stats['combustible_nn'] if self.game_stats['final'] == self.game_stats['bt'] else self.game_stats['combustible_bt']

        if peor == 0:
            return '0.0%'

        mejora = (peor - mejor) / peor * 100
        return f'{mejora:.1f}%'

    def get_scaled_positions(self):
        scaled = {}
        for nodo, coord in self.reparto.positions.items():
            x = int(MAP_MARGIN_X + (coord[0] + 1) / 2 * (MAP_WIDTH - 120) + 60)
            y = int(MAP_MARGIN_Y + (coord[1] + 1) / 2 * (MAP_HEIGHT - 120) + 60)
            scaled[nodo] = (x, y)
        return scaled

    def render_footer(self):
        footer = self.font_small.render('Teclas: Q salir | M menú | R regenerar | SPACE jugar minijuego', True, COLOR_TEXT)
        self.screen.blit(footer, (MAP_MARGIN_X, SCREEN_HEIGHT - 40))


if __name__ == '__main__':
    app = PygameRepartoApp()
    app.run()
