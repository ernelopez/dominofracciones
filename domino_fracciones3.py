import pygame
import random
import os
from fractions import Fraction
from math import atan2, degrees

pygame.init()

ANCHO_INICIAL = 1200
ALTO_INICIAL = 800

screen = pygame.display.set_mode((ANCHO_INICIAL, ALTO_INICIAL), pygame.RESIZABLE)
pygame.display.set_caption("Dominó de fracciones")

clock = pygame.time.Clock()

# Colores
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
VERDE = (100, 220, 120)
GRIS_FONDO = (40, 40, 40)
GRIS_PANEL = (30, 30, 30)
AMARILLO = (250, 210, 90)
VERDE_MSG = (100, 220, 120)
ROJO_MSG = (220, 90, 90)
CELESTE = (120, 190, 255)

fuente = pygame.font.SysFont(None, 24)
fuente_grande = pygame.font.SysFont(None, 36)

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
FONDO_FICHA = pygame.image.load(os.path.join(ASSETS_DIR, "ficha_fondo.png")).convert_alpha()
DORSO_FICHA = pygame.image.load(os.path.join(ASSETS_DIR, "ficha_dorso.png")).convert_alpha()


# ---------------------------------------------------------------------------
# Modelo de datos
# ---------------------------------------------------------------------------

class Fraccion:

    def __init__(self, numerador, denominador):
        self.numerador = numerador
        self.denominador = denominador

    def valor(self):
        return Fraction(self.numerador, self.denominador)

    def texto(self):
        return f"{self.numerador}/{self.denominador}"


class Ficha:

    ANCHO_FICHA = 100
    ALTO_FICHA = 55

    def __init__(self, izquierda, derecha):

        self.izquierda = izquierda
        self.derecha = derecha

        self.x = 0
        self.y = 0

        self.ancho = self.ANCHO_FICHA
        self.alto = self.ALTO_FICHA

        # Rotación visual (0 o 90) mientras está en mano/pozo, antes de jugarla
        self.angulo_mano = 0

        # Estado: "pozo" (boca abajo), "mano1", "mano2" o "tablero"
        self.estado = "pozo"
        self.dueño = None  # 1 o 2 cuando está en una mano

        self.arrastrando = False
        self.offset_x = 0
        self.offset_y = 0

        # Para distinguir clic de arrastre
        self.click_x = 0
        self.click_y = 0
        self.se_movio = False

        # Ángulo en el tablero, calculado dinámicamente según hacia dónde
        # apunta realmente esa ficha dentro del camino (ver reacomodar_cadena)
        self.tablero_centro = (0, 0)
        self.tablero_angulo = 0.0

    def es_doble(self):
        return self.izquierda.valor() == self.derecha.valor()

    def valor_maximo(self):
        return max(self.izquierda.valor(), self.derecha.valor())

    def rect(self):
        return pygame.Rect(self.x, self.y, self.ancho, self.alto)

    def girar_logico(self):
        """Invierte izquierda/derecha (para que el lado que coincide quede pegado a la cadena)."""
        self.izquierda, self.derecha = self.derecha, self.izquierda

    def dibujar(self, pantalla, boca_abajo=False):

        if boca_abajo:
            superficie = pygame.transform.smoothscale(DORSO_FICHA, (self.ancho, self.alto))
            pantalla.blit(superficie, (self.x, self.y))
            return

        # Armamos la ficha "horizontal" en una superficie aparte y después la rotamos
        base = pygame.Surface((self.ancho, self.alto), pygame.SRCALPHA)

        fondo = pygame.transform.smoothscale(FONDO_FICHA, (self.ancho, self.alto))
        base.blit(fondo, (0, 0))

        if self.arrastrando:
            resaltado = pygame.Surface((self.ancho, self.alto), pygame.SRCALPHA)
            resaltado.fill((250, 210, 90, 70))
            base.blit(resaltado, (0, 0))

        pygame.draw.line(base, NEGRO, (self.ancho // 2, 4), (self.ancho // 2, self.alto - 4), 2)

        texto1 = fuente.render(self.izquierda.texto(), True, NEGRO)
        texto2 = fuente.render(self.derecha.texto(), True, NEGRO)

        base.blit(texto1, texto1.get_rect(center=(self.ancho * 0.25, self.alto // 2)))
        base.blit(texto2, texto2.get_rect(center=(self.ancho * 0.75, self.alto // 2)))

        if self.estado == "tablero":
            angulo = self.tablero_angulo
            cx, cy = self.tablero_centro
        else:
            angulo = self.angulo_mano
            cx, cy = self.x + self.ancho / 2, self.y + self.alto / 2

        if angulo:
            base = pygame.transform.rotate(base, angulo)

        rect_final = base.get_rect(center=(cx, cy))
        pantalla.blit(base, rect_final.topleft)


# Las 28 fichas del juego: (izquierda, derecha) como pares (numerador, denominador).
# Las primeras 7 son "dobles" (mismo valor de los dos lados), igual que en un dominó clásico.
FICHAS_DATA = [
    ((1, 2), (50, 100)),
    ((1, 4), (4, 16)),
    ((1, 8), (8, 64)),
    ((1, 3), (3, 9)),
    ((1, 6), (6, 36)),
    ((1, 5), (5, 25)),
    ((1, 10), (10, 100)),
    ((10, 40), (4, 8)),
    ((3, 24), (2, 8)),
    ((10, 30), (2, 16)),
    ((10, 60), (2, 6)),
    ((5, 25), (2, 12)),
    ((4, 40), (2, 10)),
    ((25, 50), (5, 40)),
    ((3, 12), (4, 12)),
    ((10, 80), (2, 12)),
    ((5, 15), (3, 15)),
    ((10, 60), (3, 30)),
    ((7, 21), (40, 80)),
    ((6, 36), (25, 100)),
    ((4, 20), (4, 32)),
    ((8, 80), (8, 24)),
    ((12, 24), (1, 6)),
    ((5, 20), (1, 5)),
    ((100, 800), (6, 60)),
    ((2, 10), (5, 10)),
    ((7, 70), (6, 24)),
    ((30, 60), (5, 50)),
]


def crear_fichas():
    fichas = [Ficha(Fraccion(*izq), Fraccion(*der)) for izq, der in FICHAS_DATA]
    random.shuffle(fichas)
    return fichas


def repartir(fichas):
    """Reparte 6 fichas a cada jugador; el resto queda en el pozo."""

    mano1 = fichas[0:6]
    mano2 = fichas[6:12]
    pozo = fichas[12:]

    for f in mano1:
        f.estado = "mano1"
        f.dueño = 1

    for f in mano2:
        f.estado = "mano2"
        f.dueño = 2

    for f in pozo:
        f.estado = "pozo"

    return mano1, mano2, pozo


def determinar_jugador_inicial(mano1, mano2):
    """El jugador que tenga el doble más alto empieza; si nadie tiene doble,
    empieza quien tenga la ficha de mayor valor."""

    dobles1 = [f for f in mano1 if f.es_doble()]
    dobles2 = [f for f in mano2 if f.es_doble()]

    if dobles1 or dobles2:
        mejor1 = max((f.valor_maximo() for f in dobles1), default=None)
        mejor2 = max((f.valor_maximo() for f in dobles2), default=None)

        if mejor1 is not None and (mejor2 is None or mejor1 > mejor2):
            return 1
        if mejor2 is not None and (mejor1 is None or mejor2 > mejor1):
            return 2

    max1 = max(f.valor_maximo() for f in mano1)
    max2 = max(f.valor_maximo() for f in mano2)

    return 1 if max1 >= max2 else 2


# ---------------------------------------------------------------------------
# Estado del juego
# ---------------------------------------------------------------------------

todas_las_fichas = crear_fichas()
mano1, mano2, pozo = repartir(todas_las_fichas)
cadena = []  # fichas colocadas en el tablero, en orden (de "extremo izquierdo" a "extremo derecho")

jugador_actual = determinar_jugador_inicial(mano1, mano2)

mensaje = ""
mensaje_timer = 0

ficha_seleccionada = None

# Posición a lo largo del camino del tablero (arco) que ocupan los dos extremos de la cadena
s_izq = 0.0
s_der = 0.0


def mano_del_jugador(n):
    return mano1 if n == 1 else mano2


def cambiar_turno():
    global jugador_actual
    jugador_actual = 2 if jugador_actual == 1 else 1


def mostrar_mensaje(texto, duracion=90):
    global mensaje, mensaje_timer
    mensaje = texto
    mensaje_timer = duracion


# ---------------------------------------------------------------------------
# Layout (se recalcula en cada resize, así funciona con ventana redimensionable)
# ---------------------------------------------------------------------------

def calcular_layout():
    ancho, alto = screen.get_size()

    ancho_mano = 150

    rect_mano1 = pygame.Rect(0, 0, ancho_mano, alto)
    rect_mano2 = pygame.Rect(ancho - ancho_mano, 0, ancho_mano, alto)

    rect_pozo = pygame.Rect(ancho_mano + 10, 10, ancho - 2 * ancho_mano - 20, 90)

    margen = 40
    rect_tablero = pygame.Rect(
        ancho_mano + margen,
        rect_pozo.bottom + margen,
        ancho - 2 * ancho_mano - 2 * margen,
        alto - rect_pozo.bottom - margen - 70,
    )

    return ancho, alto, rect_mano1, rect_mano2, rect_pozo, rect_tablero


def camino_tablero(rect_tablero):
    """Devuelve las esquinas del camino rectangular por el que 'dobla' la cadena
    de fichas dentro del área del tablero, junto con el perímetro total."""

    inset = Ficha.ALTO_FICHA // 2 + 5
    area = rect_tablero.inflate(-2 * inset, -2 * inset)

    esquinas = [area.topleft, area.topright, area.bottomright, area.bottomleft]
    lados = [area.width, area.height, area.width, area.height]
    perimetro = sum(lados)

    return esquinas, lados, perimetro


def punto_en_camino(s, rect_tablero):
    """Convierte una posición de arco 's' en un punto (x, y) y un ángulo (0 o 90)."""

    esquinas, lados, perimetro = camino_tablero(rect_tablero)

    s = s % perimetro

    acumulado = 0
    for i in range(4):
        largo = lados[i]

        if s <= acumulado + largo:
            t = (s - acumulado) / largo if largo else 0
            x0, y0 = esquinas[i]
            x1, y1 = esquinas[(i + 1) % 4]
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            angulo = 0 if i in (0, 2) else 90
            return x, y, angulo

        acumulado += largo

    x0, y0 = esquinas[0]
    return x0, y0, 0


def reacomodar_cadena(rect_tablero):
    """Recalcula posición y rotación de cada ficha ya colocada, mirando los dos
    puntos reales del camino que ocupa (borde de entrada y de salida), para que
    el giro visual sea siempre el correcto sin importar en qué esquina esté."""

    if not cadena:
        return

    s = s_izq

    for ficha in cadena:
        s_min = s
        s_max = s + Ficha.ANCHO_FICHA

        x_min, y_min, _ = punto_en_camino(s_min, rect_tablero)
        x_max, y_max, _ = punto_en_camino(s_max, rect_tablero)

        dx = x_max - x_min
        dy = y_max - y_min

        ficha.tablero_angulo = -degrees(atan2(dy, dx))
        ficha.tablero_centro = ((x_min + x_max) / 2, (y_min + y_max) / 2)

        ficha.x = ficha.tablero_centro[0] - ficha.ancho / 2
        ficha.y = ficha.tablero_centro[1] - ficha.alto / 2

        s += Ficha.ANCHO_FICHA


def ubicar_mano(fichas, rect):
    """Acomoda las fichas de una mano en una columna dentro de su panel lateral."""

    if not fichas:
        return

    margen = 12
    x = rect.x + (rect.width - Ficha.ANCHO_FICHA) // 2
    y = rect.y + 40

    for f in fichas:
        f.x = x
        f.y = y
        f.ancho = Ficha.ANCHO_FICHA
        f.alto = Ficha.ALTO_FICHA
        y += Ficha.ALTO_FICHA + margen


def ubicar_pozo(fichas, rect):
    """Acomoda las fichas del pozo (boca abajo) en filas dentro de su panel."""

    if not fichas:
        return

    margen = 8
    columnas = max(1, rect.width // (Ficha.ANCHO_FICHA + margen))
    x0 = rect.x + margen
    y0 = rect.y + margen

    for i, f in enumerate(fichas):
        col = i % columnas
        fila = i // columnas
        f.ancho = Ficha.ANCHO_FICHA
        f.alto = Ficha.ALTO_FICHA
        f.x = x0 + col * (Ficha.ANCHO_FICHA + margen)
        f.y = y0 + fila * (Ficha.ALTO_FICHA + margen)


# ---------------------------------------------------------------------------
# Lógica de juego
# ---------------------------------------------------------------------------

def extremos_actuales():
    if not cadena:
        return None, None
    return cadena[0].izquierda.valor(), cadena[-1].derecha.valor()


def zonas_enganche(rect_tablero):
    if not cadena:
        cx, cy = rect_tablero.center
        zona = pygame.Rect(0, 0, Ficha.ANCHO_FICHA * 2, Ficha.ALTO_FICHA * 2)
        zona.center = (cx, cy)
        return zona, zona

    x1, y1, _ = punto_en_camino(s_izq, rect_tablero)
    x2, y2, _ = punto_en_camino(s_der, rect_tablero)

    tam = Ficha.ANCHO_FICHA * 1.4
    zona_izq = pygame.Rect(0, 0, tam, tam)
    zona_izq.center = (x1, y1)

    zona_der = pygame.Rect(0, 0, tam, tam)
    zona_der.center = (x2, y2)

    return zona_izq, zona_der


def intentar_colocar(ficha, pos, rect_tablero):
    global s_izq, s_der

    if ficha.dueño != jugador_actual:
        return  # solo se puede jugar con fichas de la propia mano

    if not cadena:
        if not rect_tablero.collidepoint(pos):
            return  # hay que soltarla dentro del tablero
        cadena.append(ficha)
        s_izq = -Ficha.ANCHO_FICHA / 2
        s_der = Ficha.ANCHO_FICHA / 2
        ficha.estado = "tablero"
        mano_del_jugador(ficha.dueño).remove(ficha)
        reacomodar_cadena(rect_tablero)
        mostrar_mensaje("¡Bien!")
        cambiar_turno()
        return

    zona_izq, zona_der = zonas_enganche(rect_tablero)

    left_end, right_end = extremos_actuales()
    colocada = False

    if zona_izq.collidepoint(pos):
        if ficha.derecha.valor() == left_end:
            cadena.insert(0, ficha)
            s_izq -= Ficha.ANCHO_FICHA
            colocada = True
        elif ficha.izquierda.valor() == left_end:
            ficha.girar_logico()
            cadena.insert(0, ficha)
            s_izq -= Ficha.ANCHO_FICHA
            colocada = True

    elif zona_der.collidepoint(pos):
        if ficha.izquierda.valor() == right_end:
            cadena.append(ficha)
            s_der += Ficha.ANCHO_FICHA
            colocada = True
        elif ficha.derecha.valor() == right_end:
            ficha.girar_logico()
            cadena.append(ficha)
            s_der += Ficha.ANCHO_FICHA
            colocada = True

    if colocada:
        ficha.estado = "tablero"
        mano_del_jugador(ficha.dueño).remove(ficha)
        reacomodar_cadena(rect_tablero)
        mostrar_mensaje("¡Bien!")
        cambiar_turno()
    else:
        mostrar_mensaje("¡Mal!")


def robar_del_pozo():
    """El jugador activo levanta una ficha del pozo (boca abajo) y la suma a su mano."""

    if not pozo:
        return

    ficha = pozo.pop()
    ficha.estado = f"mano{jugador_actual}"
    ficha.dueño = jugador_actual
    ficha.angulo_mano = 0
    mano_del_jugador(jugador_actual).append(ficha)


# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------

running = True

while running:

    ancho, alto, rect_mano1, rect_mano2, rect_pozo, rect_tablero = calcular_layout()

    screen.fill(GRIS_FONDO)

    for evento in pygame.event.get():

        if evento.type == pygame.QUIT:
            running = False

        if evento.type == pygame.VIDEORESIZE:
            screen = pygame.display.set_mode((evento.w, evento.h), pygame.RESIZABLE)

        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:

            # ¿Clic en el pozo? -> robar ficha
            if rect_pozo.collidepoint(evento.pos) and pozo:
                robar_del_pozo()
            else:
                mano_activa = mano_del_jugador(jugador_actual)
                for ficha in reversed(mano_activa):
                    if ficha.rect().collidepoint(evento.pos):
                        ficha_seleccionada = ficha
                        ficha.arrastrando = True
                        ficha.se_movio = False
                        ficha.click_x, ficha.click_y = evento.pos
                        ficha.offset_x = ficha.x - evento.pos[0]
                        ficha.offset_y = ficha.y - evento.pos[1]
                        break

        if evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            if ficha_seleccionada is not None:
                ficha_seleccionada.arrastrando = False

                if not ficha_seleccionada.se_movio:
                    # Fue un clic (no un arrastre): gira la ficha 90°
                    ficha_seleccionada.angulo_mano = (ficha_seleccionada.angulo_mano + 90) % 360
                else:
                    intentar_colocar(ficha_seleccionada, evento.pos, rect_tablero)

                ficha_seleccionada = None

        if evento.type == pygame.MOUSEMOTION:
            if ficha_seleccionada is not None:
                dx = evento.pos[0] - ficha_seleccionada.click_x
                dy = evento.pos[1] - ficha_seleccionada.click_y
                if dx * dx + dy * dy > 16:
                    ficha_seleccionada.se_movio = True

                ficha_seleccionada.x = evento.pos[0] + ficha_seleccionada.offset_x
                ficha_seleccionada.y = evento.pos[1] + ficha_seleccionada.offset_y

    # --- Layout de manos y pozo (si no se está arrastrando esa ficha) ---
    ubicar_mano([f for f in mano1 if f is not ficha_seleccionada], rect_mano1)
    ubicar_mano([f for f in mano2 if f is not ficha_seleccionada], rect_mano2)
    ubicar_pozo(pozo, rect_pozo)

    if cadena:
        reacomodar_cadena(rect_tablero)

    # --- Paneles ---
    pygame.draw.rect(screen, GRIS_PANEL, rect_mano1, border_radius=8)
    pygame.draw.rect(screen, GRIS_PANEL, rect_mano2, border_radius=8)
    pygame.draw.rect(screen, GRIS_PANEL, rect_pozo, border_radius=8)
    pygame.draw.rect(screen, VERDE, rect_tablero, 3, border_radius=8)

    color_j1 = CELESTE if jugador_actual == 1 else BLANCO
    color_j2 = CELESTE if jugador_actual == 2 else BLANCO

    screen.blit(fuente.render("Jugador 1", True, color_j1), (rect_mano1.x + 10, rect_mano1.y + 10))
    screen.blit(fuente.render("Jugador 2", True, color_j2), (rect_mano2.x + 10, rect_mano2.y + 10))
    screen.blit(fuente.render(f"Pozo ({len(pozo)})", True, BLANCO), (rect_pozo.x, rect_pozo.y - 22))

    # Resaltar zonas de enganche mientras se arrastra una ficha propia
    if ficha_seleccionada is not None and ficha_seleccionada.se_movio:
        zona_izq, zona_der = zonas_enganche(rect_tablero)
        for zona in (zona_izq, zona_der):
            resaltado = pygame.Surface((int(zona.width), int(zona.height)), pygame.SRCALPHA)
            resaltado.fill((255, 255, 0, 70))
            screen.blit(resaltado, zona.topleft)

    # --- Dibujar fichas ---
    for f in pozo:
        f.dibujar(screen, boca_abajo=True)

    for f in mano1:
        if f is not ficha_seleccionada:
            f.dibujar(screen)

    for f in mano2:
        if f is not ficha_seleccionada:
            f.dibujar(screen)

    for f in cadena:
        f.dibujar(screen)

    if ficha_seleccionada is not None:
        ficha_seleccionada.dibujar(screen)

    # --- Indicador de turno y mensajes ---
    texto_turno = fuente_grande.render(f"Turno: Jugador {jugador_actual}", True, BLANCO)
    screen.blit(texto_turno, texto_turno.get_rect(center=(ancho // 2, alto - 35)))

    if mensaje_timer > 0:
        color_msg = VERDE_MSG if mensaje == "¡Bien!" else ROJO_MSG
        texto_msg = fuente_grande.render(mensaje, True, color_msg)
        screen.blit(texto_msg, texto_msg.get_rect(center=(ancho // 2, alto - 65)))
        mensaje_timer -= 1

    pygame.display.flip()
    clock.tick(60)

pygame.quit()