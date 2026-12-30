import pygame
import sys
import os
from settings import Settings
from states import SplashState


class Game:
    def __init__(self):
        pygame.init()
        self.settings = Settings().load()

        flags = pygame.SCALED
        if self.settings.fullscreen:
            flags |= pygame.FULLSCREEN
        try:
            self.screen = pygame.display.set_mode((1280, 720), flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((1280, 720), pygame.SCALED)

        pygame.display.set_caption("Ильинские Бродилки")
        self.running = True
        self.state = SplashState(self)

    def run(self):
        clock = pygame.time.Clock()
        while self.running:
            dt = min(clock.tick(60) / 1000.0, 0.05)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    break
                self.state.handle_event(event)

            if not self.running:
                break

            self.state.update(dt)
            if self.state.next_state is not None:
                self.state = self.state.next_state

            self.state.draw(self.screen)
            pygame.display.flip()

        self.settings.save()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    if getattr(sys, 'frozen', False):
        os.chdir(os.path.dirname(sys.executable))
    Game().run()