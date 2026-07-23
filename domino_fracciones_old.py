import pygame
import random
from fractions import Fraction

pygame.init()

ANCHO = 1200
ALTO = 800

screen = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Dominó de fracciones")

clock = pygame.time.Clock()

# Colores
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
VERDE = (100, 220, 120)
GRIS_FONDO = (40, 40, 40)
GRIS_POZO = (30, 30, 30)
AMARILLO = (250, 210, 90)
VERDE_MSG = (100, 220, 120)
ROJO_MSG = (220, 90, 90)

fuente = pygame.font.SysFont(None, 26)
fuente_grande = pygame.font.SysFont(None, 40)


class Fraccion:

    def __init__(self, numerador, denominador):
        self.numerador = numerador
        self.denominador = denominador

    # Valor usado para comparar (fracciones equivalentes tienen el mismo valor)
    def valor(self):
        return Fraction(self.numerador, self.denominador)

    # Texto que se muestra en pantalla
    def texto(self):
        return f"{self.numerador}/{self.denominador}"


class Ficha:

    ANCHO_FICHA = 100
    ALTO_FICHA = 55

    def __init__(self, izquierda, derecha, x=0, y=0):

        self.izquierda = izquierda
        self.derecha = derecha

        self.x = x
        self.y = y

        # Posición original en el pozo, para volver si el intento falla
        self.pozo_x = x
        self.pozo_y = y

        self.ancho = self.ANCHO_FICHA
        self.alto = self.ALTO_FICHA

        self.arrastrando = False
        self.offset_x = 0
        self.offset_y = 0

        # True mientras la ficha sigue disponible en el pozo
        self.en_pozo = True

    def rect(self):
        return pygame.Rect(self.x, self.y, self.ancho, self.alto)

    def girar(self):
        self.izquierda, self.derecha = self.derecha, self.izquierda

    def volver_al_pozo(self):
        self.x = self.pozo_x
        self.y = self.pozo_y
        self.en_pozo = True

    def dibujar(self, pantalla):

        rect = self.rect()

        color_fondo = AMARILLO if self.arrastrando else BLANCO

        pygame.draw.rect(pantalla, color_fondo, rect, border_radius=6)
        pygame.draw.rect(pantalla, NEGRO, rect, 2, border_radius=6)

        pygame.draw.line(
            pantalla,
            NEGRO,
            (self.x + self.ancho // 2, self.y),
            (self.x + self.ancho // 2, self.y + self.alto),
            2
        )

        texto1 = fuente.render(self.izquierda.texto(), True, NEGRO)
        texto2 = fuente.render(self.derecha.texto(), True, NEGRO)

        pantalla.blit(
            texto1,
            texto1.get_rect(center=(self.x + self.ancho * 0.25, self.y + self.alto // 2))
        )
        pantalla.blit(
            texto2,
            texto2.get_rect(center=(self.x + self.ancho * 0.75, self.y + self.alto // 2))
        )


# Las 28 fichas del juego (izquierda, derecha) como pares (numerador, denominador)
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


def crear_pozo():
    """Crea las 28 fichas y las acomoda en una grilla visible (el pozo)."""

    datos = FICHAS_DATA[:]
    random.shuffle(datos)

    fichas = []

    columnas = 7
    margen_x = 20
    margen_y = 15
    inicio_x = 30
    inicio_y = 40

    for i, (izq, der) in enumerate(datos):
        col = i % columnas
        fila = i // columnas

        x = inicio_x + col * (Ficha.ANCHO_FICHA + margen_x)
        y = inicio_y + fila * (Ficha.ALTO_FICHA + margen_y)

        ficha = Ficha(Fraccion(*izq), Fraccion(*der), x, y)
        fichas.append(ficha)

    return fichas


pozo = crear_pozo()
cadena = []  # fichas ya colocadas en el tablero, en orden de izquierda a derecha

jugador_actual = 1
mensaje = ""
mensaje_timer = 0

ficha_seleccionada = None

TABLERO_RECT = pygame.Rect(50, 340, 1100, 110)
ZONA_ANCHO = 160  # ancho de cada zona de enganche, en los extremos de la cadena


def zonas_enganche():
    """Devuelve (zona_izquierda, zona_derecha), las áreas donde hay que soltar
    la ficha para intentar engancharla a cada extremo del tablero."""

    if not cadena:
        centro = TABLERO_RECT.centerx
        zona = pygame.Rect(centro - ZONA_ANCHO, TABLERO_RECT.y, ZONA_ANCHO * 2, TABLERO_RECT.height)
        return zona, zona

    total_ancho = len(cadena) * Ficha.ANCHO_FICHA
    inicio_x = TABLERO_RECT.centerx - total_ancho // 2

    izq_x = inicio_x
    der_x = inicio_x + total_ancho

    zona_izq = pygame.Rect(izq_x - ZONA_ANCHO, TABLERO_RECT.y, ZONA_ANCHO, TABLERO_RECT.height)
    zona_der = pygame.Rect(der_x, TABLERO_RECT.y, ZONA_ANCHO, TABLERO_RECT.height)

    return zona_izq, zona_der


def reacomodar_cadena():
    """Recalcula la posición x,y de cada ficha ya colocada, para que se vean en fila."""

    total_ancho = len(cadena) * Ficha.ANCHO_FICHA
    inicio_x = TABLERO_RECT.centerx - total_ancho // 2
    y = TABLERO_RECT.centery - Ficha.ALTO_FICHA // 2

    for i, ficha in enumerate(cadena):
        ficha.x = inicio_x + i * Ficha.ANCHO_FICHA
        ficha.y = y


def mostrar_mensaje(texto, duracion=90):
    global mensaje, mensaje_timer
    mensaje = texto
    mensaje_timer = duracion


def cambiar_turno():
    global jugador_actual
    jugador_actual = 2 if jugador_actual == 1 else 1


def intentar_colocar(ficha, pos):
    """Valida si la ficha encaja donde fue soltada y actualiza el estado del juego."""

    # Primera ficha del juego: se acepta en cualquier orientación
    if not cadena:
        cadena.append(ficha)
        ficha.en_pozo = False
        reacomodar_cadena()
        mostrar_mensaje("¡Bien!")
        cambiar_turno()
        return

    zona_izq, zona_der = zonas_enganche()

    left_end = cadena[0].izquierda.valor()
    right_end = cadena[-1].derecha.valor()

    colocada = False

    if zona_izq.collidepoint(pos):
        if ficha.derecha.valor() == left_end:
            cadena.insert(0, ficha)
            colocada = True
        elif ficha.izquierda.valor() == left_end:
            ficha.girar()
            cadena.insert(0, ficha)
            colocada = True

    elif zona_der.collidepoint(pos):
        if ficha.izquierda.valor() == right_end:
            cadena.append(ficha)
            colocada = True
        elif ficha.derecha.valor() == right_end:
            ficha.girar()
            cadena.append(ficha)
            colocada = True

    if colocada:
        ficha.en_pozo = False
        reacomodar_cadena()
        mostrar_mensaje("¡Bien!")
        cambiar_turno()
    else:
        ficha.volver_al_pozo()
        mostrar_mensaje("¡Mal!")


running = True

while running:

    screen.fill(GRIS_FONDO)

    # Zona del pozo
    pygame.draw.rect(screen, GRIS_POZO, (10, 10, 1180, 320), border_radius=8)
    titulo_pozo = fuente.render("Pozo de fichas", True, BLANCO)
    screen.blit(titulo_pozo, (15, 15))

    # Zona de tablero
    pygame.draw.rect(screen, VERDE, TABLERO_RECT, 3, border_radius=8)

    # Resaltar las zonas de enganche mientras se arrastra una ficha
    if ficha_seleccionada is not None:
        zona_izq, zona_der = zonas_enganche()

        resaltado = pygame.Surface((zona_izq.width, zona_izq.height), pygame.SRCALPHA)
        resaltado.fill((255, 255, 0, 60))
        screen.blit(resaltado, zona_izq.topleft)

        if zona_der != zona_izq:
            resaltado2 = pygame.Surface((zona_der.width, zona_der.height), pygame.SRCALPHA)
            resaltado2.fill((255, 255, 0, 60))
            screen.blit(resaltado2, zona_der.topleft)

    for evento in pygame.event.get():

        if evento.type == pygame.QUIT:
            running = False

        # Tomar una ficha del pozo
        if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
            for ficha in reversed(pozo):
                if ficha.en_pozo and ficha.rect().collidepoint(evento.pos):
                    ficha_seleccionada = ficha
                    ficha.arrastrando = True
                    ficha.offset_x = ficha.x - evento.pos[0]
                    ficha.offset_y = ficha.y - evento.pos[1]
                    break

        # Soltar la ficha: se intenta colocar en el tablero
        if evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
            if ficha_seleccionada is not None:
                ficha_seleccionada.arrastrando = False
                intentar_colocar(ficha_seleccionada, evento.pos)
                ficha_seleccionada = None

        # Mover la ficha mientras se arrastra
        if evento.type == pygame.MOUSEMOTION:
            if ficha_seleccionada is not None:
                ficha_seleccionada.x = evento.pos[0] + ficha_seleccionada.offset_x
                ficha_seleccionada.y = evento.pos[1] + ficha_seleccionada.offset_y

        # Girar la ficha mientras se arrastra (por si el jugador quiere ver el otro lado)
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_r:
            if ficha_seleccionada is not None:
                ficha_seleccionada.girar()

    # Dibujar las fichas que siguen en el pozo
    for ficha in pozo:
        if ficha.en_pozo:
            ficha.dibujar(screen)

    # Dibujar las fichas ya colocadas en el tablero
    for ficha in cadena:
        ficha.dibujar(screen)

    # Indicador de turno
    texto_turno = fuente_grande.render(f"Turno: Jugador {jugador_actual}", True, BLANCO)
    screen.blit(texto_turno, (480, 460))

    # Mensaje de acierto / error
    if mensaje_timer > 0:
        color_msg = VERDE_MSG if mensaje == "¡Bien!" else ROJO_MSG
        texto_msg = fuente_grande.render(mensaje, True, color_msg)
        screen.blit(texto_msg, (540, 505))
        mensaje_timer -= 1

    pygame.display.flip()
    clock.tick(60)

pygame.quit()