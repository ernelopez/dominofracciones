#primera versión

import pygame
from fractions import Fraction

pygame.init()

# Dimensiones
ANCHO = 900
ALTO = 600

screen = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Dominó de fracciones")

clock = pygame.time.Clock()

# Colores
BLANCO = (255, 255, 255)
NEGRO = (0, 0, 0)
VERDE = (100, 220, 120)


class Fraccion:
    
    def __init__(self, numerador, denominador):
        self.numerador = numerador
        self.denominador = denominador

    # Valor usado para comparar
    def valor(self):
        return Fraction(self.numerador, self.denominador)

    # Texto que se muestra en pantalla
    def texto(self):
        return f"{self.numerador}/{self.denominador}"


class Ficha:

    def __init__(self, x, y, izquierda, derecha):

        self.x = x
        self.y = y

        self.izquierda = izquierda
        self.derecha = derecha

        self.ancho = 120
        self.alto = 60

        self.arrastrando = False
        self.offset_x = 0
        self.offset_y = 0


    def rect(self):

        return pygame.Rect(
            self.x,
            self.y,
            self.ancho,
            self.alto
        )


    def girar(self):

        self.izquierda, self.derecha = (
            self.derecha,
            self.izquierda
        )


    def dibujar(self, pantalla):

        rect = self.rect()

        pygame.draw.rect(
            pantalla,
            BLANCO,
            rect
        )

        pygame.draw.rect(
            pantalla,
            NEGRO,
            rect,
            2
        )

        # Línea divisoria
        pygame.draw.line(
            pantalla,
            NEGRO,
            (self.x + self.ancho//2, self.y),
            (self.x + self.ancho//2, self.y + self.alto),
            2
        )

        fuente = pygame.font.SysFont(None, 26)

        texto1 = fuente.render(
            self.izquierda.texto(),
            True,
            NEGRO
        )

        texto2 = fuente.render(
            self.derecha.texto(),
            True,
            NEGRO
        )

        pantalla.blit(
            texto1,
            (self.x + 10, self.y + 18)
        )

        pantalla.blit(
            texto2,
            (self.x + 70, self.y + 18)
        )


# Fichas de prueba
fichas = [

    Ficha(
        100,
        450,
        Fraccion(1,2),
        Fraccion(3,6)
    ),

    Ficha(
        250,
        450,
        Fraccion(2,3),
        Fraccion(4,6)
    ),

    Ficha(
        400,
        450,
        Fraccion(1,4),
        Fraccion(2,8)
    )

]


running = True

while running:

    screen.fill((40,40,40))


    # Zona de tablero
    pygame.draw.rect(
        screen,
        VERDE,
        (50,50,800,300),
        3
    )


    for evento in pygame.event.get():


        if evento.type == pygame.QUIT:
            running = False


        # Tomar ficha
        if evento.type == pygame.MOUSEBUTTONDOWN:

            if evento.button == 1:

                for ficha in fichas:

                    if ficha.rect().collidepoint(evento.pos):

                        ficha.arrastrando = True

                        ficha.offset_x = (
                            ficha.x - evento.pos[0]
                        )

                        ficha.offset_y = (
                            ficha.y - evento.pos[1]
                        )


        # Soltar ficha
        if evento.type == pygame.MOUSEBUTTONUP:

            if evento.button == 1:

                for ficha in fichas:
                    ficha.arrastrando = False


        # Mover ficha
        if evento.type == pygame.MOUSEMOTION:

            for ficha in fichas:

                if ficha.arrastrando:

                    ficha.x = (
                        evento.pos[0]
                        + ficha.offset_x
                    )

                    ficha.y = (
                        evento.pos[1]
                        + ficha.offset_y
                    )


        # Girar ficha
        if evento.type == pygame.KEYDOWN:

            if evento.key == pygame.K_r:

                for ficha in fichas:

                    if ficha.arrastrando:

                        ficha.girar()


    # Dibujar fichas
    for ficha in fichas:
        ficha.dibujar(screen)


    pygame.display.flip()

    clock.tick(60)


pygame.quit()