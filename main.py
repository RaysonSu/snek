from __future__ import annotations

import os
import time
import colorama

# from typing import MutableSequence
from random import randint
from threading import Thread

from pynput import keyboard
from pynput.keyboard import Key, KeyCode


DEFAULT_SNEK_LENGTH = 3

class BitMap:
    def __init__(self, data: list[list[int]]) -> None:
        self.__data = data
    
    def get_pixel_data(self, row: int, col: int) -> int:
        return self.__data[row][col]

    @property
    def height(self) -> int:
        return len(self.__data)
    
    @property
    def width(self) -> int:
        return len(self.__data[0])

class Sprite:
    def __init__(self, bit_maps: list[BitMap], pallet_id: int, sprite_id: int = 0, x: int = 0, y: int = 0, z: int = 0) -> None:
        self.bit_maps = bit_maps
        self.pallet_id = pallet_id
        self.sprite_id = sprite_id
        self.x = x
        self.y = y
        self.z = z

class Palette:
    def __init__(self, colors: list[None | str]) -> None:
        self.__colors = colors
    
    def update_color(self, id: int, new_color: None | str) -> None:
        self.__colors[id] = new_color
    
    def get_color(self, id: int) -> str | None:
        return self.__colors[id]

class Snek:
    def __init__(self, x: int = 0, y: int = 0) -> None:
        self.__head = SnekPart(x, y, color=1)
        self.__tail = self.__head
    
    @property
    def head(self) -> SnekPart:
        return self.__head
    
    def get_longer(self) -> SnekPart:
        new_part = SnekPart(self.__tail.x, self.__tail.y)
        new_part.z -= 1

        self.__tail.child = new_part
        self.__tail = new_part

        return self.__tail
    
    def move(self, dx: int, dy: int) -> None:
        part = self.__head

        prev_x = part.x
        prev_y = part.y

        part.x += dx
        part.y += dy

        while part.child:
            child = part.child

            # what??
            prev_x, child.x = child.x, prev_x
            prev_y, child.y = child.y, prev_y

            part = child
    
    def contains(self, x: int, y: int) -> bool:
        part = self.head
        while part:
            if x == part.x and y == part.y:
                return True

            part = part.child
        
        return False


class SnekPart(Sprite):
    def __init__(self, x: int = 0, y: int = 0, child: SnekPart | None = None, color: int = 0) -> None:
        super().__init__([BitMap([[color]])], 0, 0, x, y, 1)
        self.child = child

class Apple(Sprite):
    def __init__(self, x: int = 0, y: int = 0) -> None:
        super().__init__([BitMap([[3]])], 0, 0, x, y, 1)

class Renderer:
    def __init__(self, width: int = 100, height: int = 100) -> None:
        self.__sprites: dict[int, Sprite] = {}
        self.__palettes: list[Palette] = []
        self.__width = width
        self.__height = height
        self.__grid: list[list[tuple[int, None | str]]] = [[(-100000, None) for _ in range(self.__width)] for _ in range(self.__height)]

        self.__screen_cleared = False
    
    @property
    def width(self) -> int:
        return self.__width

    @property
    def height(self) -> int:
        return self.__height

    def __move_cursor_to_top_left_corner(self) -> None:
        print("\x1b[H", end="")
    
    def __clear_screen(self) -> None:
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def __update_grid(self) -> None:
        # TODO: optimise
        self.__grid = [[(-100000, None) for _ in range(self.__width)] for _ in range(self.__height)]

        for sprite in self.__sprites.values():
            if not sprite:
                continue

            row = sprite.y
            col = sprite.x

            bit_map = sprite.bit_maps[sprite.sprite_id]
            for sprite_row in range(bit_map.height):
                for sprite_col in range(bit_map.width):
                    palette = self.__palettes[sprite.pallet_id]
                    tile = palette.get_color(bit_map.get_pixel_data(sprite_row, sprite_col))

                    if not tile:
                        continue

                    tile_row = row + sprite_row
                    tile_col = col + sprite_col

                    if 0 <= tile_row < self.__height and 0 <= tile_col < self.__width:
                        self.__grid[tile_row][tile_col] = max(self.__grid[tile_row][tile_col], (sprite.z, tile))
                    
                    # col += 1
        
    def render(self) -> None:
        self.__update_grid()

        if not self.__screen_cleared:
            self.__clear_screen()
            self.__screen_cleared = True
        
        self.__move_cursor_to_top_left_corner()
        for line in self.__grid:
            for _, tile in line:
                print(colorama.Back.RESET, end="")
                if tile:
                    print(tile, end="")
                print("  ", end="")
            
            print(colorama.Back.RESET)
                

    def update_palette(self, palette_id: int, color_id: int, color: str) -> None:
        self.__palettes[palette_id].update_color(color_id, color)
    
    def create_palette(self, size: int) -> int:
        self.__palettes.append(Palette([None for _ in range(size)]))
        return len(self.__palettes) - 1
    
    def add_sprite(self, sprite: Sprite) -> int:
        id = 0
        while id in self.__sprites:
            id = randint(0, (1 << 31) - 1)
        self.__sprites[id] = sprite
        return id
    
    def remove_sprite(self, id: int) -> None:
        del self.__sprites[id]

class Game:
    def __init__(self, width: int, height: int) -> None:
        self.__width = width
        self.__height = height
        self.__engine = Renderer(width, height)
        
        self.__palette_id = self.__engine.create_palette(4)
        self.__engine.update_palette(self.__palette_id, 0, colorama.Back.GREEN)
        self.__engine.update_palette(self.__palette_id, 1, colorama.Back.BLUE)
        self.__engine.update_palette(self.__palette_id, 2, colorama.Back.WHITE)
        self.__engine.update_palette(self.__palette_id, 3, colorama.Back.RED)

        self.__snek = Snek(width // 2, height // 2)

        self.__engine.add_sprite(self.__snek.head)
        for _ in range(DEFAULT_SNEK_LENGTH - 1):
            self.__engine.add_sprite(self.__snek.get_longer())
            self.__snek.move(0, 1)
        
        
        vertical_wall = BitMap([[2] for _ in range(self.__engine.height)])
        horizontal_wall = BitMap([[2 for _ in range(self.__engine.width)]])

        self.__engine.add_sprite(Sprite([vertical_wall], 0, 0, 0, 0, 100))
        self.__engine.add_sprite(Sprite([horizontal_wall], 0, 0, 0, 0, 100))
        self.__engine.add_sprite(Sprite([vertical_wall], 0, 0, self.__engine.width - 1, 0, 100))
        self.__engine.add_sprite(Sprite([horizontal_wall], 0, 0, 0, self.__engine.height - 1, 100))

        self.__apple = Apple(1, 1)
        self.__spwan_apple()
        self.__engine.add_sprite(self.__apple)

        self.__vx, self.__vy = 0, 1
        self.__snek_alive = True

        self.__render_thread = Thread(target=self.__tick_handler)
        self.__control_thread = keyboard.Listener(on_release=self.__control_handler)
    
    def __tick_handler(self) -> None:
        while self.__snek_alive:
            self.__tick()
            time.sleep(1 / 4)
        
        self.__control_thread.stop()
    
    def __control_handler(self, key: Key | KeyCode | None) -> None:
        if key == Key.right:
            self.__vx, self.__vy = 1, 0
        elif key == Key.left:
            self.__vx, self.__vy = -1, 0
        elif key == Key.up:
            self.__vx, self.__vy = 0, -1
        elif key == Key.down:
            self.__vx, self.__vy = 0, 1

        # return self.__snek_alive

    def __tick(self) -> None:
        x, y = self.__snek.head.x + self.__vx, self.__snek.head.y + self.__vy

        if self.__snek.contains(x, y):
            self.__snek_alive = False
        
        if x == self.__apple.x and y == self.__apple.y:
            self.__engine.add_sprite(self.__snek.get_longer())
            self.__spwan_apple()

        if x == 1 or x == self.__width - 1 or y == 1 or y == self.__height - 1:
            self.__snek_alive = False
        
        self.__snek.move(self.__vx, self.__vy)
        self.__engine.render()

    def __spwan_apple(self) -> None:
        while True:
            x = randint(1, self.__width - 1)
            y = randint(1, self.__height - 1)

            if self.__apple.x == x or self.__apple.y == y:
                continue

            if self.__snek.contains(x, y):
                continue
                
            self.__apple.x = x
            self.__apple.y = y
            return

    def start(self) -> None:
        self.__render_thread.start()
        self.__control_thread.start()

        


def main() -> None:
    game = Game(20, 20)
    game.start()

if __name__ == "__main__":
    main()
